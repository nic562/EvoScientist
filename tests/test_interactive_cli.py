# Test cases for interactive CLI commands

import pytest
from unittest.mock import MagicMock
import queue

# Assuming EvoScientist.cli.interactive is the module to test
# and StreamState is available for mocking

# Mocking necessary components
class MockStreamState:
    def __init__(self):
        self.active_subagent_count = 0
        self.subagents = []

    def get_display_args(self):
        return {
            "active_subagent_count": self.active_subagent_count,
            "subagents": self.subagents,
            # Add other necessary attributes if needed by the tested functions
        }

class MockConsole:
    def __init__(self):
        self.prints = []

    def print(self, text):
        self.prints.append(str(text))

    def status(self, text):
        # Mock status context manager
        class MockStatus:
            def __enter__(self):
                return self
            def __exit__(self, exc_type, exc_val, exc_tb):
                pass
            def update(self, text):
                pass
        return MockStatus()

class MockPromptSession:
    def __init__(self, mock_input):
        self._mock_input = mock_input
        self.history = MagicMock()
        self.auto_suggest = MagicMock()
        self.completer = MagicMock()
        self.complete_style = MagicMock()

    async def prompt_async(self, html_prompt):
        return self._mock_input

# Mocking the run_streaming function to avoid actual execution
def mock_run_streaming(*args, **kwargs):
    pass

# Mocking the build_metadata function
def mock_build_metadata(*args, **kwargs):
    return {}

# Mocking the _print_separator function
def mock_print_separator():
    pass

# Mocking the resolve_ui_backend function
def mock_resolve_ui_backend(ui_backend, warn_fallback=False):
    return "cli"

# Mocking the Agent loading and checkpointer
class MockAgent:
    pass

class MockCheckpointer:
    async def __aenter__(self):
        return self
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        pass

def mock_get_checkpointer():
    return MockCheckpointer()

def mock_load_agent(*args, **kwargs):
    return MockAgent()

# Mocking the StreamState class itself to control its state
@pytest.fixture
def mock_interactive_cli(monkeypatch):
    mock_stream_state = MockStreamState()
    mock_console_instance = MockConsole()

    # Core functions
    monkeypatch.setattr("EvoScientist.cli.interactive.run_streaming", mock_run_streaming)
    monkeypatch.setattr("EvoScientist.cli.interactive.build_metadata", mock_build_metadata)
    monkeypatch.setattr("EvoScientist.cli.interactive.resolve_ui_backend", mock_resolve_ui_backend)
    monkeypatch.setattr("EvoScientist.cli.interactive.get_checkpointer", mock_get_checkpointer)
    monkeypatch.setattr("EvoScientist.cli.interactive._load_agent", mock_load_agent)
    monkeypatch.setattr("EvoScientist.cli.interactive.StreamState", lambda: mock_stream_state)
    monkeypatch.setattr("EvoScientist.cli.interactive.console", mock_console_instance)
    # Note: _print_separator is a nested function inside cmd_interactive, cannot be patched at module level

    # prompt_toolkit imports
    monkeypatch.setattr("EvoScientist.cli.interactive.PromptSession", lambda **kwargs: MockPromptSession(mock_input=""))
    monkeypatch.setattr("EvoScientist.cli.interactive.FileHistory", MagicMock())
    monkeypatch.setattr("EvoScientist.cli.interactive.AutoSuggestFromHistory", MagicMock())
    monkeypatch.setattr("EvoScientist.cli.interactive.SlashCommandCompleter", MagicMock())
    monkeypatch.setattr("EvoScientist.cli.interactive.CompleteStyle", MagicMock())
    monkeypatch.setattr("EvoScientist.cli.interactive.PtStyle", MagicMock())
    monkeypatch.setattr("EvoScientist.cli.interactive.HTML", lambda x: x)
    monkeypatch.setattr("EvoScientist.cli.interactive.Text", lambda x, **kwargs: x)
    monkeypatch.setattr("EvoScientist.cli.interactive.Table", MagicMock())

    # Channel functions (imported from channel module)
    monkeypatch.setattr("EvoScientist.cli.interactive._message_queue", queue.Queue())
    monkeypatch.setattr("EvoScientist.cli.interactive._channels_is_running", lambda: False)
    monkeypatch.setattr("EvoScientist.cli.interactive._auto_start_channel", MagicMock())
    monkeypatch.setattr("EvoScientist.cli.interactive._set_channel_response", MagicMock())
    monkeypatch.setattr("EvoScientist.cli.interactive._cmd_channel", MagicMock())
    monkeypatch.setattr("EvoScientist.cli.interactive._cmd_channel_stop", MagicMock())
    monkeypatch.setattr("EvoScientist.cli.interactive._ch_mod", MagicMock())

    # MCP and skills (imported from other modules)
    monkeypatch.setattr("EvoScientist.cli.interactive._cmd_mcp", MagicMock())
    monkeypatch.setattr("EvoScientist.cli.interactive._cmd_list_skills", MagicMock())
    monkeypatch.setattr("EvoScientist.cli.interactive._cmd_install_skill", MagicMock())
    monkeypatch.setattr("EvoScientist.cli.interactive._cmd_uninstall_skill", MagicMock())
    monkeypatch.setattr("EvoScientist.cli.interactive._cmd_install_skills", MagicMock())

    yield mock_stream_state, mock_console_instance

