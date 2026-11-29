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


# --- startup mode tests (TS-89) ---

STEP_DOCS = [f"# Step {i + 1} Output\n\nContent for step {i + 1}." for i in range(7)]


def _make_exists(existing_paths):
    existing = set(existing_paths)
    return lambda path: str(path) in existing


def _make_file_reader(contents_by_path):
    def open_side_effect(path, *args, **kwargs):
        content = contents_by_path.get(str(path), "")
        return mock_open(read_data=content).return_value
    return open_side_effect


def test_fresh_start_when_no_output_files_exist():
    steps = _make_steps()
    with patch("os.path.exists", return_value=False):
        pipeline = Pipeline(steps)
    assert pipeline._active_index == 0
    for step in steps:
        step.provide_context.assert_not_called()


def test_resume_advances_to_first_incomplete_step_and_loads_context():
    steps = _make_steps()
    existing = [steps[i].output_file for i in range(3)]
    contents = {steps[i].output_file: STEP_DOCS[i] for i in range(3)}
    with (
        patch("os.path.exists", side_effect=_make_exists(existing)),
        patch("builtins.input", return_value="resume"),
        patch("builtins.open", side_effect=_make_file_reader(contents)),
    ):
        pipeline = Pipeline(steps)
    assert pipeline._active_index == 3
    steps[3].provide_context.assert_called_once_with(STEP_DOCS[:3])
    for step in steps[4:]:
        step.provide_context.assert_not_called()


def test_restart_from_step_sets_active_index_and_provides_context_to_all_remaining():
    steps = _make_steps()
    existing = [steps[i].output_file for i in range(3)]
    contents = {steps[i].output_file: STEP_DOCS[i] for i in range(3)}
    with (
        patch("os.path.exists", side_effect=_make_exists(existing)),
        patch("builtins.input", return_value="2"),  # 1-indexed: restart from step 2
        patch("builtins.open", side_effect=_make_file_reader(contents)),
    ):
        pipeline = Pipeline(steps)
    assert pipeline._active_index == 1  # 0-indexed: step 2 = index 1
    expected_context = STEP_DOCS[:1]   # only step 1's doc (steps 1..K-1 where K=2)
    steps[1].provide_context.assert_called_once_with(expected_context)
    for step in steps[2:]:
        step.provide_context.assert_called_once_with(expected_context)
    steps[0].provide_context.assert_not_called()


def test_provide_context_call_counts_resume_vs_restart():
    existing_paths = [_make_steps()[i].output_file for i in range(3)]

    # Resume: only the single active step receives provide_context
    steps_resume = _make_steps()
    contents_resume = {steps_resume[i].output_file: STEP_DOCS[i] for i in range(3)}
    with (
        patch("os.path.exists", side_effect=_make_exists(existing_paths)),
        patch("builtins.input", return_value="resume"),
        patch("builtins.open", side_effect=_make_file_reader(contents_resume)),
    ):
        Pipeline(steps_resume)
    assert sum(s.provide_context.call_count for s in steps_resume) == 1

    # Restart from step 2: step K and all 5 subsequent steps receive provide_context
    steps_restart = _make_steps()
    contents_restart = {steps_restart[i].output_file: STEP_DOCS[i] for i in range(3)}
    with (
        patch("os.path.exists", side_effect=_make_exists(existing_paths)),
        patch("builtins.input", return_value="2"),
        patch("builtins.open", side_effect=_make_file_reader(contents_restart)),
    ):
        Pipeline(steps_restart)
    assert sum(s.provide_context.call_count for s in steps_restart) == 6  # indices 1–6
    assert steps_restart[0].provide_context.call_count == 0


# --- input validation tests ---


def test_invalid_non_integer_input_then_resume():
    steps = _make_steps()
    existing = [steps[i].output_file for i in range(3)]
    contents = {steps[i].output_file: STEP_DOCS[i] for i in range(3)}
    with (
        patch("os.path.exists", side_effect=_make_exists(existing)),
        patch("builtins.input", side_effect=["foo", "resume"]),
        patch("builtins.open", side_effect=_make_file_reader(contents)),
        patch("builtins.print"),
    ):
        pipeline = Pipeline(steps)
    assert pipeline._active_index == 3


def test_step_number_zero_rejected_then_valid_restart():
    steps = _make_steps()
    existing = [steps[i].output_file for i in range(3)]
    contents = {steps[i].output_file: STEP_DOCS[i] for i in range(3)}
    with (
        patch("os.path.exists", side_effect=_make_exists(existing)),
        patch("builtins.input", side_effect=["0", "2"]),
        patch("builtins.open", side_effect=_make_file_reader(contents)),
        patch("builtins.print"),
    ):
        pipeline = Pipeline(steps)
    assert pipeline._active_index == 1


def test_step_number_beyond_completed_range_rejected_then_resume():
    steps = _make_steps()
    existing = [steps[i].output_file for i in range(3)]
    contents = {steps[i].output_file: STEP_DOCS[i] for i in range(3)}
    with (
        patch("os.path.exists", side_effect=_make_exists(existing)),
        patch("builtins.input", side_effect=["5", "resume"]),
        patch("builtins.open", side_effect=_make_file_reader(contents)),
        patch("builtins.print"),
    ):
        pipeline = Pipeline(steps)
    assert pipeline._active_index == 3
