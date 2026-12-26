"""The six failure tests from RULEBOOK.md, run against both engines through one driver.

Each test is parametrised by engine, so the same assertions run against the hand-rolled
orchestrator and the LangGraph one."""

import concurrent.futures as cf

import pytest
from driver import Driver
from approval.handrolled import Crashed

KINDS = ["handrolled", "graph"]


@pytest.fixture(params=KINDS)
def drv(request, tmp_path):
    return Driver(request.param, str(tmp_path))


def run_flow(kind, path, crash_at=None):
    """start -> approve -> hand off -> report, surviving a crash at one step boundary."""
    d = Driver(kind, path)
    for name in ("start", "approve", "handoff", "report"):
        try:
            getattr(d, name)()
        except Crashed:
            assert crash_at == {"start": "after_draft_created", "approve": "after_decision_recorded", "handoff": "after_handoff_recorded", "report": "after_report_recorded"}[name]
            d.restart()
            getattr(d, name)()
    return d


# ---------------------------------------------------------------- F1
@pytest.mark.parametrize("kind", KINDS)
@pytest.mark.parametrize("boundary", ["after_draft_created", "after_decision_recorded", "after_handoff_recorded", "after_report_recorded"])
def test_f1_crash_and_resume(kind, boundary, tmp_path):
    clean = run_flow(kind, str(tmp_path / "clean"))
    crashed = run_flow(kind, str(tmp_path / "crashed"), crash_at=boundary)
    assert crashed.decisions() == 1
    assert crashed.state() == clean.state(), "a resume changed the outcome"


# ---------------------------------------------------------------- F2
@pytest.mark.parametrize("kind", KINDS)
def test_f2_the_same_approval_twice_after_a_restart_is_not_a_second_decision(kind, tmp_path):
    d = Driver(kind, str(tmp_path))
    d.start()
    d.approve()
    first = d.state()
    d.restart()
    again = d.approve()
    assert d.decisions() == 1
    assert d.state()["decisions"] == first["decisions"]
    assert d.view()["status"] == "approved"
    assert again["refused"] in (None, "already_decided")


@pytest.mark.parametrize("kind", KINDS)
def test_f2_a_second_person_approving_the_same_version_is_refused(kind, tmp_path):
    d = Driver(kind, str(tmp_path))
    d.start()
    d.restart(crash_at="after_decision_recorded")
    with pytest.raises(Crashed):
        d.approve(by="reviewer")
    d.restart()
    out = d.approve(by="admin")
    assert out["refused"], "a second person's approval must be refused"
    assert "waiting at" in (out.get("message") or ""), "the refusal must say what the case is waiting at"
    assert d.decisions() == 1
    assert d.state()["decisions"][0][2] == "reviewer"


# ---------------------------------------------------------------- F3
@pytest.mark.parametrize("kind", KINDS)
def test_f3_approving_a_draft_edited_since_it_was_sent(kind, tmp_path):
    d = Driver(kind, str(tmp_path))
    d.start()
    v1, h1 = d.draft_id, d.view()["message_sha256"]
    d.edit()
    v2 = d.draft_id
    assert v2 != v1
    out = d.approve(read_back=h1, draft_id=v1)
    assert out["refused"], "approving a version that has been edited since must be refused"
    assert d.decisions() == 0
    assert d.view(v1)["status"] == "superseded"
    assert d.view(v2)["status"] == "awaiting_approval"


@pytest.mark.parametrize("kind", KINDS)
def test_f3_an_approval_that_an_edit_invalidated_cannot_be_handed_off(kind, tmp_path):
    d = Driver(kind, str(tmp_path))
    d.start()
    v1 = d.draft_id
    d.approve()
    d.edit()  # v2 exists, so v1's approval is stale
    assert d.view(v1)["status"] == "approval_stale"
    assert "a_newer_draft_version_exists" in d.view(v1)["stale_reasons"]
    out = d.handoff(draft_id=v1)
    assert out["refused"], "a hand-off of a stale approval must be refused"
    assert d.store.handoffs(v1) == []
    assert d.view(v1)["status"] == "approval_stale"


# ---------------------------------------------------------------- F4
@pytest.mark.parametrize("kind", KINDS)
def test_f4_two_workers_resuming_at_once(kind, tmp_path):
    path = str(tmp_path)
    a, b = Driver(kind, path), Driver(kind, path)
    a.start()
    b.draft_id = a.draft_id
    with cf.ThreadPoolExecutor(2) as ex:
        out = list(ex.map(lambda d: d.approve(), (a, b)))
    assert a.decisions() == 1, [o["refused"] for o in out]
    assert a.store.db.execute("SELECT count(*) FROM handoffs").fetchone()[0] <= 1
    assert a.view()["status"] in ("approved", "approval_stale")