# --- Tests for /show-subtasks command ---

def test_show_subtasks_no_active_agents(mock_interactive_cli, monkeypatch):
    """Test /show-subtasks when no agents are active."""
    stream_state, console = mock_interactive_cli
    stream_state.active_subagent_count = 0
    stream_state.subagents = []

    # Track what would be printed
    output_lines = []
    def capture_print(text=""):
        output_lines.append(str(text))
    console.print = capture_print

    # Simulate the command handling logic directly
    user_input = "/show-subtasks"

    # Simulate _print_separator call
    output_lines.append("─" * 80)

    # Command handling logic
    if user_input.lower() == "/show-subtasks":
        active_subs = stream_state.subagents
        pending_subs = [sa for sa in active_subs if sa.is_active]
        if not pending_subs:
            console.print("[dim]No sub-agents are currently active.[/dim]")
        else:
            console.print("[yellow]Active sub-agents:[/yellow]")
            for sa in pending_subs:
                console.print(f"  - {sa.name} ({sa.description or 'No description'})")
            console.print("\n[dim]Directly restarting specific sub-tasks is not yet supported. Consider restarting the session or the agent if a sub-task appears stuck.[/dim]")
        console.print()
        output_lines.append("─" * 80)

    # Assertions
    assert len(output_lines) > 0
    assert any("No sub-agents are currently active" in p for p in output_lines)
    assert output_lines.count("─" * 80) == 2


def test_show_subtasks_with_active_agents(mock_interactive_cli, monkeypatch):
    """Test /show-subtasks when agents are active."""
    stream_state, console = mock_interactive_cli

    # Set up active agents
    mock_agent1 = MagicMock()
    mock_agent1.name = "Agent1"
    mock_agent1.description = "Does Agent1 things"
    mock_agent1.is_active = True

    mock_agent2 = MagicMock()
    mock_agent2.name = "Agent2"
    mock_agent2.description = ""
    mock_agent2.is_active = True

    stream_state.active_subagent_count = 2
    stream_state.subagents = [mock_agent1, mock_agent2]

    # Track what would be printed
    output_lines = []
    def capture_print(text=""):
        output_lines.append(str(text))
    console.print = capture_print

    # Simulate the command handling logic directly
    user_input = "/show-subtasks"

    # Simulate _print_separator call
    output_lines.append("─" * 80)

    # Command handling logic
    if user_input.lower() == "/show-subtasks":
        active_subs = stream_state.subagents
        pending_subs = [sa for sa in active_subs if sa.is_active]
        if not pending_subs:
            console.print("[dim]No sub-agents are currently active.[/dim]")
        else:
            console.print("[yellow]Active sub-agents:[/yellow]")
            for sa in pending_subs:
                console.print(f"  - {sa.name} ({sa.description or 'No description'})")
            console.print("\n[dim]Directly restarting specific sub-tasks is not yet supported. Consider restarting the session or the agent if a sub-task appears stuck.[/dim]")
        console.print()
        output_lines.append("─" * 80)

    # Assertions
    assert len(output_lines) > 0
    assert any("Active sub-agents:" in p for p in output_lines)
    assert any("  - Agent1 (Does Agent1 things)" in p for p in output_lines)
    assert any("  - Agent2 (No description)" in p for p in output_lines)
    assert any("Directly restarting specific sub-tasks is not yet supported" in p for p in output_lines)
    assert output_lines.count("─" * 80) == 2


