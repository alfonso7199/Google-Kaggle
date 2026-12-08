# Copyright 2026 PE-Vericore Contributors
# Licensed under the Apache License, Version 2.0

"""Container, multimodal vision/PDF, hard-gate audit, and MCP tool layer."""

from __future__ import annotations

import base64
import collections
import io
import json
import os
import posixpath
import re
import shlex
from typing import Any

import auditor
from PIL import Image
import pypdfium2 as pdfium
import taskbridge

TOOL_RESULT_CHARS = 30_000
DIRECT_MCP_CHARS = 35_000
MAX_DIRECT_TOOLS = 96
DEFAULT_IMAGE_MAX_DIM = int(os.environ.get("IMAGE_MAX_DIM", "1600"))
MAX_PDF_PAGES_PER_CALL = 3


# Gemini (and some OpenAI-compatible backends behind LiteLLM) accept only an
# OpenAPI-style subset of JSON Schema for function parameters; one unsupported
# keyword ($ref, anyOf, const, additionalProperties, ...) in one MCP tool makes
# every model call fail. Claude accepts full JSON Schema, so it keeps the
# original schemas (lossless); every other model gets a sanitized copy where
# whatever is dropped is moved into the description text.
SANITIZE_SCHEMAS = os.environ.get(
    "SANITIZE_TOOL_SCHEMAS",
    "0" if "claude" in os.environ.get("MODEL_NAME", "").lower() else "1",
) == "1"
_SCHEMA_KEEP = {
    "type", "description", "enum", "properties", "required", "items",
    "nullable", "minimum", "maximum", "minItems", "maxItems", "minLength",
    "maxLength", "format",
}
_SCHEMA_TYPES = {"string", "number", "integer", "boolean", "array", "object"}
_SCHEMA_FORMATS = {"date-time", "enum", "int32", "int64", "float", "double"}


def sanitize_schema(
    schema: Any, defs: dict[str, Any] | None = None, depth: int = 0
) -> dict[str, Any]:
  """Reduces a JSON Schema to the portable subset (see SANITIZE_SCHEMAS)."""
  if not isinstance(schema, dict) or depth > 12:
    return {"type": "string"}
  if defs is None:
    defs = {**schema.get("definitions", {}), **schema.get("$defs", {})}
  notes: list[str] = []
  ref = schema.get("$ref")
  if isinstance(ref, str):
    target = defs.get(ref.rsplit("/", 1)[-1])
    merged = {**(target or {}), **{k: v for k, v in schema.items() if k != "$ref"}}
    return sanitize_schema(merged, defs, depth + 1)
  for key in ("anyOf", "oneOf"):
    options = schema.get(key)
    if isinstance(options, list) and options:
      non_null = [o for o in options if not (isinstance(o, dict) and o.get("type") == "null")]
      chosen = non_null[0] if non_null else {"type": "string"}
      base = {k: v for k, v in schema.items() if k != key}
      out = sanitize_schema({**chosen, **base}, defs, depth + 1)
      if len(non_null) > 1:
        alts = ", ".join(
            json.dumps(o, separators=(",", ":"))[:120] for o in non_null[1:4]
        )
        out["description"] = (out.get("description", "") + f" (also accepts: {alts})").strip()
      if len(non_null) < len(options):
        out["nullable"] = True
      return out
  all_of = schema.get("allOf")
  if isinstance(all_of, list) and all_of:
    merged: dict[str, Any] = {k: v for k, v in schema.items() if k != "allOf"}
    for part in all_of:
      part = sanitize_schema(part, defs, depth + 1)
      merged.setdefault("properties", {}).update(part.get("properties", {}))
      merged["required"] = sorted(set(merged.get("required", [])) | set(part.get("required", [])))
      for k, v in part.items():
        if k not in ("properties", "required"):
          merged.setdefault(k, v)
    return sanitize_schema(merged, defs, depth + 1)

  out: dict[str, Any] = {}
  typ = schema.get("type")
  if isinstance(typ, list):
    if "null" in typ:
      out["nullable"] = True
    typ = next((t for t in typ if t != "null"), "string")
  if "const" in schema:
    schema = {**schema, "enum": [schema["const"]]}
  if typ not in _SCHEMA_TYPES:
    typ = (
        "object" if "properties" in schema
        else "array" if "items" in schema
        else "string"
    )
  out["type"] = typ
  for key, value in schema.items():
    if key in ("type", "properties", "items", "required", "enum", "format"):
      continue
    if key in _SCHEMA_KEEP:
      out[key] = value
    elif key not in ("$schema", "$defs", "definitions", "title", "const", "$id",
                     "$comment", "examples", "additionalProperties",
                     "readOnly", "writeOnly", "deprecated"):
      notes.append(f"{key}={json.dumps(value, separators=(',', ':'))[:80]}")
  enum = schema.get("enum")
  if isinstance(enum, list) and enum:
    if typ == "string" and all(isinstance(e, str) for e in enum):
      out["enum"] = enum
    else:
      notes.append("allowed values: " + ", ".join(json.dumps(e) for e in enum[:20]))
  fmt = schema.get("format")
  if isinstance(fmt, str):
    if fmt in _SCHEMA_FORMATS:
      out["format"] = fmt
    else:
      notes.append(f"format={fmt}")
  if typ == "object":
    props = schema.get("properties")
    out["properties"] = {
        str(k): sanitize_schema(v, defs, depth + 1)
        for k, v in (props.items() if isinstance(props, dict) else [])
    }
    req = schema.get("required")
    if isinstance(req, list):
      req = [r for r in req if r in out["properties"]]
      if req:
        out["required"] = req
  elif typ == "array":
    out["items"] = sanitize_schema(schema.get("items") or {"type": "string"}, defs, depth + 1)
  if notes:
    out["description"] = (
        (out.get("description") or "") + " [" + "; ".join(notes) + "]"
    ).strip()
  if isinstance(out.get("description"), str):
    out["description"] = out["description"][:1024]
  return out


