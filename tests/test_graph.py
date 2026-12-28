"""The whole graph with a scripted model and no containers."""

import subprocess

import pytest
from langchain_core.messages import AIMessage
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.types import Command
from ollama import ResponseError

from agentteam import graph, sandbox
from agentteam.cli import start


def write(path, content):
    call = {"name": "write_file", "args": {"path": path, "content": content}, "id": "1"}
    return AIMessage("", tool_calls=[call])


TEST = write("tests/test_vat.py", "def test_vat(): ...\n")
GOOD = write("cart.py", "VAT = 1\n")
BAD = write("cart.py", "WRONG = 1\n")
OK = AIMessage("ok")
FINE = AIMessage("No objections.")
CODE_WRONG = AIMessage("The code is wrong.\nVERDICT: CODE WRONG")
TEST_WRONG = AIMessage("Swapped.\n**VERDICT: TEST WRONG**")
SOUND = AIMessage("All values recomputed.\n**VERDICT: OK**")


@pytest.fixture
def run(demo, tmp_path, monkeypatch):
    runs = tmp_path / "runs"
    runs.mkdir()
    source = demo("python")
    monkeypatch.setattr(sandbox, "build_image", lambda *a: "img")

    def fake_tests(repo, image, stack):
        test = repo / "tests/test_vat.py"
        ok = not test.exists() or "FIXED" in test.read_text() or "VAT" in (repo / "cart.py").read_text()
        return ok, "output"

    monkeypatch.setattr(sandbox, "run_tests", fake_tests)

    def go(replies, answers, task="add vat"):
        script = iter(replies)

        class Model:
            def bind_tools(self, tools):
                return self

            def stream(self, messages):
                reply = next(script)
                if isinstance(reply, Exception):
                    raise reply
                yield reply

        payload = start(source, task, runs)
        config = {"configurable": {"thread_id": payload["run_id"]}}
        for answer in [None, *answers]:
            # A new saver and graph each time: approval must survive a restart.
            with SqliteSaver.from_conn_string(str(runs / payload["run_id"] / "state.db")) as saver:
                g = graph.build(saver, runs, lambda role: Model())
                result = g.invoke(payload if answer is None else Command(resume=answer), config)
        branches = subprocess.check_output(["git", "-C", source, "branch", "--list", "agentteam/*"], text=True)
        assert (source / "cart.py").read_text().startswith("def total")  # user's checkout is never touched
        return result, branches

    return go


def test_retry_then_deliver(run):
    result, branches = run([AIMessage("plan"), FINE, TEST, OK, SOUND, BAD, OK, CODE_WRONG, GOOD, OK, AIMessage("No problems found.")], [True, True])
    assert result["status"].startswith("done")
    assert result["attempts"] == 2
    assert "+VAT = 1" in result["diff"]
    assert "agentteam/" in branches


def test_rejected_plan_stops(run):
    result, branches = run([AIMessage("plan"), FINE], [False])
    assert result["status"] == "rejected at plan" and not branches


def test_rejected_diff_creates_no_branch(run):
    result, branches = run([AIMessage("plan"), FINE, TEST, OK, SOUND, GOOD, OK, AIMessage("fine")], [True, False])
    assert result["status"] == "rejected at diff" and not branches


def test_gives_up_after_max_attempts(run):
    result, branches = run([AIMessage("plan"), FINE, TEST, OK, SOUND, *[BAD, OK, CODE_WRONG] * graph.MAX_ATTEMPTS], [True])
    assert "still fail after 4 attempts" in result["status"] and not branches


def test_missing_tests_stop_the_run(run):
    result, _ = run([AIMessage("plan"), FINE, *[OK] * graph.MAX_TEST_ATTEMPTS], [True])
    assert "could not write usable tests" in result["status"]


def test_secret_in_task_stops_the_run(run):
    result, _ = run([], [], task="use AKIA" + "A" * 16)
    assert "secret" in result["status"]


NEEDS_LIB = AIMessage("plan\n\n**Dependencies:** humanize")
ADD_LIB = write("requirements.txt", "humanize==4.9.0\n")


def test_library_needs_its_own_approval(run):
    replies = [NEEDS_LIB, FINE, ADD_LIB, OK, TEST, OK, SOUND, GOOD, OK, AIMessage("fine")]
    result, branches = run(replies, [True, True, True])
    assert result["status"].startswith("done") and branches
    assert "+humanize" in result["manifest_diff"] and "+humanize" in result["diff"]


def test_rejected_library_stops(run):
    result, branches = run([NEEDS_LIB, FINE, ADD_LIB, OK], [True, False])
    assert result["status"] == "rejected at dependencies" and not branches