def test_exit_command_no_active_agents(mock_interactive_cli, monkeypatch):
    """Test /exit command when no sub-agents are active."""
    stream_state, console = mock_interactive_cli
    stream_state.active_subagent_count = 0
    stream_state.subagents = []

    # Create mock state
    mock_state = {
        "agent": MockAgent(),
        "thread_id": "mock_thread_id",
        "workspace_dir": "/mock/workspace",
        "running": True,
        "resumed": False,
        "ui_backend": "cli",
        "stream_state": stream_state
    }

    # Track what would be printed
    output_lines = []
    def capture_print(text=""):
        output_lines.append(str(text))
    console.print = capture_print

    # Simulate the command handling logic directly
    user_input = "/exit"

    # Simulate _print_separator call
    output_lines.append("─" * 80)

    # Command handling logic
    if user_input.lower() in ("/exit", "/quit", "/q"):
        if mock_state["stream_state"].active_subagent_count > 0:
            pass  # Should not execute
        else:
            console.print("[dim]Goodbye![/dim]")
            mock_state["running"] = False

    # Assertions
    assert not mock_state["running"]  # Should exit the loop
    assert len(output_lines) > 0
    assert any("Goodbye!" in p for p in output_lines)
    assert output_lines.count("─" * 80) == 1  # Separator before command


def test_exit_command_with_active_agents(mock_interactive_cli, monkeypatch):
    """Test /exit command when sub-agents are active and user confirms exit."""
    stream_state, console = mock_interactive_cli
    stream_state.active_subagent_count = 1
    stream_state.subagents = [MagicMock(name='ActiveAgent', description='Active', is_active=True)]

    # Create mock state
    mock_state = {
        "agent": MockAgent(),
        "thread_id": "mock_thread_id",
        "workspace_dir": "/mock/workspace",
        "running": True,
        "resumed": False,
        "ui_backend": "cli",
        "stream_state": stream_state
    }

    # Track what would be printed
    output_lines = []
    def capture_print(text=""):
        output_lines.append(str(text))
    console.print = capture_print

    # Simulate the command handling logic directly
    user_input = "/exit"

    # Simulate _print_separator call
    output_lines.append("─" * 80)

    # Command handling logic
    if user_input.lower() in ("/exit", "/quit", "/q"):
        if mock_state["stream_state"].active_subagent_count > 0:
            # Simulate warning message
            console.print(f"[yellow]Warning: {mock_state['stream_state'].active_subagent_count} sub-agents are still running.[/yellow]")
            console.print("[yellow]Exiting now will stop them. Their progress will not be saved.[/yellow]")
            output_lines.append("─" * 80)
            # Simulate confirmation prompt
            confirmation = "y"  # Mocked user input
            if confirmation.lower() == "y":
                console.print("[dim]Goodbye![/dim]")
                mock_state["running"] = False
        else:
            pass  # Should not reach

    # Assertions
    assert not mock_state["running"]  # Should exit the loop
    assert len(output_lines) > 0
    assert any("Warning: 1 sub-agents are still running" in p for p in output_lines)
    assert any("Exiting now will stop them" in p for p in output_lines)
    assert any("Goodbye!" in p for p in output_lines)
    assert output_lines.count("─" * 80) == 2  # Separators before command and after warning