def clip(text: str, limit: int = TOOL_RESULT_CHARS) -> str:
  if len(text) <= limit:
    return text
  head = limit * 2 // 3
  return (
      f"{text[:head]}\n[... {len(text) - limit} characters cut ...]\n"
      f"{text[-(limit - head):]}"
  )


def unique_name(name: str, taken: Any) -> str:
  candidate, n = name[:64], 1
  while candidate in taken:
    n += 1
    candidate = f"{name[:63 - len(str(n))]}_{n}"
  return candidate


def tool_spec(
    name: str, description: str, required: list[str], **properties: Any
) -> dict[str, Any]:
  return {
      "type": "function",
      "function": {
          "name": name,
          "description": description,
          "parameters": {
              "type": "object",
              "properties": properties,
              "required": required,
          },
      },
  }


CORE_READ_TOOLS = [
    tool_spec(
        "bash",
        "Run a bash command in the task container (starts in workdir) and"
        " return exit code and output. Only files persist between calls.",
        ["command"],
        command={"type": "string"},
        timeout_sec={
            "type": "integer",
            "description": "Timeout in seconds (default 120, max 600).",
        },
    ),
    tool_spec(
        "read_file",
        "Read a text file from the task container with line numbers. Use"
        " start_line/end_line (1-indexed inclusive) for large files.",
        ["path"],
        path={"type": "string"},
        start_line={"type": "integer"},
        end_line={"type": "integer"},
    ),
    tool_spec(
        "search_corpus",
        "Fast multi-format regex/keyword search across PDF, DOCX, XLSX, CSV,"
        " EML, SEC, TXT, MD, JSON, and XML files inside a container directory."
        " Returns file paths, page/sheet/line locations, and snippets.",
        ["directory", "query"],
        directory={"type": "string"},
        query={"type": "string"},
        extensions={
            "type": "string",
            "description": (
                "Optional comma-separated extensions, e.g. '.pdf,.docx,.xlsx'."
            ),
        },
        max_hits={
            "type": "integer",
            "description": "Maximum matches to return (default 25, max 60).",
        },
    ),
    tool_spec(
        "audit_deliverable",
        "Deterministic Hard-Gate structural audit on a deliverable file or"
        " archive (.zip, .xlsx, .docx, .pdf, .dxf, .ifc, .py, .csv, .json,"
        " .md). Checks ZIP CRC & every inner member, Excel error cells"
        " (#REF!/#DIV/0!/#VALUE!/#NAME?/NaN) AND uncached formulas (data_only"
        " None), DOCX/PDF readability & placeholders, DXF extents, and IFC"
        " express_rules validation.",
        ["path"],
        path={"type": "string"},
    ),
    tool_spec(
        "audit_citations",
        "Deterministic citation & constraint-register precision auditor."
        " Verifies every row of a constraint register (.xlsx/.csv or inside a"
        " .zip) against the raw project corpus: checks that every cited"
        " document exists, flags potentially superseded revisions, verifies"
        " cited clauses appear in the matched document, and reports estimated"
        " precision.",
        ["register_path", "corpus_dir"],
        register_path={"type": "string"},
        corpus_dir={"type": "string"},
    ),
]

