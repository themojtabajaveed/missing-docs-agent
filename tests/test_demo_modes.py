"""The demo's developer-machine switch, MDA_DEMO_NO_NETNS=1 (for macOS, which has no network namespaces). Part of: make test-handoff.

Off (the default) the demo's workers use the sandbox exactly as a deployment does. On, the three sandbox calls the demo makes (inspect, preview,
text layer) keep every limit except the network-namespace requirement, and the demo says so. The macOS condition is simulated on Linux by running
the sandbox child with os.unshare removed: without the switch every upload stays quarantined (fail closed); with it the demo builds, and its
first draft is byte-for-byte the one a Linux run produces. The switch exists only in scripts/demo.py."""
import dataclasses, json, os, pathlib, re, shutil, subprocess, sys, tempfile
import pytest
from intake import sandbox

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import demo  # noqa: E402

NO_UNSHARE = """import os, runpy, sys
for name in ("unshare", "CLONE_NEWNET", "CLONE_NEWUSER"):      # what macOS lacks
    if hasattr(os, name): delattr(os, name)
runpy.run_path({child!r}, run_name="__main__")
"""


@pytest.fixture
def macos_like(tmp_path, monkeypatch):
    """Run every sandbox child as it would run on macOS: no os.unshare at all."""
    w = tmp_path / "child_without_namespaces.py"
    w.write_text(NO_UNSHARE.format(child=str(sandbox.CHILD)))
    os.chmod(tmp_path, 0o755); os.chmod(w, 0o644)
    monkeypatch.setattr(sandbox, "CHILD", w)
    return w


def test_the_switch_is_off_unless_it_is_exactly_1():
    assert demo.no_netns({}) is False and demo.no_netns({"MDA_DEMO_NO_NETNS": ""}) is False
    assert demo.no_netns({"MDA_DEMO_NO_NETNS": "1"}) is True
    for bad in ("0", "true", "yes", "on", " 1", "2"):
        with pytest.raises(SystemExit, match="must be 1"): demo.no_netns({"MDA_DEMO_NO_NETNS": bad})


def test_off_leaves_the_sandbox_exactly_as_deployed_and_on_relaxes_only_the_namespace():
    assert demo.sandbox_overrides(False) == ({}, {}), "off: the workers get their default sandbox calls, untouched"
    intake_kw, extract_kw = demo.sandbox_overrides(True)
    pairs = [(intake_kw["inspect"], sandbox.inspect, sandbox.DEFAULT), (intake_kw["preview"], sandbox.preview, sandbox.PREVIEW_LIMITS),
             (extract_kw["text_layer"], sandbox.text_layer, sandbox.TEXT_LIMITS)]
    assert set(intake_kw) == {"inspect", "preview"} and set(extract_kw) == {"text_layer"}
    for fn, real, base in pairs:
        assert fn.func is real and set(fn.keywords) == {"limits"}
        assert fn.keywords["limits"] == dataclasses.replace(base, require_network_isolation=False), "every other limit is unchanged"
    assert sandbox.DEFAULT.require_network_isolation and sandbox.PREVIEW_LIMITS.require_network_isolation and sandbox.TEXT_LIMITS.require_network_isolation


def test_without_namespaces_the_sandbox_fails_closed_unless_the_demo_switch_is_on(macos_like):
    with pytest.raises(sandbox.SandboxError) as e: sandbox.inspect(b"a,b\n1,2\n")
    assert e.value.kind == "isolation_unavailable", "the default refuses to parse without network isolation"
    intake_kw, _ = demo.sandbox_overrides(True)
    v, rel = intake_kw["inspect"](b"a,b\n1,2\n")
    assert v.ok and rel is not None, "with the demo switch the same file is parsed (every other limit still applies)"


def test_the_switch_lives_only_in_the_demo():
    hits = []
    for f in [*ROOT.joinpath("src").rglob("*.py"), *ROOT.joinpath("scripts").rglob("*.py")]:
        t = f.read_text()
        if "MDA_DEMO_NO_NETNS" in t or re.search(r"require_network_isolation\s*=\s*False", t): hits.append(str(f.relative_to(ROOT)))
    assert sorted(hits) == ["scripts/demo.py", "scripts/m6_audit.py"], hits            # the demo defines it; the M6 audit runs the demo's self-check with it
    assert not [h for h in hits if h.startswith("src/")], "no deployed code knows the switch"
    m6 = (ROOT / "scripts/m6_audit.py").read_text()
    assert not re.search(r"require_network_isolation\s*=\s*False", m6) and 'env["MDA_DEMO_NO_NETNS"] = mode' in m6, "the audit only sets the switch for the demo subprocess"
    import inspect
    pat = re.compile(r"require_network_isolation\s*=\s*False")
    code = (ROOT / "scripts/demo.py").read_text().replace(demo.__doc__, "")
    assert len(pat.findall(code)) == len(pat.findall(inspect.getsource(demo.sandbox_overrides))) == 1, "relaxed in exactly one place: sandbox_overrides"
    assert "MDA_DEMO_NO_NETNS" in inspect.getsource(demo.no_netns) and code.count('"MDA_DEMO_NO_NETNS"') == 1, "read in exactly one place: no_netns"


