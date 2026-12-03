# Copyright 2026 PE-Vericore Contributors
# Licensed under the Apache License, Version 2.0

"""Deliverable snapshot / rollback guard around Targeted Repair rounds.

A false `VERDICT: FAIL` from the verifier must never be able to destroy a good
deliverable (one broken hard constraint caps a design task at 0.40). Before
each repair round the harness snapshots every file the agent produced under the
task workdir, scores the deliverables with the deterministic auditor, and after
the repair restores the snapshot if the deterministic defect score got worse.

All work runs inside the task container with python3 (already required by the
auditors), so no extra dependencies are needed in the serve container.
"""

from __future__ import annotations

import json
import re
from typing import Any

import auditor
import taskbridge
import tools

SNAP_ROOT = "/tmp/_pe_snap"
MARKER = f"{SNAP_ROOT}/t0"
DELIVERABLE_EXTS = (
    ".zip", ".xlsx", ".xlsm", ".docx", ".pdf", ".dxf", ".ifc", ".py",
    ".csv", ".json", ".md", ".txt",
)
MAX_AUDITED_FILES = 30


def parse_json_output(text: str | None) -> dict[str, Any]:
  """Parses the JSON report a container script prints, tolerating noise.

  session.exec merges stderr into the output, so a DeprecationWarning (e.g.
  tarfile.extractall on Python 3.12+) can precede the JSON line. A failed
  parse here once reported a rollback that HAD happened as "not restored".
  The last line that parses as a JSON object wins.
  """
  lines = (text or "").strip().splitlines()
  for line in reversed(lines):
    line = line.strip()
    if line.startswith("{"):
      try:
        obj = json.loads(line)
      except ValueError:
        continue
      if isinstance(obj, dict):
        return obj
  # Multi-line (indented) JSON, as the deliverable auditor prints: try each
  # line that opens an object at column 0, last first. Until v6 this case
  # raised, so every repair round scored "0 -> 0" and the rollback guard never
  # fired.
  decoder = json.JSONDecoder()
  for i in range(len(lines) - 1, -1, -1):
    if lines[i].startswith("{"):
      try:
        obj, _ = decoder.raw_decode("\n".join(lines[i:]).strip())
      except ValueError:
        continue
      if isinstance(obj, dict):
        return obj
  raise ValueError(f"no JSON object in script output: {(text or '')[:200]!r}")

# argv: roots_json marker snap_dir
SNAPSHOT_SCRIPT = r'''
import json, os, sys, tarfile, warnings
warnings.filterwarnings("ignore")
roots_raw, marker, snap = sys.argv[1], sys.argv[2], sys.argv[3]
roots = json.loads(roots_raw) if roots_raw.startswith("[") else [roots_raw]
MAX_FILE = 64 * 1024 * 1024
MAX_TOTAL = 400 * 1024 * 1024
os.makedirs(snap, exist_ok=True)
t0 = os.path.getmtime(marker) if os.path.exists(marker) else 0.0
produced, all_files, skipped, seen, total = [], [], [], set(), 0
for root in roots:
    if not root or not os.path.isdir(root):
        continue
    for dp, dns, fns in os.walk(root):
        if dp.startswith("/tmp") or dp.startswith("/proc"):
            dns[:] = []
            continue
        dns[:] = [d for d in dns if d not in (".git", "__pycache__", "node_modules")]
        for fn in fns:
            p = os.path.join(dp, fn)
            if p in seen:
                continue
            seen.add(p)
            try:
                st = os.lstat(p)
            except OSError:
                continue
            all_files.append(p)
            if st.st_mtime <= t0 or not os.path.isfile(p) or os.path.islink(p):
                continue
            if st.st_size > MAX_FILE or total + st.st_size > MAX_TOTAL:
                skipped.append(p)
                continue
            total += st.st_size
            produced.append(p)
with tarfile.open(os.path.join(snap, "files.tar"), "w") as tf:
    for p in produced:
        tf.add(p, arcname=p.lstrip("/"), recursive=False)
with open(os.path.join(snap, "manifest.json"), "w") as f:
    json.dump({"roots": roots, "produced": produced, "all": all_files, "skipped": skipped}, f)
open(os.path.join(snap, "taken"), "w").close()
print(json.dumps({"ok": True, "produced": produced, "skipped": skipped, "bytes": total}))
'''