VISION_TOOLS = [
    tool_spec(
        "view_image",
        "Visually inspect an image file (.png, .jpg, .webp) from the task"
        " container. Use optional normalized crop_box [x0, y0, x1, y1] (0..1)"
        " to zoom into CAD callouts, schedules, legends, or title blocks.",
        ["path"],
        path={"type": "string"},
        crop_box={
            "type": "array",
            "items": {"type": "number"},
            "description": (
                "Optional normalized [x0, y0, x1, y1] in 0.0..1.0 to zoom into"
                " a region."
            ),
        },
        max_dim={
            "type": "integer",
            "description": (
                "Max width/height in pixels (default 1600, max 2400)."
            ),
        },
    ),
    tool_spec(
        "render_pdf_pages",
        "Render 1-indexed pages of a PDF file from the task container into"
        " images so you can inspect drawings, markups, diagrams, and scanned"
        " tables visually (up to 3 pages per call).",
        ["path", "pages"],
        path={"type": "string"},
        pages={
            "type": "array",
            "items": {"type": "integer"},
            "description": "List of 1-indexed page numbers (max 3 per call).",
        },
        dpi={
            "type": "integer",
            "description": (
                "Render DPI (72..250, default 150; use 200-250 with crop_box"
                " for tiny CAD callouts)."
            ),
        },
        crop_box={
            "type": "array",
            "items": {"type": "number"},
            "description": (
                "Optional normalized [x0, y0, x1, y1] in 0.0..1.0 to crop each"
                " rendered page."
            ),
        },
    ),
]

WRITE_TOOLS = [
    tool_spec(
        "write_file",
        "Create or overwrite a text file in the task container; parent"
        " directories are created automatically.",
        ["path", "content"],
        path={"type": "string"},
        content={"type": "string"},
        append={
            "type": "boolean",
            "description": "Append to end of file instead of overwriting.",
        },
    ),
    tool_spec(
        "edit_file",
        "Replace exact text in a text file. old_text must match uniquely unless"
        " replace_all is true.",
        ["path", "old_text", "new_text"],
        path={"type": "string"},
        old_text={"type": "string"},
        new_text={"type": "string"},
        replace_all={"type": "boolean"},
    ),
]

MCP_EXPLORER_TOOLS = [
    tool_spec(
        "mcp_find",
        "Search the task's MCP tools by app/prefix or keywords and show their"
        " full descriptions and JSON parameter schemas.",
        ["query"],
        query={
            "type": "string",
            "description": "Tool name, app prefix, or keywords.",
        },
    ),
    tool_spec(
        "mcp_call",
        "Call one of the task's MCP tools by exact name as listed.",
        ["tool", "arguments"],
        tool={"type": "string"},
        arguments={"type": "object"},
    ),
]