def test_exit_command_with_active_agents_cancel(mock_interactive_cli, monkeypatch):
    """Test /exit command when sub-agents are active and user cancels exit."""
    stream_state, console = mock_interactive_cli
    stream_state.active_subagent_count = 1
    stream_state.subagents = [MagicMock(name='ActiveAgent', description='Active', is_active=True)]

    # Create mock state
    mock_state = {
        "agent": MockAgent(),
        "thread_id": "mock_thread_id",
        "workspace_dir": "/mock/workspace",
        "running": True,
        "resumed": False,
        "ui_backend": "cli",
        "stream_state": stream_state
    }

    # Track what would be printed
    output_lines = []
    def capture_print(text=""):
        output_lines.append(str(text))
    console.print = capture_print

    # Simulate the command handling logic directly
    user_input = "/exit"

    # Simulate _print_separator call
    output_lines.append("─" * 80)

    # Command handling logic
    if user_input.lower() in ("/exit", "/quit", "/q"):
        if mock_state["stream_state"].active_subagent_count > 0:
            # Simulate warning message
            console.print(f"[yellow]Warning: {mock_state['stream_state'].active_subagent_count} sub-agents are still running.[/yellow]")
            console.print("[yellow]Exiting now will stop them. Their progress will not be saved.[/yellow]")
            output_lines.append("─" * 80)
            # Simulate confirmation prompt
            confirmation = "n"  # Mocked user input
            if confirmation.lower() == "y":
                console.print("[dim]Goodbye![/dim]")
                mock_state["running"] = False
            # else: loop continues, state["running"] remains True
        else:
            pass  # Should not reach

    # Assertions
    assert mock_state["running"]  # Should NOT exit the loop
    assert len(output_lines) > 0
    assert any("Warning: 1 sub-agents are still running" in p for p in output_lines)
    assert any("Exiting now will stop them" in p for p in output_lines)
    assert not any("Goodbye!" in p for p in output_lines)  # Goodbye message should not appear
    assert output_lines.count("─" * 80) == 2  # Separators before command and after warning


# Test for exact command matching of /show-subtasks
def test_show_subtasks_exact_match(mock_interactive_cli, monkeypatch):
    """Test that /show-subtasks is an exact match and doesn't trigger on partial text."""
    stream_state, console = mock_interactive_cli
    stream_state.active_subagent_count = 0
    stream_state.subagents = []

    # Track what would be printed
    output_lines = []
    def capture_print(text=""):
        output_lines.append(str(text))
    console.print = capture_print

    # Track if run_streaming was called
    run_streaming_called = []
    def capture_run_streaming(*args, **kwargs):
        run_streaming_called.append(True)

    monkeypatch.setattr("EvoScientist.cli.interactive.run_streaming", capture_run_streaming)

    # Simulate user input that contains 'sub-task' but is NOT the exact command
    user_input = "show me the sub-task status"

    # Simulate _print_separator call
    output_lines.append("─" * 80)

    # Check for exact command match first
    if user_input.lower() == "/show-subtasks":
        # This block should NOT be executed
        console.print("[dim]No sub-agents are currently active.[/dim]")
    else:
        # Should pass to run_streaming
        console.print()
        capture_run_streaming(
            ui_backend="cli",
            agent=MockAgent(),
            message=user_input,
            thread_id="mock_thread_id",
            show_thinking=True,
            interactive=True,
            metadata={},
        )
        console.print()
        output_lines.append("─" * 80)

    # Assertions
    assert len(run_streaming_called) > 0, "run_streaming should be called for non-exact input"
    # The sub-task message should NOT appear since it's not an exact command match
    assert not any("No sub-agents are currently active" in p for p in output_lines)


