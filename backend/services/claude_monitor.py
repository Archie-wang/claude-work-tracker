"""
Scan Claude Code's local data to detect active sessions,
parse task/step progress, and detect completion.
"""
import os
import json
import subprocess
import glob
import time
from dataclasses import dataclass, field
from pathlib import Path

CLAUDE_DIR = os.path.expanduser("~/.claude")
TASKS_DIR = os.path.join(CLAUDE_DIR, "tasks")
PROJECTS_DIR = os.path.join(CLAUDE_DIR, "projects")
PLANS_DIR = os.path.join(CLAUDE_DIR, "plans")

# Seconds threshold: if JSONL not modified within this, consider output done
IDLE_THRESHOLD = 10


@dataclass
class ClaudeTask:
    id: str
    subject: str
    description: str
    status: str  # pending / in_progress / completed
    active_form: str = ""


@dataclass
class ClaudeSession:
    session_id: str
    project_dir: str
    tasks: list[ClaudeTask] = field(default_factory=list)
    is_running: bool = False
    pid: int | None = None
    output_status: str = "stopped"  # running / idle / stopped


def _get_running_claude_processes() -> dict[str, int]:
    """Return {working_directory: pid} for all running claude processes."""
    result = {}
    try:
        ps_out = subprocess.run(
            ["ps", "-eo", "pid,comm"], capture_output=True, text=True, timeout=5
        )
        pids = []
        for line in ps_out.stdout.strip().split("\n"):
            parts = line.strip().split()
            if len(parts) >= 2 and parts[1] == "claude":
                pids.append(int(parts[0]))

        for pid in pids:
            try:
                lsof_out = subprocess.run(
                    ["lsof", "-p", str(pid)],
                    capture_output=True, text=True, timeout=5,
                )
                for line in lsof_out.stdout.split("\n"):
                    if "cwd" in line:
                        cwd = line.split()[-1]
                        result[cwd] = pid
                        break
            except Exception:
                continue
    except Exception:
        pass
    return result


def _decode_claude_path(encoded: str) -> str:
    """Decode Claude Code's encoded directory path back to the real filesystem path.

    Claude Code encodes paths by replacing both / and _ with -.
    We greedily reconstruct the path by checking which segments exist on disk.
    """
    encoded = encoded.lstrip("-")
    parts = encoded.split("-")

    path = "/"
    i = 0
    while i < len(parts):
        found = False
        # Try matching as many segments as possible into one directory name
        for end in range(len(parts), i, -1):
            candidate_parts = parts[i:end]
            for sep in ["_", "-", ".", ""]:
                segment = sep.join(candidate_parts)
                test_path = os.path.join(path, segment)
                if os.path.exists(test_path):
                    path = test_path
                    i = end
                    found = True
                    break
            if found:
                break

        if not found:
            path = os.path.join(path, parts[i])
            i += 1

    return path


def _session_id_to_project_dir(session_id: str) -> str | None:
    """Map a session UUID to its project directory by finding the matching JSONL."""
    pattern = os.path.join(PROJECTS_DIR, "*", f"{session_id}.jsonl")
    matches = glob.glob(pattern)
    if not matches:
        return None

    proj_dir_name = os.path.basename(os.path.dirname(matches[0]))
    path = _decode_claude_path(proj_dir_name)

    return path if os.path.isdir(path) else "/" + proj_dir_name.lstrip("-").replace("-", "/")


def _read_session_tasks(session_id: str) -> list[ClaudeTask]:
    """Read all task JSON files for a given session."""
    task_dir = os.path.join(TASKS_DIR, session_id)
    if not os.path.isdir(task_dir):
        return []

    tasks = []
    for f in sorted(glob.glob(os.path.join(task_dir, "*.json"))):
        try:
            with open(f) as fh:
                data = json.load(fh)
                tasks.append(ClaudeTask(
                    id=data.get("id", ""),
                    subject=data.get("subject", ""),
                    description=data.get("description", ""),
                    status=data.get("status", "pending"),
                    active_form=data.get("activeForm", ""),
                ))
        except Exception:
            continue
    return tasks


def _read_plan_file(session_id: str) -> str | None:
    """Try to find and read a plan file associated with this session's project."""
    return None  # Will be enhanced


def _get_latest_jsonl_mtime(project_dir: str) -> float | None:
    """Get the most recent JSONL modification time for a project directory."""
    if not os.path.isdir(PROJECTS_DIR):
        return None

    norm_dir = os.path.normpath(project_dir)
    best_mtime = None

    for encoded_name in os.listdir(PROJECTS_DIR):
        proj_path = os.path.join(PROJECTS_DIR, encoded_name)
        if not os.path.isdir(proj_path):
            continue
        decoded = _decode_claude_path(encoded_name)
        if os.path.normpath(decoded) != norm_dir:
            continue
        # Found matching project dir, scan JSONL files
        for jsonl in glob.glob(os.path.join(proj_path, "*.jsonl")):
            try:
                mt = os.stat(jsonl).st_mtime
                if best_mtime is None or mt > best_mtime:
                    best_mtime = mt
            except OSError:
                continue
    return best_mtime