def _apply_crop_and_resize(
    img: Image.Image, crop_box: Any, max_dim: int
) -> tuple[Image.Image, str]:
  orig_w, orig_h = img.size
  crop_note = "full"
  if isinstance(crop_box, list) and len(crop_box) == 4:
    try:
      x0, y0, x1, y1 = [float(v) for v in crop_box]
      x0 = max(0.0, min(1.0, x0))
      y0 = max(0.0, min(1.0, y0))
      x1 = max(0.0, min(1.0, x1))
      y1 = max(0.0, min(1.0, y1))
      if x1 > x0 and y1 > y0:
        px0, py0 = int(round(x0 * orig_w)), int(round(y0 * orig_h))
        px1, py1 = int(round(x1 * orig_w)), int(round(y1 * orig_h))
        if px1 > px0 and py1 > py0:
          img = img.crop((px0, py0, px1, py1))
          crop_note = f"crop=[{x0:.2f},{y0:.2f},{x1:.2f},{y1:.2f}]"
    except (TypeError, ValueError):
      pass
  if img.mode not in ("RGB", "RGBA"):
    img = img.convert("RGB")
  w, h = img.size
  cap = max(256, min(2400, int(max_dim or DEFAULT_IMAGE_MAX_DIM)))
  if max(w, h) > cap:
    scale = cap / float(max(w, h))
    img = img.resize(
        (max(1, int(round(w * scale))), max(1, int(round(h * scale)))),
        Image.Resampling.LANCZOS,
    )
  return img, f"{orig_w}x{orig_h}->{img.size[0]}x{img.size[1]} ({crop_note})"


# Claude rejects images over 5 MB and the request fails for every model call
# that still carries one, so photo-like pages and scans (which PNG barely
# compresses) are re-encoded as JPEG and, if still too big, scaled down.
IMAGE_B64_LIMIT = 4_500_000


def _encode_png_b64(img: Image.Image) -> str:
  buf = io.BytesIO()
  img.save(buf, format="PNG", optimize=True)
  return base64.b64encode(buf.getvalue()).decode("ascii")


def _encode_image_b64(img: Image.Image) -> tuple[str, str]:
  """Encodes `img` as PNG, or JPEG when the PNG would exceed IMAGE_B64_LIMIT.

  Returns the base64 data and its media type.
  """
  b64 = _encode_png_b64(img)
  if len(b64) <= IMAGE_B64_LIMIT:
    return b64, "image/png"
  rgb = img.convert("RGB")
  quality = 85
  while True:
    buf = io.BytesIO()
    rgb.save(buf, format="JPEG", quality=quality, optimize=True)
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    w, h = rgb.size
    if len(b64) <= IMAGE_B64_LIMIT or max(w, h) <= 512:
      return b64, "image/jpeg"
    rgb = rgb.resize(
        (max(1, int(w * 0.8)), max(1, int(h * 0.8))),
        Image.Resampling.LANCZOS,
    )
    quality = max(60, quality - 5)


def _inline_py_command(script: str, args: list[str]) -> str:
  """Builds a shell-safe python3 invocation executing `script` with `args`."""
  payload = base64.b64encode(script.encode("utf-8")).decode("ascii")
  quoted = " ".join(shlex.quote(a) for a in args)
  return (
      "python3 -c "
      f"\"import base64,sys; exec(compile(base64.b64decode('{payload}'),"
      " '<pe_audit>', 'exec'))\" "
      f"{quoted}"
  )