# argv: roots_json marker
LIST_PRODUCED_SCRIPT = r'''
import json, os, sys
roots_raw, marker = sys.argv[1], sys.argv[2]
roots = json.loads(roots_raw) if roots_raw.startswith("[") else [roots_raw]
t0 = os.path.getmtime(marker) if os.path.exists(marker) else 0.0
produced, seen = [], set()
for root in roots:
    if not root or not os.path.isdir(root):
        continue
    for dp, dns, fns in os.walk(root):
        if dp.startswith("/tmp") or dp.startswith("/proc"):
            dns[:] = []
            continue
        dns[:] = [d for d in dns if d not in (".git", "__pycache__", "node_modules")]
        for fn in sorted(fns):
            p = os.path.join(dp, fn)
            if p in seen:
                continue
            seen.add(p)
            try:
                st = os.lstat(p)
            except OSError:
                continue
            if st.st_mtime > t0 and os.path.isfile(p) and not os.path.islink(p):
                produced.append({"path": p, "size": st.st_size})
print(json.dumps({"ok": True, "produced": produced[:80]}))
'''

# argv: workdir_or_roots snap_dir
RESTORE_SCRIPT = r'''
import json, os, sys, tarfile, warnings
warnings.filterwarnings("ignore")
roots_raw, snap = sys.argv[1], sys.argv[2]
with open(os.path.join(snap, "manifest.json")) as f:
    man = json.load(f)
roots = man.get("roots") or ([roots_raw] if not roots_raw.startswith("[") else json.loads(roots_raw))
known = set(man["all"])
taken = os.path.getmtime(os.path.join(snap, "taken"))
removed = []
# Files that did not exist at snapshot time were created by the repair: remove.
for root in roots:
    if not root or not os.path.isdir(root):
        continue
    for dp, dns, fns in os.walk(root):
        if dp.startswith("/tmp") or dp.startswith("/proc"):
            dns[:] = []
            continue
        for fn in fns:
            p = os.path.join(dp, fn)
            if p in known:
                continue
            try:
                if os.path.getmtime(p) >= taken - 1:
                    os.remove(p)
                    removed.append(p)
            except OSError:
                pass
with tarfile.open(os.path.join(snap, "files.tar")) as tf:
    if hasattr(tarfile, "data_filter"):  # py>=3.12: keep pre-3.14 semantics
        tf.extractall("/", filter="fully_trusted")
    else:
        tf.extractall("/")
print(json.dumps({"ok": True, "restored": len(man["produced"]), "removed": removed}))
'''


async def mark_start(session: taskbridge.Session) -> None:
  """Records the task start time so only agent-produced files get snapshotted."""
  try:
    await session.exec(
        f"mkdir -p {SNAP_ROOT} && touch {MARKER}", timeout_sec=30
    )
  except (taskbridge.TaskError, RuntimeError) as exc:
    await session.log(f"checkpoint: could not create start marker: {exc}")


_PATH_RE = re.compile(r"(?<![\w.~/-])(/[A-Za-z0-9_.@+-]+(?:/[A-Za-z0-9_.@+-]+)*)/?")
_SYSTEM_ROOTS = (
    "/tmp", "/proc", "/sys", "/dev", "/usr", "/etc", "/bin", "/sbin", "/lib",
    "/lib64", "/opt", "/var", "/run", "/boot", "/root", "/home", "/srv", "/mnt",
)
MAX_ROOTS = 8


def output_roots(instruction: str, workdir: str) -> list[str]:
  """Directories to guard: the workdir plus those of absolute paths the task
  instruction names (deliverables may live outside the workdir, e.g. an
  `/app/output/` folder). Generic: no task ids, only what the instruction says.
  """
  candidates = [workdir.rstrip("/") or "/"]
  for match in _PATH_RE.finditer(instruction):
    path = match.group(1).rstrip(".,;:")
    last = path.rsplit("/", 1)[-1]
    if "." in last.strip("."):  # looks like a file: guard its folder
      path = path.rsplit("/", 1)[0] or "/"
    candidates.append(path)
  roots: list[str] = []
  for path in sorted(set(candidates), key=lambda p: (p.count("/"), p)):
    if path in ("", "/") or any(
        path == s or path.startswith(s + "/") for s in _SYSTEM_ROOTS
    ):
      continue
    if any(path == r or path.startswith(r + "/") for r in roots):
      continue  # already covered by an ancestor
    roots.append(path)
  return roots[:MAX_ROOTS]