def test_library_alone_does_not_count_as_a_test(run):
    result, _ = run([NEEDS_LIB, FINE, ADD_LIB, OK, *[OK] * graph.MAX_TEST_ATTEMPTS], [True, True])
    assert "could not write usable tests" in result["status"]


def test_wrong_tests_are_rewritten_before_coding(run):
    wrong = AIMessage("10% off 150 is 135, not 90.\nVERDICT: WRONG")
    replies = [AIMessage("plan"), FINE, TEST, OK, wrong, TEST, OK, SOUND, GOOD, OK, AIMessage("fine")]
    result, _ = run(replies, [True, True])
    assert result["status"].startswith("done") and result["attempts"] == 1


def test_planner_answers_objections(run):
    replies = [AIMessage("draft"), AIMessage("It rounds up."), AIMessage("final plan")]
    result, _ = run(replies, [False])
    assert result["plan"] == "final plan"


def test_rejected_tests_are_removed(run):
    wrong = AIMessage("VERDICT: WRONG")
    stale = write("tests/test_stale.py", "")
    first = AIMessage("", tool_calls=[*TEST.tool_calls, *stale.tool_calls])
    replies = [NEEDS_LIB, FINE, ADD_LIB, OK, first, OK, wrong, TEST, OK, SOUND, GOOD, OK, AIMessage("fine")]
    result, _ = run(replies, [True, True, True])
    assert result["status"].startswith("done")
    assert "test_stale" not in result["diff"] and "+humanize" in result["diff"]


def test_wrong_test_is_corrected_after_a_dispute(run):
    # fake_tests passes once cart.py has VAT, or once the disputed test is gone from the file
    strict = write("tests/test_vat.py", "def test_vat():\n    assert 1 == 2\n")
    fixed = write("tests/test_vat.py", "def test_vat():\n    assert 1 == 1  # FIXED\n")
    replies = [AIMessage("plan"), FINE, strict, OK, SOUND, BAD, OK, TEST_WRONG, fixed, OK, AIMessage("fine")]
    result, _ = run(replies, [True, True])
    assert result["status"].startswith("done") and result["attempts"] == 1
    assert "Swapped." in result["rulings"][0] and "FIXED" in result["diff"]


def test_a_ruling_cannot_remove_assertions(run):
    strict = write("tests/test_vat.py", "def test_vat():\n    assert 1 == 2\n")
    gutted = write("tests/test_vat.py", "def test_vat():\n    pass  # FIXED\n")
    replies = [AIMessage("plan"), FINE, strict, OK, SOUND, BAD, OK, TEST_WRONG, gutted, OK, GOOD, OK, AIMessage("fine")]
    result, _ = run(replies, [True, True])
    assert "assert 1 == 2" in result["diff"] and "FIXED" not in result["diff"] and not result["rulings"]


def test_garbled_model_answer_is_retried(run):
    result, _ = run([ResponseError("XML syntax error"), AIMessage("plan"), FINE], [False])
    assert result["status"] == "rejected at plan"


def test_endless_garbled_answers_end_the_turn(run):
    result, _ = run([ResponseError("XML syntax error")] * graph.MAX_GARBLED, [])
    assert "no plan" in result["status"]


def test_no_one_is_judged_by_their_own_family():
    family = {role: model[:4] for role, model in graph.MODELS.items()}
    assert all(family[a] != family[b] for a, b in graph.JUDGED_BY)


def test_referee_can_have_its_own_model(run, monkeypatch):
    monkeypatch.setitem(graph.MODELS, "referee", "other")
    seats = []
    build = graph.build
    monkeypatch.setattr(graph, "build", lambda saver, runs, llm: build(saver, runs, lambda r: seats.append(r) or llm(r)))
    run([AIMessage("plan"), FINE, TEST, OK, SOUND, BAD, OK, CODE_WRONG, GOOD, OK, AIMessage("No problems found.")], [True, True])
    assert seats.count("referee") == 1 and seats.count("checker") == 1


def test_going_in_circles_ends_in_an_answer(run):
    look = AIMessage("", tool_calls=[{"name": "read_file", "args": {"path": "missing.py"}, "id": "1"}])
    result, _ = run([AIMessage("plan"), FINE, TEST, OK, look, look, look, SOUND, GOOD, OK, FINE], [True, True])
    assert result["status"].startswith("done")


def test_a_cut_off_tool_call_does_not_run(run):
    half = AIMessage("", tool_calls=[{"name": "write_file", "args": {"path": "tests/test_half.py", "content": "def te"}, "id": "1"}],
                     response_metadata={"stop_reason": "max_tokens"})  # fmt: skip
    result, _ = run([AIMessage("plan"), FINE, half, TEST, OK, SOUND, GOOD, OK, FINE], [True, True])
    assert result["status"].startswith("done") and "test_vat" in result["diff"] and "test_half" not in result["diff"]