def _tool_parameters(schema: Any) -> dict[str, Any]:
  """Function-call parameters for one MCP tool's inputSchema."""
  if SANITIZE_SCHEMAS:
    params = sanitize_schema(schema or {"type": "object"})
    if params.get("type") != "object":  # MCP inputSchema is always an object
      params = {"type": "object", "properties": {}}
    return params
  params = {
      k: v for k, v in (schema if isinstance(schema, dict) else {}).items()
      if k != "$schema"
  } or {"type": "object", "properties": {}}
  # Claude takes full JSON Schema, except at the top level: the input schema
  # must be `type: object` without anyOf/oneOf/allOf, or every request fails.
  typ = params.get("type")
  if any(k in params for k in ("anyOf", "oneOf", "allOf")) or (
      typ is not None and typ != "object"
      and not (isinstance(typ, list) and "object" in typ)
  ):
    params = sanitize_schema(params)
    if params.get("type") != "object":
      params = {"type": "object", "properties": {}}
  else:
    params["type"] = "object"
  return params


class MCPServer(taskbridge.MCPClient):
  """Client wrapper for a task MCP server."""

  def __init__(self, session: taskbridge.Session, spec: dict[str, Any]) -> None:
    super().__init__(session, spec["url"], client="pe-vericore")
    self.name = spec["name"]
    self.tools: list[dict[str, Any]] = []

  async def start(self) -> None:
    await self.initialize()
    self.tools = await self.list_tools()

  async def call(self, name: str, arguments: dict[str, Any]) -> str:
    result = await self.call_tool(name, arguments)
    parts: list[str] = []
    content = (
        result.get("content") if isinstance(result.get("content"), list) else []
    )
    for item in content:
      kind = item.get("type") if isinstance(item, dict) else None
      if kind == "text":
        parts.append(str(item.get("text", "")))
      elif kind == "resource":
        parts.append(json.dumps(item.get("resource"))[:TOOL_RESULT_CHARS])
      elif kind == "resource_link":
        parts.append(json.dumps(item)[:TOOL_RESULT_CHARS])
      else:
        parts.append(f"[{kind or 'unknown'} content not shown]")
    if not parts and result.get("structuredContent") is not None:
      parts.append(json.dumps(result["structuredContent"]))
    text = "\n".join(parts) or "(no content)"
    return f"error: {text}" if result.get("isError") else text


