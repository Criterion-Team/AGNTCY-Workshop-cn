"""One done-when check per lab (WP 20). Runs nightly from Jan 11 against each
labN-solution tag on a fresh environment. Each test stays skipped until the
WPs it depends on are merged; the owner of the last WP removes the skip.
"""

import pytest

pytestmark = pytest.mark.acceptance


@pytest.mark.skip(reason="needs WP 1, 2")
def test_lab1_coffeeagntcy_answers_sample_prompts():
    """Done when: Corto and Lungo answer the sample prompts on a clean
    workstation in under 10 minutes from clone."""
    pytest.fail("not implemented")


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