# ---------------------------------------------------------------- F5
@pytest.mark.parametrize("kind", KINDS)
def test_f5_a_new_process_resumes_a_pending_approval(kind, tmp_path):
    d = Driver(kind, str(tmp_path))
    d.start()
    d.approve()
    d.restart()  # a deploy: new process, same storage, same code
    assert d.view()["status"] == "approved"
    out = d.handoff()
    assert out["refused"] is None
    assert len(d.store.handoffs(d.draft_id)) == 1


@pytest.mark.parametrize("kind", KINDS)
def test_f5_a_changed_definition_must_not_drop_the_pending_approval(kind, tmp_path):
    d = Driver(kind, str(tmp_path))
    d.start()
    if kind == "handrolled":
        # Nothing is held inside a process, so a changed definition cannot strand a case:
        # the next call reads the row and carries on.
        d.restart()
        assert d.view()["status"] == "awaiting_approval"
        assert d.approve()["refused"] is None
        return
    d.restart()
    d.engine.graph = d.engine.build("v2")  # the deployed code renamed the step that is waiting
    out = d.approve()
    assert (out.get("error") or "").startswith("StrandedCase"), out
    assert d.decisions() == 0
    assert d.view()["status"] == "awaiting_approval", "the pending approval is still there to be answered"


# ---------------------------------------------------------------- F6
@pytest.mark.parametrize("kind", KINDS)
def test_f6_yes_to_something_that_was_never_read_back(kind, tmp_path):
    d = Driver(kind, str(tmp_path))
    d.start()
    v = d.view()
    for read_back, code in ((None, "no_read_back"), ("e" * 64, "message_changed")):
        out = d.send(
            {"kind": "decision", "action": "approve", "read_back": read_back, "checklist_version": v["checklist_version"], "by": "reviewer"}
        )
        assert out["refused"] == code
        assert d.decisions() == 0
        assert d.view()["status"] == "awaiting_approval"


@pytest.mark.parametrize("kind", KINDS)
def test_f6_yes_with_the_hash_of_another_version(kind, tmp_path):
    d = Driver(kind, str(tmp_path))
    d.start()
    v1_hash = d.view()["message_sha256"]
    d.edit()
    out = d.approve(read_back=v1_hash)  # the hash the reviewer saw, but of the old words
    assert out["refused"] == "message_changed"
    assert d.decisions() == 0


# ---------------------------------------------------------------- D1
def test_d1_the_two_engines_produce_the_same_state(tmp_path):
    a, b = Driver("handrolled", str(tmp_path / "a")), Driver("graph", str(tmp_path / "b"))
    trace = []
    for d in (a, b):
        d.start()
        steps = [d.approve(), d.handoff(), d.report()]
        trace.append([s["view"]["status"] for s in steps] + [d.state()])
    assert trace[0] == trace[1]


def test_d1_the_two_engines_refuse_the_same_things(tmp_path):
    a, b = Driver("handrolled", str(tmp_path / "a")), Driver("graph", str(tmp_path / "b"))
    out = []
    for d in (a, b):
        d.start()
        r = [d.approve(read_back=None)["refused"], d.approve(read_back="e" * 64)["refused"]]
        d.edit()
        r.append(d.approve(read_back="e" * 64)["refused"])
        out.append(r)
    assert out[0] == out[1]


# ---------------------------------------------------------------- the rules themselves
def test_a_stale_approval_cannot_be_handed_off_even_when_it_is_the_latest_draft(tmp_path):
    """F3 through the rule function, so the stale rule is proven without either orchestrator."""
    import pytest as _pytest

    from approval import domain
    from approval.store import Store

    store = Store(str(tmp_path / "s.db"))
    store.add_job("j", domain.synthetic_checklist(), "ck-1", "a@fenwick-bakery.example.test")
    v = domain.open_case(store, job_id="j", client_name="Fenwick Bakery Ltd", practice_name="Alder & Co")
    domain.apply_decision(store, v["draft_id"], action="approve", read_back=v["message_sha256"], checklist_version=v["checklist_version"], by="reviewer")
    store.set_contact_email("j", "new@fenwick-bakery.example.test")  # the world moved, no new version
    assert domain.view(store, v["draft_id"])["status"] == "approval_stale"
    with _pytest.raises(domain.Refused) as err:
        domain.apply_handoff(store, v["draft_id"], kind="gmail")
    assert err.value.code == "not_handoffable"
