"""Parser isolation. Untrusted bytes are parsed (formats.process) only in a short-lived child process that, BEFORE it reads a single byte:
  * caps its own address space, CPU time, file size (0: it cannot write files), open files and core dumps (setrlimit);
  * moves into a new, empty network namespace (no interfaces up: no route to the proxy, the database or the internet);
  * drops root to the unprivileged 'nobody' user when started as root, so it cannot read the quarantine or the object store;
  * starts with an empty environment (no database password, no API key) under `python -I` (no PYTHONPATH, no user site, no cwd on the path).
The parent adds a wall-clock timeout and kills the child on expiry.

Outcomes. A file that exhausts a limit (memory, CPU, wall time) or crashes the parser is the FILE's property: it becomes a `too_complex` refusal.
Anything that says the sandbox itself could not run (isolation unavailable, unreadable output, a spawn failure) is the ENVIRONMENT's property: it
raises SandboxError, the worker retries later and the upload stays quarantined (fail closed). This is process isolation on one kernel, not a VM (R33)."""
import base64, dataclasses, json, os, pathlib, signal, subprocess, sys
from .formats import Verdict

CHILD = pathlib.Path(__file__).with_name("_child.py")
SRC = pathlib.Path(__file__).resolve().parents[1]
FILE_FAULT_SIGNALS = {signal.SIGXCPU, signal.SIGSEGV, signal.SIGBUS, signal.SIGABRT, signal.SIGKILL, signal.SIGFPE, signal.SIGILL}
EXIT_MEMORY, EXIT_ISOLATION, EXIT_USAGE = 70, 71, 72


class SandboxError(RuntimeError):
    def __init__(self, kind, detail=""):
        super().__init__(f"{kind}: {detail}" if detail else kind); self.kind, self.detail = kind, detail


@dataclasses.dataclass(frozen=True)
class Limits:
    memory_bytes: int = 1024 * 1024 * 1024
    cpu_seconds: int = 20
    wall_seconds: float = 45.0
    max_input: int = 20 * 1024 * 1024 + 1
    require_network_isolation: bool = True        # False only for a developer machine without namespaces; never in a deployment


DEFAULT = Limits()


def run(data: bytes, limits: Limits = DEFAULT, target: str = "intake.formats:process", extra_path: str | None = None) -> dict:
    """Run `target(data)` in the sandbox and return its JSON-able result. Raises SandboxError for environmental failures."""
    if len(data) > limits.max_input: return {"verdict": Verdict(False, reason="too_large", detail=f"{len(data)} bytes").to_dict(), "released": None}
    cfg = json.dumps({"mem": limits.memory_bytes, "cpu": limits.cpu_seconds, "netns": limits.require_network_isolation, "target": target,
                      "paths": [str(SRC)] + ([extra_path] if extra_path else []), "max_input": limits.max_input})
    try:
        p = subprocess.run([sys.executable, "-I", str(CHILD), cfg], input=data, capture_output=True, timeout=limits.wall_seconds,
                           env={"LANG": "C.UTF-8"}, cwd="/", close_fds=True, start_new_session=True)
    except subprocess.TimeoutExpired:
        return _too_complex(f"no answer within {limits.wall_seconds:g} s")
    except OSError as e:
        raise SandboxError("spawn_failed", type(e).__name__) from None
    if p.returncode < 0 and -p.returncode in FILE_FAULT_SIGNALS: return _too_complex(f"parser stopped by {signal.Signals(-p.returncode).name}")
    if p.returncode == EXIT_MEMORY: return _too_complex(f"memory limit {limits.memory_bytes // 2**20} MiB")
    if p.returncode == EXIT_ISOLATION: raise SandboxError("isolation_unavailable", p.stderr.decode("utf-8", "replace")[-200:])
    if p.returncode != 0: raise SandboxError("crashed", f"exit {p.returncode}: {p.stderr.decode('utf-8', 'replace')[-200:]}")
    try:
        out = json.loads(p.stdout)
        v = Verdict(**out["verdict"])
        rel = base64.b64decode(out["released"]) if out.get("released") is not None else None
    except Exception as e:
        raise SandboxError("bad_output", type(e).__name__) from None
    if v.ok != (rel is not None): raise SandboxError("bad_output", "accepted without released bytes, or refused with them")
    return {"verdict": v.to_dict(), "released": rel}


def _too_complex(detail): return {"verdict": Verdict(False, reason="too_complex", detail=detail).to_dict(), "released": None}


def inspect(data: bytes, limits: Limits = DEFAULT) -> tuple[Verdict, bytes | None]:
    r = run(data, limits)
    return Verdict(**r["verdict"]), r["released"]