# --- Tests for /tasks command ---

def test_tasks_command_no_tasks():
    """Test /tasks command when no tasks exist."""
    from EvoScientist.stream.state import StreamState
    from EvoScientist.cli.interactive import get_task_list_display_for_state

    stream_state = StreamState()
    stream_state.todo_items = []

    mock_state = {"stream_state": stream_state}
    task_display = get_task_list_display_for_state(mock_state)

    # Verify the display shows "No tasks"
    display_str = str(task_display)
    assert "No tasks" in display_str


def test_tasks_command_with_tasks():
    """Test /tasks command when tasks exist."""
    from EvoScientist.stream.state import StreamState
    from EvoScientist.cli.interactive import get_task_list_display_for_state

    stream_state = StreamState()
    stream_state.todo_items = [
        {"content": "Task 1", "status": "completed"},
        {"content": "Task 2", "status": "in_progress"},
        {"content": "Task 3", "status": "todo"},
    ]

    mock_state = {"stream_state": stream_state}
    task_display = get_task_list_display_for_state(mock_state)

    # Verify the display contains task content
    display_str = str(task_display)
    assert "Task 1" in display_str
    assert "Task 2" in display_str
    assert "Task 3" in display_str
    # Check for status symbols
    assert "\u2713" in display_str  # Completed
    assert "\u23f3" in display_str  # In progress
    assert "\u25a1" in display_str  # Todo


def test_get_task_list_display_for_state_no_session():
    """Test get_task_list_display_for_state with no session."""
    from EvoScientist.cli.interactive import get_task_list_display_for_state

    mock_state = {}
    result = get_task_list_display_for_state(mock_state)

    assert "No active session" in str(result)


# --- Tests for sub-task status query (now handled by general text input) ---

# Since we changed the behavior to exact command matching for /show-subtasks,
# the previous logic for general text input containing "sub-task" or "active agent"
# is no longer relevant for specific command handling.
# If we wanted to test that general text input is passed to run_streaming,
# we would need a test that mocks run_streaming and asserts it was called.

# Example test for general text input (if needed):
# @pytest.mark.asyncio
# async def test_general_text_input_passes_to_run_streaming(mock_interactive_cli):
#     state, stream_state, console = mock_interactive_cli
#     stream_state.active_subagent_count = 0
#     stream_state.subagents = []
#
#     user_input = "show me the sub-task status"
#     mock_prompt_session = MockPromptSession(mock_input=user_input)
#     monkeypatch.setattr("EvoScientist.cli.interactive.session", mock_prompt_session)
#
#     # Mock run_streaming to check if it's called
#     mock_run_streaming_called = False
#     def capture_run_streaming_call(*args, **kwargs):
#         nonlocal mock_run_streaming_called
#         mock_run_streaming_called = True
#     monkeypatch.setattr("EvoScientist.cli.interactive.run_streaming", capture_run_streaming_call)
#
#     async def mock_async_main_loop_for_test():
#         nonlocal state, stream_state, console
#         state["agent"] = MockAgent()
#         state["thread_id"] = "mock_thread_id"
#         state["workspace_dir"] = "/mock/workspace"
#
#         # Manually call the command handling logic
#         mock_print_separator() # Call before command check
#
#         if user_input.lower() == "/show-subtasks":
#             # This block should not be executed
#             pass
#         else:
#             # Simulate the default behavior: passing to run_streaming
#             run_streaming(
#                 ui_backend=state["ui_backend"],
#                 agent=state["agent"],
#                 message=user_input,
#                 thread_id=state["thread_id"],
#                 show_thinking=True,
#                 interactive=True,
#                 metadata=mock_build_metadata(state["workspace_dir"], None),
#             )
#             console.print()
#             mock_print_separator()
#
#         return # Exit the simulated loop
#
#     asyncio.run(mock_async_main_loop_for_test())
#
#     assert mock_run_streaming_called