class ToolRegistry:
  """Manages container tools, vision/PDF, hard-gate auditors, and MCP routing."""

  def __init__(
      self, session: taskbridge.Session, *, enable_vision: bool = True
  ) -> None:
    self.session = session
    self.enable_vision = enable_vision
    self.mcp: dict[str, tuple[MCPServer, dict[str, Any]]] = {}
    self.mcp_direct_functions: list[dict[str, Any]] = []
    self.use_mcp_explorer = False
    self.mcp_prompt_section = ""
    self.pending_images: list[dict[str, Any]] = []
    self.modified_files: set[str] = set()
    self.mcp_action_log: list[str] = []
    self.tool_counts: collections.Counter[str] = collections.Counter()

  async def connect_mcp(self) -> str:
    for spec in self.session.mcp_servers:
      server = MCPServer(self.session, spec)
      try:
        await server.start()
      except (taskbridge.TaskError, RuntimeError, ValueError) as exc:
        await self.session.log(f"MCP server {server.name} unavailable: {exc}")
        continue
      for t in server.tools:
        raw_name = re.sub(r"[^A-Za-z0-9_-]", "_", f"{server.name}__{t['name']}")
        self.mcp[unique_name(raw_name, self.mcp)] = (server, t)
      await self.session.log(
          f"MCP server {server.name}: {len(server.tools)} tools"
      )

    if not self.mcp:
      self.mcp_prompt_section = ""
      return ""

    functions = [
        {
            "type": "function",
            "function": {
                "name": name,
                "description": (t.get("description") or t["name"])[:1024],
                "parameters": _tool_parameters(t.get("inputSchema")),
            },
        }
        for name, (_, t) in self.mcp.items()
    ]

    groups: dict[str, list[str]] = collections.defaultdict(list)
    for full_name, (server, t) in self.mcp.items():
      tname = t["name"]
      prefix = re.split(r"[_.:-]", tname)[0] if tname else "general"
      groups[f"{server.name}/{prefix}"].append(full_name)

    directory_lines = [
        f"- `{grp}` ({len(names)} tools): {', '.join(names[:12])}"
        + (f", ... (+{len(names) - 12} more)" if len(names) > 12 else "")
        for grp, names in sorted(groups.items())
    ]
    directory = "\n".join(directory_lines)

    base_count = len(CORE_READ_TOOLS) + len(VISION_TOOLS) + len(WRITE_TOOLS)
    if (
        len(json.dumps(functions)) <= DIRECT_MCP_CHARS
        and base_count + len(functions) <= MAX_DIRECT_TOOLS
    ):
      self.mcp_direct_functions = functions
      self.use_mcp_explorer = False
      self.mcp_prompt_section = (
          "\n\n### Task MCP Enterprise Apps (Direct Tools):\n"
          "The task provides live local applications via MCP tools (check if"
          " any app requires a login/session tool first):\n"
          f"{directory}"
      )
    else:
      self.mcp_direct_functions = []
      self.use_mcp_explorer = True
      self.mcp_prompt_section = (
          "\n\n### Task MCP Enterprise Apps (Catalog Explorer):\n"
          "The task provides live local applications grouped below. Call"
          " `mcp_find` with an app prefix or keyword to inspect parameter"
          " schemas, then call `mcp_call` to invoke tools (check if any app"
          " requires a login/session tool first):\n"
          f"{directory}"
      )
    return self.mcp_prompt_section

  def get_tools(self, *, read_only: bool = False) -> list[dict[str, Any]]:
    base = list(CORE_READ_TOOLS)
    if self.enable_vision:
      base += list(VISION_TOOLS)
    if not read_only:
      base += list(WRITE_TOOLS)
    if self.use_mcp_explorer:
      return base + list(MCP_EXPLORER_TOOLS)
    return base + list(self.mcp_direct_functions)

  def pop_pending_images(self) -> list[dict[str, Any]]:
    imgs = list(self.pending_images)
    self.pending_images.clear()
    return imgs

  def resolve_path(self, path: str) -> str:
    if path.startswith("/"):
      return posixpath.normpath(path)
    return posixpath.normpath(posixpath.join(self.session.workdir, path))

  def audit_summary(self) -> str:
    files = sorted(self.modified_files)
    file_str = (
        "\n".join(f"  - {p}" for p in files)
        if files
        else "  (none recorded via write_file/edit_file; inspect bash outputs)"
    )
    mcp_str = (
        "\n".join(f"  - {entry}" for entry in self.mcp_action_log[-40:])
        if self.mcp_action_log
        else "  (none)"
    )
    return (
        f"Files written/edited via file tools:\n{file_str}\n\n"
        f"Recent MCP tool calls ({len(self.mcp_action_log)} total):\n{mcp_str}"
    )

  async def run_tool(
      self, name: str, args: dict[str, Any], *, read_only: bool = False
  ) -> str:
    self.tool_counts[name] += 1
    try:
      if name == "bash":
        cmd = str(args["command"])
        timeout = int(args.get("timeout_sec") or 120)
        res = await self.session.exec(cmd, timeout_sec=timeout)
        out = res.get("output", "")
        note = " [timed out]" if res.get("timed_out") else ""
        trunc = " [output truncated]" if res.get("truncated") else ""
        return clip(f"exit code {res.get('exit_code')}{note}{trunc}\n{out}")

      if name == "read_file":
        path = str(args["path"])
        raw = await self.session.read_file(path)
        text = raw.decode("utf-8", "replace")
        lines = text.splitlines()
        start = max(1, int(args.get("start_line") or 1))
        end = int(args.get("end_line") or len(lines))
        end = min(len(lines), max(start, end))
        numbered = "\n".join(
            f"{i}: {lines[i - 1]}" for i in range(start, end + 1)
        )
        header = f"[{path}: showing lines {start}-{end} of {len(lines)}]\n"
        return clip(header + numbered)

      if name == "search_corpus":
        directory = str(args["directory"])
        query = str(args["query"])
        exts = str(args.get("extensions") or "")
        max_hits = str(max(1, min(60, int(args.get("max_hits") or 25))))
        cmd = _inline_py_command(
            auditor.CORPUS_SEARCH_SCRIPT, [directory, query, exts, max_hits]
        )
        res = await self.session.exec(cmd, timeout_sec=120)
        return clip(res.get("output") or f"exit code {res.get('exit_code')}")

      if name == "audit_deliverable":
        target = str(args["path"])
        cmd = _inline_py_command(auditor.DELIVERABLE_AUDITOR_SCRIPT, [target])
        res = await self.session.exec(cmd, timeout_sec=180)
        return clip(res.get("output") or f"exit code {res.get('exit_code')}")

      if name == "audit_citations":
        reg_path = str(args["register_path"])
        corpus_dir = str(args["corpus_dir"])
        cmd = _inline_py_command(
            auditor.CITATION_AUDITOR_SCRIPT, [reg_path, corpus_dir]
        )
        res = await self.session.exec(cmd, timeout_sec=180)
        return clip(res.get("output") or f"exit code {res.get('exit_code')}")

      if name == "write_file":
        if read_only:
          return "error: write_file is disabled during read-only phase."
        path = str(args["path"])
        content = str(args["content"])
        append = bool(args.get("append", False))
        size = await self.session.write_file(path, content, append=append)
        norm = self.resolve_path(path)
        if not norm.startswith("/tmp/"):
          self.modified_files.add(norm)
        return f"wrote {size} bytes to {path}"

      if name == "edit_file":
        if read_only:
          return "error: edit_file is disabled during read-only phase."
        path = str(args["path"])
        old = str(args["old_text"])
        new = str(args["new_text"])
        replace_all = bool(args.get("replace_all", False))
        if not old:
          return "error: old_text must not be empty"
        text = (await self.session.read_file(path)).decode("utf-8", "replace")
        count = text.count(old)
        if count == 0:
          return f"error: old_text not found in {path}"
        if count > 1 and not replace_all:
          return (
              f"error: old_text appears {count} times in {path}; provide more"
              " surrounding context or set replace_all=true"
          )
        updated = (
            text.replace(old, new) if replace_all else text.replace(old, new, 1)
        )
        size = await self.session.write_file(path, updated)
        norm = self.resolve_path(path)
        if not norm.startswith("/tmp/"):
          self.modified_files.add(norm)
        return (
            f"replaced {count if replace_all else 1} occurrence(s) in {path}"
            f" ({size} bytes)"
        )

      if name == "view_image":
        if not self.enable_vision:
          return "error: vision tools are disabled in this HARNESS_MODE."
        return await self._view_image(args)

      if name == "render_pdf_pages":
        if not self.enable_vision:
          return "error: vision tools are disabled in this HARNESS_MODE."
        return await self._render_pdf_pages(args)

      if name == "mcp_find":
        return self._find_mcp(str(args.get("query") or ""))

      if name == "mcp_call":
        tname = str(args["tool"])
        targs = args.get("arguments")
        if not isinstance(targs, dict):
          return "error: arguments must be a JSON object"
        return await self._call_mcp(tname, targs)

      if name in self.mcp:
        return await self._call_mcp(name, args)

      return f"error: unknown tool {name!r}"
    except (taskbridge.TaskError, KeyError, TypeError, ValueError) as exc:
      return f"error: {type(exc).__name__}: {exc}"

  async def _view_image(self, args: dict[str, Any]) -> str:
    path = str(args["path"])
    raw = await self.session.read_file(path)
    try:
      img = Image.open(io.BytesIO(raw))
      img.load()
    except Exception as exc:  # pylint: disable=broad-exception-caught
      return f"error: could not decode image {path}: {exc}"
    processed, desc = _apply_crop_and_resize(
        img,
        args.get("crop_box"),
        int(args.get("max_dim") or DEFAULT_IMAGE_MAX_DIM),
    )
    b64, mime = _encode_image_b64(processed)
    label = f"{path} ({desc})"
    self.pending_images.append({
        "type": "image_url",
        "image_url": {"url": f"data:{mime};base64,{b64}"},
        "_label": label,
    })
    return (
        f"Attached image {label}. Inspect it visually now and immediately"
        " record all extracted dimensions, coordinates, schedules, and callouts"
        " in `/tmp/_pe_work/drawing_notes.md` (older images are evicted from"
        " context). Use crop_box=[x0,y0,x1,y1] only for unreadable fine text."
    )

  async def _render_pdf_pages(self, args: dict[str, Any]) -> str:
    path = str(args["path"])
    raw_pages = args.get("pages")
    if not isinstance(raw_pages, list) or not raw_pages:
      return "error: pages must be a non-empty list of 1-indexed integers"
    pages = [int(p) for p in raw_pages[:MAX_PDF_PAGES_PER_CALL]]
    dpi = max(72, min(250, int(args.get("dpi") or 150)))
    raw = await self.session.read_file(path)
    try:
      doc = pdfium.PdfDocument(raw)
    except Exception as exc:  # pylint: disable=broad-exception-caught
      return f"error: could not open PDF {path}: {exc}"

    total_pages = len(doc)
    rendered_info: list[str] = []
    scale = dpi / 72.0
    try:
      for p in pages:
        if p < 1 or p > total_pages:
          rendered_info.append(f"page {p}: out of range (1..{total_pages})")
          continue
        page = doc[p - 1]
        bitmap = page.render(scale=scale)
        pil_img = bitmap.to_pil()
        processed, desc = _apply_crop_and_resize(
            pil_img, args.get("crop_box"), DEFAULT_IMAGE_MAX_DIM
        )
        b64, mime = _encode_image_b64(processed)
        label = f"{path} p.{p}/{total_pages} @{dpi}dpi ({desc})"
        self.pending_images.append({
            "type": "image_url",
            "image_url": {"url": f"data:{mime};base64,{b64}"},
            "_label": label,
        })
        rendered_info.append(label)
    finally:
      doc.close()

    return (
        f"PDF {path} has {total_pages} page(s). Attached rendered page"
        " image(s) (record extracted values/callouts in `/tmp/_pe_work/` before"
        " moving on since older images are evicted):\n"
        + "\n".join(f"- {info}" for info in rendered_info)
    )

  def _find_mcp(self, query: str) -> str:
    words = [w for w in re.split(r"[^a-z0-9]+", query.lower()) if w]

    def score(item: tuple[str, tuple[MCPServer, dict[str, Any]]]) -> int:
      name, (_, t) = item
      text = f"{name} {t.get('description') or ''}".lower()
      return (
          (query.lower() == name.lower()) * 100
          + sum(w in name.lower() for w in words) * 4
          + sum(w in text for w in words)
      )

    best = [
        item
        for item in sorted(self.mcp.items(), key=score, reverse=True)[:12]
        if score(item) > 0
    ]
    if not best:
      return (
          f"no MCP tool matches {query!r}; check the app directory in the"
          " system prompt"
      )
    found = [
        f"{name}: {(t.get('description') or '')[:400]}\n"
        f"parameters: {json.dumps(t.get('inputSchema') or {})}"
        for name, (_, t) in best
    ]
    while len(found) > 1 and len("\n\n".join(found)) > TOOL_RESULT_CHARS:
      found.pop()
    return "\n\n".join(found)

  async def _call_mcp(self, name: str, arguments: dict[str, Any]) -> str:
    if name not in self.mcp:
      return (
          f"error: unknown MCP tool {name!r}; use mcp_find to check exact names"
      )
    server, t = self.mcp[name]
    out = await server.call(t["name"], arguments)
    arg_preview = json.dumps(arguments, ensure_ascii=False)[:140]
    self.mcp_action_log.append(f"{name}({arg_preview})")
    return clip(out)
