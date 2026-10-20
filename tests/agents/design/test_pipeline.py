from unittest.mock import MagicMock, patch, mock_open

from agents.design.pipeline import Pipeline


def _make_mock_step(output_file: str, is_complete: bool = False) -> MagicMock:
    step = MagicMock()
    step.output_file = output_file
    step.is_complete.return_value = is_complete
    step.run_turn.return_value = None
    return step


def _make_steps(is_complete: bool = False) -> list:
    return [_make_mock_step(f"docs/step{i}.md", is_complete) for i in range(7)]


def test_pipeline_starts_incomplete():
    pipeline = Pipeline(_make_steps())
    assert pipeline.is_complete() is False


def test_run_turn_delegates_to_active_step_only():
    steps = _make_steps()
    pipeline = Pipeline(steps)

    pipeline.run_turn("hello")

    steps[0].run_turn.assert_called_once_with("hello")
    for step in steps[1:]:
        step.run_turn.assert_not_called()


def test_active_step_advances_to_next_after_completion():
    steps = _make_steps()
    steps[0].is_complete.return_value = True
    pipeline = Pipeline(steps)

    with patch("builtins.open", mock_open(read_data="")):
        pipeline.run_turn("first turn")
        pipeline.run_turn("second turn")

    steps[0].run_turn.assert_called_once_with("first turn")
    steps[1].run_turn.assert_called_once_with("second turn")


def test_provide_context_called_with_completed_step_file_content():
    steps = _make_steps()
    steps[0].is_complete.return_value = True
    pipeline = Pipeline(steps)

    with patch("builtins.open", mock_open(read_data="step0 output content")):
        pipeline.run_turn("first turn")

    steps[1].provide_context.assert_called_once_with(["step0 output content"])
    steps[1].run_turn.assert_not_called()


def test_context_accumulates_across_multiple_completed_steps():
    steps = _make_steps()
    steps[0].is_complete.return_value = True
    steps[1].is_complete.return_value = True
    pipeline = Pipeline(steps)

    open_handles = [
        mock_open(read_data="content from step0").return_value,
        mock_open(read_data="content from step1").return_value,
    ]
    with patch("builtins.open", side_effect=open_handles):
        pipeline.run_turn("turn1")
        pipeline.run_turn("turn2")

    steps[2].provide_context.assert_called_once_with(
        ["content from step0", "content from step1"]
    )


def test_pipeline_is_complete_after_all_seven_steps_finish():
    steps = _make_steps(is_complete=True)
    pipeline = Pipeline(steps)

    with patch("builtins.open", mock_open(read_data="")):
        for i in range(7):
            pipeline.run_turn(f"turn {i}")

    assert pipeline.is_complete() is True


def test_run_turn_after_completion_returns_message_and_calls_no_step():
    steps = _make_steps(is_complete=True)
    pipeline = Pipeline(steps)

    with patch("builtins.open", mock_open(read_data="")):
        for i in range(7):
            pipeline.run_turn(f"turn {i}")

    call_counts = [s.run_turn.call_count for s in steps]

    result = pipeline.run_turn("too late")

    assert isinstance(result, str)
    assert len(result) > 0
    for i, step in enumerate(steps):
        assert step.run_turn.call_count == call_counts[i]