def _compute_output_status(project_dir: str, is_running: bool) -> str:
    """Determine output_status: running / idle / waiting / stopped."""
    if not is_running:
        return "stopped"
    mtime = _get_latest_jsonl_mtime(project_dir)
    if mtime is None:
        return "idle"
    age = time.time() - mtime
    if age < IDLE_THRESHOLD:
        return "running"
    # Idle — check if waiting for user decision
    if _check_waiting_for_input(project_dir):
        return "waiting"
    return "idle"


def _check_waiting_for_input(project_dir: str) -> bool:
    """Check if the latest session is waiting for user input (permission or AskUserQuestion)."""
    if not os.path.isdir(PROJECTS_DIR):
        return False

    norm_dir = os.path.normpath(project_dir)
    latest_jsonl = None
    latest_mtime = 0.0

    for encoded_name in os.listdir(PROJECTS_DIR):
        proj_path = os.path.join(PROJECTS_DIR, encoded_name)
        if not os.path.isdir(proj_path):
            continue
        decoded = _decode_claude_path(encoded_name)
        if os.path.normpath(decoded) != norm_dir:
            continue
        for jsonl_file in glob.glob(os.path.join(proj_path, "*.jsonl")):
            try:
                mt = os.stat(jsonl_file).st_mtime
                if mt > latest_mtime:
                    latest_mtime = mt
                    latest_jsonl = jsonl_file
            except OSError:
                continue

    if not latest_jsonl:
        return False

    try:
        # Read last 16KB to find the last complete JSON line
        with open(latest_jsonl, "rb") as f:
            f.seek(0, 2)
            size = f.tell()
            read_size = min(size, 16384)
            f.seek(size - read_size)
            data = f.read().decode("utf-8", errors="replace")

        lines = data.strip().split("\n")
        # Parse from the end to find last valid JSON entry
        for line in reversed(lines):
            line = line.strip()
            if not line:
                continue
            try:
                entry = json.loads(line)
            except json.JSONDecodeError:
                continue

            # Last entry is assistant with tool_use → waiting for permission/decision
            if entry.get("role") == "assistant":
                content = entry.get("content", [])
                if isinstance(content, list):
                    for block in content:
                        if isinstance(block, dict) and block.get("type") == "tool_use":
                            return True
                return False
            # Last entry is user/tool_result → Claude should be processing
            return False
    except Exception:
        return False

    return False


def _get_all_project_sessions() -> dict[str, list[str]]:
    """Scan ~/.claude/projects/ to find all session IDs grouped by decoded project dir.
    Returns {project_dir: [session_id, ...]}
    """
    result: dict[str, list[str]] = {}
    if not os.path.isdir(PROJECTS_DIR):
        return result
    for encoded_name in os.listdir(PROJECTS_DIR):
        proj_path = os.path.join(PROJECTS_DIR, encoded_name)
        if not os.path.isdir(proj_path):
            continue
        decoded = _decode_claude_path(encoded_name)
        sessions = []
        for jsonl in glob.glob(os.path.join(proj_path, "*.jsonl")):
            sid = os.path.splitext(os.path.basename(jsonl))[0]
            sessions.append(sid)
        if sessions:
            result[decoded] = sessions
    return result


def get_all_sessions() -> list[ClaudeSession]:
    """Discover all Claude Code sessions with their task progress.
    Includes both plan-mode sessions (with tasks) and conversational sessions (JSONL only).
    """
    running = _get_running_claude_processes()
    all_project_sessions = _get_all_project_sessions()

    # Track which session IDs we've already added
    seen_session_ids: set[str] = set()
    sessions = []

    # 1) Sessions with tasks (plan mode)
    if os.path.isdir(TASKS_DIR):
        for session_id in os.listdir(TASKS_DIR):
            task_dir = os.path.join(TASKS_DIR, session_id)
            if not os.path.isdir(task_dir):
                continue

            tasks = _read_session_tasks(session_id)
            if not tasks:
                continue

            project_dir = _session_id_to_project_dir(session_id) or ""

            is_running = False
            pid = None
            for rd, rpid in running.items():
                if rd == project_dir or (project_dir and rd.startswith(project_dir)):
                    is_running = True
                    pid = rpid
                    break

            output_status = _compute_output_status(project_dir, is_running) if project_dir else ("stopped" if not is_running else "idle")

            sessions.append(ClaudeSession(
                session_id=session_id,
                project_dir=project_dir,
                tasks=tasks,
                is_running=is_running,
                pid=pid,
                output_status=output_status,
            ))
            seen_session_ids.add(session_id)

    # 2) Conversational sessions (no tasks, JSONL only)
    for proj_dir, sids in all_project_sessions.items():
        is_running = False
        pid = None
        for rd, rpid in running.items():
            if rd == proj_dir or (proj_dir and rd.startswith(proj_dir)):
                is_running = True
                pid = rpid
                break

        # Only include if process is running and no task-based session already covers this dir
        has_task_session = any(
            s.project_dir == proj_dir for s in sessions
        )
        if has_task_session:
            # Update existing session's output_status
            for s in sessions:
                if s.project_dir == proj_dir:
                    s.output_status = _compute_output_status(proj_dir, is_running)
            continue

        if not is_running:
            continue

        # Pick the most recently modified session
        latest_sid = None
        latest_mtime = 0
        for sid in sids:
            if sid in seen_session_ids:
                continue
            jsonl_pattern = os.path.join(PROJECTS_DIR, "*", f"{sid}.jsonl")
            for f in glob.glob(jsonl_pattern):
                try:
                    mt = os.stat(f).st_mtime
                    if mt > latest_mtime:
                        latest_mtime = mt
                        latest_sid = sid
                except OSError:
                    pass

        if latest_sid:
            output_status = _compute_output_status(proj_dir, is_running)
            sessions.append(ClaudeSession(
                session_id=latest_sid,
                project_dir=proj_dir,
                tasks=[],
                is_running=is_running,
                pid=pid,
                output_status=output_status,
            ))
            seen_session_ids.add(latest_sid)

    # Sort: running first, then by number of in_progress tasks
    sessions.sort(key=lambda s: (
        not s.is_running,
        -sum(1 for t in s.tasks if t.status == "in_progress"),
    ))

    return sessions