async def snapshot(
    session: taskbridge.Session, name: str
) -> dict[str, Any] | None:
  """Snapshots agent-produced files under the workdir and output roots."""
  if session.workdir.rstrip("/") in ("", "/tmp"):
    # Workdir "/" would walk (and on restore prune) the whole filesystem.
    await session.log("checkpoint: workdir is '/', repair guard disabled")
    return None
  roots = output_roots(session.instruction or "", session.workdir)
  snap_dir = f"{SNAP_ROOT}/{name}"
  cmd = tools._inline_py_command(  # pylint: disable=protected-access
      SNAPSHOT_SCRIPT, [json.dumps(roots), MARKER, snap_dir]
  )
  try:
    res = await session.exec(cmd, timeout_sec=300)
    info = parse_json_output(res.get("output"))
  except (taskbridge.TaskError, RuntimeError, ValueError) as exc:
    await session.log(f"checkpoint: snapshot {name} failed: {exc}")
    return None
  if not info.get("ok"):
    return None
  info["dir"] = snap_dir
  return info


async def restore(session: taskbridge.Session, snap: dict[str, Any]) -> bool:
  cmd = tools._inline_py_command(  # pylint: disable=protected-access
      RESTORE_SCRIPT, [session.workdir, snap["dir"]]
  )
  try:
    res = await session.exec(cmd, timeout_sec=300)
    info = parse_json_output(res.get("output"))
  except (taskbridge.TaskError, RuntimeError, ValueError) as exc:
    await session.log(f"checkpoint: restore failed: {exc}")
    return False
  await session.log(
      f"checkpoint: restored {info.get('restored')} file(s), removed"
      f" {len(info.get('removed') or [])} repair-created file(s)"
  )
  return bool(info.get("ok"))


def _report_defects(rep: dict[str, Any]) -> int:
  """Scores one auditor JSON report: only hard failures count.

  A report with ok=True carries warnings only (e.g. "formula has no cached
  value", which openpyxl-written live formulas always trigger). Counting them
  once rolled back a repair that correctly replaced hard-coded numbers with the
  live formulas the task demanded. Issues count only inside a failed report.
  """
  if rep.get("ok", True):
    score = 0
  else:
    score = 10 + len(rep.get("issues") or [])
  for member in rep.get("members") or []:
    score += _report_defects(member)
  return score


async def defect_score(
    session: taskbridge.Session, paths: list[str]
) -> int:
  """Deterministic defect score over deliverables (missing file counts 10)."""
  targets = [p for p in paths if p.lower().endswith(DELIVERABLE_EXTS)]
  total = 0
  for path in targets[:MAX_AUDITED_FILES]:
    cmd = tools._inline_py_command(  # pylint: disable=protected-access
        auditor.DELIVERABLE_AUDITOR_SCRIPT, [path, session.workdir]
    )
    try:
      res = await session.exec(cmd, timeout_sec=180)
      rep = parse_json_output(res.get("output"))
    except (taskbridge.TaskError, RuntimeError, ValueError):
      continue  # unauditable (timeout, noise): not evidence of a regression
    total += _report_defects(rep)
  return total


def deliverable_paths(snap: dict[str, Any]) -> list[str]:
  return list(snap.get("produced") or [])


async def list_produced(session: taskbridge.Session) -> list[dict[str, Any]]:
  """Lists agent-created/modified files under guarded roots since task start."""
  return await query_produced(session) or []


async def query_produced(
    session: taskbridge.Session,
) -> list[dict[str, Any]] | None:
  """Like list_produced, but None when the listing could not be made."""
  if session.workdir.rstrip("/") in ("", "/tmp"):
    return None
  roots = output_roots(session.instruction or "", session.workdir)
  cmd = tools._inline_py_command(  # pylint: disable=protected-access
      LIST_PRODUCED_SCRIPT, [json.dumps(roots), MARKER]
  )
  try:
    res = await session.exec(cmd, timeout_sec=60)
    info = parse_json_output(res.get("output"))
    if info.get("ok"):
      return list(info.get("produced") or [])
  except (taskbridge.TaskError, RuntimeError, ValueError):
    pass
  return None
