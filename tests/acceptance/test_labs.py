"""One done-when check per lab (WP 20). Runs nightly from Jan 11 against each
labN-solution tag on a fresh environment. Each test stays skipped until the
WPs it depends on are merged; the owner of the last WP removes the skip.
"""

import json
import os
import time
import urllib.request
from pathlib import Path

import pytest

pytestmark = pytest.mark.acceptance


CORTO_API = os.environ.get("CORTO_API", "http://127.0.0.1:8000")
CORTO_ENV = (
    Path(__file__).resolve().parents[2]
    / ".coffeeagntcy"
    / "coffeeAGNTCY"
    / "coffee_agents"
    / "corto"
    / ".env"
)
# The exit check is "under 10 minutes from clone". Fetch, pull and start are
# measured in content/dev/lab1-coffeeagntcy/03-e2e-test.md; this is the budget
# for one answer once the stack is up.
PROMPT_BUDGET_S = 60.0


def _get(path: str, timeout: float = 10.0):
    with urllib.request.urlopen(f"{CORTO_API}{path}", timeout=timeout) as r:
        return json.loads(r.read().decode())


def _corto_is_up() -> bool:
    try:
        return _get("/health", timeout=5.0).get("status") == "ok"
    except (OSError, ValueError):
        # Not running, not reachable, or not serving JSON. All mean the same
        # thing to a collection-time guard: skip rather than fail.
        return False


def _llm_is_configured() -> bool:
    """coffeeAGNTCY drives every provider through litellm's LLM_MODEL."""
    if not CORTO_ENV.exists():
        return False
    return any(
        line.strip().startswith("LLM_MODEL=") and line.split("=", 1)[1].strip(" \"'\n")
        for line in CORTO_ENV.read_text().splitlines()
    )


needs_corto = pytest.mark.skipif(
    not _corto_is_up(),
    reason=f"Corto is not answering at {CORTO_API}. Start it: python3 scripts/coffeeagntcy.py up",
)
needs_llm = pytest.mark.skipif(
    not _llm_is_configured(),
    reason=(
        "no LLM_MODEL in the Corto .env (decision 9 is open). The stack runs "
        "and serves its records without one, but cannot answer a prompt."
    ),
)


@needs_corto
def test_lab1_corto_serves_its_agent_records():
    """Everything Lab 1 shows that does not need an LLM: the stack is up, it
    publishes its sample prompts, and it serves an OASF record whose fields
    are the ones the Lab 2 debrief reads."""
    assert _get("/health")["status"] == "ok"

    prompts = _get("/suggested-prompts")
    assert isinstance(prompts, list) and prompts, "no suggested prompts served"
    assert all(isinstance(p, str) and p.strip() for p in prompts)

    record = _get("/agents/flavor-profile-farm-agent/oasf")
    # Pinned in versions.yaml as oasf.schema_version. Lab 2 builds records
    # against the same schema, so a change upstream must be noticed here.
    assert record["schema_version"] == "1.1.0"
    assert [s["id"] for s in record["skills"]] == [150103]
    assert [d["id"] for d in record["domains"]] == [1502]

    a2a = [m for m in record["modules"] if m["name"] == "integration/a2a"]
    assert a2a, "farm record carries no integration/a2a module"
    card = a2a[0]["data"]["card_data"]
    assert card["skills"][0]["id"] == "estimate_flavor"
    # coffeeAGNTCY 0.5.1 still declares A2A 0.3.0 here while we pin 1.0.
    # See docs/coffeeagntcy-notes.md. Asserted so the drift stays visible.
    assert card["protocolVersion"] == "0.3.0"


@needs_corto
@needs_llm
def test_lab1_coffeeagntcy_answers_sample_prompts():
    """Done when: Corto and Lungo answer the sample prompts on a clean
    workstation in under 10 minutes from clone."""
    prompts = _get("/suggested-prompts")
    assert prompts, "no suggested prompts to ask"

    for prompt in prompts:
        body = json.dumps({"prompt": prompt}).encode()
        req = urllib.request.Request(
            f"{CORTO_API}/agent/prompt",
            data=body,
            headers={"Content-Type": "application/json"},
        )
        started = time.monotonic()
        with urllib.request.urlopen(req, timeout=PROMPT_BUDGET_S) as r:
            answer = json.loads(r.read().decode())
        elapsed = time.monotonic() - started

        assert elapsed < PROMPT_BUDGET_S, f"{prompt!r} took {elapsed:.1f}s"
        text = answer if isinstance(answer, str) else json.dumps(answer)
        # The farm is an LLM, so the wording is not fixed. Assert it answered
        # at all, and that the answer is not the error envelope.
        assert len(text.strip()) > 40, f"answer to {prompt!r} is too short: {text!r}"
        assert "detail" not in (answer if isinstance(answer, dict) else {}), (
            f"exchange returned an error for {prompt!r}: {text}"
        )


@pytest.mark.skip(reason="needs WP 3")
def test_lab2_farm_record_validates():
    """Done when: the Lab 2 farm record and the SD-WAN Inventory record pass
    dirctl validation against OASF 1.1.0, and every field the debrief uses exists."""
    pytest.fail("not implemented")


@pytest.mark.skip(reason="needs WP 3, 4")
def test_lab3_publish_on_peer1_found_from_peer2():
    """Done when: a record published on dir-peer1 is found by skill search
    from dir-peer2 and pulled by CID."""
    pytest.fail("not implemented")


@pytest.mark.skip(reason="needs WP 5, 6, 7, 8")
def test_lab4_supervisor_answers_branch_slow():
    """Done when: the Supervisor answers "Why is the branch slow?" with
    real BFD and control-connection data, delegating over A2A on SLIM, in
    under 60 s."""
    pytest.fail("not implemented")


@pytest.mark.skip(reason="needs WP 10, 11, 12")
def test_lab5_badges_tbac_and_approval():
    """Done when: badges verify before delegation; inventory calling
    stage_change is denied with a clear message; an approved stage_change
    writes an audit entry and changes nothing on SD-WAN."""
    pytest.fail("not implemented")


@pytest.mark.skip(reason="needs WP 14, 15, 16")
def test_lab6_single_trace_and_restore():
    """Done when: one trace_id is visible in Splunk across Supervisor,
    Inventory, MCP and vManage; no secret appears in events; inject then
    restore returns the lab edge to its start state."""
    pytest.fail("not implemented")
