# Copyright 2026 PE-Vericore Contributors
# Licensed under the Apache License, Version 2.0

"""Deterministic hard gates that the harness runs itself, with no model involved.

The verifier is a model: in v5 it reported "connectivity PASS" on a route the
grader split into 31 disconnected pieces, because it re-read the same drawings
the worker misread. These gates measure the delivered files with code instead:
the deliverable auditor (STEP/IFC syntax, attribute counts, storey elevations,
unit errors, clashes, route continuity, template headers, Office/PDF/ZIP
integrity), plus a build step for deliverables that are model-generating
scripts, which are run to a temporary path and their output audited too.

Every HARD finding forces a repair round, whatever the verifier says, and the
same gate count decides whether a repair made things worse (rollback).
Everything runs in the task container with python3; nothing is task-specific.
"""

from __future__ import annotations

import json
import posixpath
from typing import Any

import auditor
import checkpoint
import taskbridge
import tools

GATE_DIR = "/tmp/_pe_gate"
MAX_FILES = 30
BUILD_TIMEOUT_SEC = 600
REPORT_CHARS = 4000
MIN_SECONDS_LEFT = 420  # skip gates when the task is about to time out
# Stop between files below this: one audit can take up to 240 s, and the
# harness still needs time to roll back and finish after the gate.
STOP_SECONDS_LEFT = 360

# argv: script_path out_path timeout_sec workdir
BUILDER_SCRIPT = r'''
import json, os, re, subprocess, sys, time
script, out_path, timeout, workdir = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]
try:
    src = open(script, encoding="utf-8", errors="replace").read()
except OSError as exc:
    print(json.dumps({"ok": False, "builder": False, "error": str(exc)}))
    sys.exit(0)
if not re.search(r"ifcopenshell|\.ifc\b|ISO-10303-21", src):
    print(json.dumps({"ok": True, "builder": False}))
    sys.exit(0)
os.makedirs(os.path.dirname(out_path), exist_ok=True)
if os.path.exists(out_path):
    os.remove(out_path)
t0 = time.time()
cwd = workdir if os.path.isdir(workdir) else os.path.dirname(os.path.abspath(script))
try:
    proc = subprocess.run([sys.executable, script, out_path], cwd=cwd, capture_output=True,
                          text=True, timeout=timeout)
except subprocess.TimeoutExpired:
    print(json.dumps({"ok": False, "builder": True, "error": "did not finish within %d s" % timeout}))
    sys.exit(0)
built = out_path if os.path.exists(out_path) and os.path.getsize(out_path) > 0 else None
if built is None:
    cands = []
    for root in (cwd, os.path.dirname(os.path.abspath(script))):
        for dp, dns, fns in os.walk(root):
            dns[:] = [d for d in dns if not d.startswith(".")]
            for fn in fns:
                p = os.path.join(dp, fn)
                if fn.lower().endswith(".ifc") and os.path.getmtime(p) >= t0 - 1:
                    cands.append(p)
    built = cands[0] if cands else None
err = (proc.stderr or "").strip().splitlines()[-6:]
print(json.dumps({"ok": proc.returncode == 0 and built is not None, "builder": True,
                  "returncode": proc.returncode, "built": built, "stderr_tail": err,
                  "seconds": round(time.time() - t0, 1)}))
'''


def _soft(issue: str) -> bool:
  return issue.startswith(("WARNING", "note")) or issue.startswith("member '")


def _collect(rep: dict[str, Any], label: str, hard: list[str], warn: list[str]) -> None:
  issues = [str(i) for i in rep.get("issues") or []]
  members = rep.get("members") or []
  if rep.get("ok") is False:
    own = [i for i in issues if not _soft(i)]
    for i in own:
      hard.append(f"{label}: {i}")
    if not own and not any(m.get("ok") is False for m in members):
      hard.append(f"{label}: failed the deliverable audit")
  warn.extend(f"{label}: {i}" for i in issues if i.startswith("WARNING"))
  for m in members:
    _collect(m, f"{label} :: {m.get('file')}", hard, warn)


async def _audit(session: taskbridge.Session, path: str) -> dict[str, Any] | None:
  cmd = tools._inline_py_command(  # pylint: disable=protected-access
      auditor.DELIVERABLE_AUDITOR_SCRIPT, [path, session.workdir]
  )
  try:
    res = await session.exec(cmd, timeout_sec=240)
    return checkpoint.parse_json_output(res.get("output"))
  except (taskbridge.TaskError, RuntimeError, ValueError):
    return None