def _build(off):
    work = pathlib.Path(tempfile.mkdtemp(prefix="mda-demo-mode-"))
    c = env = None
    try:
        c, env, jobs = demo.build(work, off)
        import mda_support as M
        from mdb import seed
        T, H = seed.tenant_id("alder"), M.bearer(seed.user_id("alder", "reviewer"))
        api, first = env.client(), next(j for j in jobs if j["plan"] == "gaps")
        ups = sorted(u["state"] for u in api.get(f"/v1/tenants/{T}/jobs/{first['id']}/uploads", headers=H).json()["items"])
        ck = api.get(f"/v1/tenants/{T}/jobs/{first['id']}/requirements", headers=H).json()
        r = api.post(f"/v1/tenants/{T}/jobs/{first['id']}/drafts", headers=H, json={"checklist_version": ck["checklist_version"]})
        d = r.json() if r.status_code == 201 else None
        return ups, ck["summary"], (d and (d["recipient"], d["subject"], d["body"], d["message_sha256"]))
    finally:
        try:
            if env: env.close()
        finally:
            if c: c.destroy()
            shutil.rmtree(work, ignore_errors=True)


def test_on_a_machine_without_namespaces_the_demo_needs_the_switch_and_then_matches_linux(monkeypatch, tmp_path):
    monkeypatch.delenv("MDA_DEMO_CONTACT_EMAIL", raising=False)
    linux = _build(False)                                                         # this machine, isolation required and available
    assert linux[0] == ["clean"] * 5 and linux[2] is not None
    w = tmp_path / "child_without_namespaces.py"
    w.write_text(NO_UNSHARE.format(child=str(sandbox.CHILD))); os.chmod(tmp_path, 0o755); os.chmod(w, 0o644)
    monkeypatch.setattr(sandbox, "CHILD", w)                                      # from here on: macOS-like, no os.unshare
    refused = _build(False)
    assert "clean" not in refused[0], f"without the switch nothing is released from quarantine: {refused[0]}"
    mac = _build(True)
    assert mac[0] == ["clean"] * 5, mac[0]
    assert mac[1] == linux[1] and mac[2] == linux[2], "same checklist, and the same recipient, subject, body and message fingerprint"


def test_the_demo_self_check_says_which_mode_it_ran_in():
    outs = {}
    for mode in ("", "1"):
        env = {k: v for k, v in os.environ.items() if k not in ("MDA_DEMO_CONTACT_EMAIL", "MDA_DEMO_NO_NETNS")}
        if mode: env["MDA_DEMO_NO_NETNS"] = mode
        r = subprocess.run([sys.executable, str(ROOT / "scripts/demo.py"), "--check", "--port", "8796"], capture_output=True, text=True, env=env, cwd=ROOT, timeout=900)
        assert r.returncode == 0, r.stdout[-500:] + r.stderr[-500:]
        assert (demo.NO_NETNS_LINE in r.stdout) == bool(mode), "the OFF line is printed exactly when the switch is on"
        outs[mode] = json.loads(r.stdout[r.stdout.index("{"):])
    assert outs[""]["network_isolation_required"] is True and outs["1"]["network_isolation_required"] is False
    assert outs[""]["jobs"] == outs["1"]["jobs"] and outs[""]["first_job_draft"] == outs["1"]["first_job_draft"]


BAD_RLIMIT = """import resource
_set = resource.setrlimit
def _refuse(kind, value):
    if kind == resource.RLIMIT_AS: raise ValueError("current limit exceeds maximum limit")
    return _set(kind, value)
resource.setrlimit = _refuse
"""


def test_with_the_switch_the_demo_checks_the_sandbox_first_and_says_exactly_why_it_cannot_run(macos_like, tmp_path, monkeypatch):
    intake_kw, _ = demo.sandbox_overrides(True)
    assert demo.preflight(intake_kw) is None, "macOS-like (no namespaces): with the switch the sandbox runs"
    w = tmp_path / "child_without_namespaces_or_memory_limit.py"
    w.write_text(BAD_RLIMIT + f"import runpy\nrunpy.run_path({str(macos_like)!r}, run_name='__main__')\n")      # chained: no namespaces AND no memory limit
    os.chmod(w, 0o644)
    monkeypatch.setattr(sandbox, "CHILD", w)
    why = demo.preflight(intake_kw)
    assert why and "(crashed)" in why and "current limit exceeds maximum limit" in why, why

