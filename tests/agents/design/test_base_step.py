from unittest.mock import MagicMock, patch

from ai.base import AIResponse
from agents.design.steps.base import Step

SYSTEM_PROMPT = "You are a design agent."
OUTPUT_PATH = "/tmp/output.md"

CONTEXT_USER_PREFIX = "Previous steps produced the following documents:\n"
CONTEXT_ASSISTANT_ACK = "I've reviewed the previous steps' output. I'm ready."


def _make_step(ai_provider=None):
    registry = MagicMock()
    registry.get_schemas.return_value = []
    return Step(
        name="test_step",
        system_prompt=SYSTEM_PROMPT,
        output_path=OUTPUT_PATH,
        ai_provider=ai_provider or MagicMock(),
        tool_registry=registry,
    )


# --- provide_context tests (TS-85) ---


def test_provide_context_two_docs_appends_user_and_assistant_messages_to_state():
    doc_a = "# Step 1 Output\n\nThis is the project definition."
    doc_b = "# Step 2 Output\n\nThis is the MVP scope."
    step = _make_step()

    step.provide_context([doc_a, doc_b])

    history = step._state.get_history()
    assert len(history) == 2
    assert history[0]["role"] == "user"
    assert history[0]["content"] == CONTEXT_USER_PREFIX + "\n\n".join([doc_a, doc_b])
    assert history[1]["role"] == "assistant"
    assert history[1]["content"] == CONTEXT_ASSISTANT_ACK


def test_provide_context_does_not_modify_system_prompt():
    step = _make_step()
    original_prompt = step._system_prompt

    step.provide_context(["# Some doc"])

    assert step._system_prompt == original_prompt


def test_provide_context_empty_list_leaves_state_unchanged():
    step = _make_step()

    step.provide_context([])

    assert step._state.get_history() == []


def test_provide_context_synthetic_turn_precedes_first_user_input():
    mock_ai = MagicMock()
    mock_ai.send.return_value = AIResponse(text="Done.", tool_calls=[])
    step = _make_step(ai_provider=mock_ai)
    doc = "# Arch doc\n\nSome content."

    step.provide_context([doc])
    step.run_turn("Write the next document")

    history = step._state.get_history()
    expected_context_content = CONTEXT_USER_PREFIX + doc
    assert history[0]["role"] == "user"
    assert history[0]["content"] == expected_context_content
    assert history[1]["role"] == "assistant"
    assert history[1]["content"] == CONTEXT_ASSISTANT_ACK
    user_input_idx = next(
        i for i, m in enumerate(history) if m.get("content") == "Write the next document"
    )
    assert user_input_idx > 1


# --- done command tests (TS-87) ---


def test_done_command_marks_step_complete():
    mock_ai = MagicMock()
    mock_ai.send.return_value = AIResponse(text="Response.", tool_calls=[])
    step = _make_step(ai_provider=mock_ai)

    step.run_turn("done")

    assert step.is_complete() is True


def test_done_command_does_not_invoke_agent_loop():
    step = _make_step()

    with patch("agents.design.steps.base.AgentLoop") as MockAgentLoop:
        step.run_turn("done")

    MockAgentLoop.return_value.run.assert_not_called()


def test_done_command_is_case_insensitive_and_whitespace_tolerant():
    mock_ai = MagicMock()
    mock_ai.send.return_value = AIResponse(text="Response.", tool_calls=[])
    for variant in ["Done", " done ", "DONE"]:
        step = _make_step(ai_provider=mock_ai)

        step.run_turn(variant)

        assert step.is_complete() is True, f"Expected complete after run_turn({variant!r})"


def test_non_done_input_delegates_to_agent_loop_normally():
    step = _make_step()

    with patch("agents.design.steps.base.AgentLoop") as MockAgentLoop:
        MockAgentLoop.return_value.run.return_value = "Response."
        step.run_turn("hello")

    MockAgentLoop.return_value.run.assert_called_once()