async def _build(session: taskbridge.Session, script: str, idx: int) -> dict[str, Any] | None:
  out = f"{GATE_DIR}/build_{idx}/model.ifc"
  cmd = tools._inline_py_command(  # pylint: disable=protected-access
      BUILDER_SCRIPT, [script, out, str(BUILD_TIMEOUT_SEC), session.workdir]
  )
  try:
    res = await session.exec(cmd, timeout_sec=BUILD_TIMEOUT_SEC + 60)
    return checkpoint.parse_json_output(res.get("output"))
  except (taskbridge.TaskError, RuntimeError, ValueError):
    return None


async def run_gates(
    session: taskbridge.Session, produced: list[dict[str, Any]]
) -> dict[str, Any]:
  """Audits every produced deliverable (and builds model scripts) with code."""
  hard: list[str] = []
  warn: list[str] = []
  notes: list[str] = []
  left = session.time_left()
  if left is not None and left < MIN_SECONDS_LEFT:
    return {"hard": [], "warn": [], "notes": ["skipped: too little time left"],
            "files": 0, "skipped": True}
  paths = [
      str(p["path"]) for p in produced
      if str(p.get("path", "")).lower().endswith(checkpoint.DELIVERABLE_EXTS)
  ][:MAX_FILES]
  for idx, path in enumerate(paths):
    left = session.time_left()
    if left is not None and left < STOP_SECONDS_LEFT:
      # A partial gate under-counts; marked skipped, it is never compared
      # with a full one by the rollback guard.
      notes.append(f"stopped after {idx} of {len(paths)} file(s): too little time left")
      return {"hard": hard, "warn": warn, "notes": notes, "files": idx,
              "skipped": True}
    rep = await _audit(session, path)
    if rep is None:
      notes.append(f"{path}: auditor produced no report")
      continue
    _collect(rep, path, hard, warn)
    if path.lower().endswith(".py"):
      left = session.time_left()
      if left is not None and left < BUILD_TIMEOUT_SEC + MIN_SECONDS_LEFT:
        notes.append(f"{path}: not built (too little time left)")
        continue
      built = await _build(session, path, idx)
      if not built or not built.get("builder"):
        continue
      if not built.get("ok"):
        detail = built.get("error") or (
            f"exit code {built.get('returncode')}; stderr: "
            + " | ".join(built.get("stderr_tail") or [])[:600]
        )
        if not built.get("built"):
          detail += "; no IFC file was written"
        hard.append(
            f"{path}: running the model script (python3 {posixpath.basename(path)}"
            f" <out.ifc>, as a grader would) failed: {detail}"
        )
        continue
      model = await _audit(session, str(built["built"]))
      if model is None:
        notes.append(f"{path}: built model could not be audited")
        continue
      _collect(model, f"{path} -> built model", hard, warn)
  return {"hard": hard, "warn": warn, "notes": notes, "files": len(paths),
          "skipped": False}


def score(gate: dict[str, Any] | None) -> int:
  """Number of hard findings (lower is better)."""
  return len((gate or {}).get("hard") or [])


def report(gate: dict[str, Any] | None) -> str:
  """Markdown block for verifier and repair prompts."""
  if not gate or gate.get("skipped"):
    why = "; ".join((gate or {}).get("notes") or ["skipped"])
    return f"### Deterministic Gate Report\n(not run: {why})"
  lines = [
      "### Deterministic Gate Report (measured by harness code on the files on"
      " disk; not a model's opinion)",
      f"Deliverable files checked: {gate.get('files', 0)}",
  ]
  hard = gate.get("hard") or []
  if hard:
    lines.append(
        f"HARD FAILURES ({len(hard)}); each one can zero the task score and the"
        " harness re-checks them after every repair:"
    )
    lines += [f"{i}. {h}" for i, h in enumerate(hard, 1)]
  else:
    lines.append("HARD FAILURES: none found by code (this does not prove the"
                 " engineering is right).")
  warn = gate.get("warn") or []
  if warn:
    lines.append(f"WARNINGS ({len(warn)}):")
    lines += [f"- {w}" for w in warn[:12]]
  for n in (gate.get("notes") or [])[:4]:
    lines.append(f"- note: {n}")
  text = "\n".join(lines)
  if len(text) > REPORT_CHARS:
    text = text[:REPORT_CHARS] + "\n[... report truncated ...]"
  return text