def get_session_by_id(session_id: str) -> ClaudeSession | None:
    """Get a single session with full details."""
    tasks = _read_session_tasks(session_id)

    running = _get_running_claude_processes()
    project_dir = _session_id_to_project_dir(session_id) or ""

    is_running = False
    pid = None
    for rd, rpid in running.items():
        if rd == project_dir or (project_dir and rd.startswith(project_dir)):
            is_running = True
            pid = rpid
            break

    output_status = _compute_output_status(project_dir, is_running) if project_dir else ("stopped" if not is_running else "idle")

    return ClaudeSession(
        session_id=session_id,
        project_dir=project_dir,
        tasks=tasks,
        is_running=is_running,
        pid=pid,
        output_status=output_status,
    )


def scan_directory(base_dir: str) -> list[dict]:
    """Scan a base directory for subdirectories that have Claude Code sessions."""
    if not os.path.isdir(base_dir):
        return []

    # Build set of known project dirs from ~/.claude/projects/
    known_dirs = set()
    if os.path.isdir(PROJECTS_DIR):
        for encoded_name in os.listdir(PROJECTS_DIR):
            proj_path = os.path.join(PROJECTS_DIR, encoded_name)
            if os.path.isdir(proj_path):
                decoded = _decode_claude_path(encoded_name)
                known_dirs.add(decoded)

    results = []
    base_norm = os.path.normpath(base_dir)

    # Check base_dir itself
    if base_norm in known_dirs or any(kd.startswith(base_norm + "/") for kd in known_dirs):
        results.append({
            "directory": base_norm,
            "name": os.path.basename(base_norm),
        })

    # Check immediate subdirectories
    try:
        for entry in sorted(os.listdir(base_dir)):
            full_path = os.path.normpath(os.path.join(base_dir, entry))
            if not os.path.isdir(full_path):
                continue
            if entry.startswith("."):
                continue
            if full_path in known_dirs or any(kd.startswith(full_path + "/") for kd in known_dirs):
                results.append({
                    "directory": full_path,
                    "name": entry,
                })
    except PermissionError:
        pass

    return results


def focus_terminal(pid: int) -> bool:
    """Focus the terminal window running the given Claude process (macOS only)."""
    # Get TTY of the process
    try:
        result = subprocess.run(
            ["ps", "-o", "tty=", "-p", str(pid)],
            capture_output=True, text=True, timeout=5,
        )
        tty = result.stdout.strip()
        if not tty or tty == "??":
            return False
        tty_path = f"/dev/{tty}"
    except Exception:
        return False

    # AppleScript: try Terminal.app first, then iTerm2
    script = f'''
tell application "System Events"
    set appNames to name of every process
end tell

if appNames contains "Terminal" then
    tell application "Terminal"
        repeat with w in windows
            repeat with t in tabs of w
                if tty of t is "{tty_path}" then
                    activate
                    set selected tab of w to t
                    set index of w to 1
                    return "ok"
                end if
            end repeat
        end repeat
    end tell
end if

if appNames contains "iTerm2" then
    tell application "iTerm2"
        repeat with w in windows
            repeat with aTab in tabs of w
                repeat with s in sessions of aTab
                    if tty of s is "{tty_path}" then
                        activate
                        select s
                        return "ok"
                    end if
                end repeat
            end repeat
        end repeat
    end tell
end if
'''

    try:
        result = subprocess.run(["osascript", "-e", script], capture_output=True, text=True, timeout=5)
        # AppleScript returns "ok" if it found and focused the window
        return "ok" in result.stdout
    except Exception:
        return False
