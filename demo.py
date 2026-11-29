#!/usr/bin/env python3
"""
Jira Agent demo.

Exercises the real agent orchestration, tool dispatch, and confirmation logic
against scripted mock responses. The LLM and Jira API are both replaced with
fakes; no credentials or network access are required.

Usage:
    python demo.py              # run the demo
    python demo.py --cast FILE  # run and save an asciinema v2 cast file

The cast file can be played back with `asciinema play FILE` or uploaded to
asciinema.org for sharing.
"""

import argparse
import json
import sys
import time
from unittest.mock import MagicMock, patch

from config.manager import Config
from core.state import StateManager
from agents.jira.confirmation import confirm
from tools.jira.registry import Registry
from ai.claude import ClaudeAdapter
from agents.jira.orchestrator import Orchestrator


# ---------------------------------------------------------------------------
# Fake configuration — no real credentials needed
# ---------------------------------------------------------------------------

_CREDENTIALS = {
    "jira_url": "https://acme.atlassian.net",
    "username": "demo@acme.com",
    "api_token": "demo-api-token",
}

_CONFIG = Config(
    credentials_path="~/.jira-agent/credentials",
    ai_provider="claude",
    ai_model="claude-sonnet-4-6",
    default_project_key="ACME",
)

_SYSTEM_PROMPT = (
    "You are a Jira assistant. Use the available tools to help the user manage "
    "their Jira projects. Never invent issue keys or project names."
)


# ---------------------------------------------------------------------------
# Scripted Anthropic SDK responses
# ---------------------------------------------------------------------------

def _sdk_tool_call(call_id: str, name: str, args: dict) -> MagicMock:
    block = MagicMock()
    block.type = "tool_use"
    block.id = call_id
    block.name = name
    block.input = args
    r = MagicMock()
    r.content = [block]
    return r


def _sdk_text(text: str) -> MagicMock:
    block = MagicMock()
    block.type = "text"
    block.text = text
    r = MagicMock()
    r.content = [block]
    return r


_LLM_RESPONSES = [
    # Turn 1 — agent fetches open issues then summarises them
    _sdk_tool_call("tc-001", "list_issues", {"project_key": "ACME"}),
    _sdk_text(
        "Here are the open issues in ACME:\n"
        "  ACME-42  [In Progress]  Fix session expiry not clearing auth tokens\n"
        "  ACME-39  [To Do]        Add rate limiting to login endpoint\n"
        "  ACME-35  [In Progress]  Profile page fails to load with large avatar"
    ),
    # Turn 2 — agent proposes create_issue, then confirms after the user approves
    _sdk_tool_call("tc-002", "create_issue", {
        "project_key": "ACME",
        "summary": "Login timeout does not redirect to sign-in page",
    }),
    _sdk_text(
        "Done. Created ACME-43: "
        "'Login timeout does not redirect to sign-in page'."
    ),
]


# ---------------------------------------------------------------------------
# Scripted Jira API responses
# ---------------------------------------------------------------------------

def _jira_issue(key: str, summary: str, status: str) -> MagicMock:
    m = MagicMock()
    m.key = key
    m.fields.summary = summary
    m.fields.status.name = status
    m.fields.assignee = None
    return m


_OPEN_ISSUES = [
    _jira_issue("ACME-42", "Fix session expiry not clearing auth tokens", "In Progress"),
    _jira_issue("ACME-39", "Add rate limiting to login endpoint", "To Do"),
    _jira_issue("ACME-35", "Profile page fails to load with large avatar", "In Progress"),
]

_NEW_ISSUE = MagicMock()
_NEW_ISSUE.key = "ACME-43"


# ---------------------------------------------------------------------------
# Recording — captures stdout with timestamps into an asciinema v2 cast file
# ---------------------------------------------------------------------------

class _Recorder:
    def __init__(self, path: str, width: int = 90, height: int = 28) -> None:
        self._path = path
        self._t0 = time.monotonic()
        self._events: list = []
        self._header = {
            "version": 2,
            "width": width,
            "height": height,
            "timestamp": int(time.time()),
            "title": "Jira Agent Demo",
        }

    def capture(self, text: str) -> None:
        elapsed = round(time.monotonic() - self._t0, 6)
        self._events.append([elapsed, "o", text])

    def save(self) -> None:
        with open(self._path, "w", newline="\n") as f:
            f.write(json.dumps(self._header) + "\n")
            for event in self._events:
                f.write(json.dumps(event) + "\n")
        print(f"\nCast saved → {self._path}", file=sys.stderr)


class _RecordingWriter:
    """Wraps sys.stdout to tee every write to a Recorder."""

    def __init__(self, real, recorder: _Recorder) -> None:
        self._real = real
        self._recorder = recorder

    def write(self, text: str) -> int:
        result = self._real.write(text)
        if text:
            self._recorder.capture(text)
        return result

    def flush(self) -> None:
        self._real.flush()

    def isatty(self) -> bool:
        return hasattr(self._real, "isatty") and self._real.isatty()


# ---------------------------------------------------------------------------
# Output helpers
# ---------------------------------------------------------------------------

def _write(s: str) -> None:
    sys.stdout.write(s)
    sys.stdout.flush()


def _typewrite(s: str, delay: float = 0.045) -> None:
    for ch in s:
        _write(ch)
        time.sleep(delay)
    _write("\n")


def _pause(s: float) -> None:
    time.sleep(s)


# ---------------------------------------------------------------------------
# Confirmation mock — displays the prompt then auto-types the answer
# ---------------------------------------------------------------------------

def _auto_confirm(prompt: str = "") -> str:
    _write(prompt)
    _pause(0.7)
    _typewrite("y", delay=0.12)
    return "y"


# ---------------------------------------------------------------------------
# Demo
# ---------------------------------------------------------------------------

def _turn(orchestrator: Orchestrator, user_text: str) -> None:
    _write("\n> ")
    _typewrite(user_text)
    _pause(0.35)
    orchestrator.run_turn(user_text)


def main() -> None:
    parser = argparse.ArgumentParser(description="Jira Agent demo")
    parser.add_argument("--cast", metavar="FILE", help="save an asciinema v2 cast file")
    args = parser.parse_args()

    recorder: _Recorder | None = None
    if args.cast:
        recorder = _Recorder(args.cast)
        sys.stdout = _RecordingWriter(sys.__stdout__, recorder)

    try:
        _write("\n")
        _write("  Jira Agent -- demo\n")
        _write("  mocked LLM and Jira API - no credentials required\n")
        _write("  " + "-" * 50 + "\n")
        _pause(0.9)

        with (
            patch("tools.jira.registry.load_credentials", return_value=_CREDENTIALS),
            patch("tools.jira.registry.JIRA"),
            patch("tools.jira.read.list_issues.load_credentials", return_value=_CREDENTIALS),
            patch("tools.jira.read.list_issues.JIRA") as mock_list_jira,
            patch("tools.jira.write.create_issue.load_credentials", return_value=_CREDENTIALS),
            patch("tools.jira.write.create_issue.JIRA") as mock_create_jira,
            patch("ai.claude.anthropic.Anthropic") as mock_anthropic,
            patch("builtins.input", new=_auto_confirm),
        ):
            mock_anthropic.return_value.messages.create.side_effect = _LLM_RESPONSES
            mock_list_jira.return_value.search_issues.return_value = _OPEN_ISSUES
            mock_create_jira.return_value.create_issue.return_value = _NEW_ISSUE

            state = StateManager()
            registry = Registry("~/.jira-agent/credentials")
            adapter = ClaudeAdapter(_CONFIG, system_prompt=_SYSTEM_PROMPT)
            # The demo uses Registry directly (no MCP subprocess), matching the
            # integration-test approach. The same Orchestrator and AgentLoop
            # code paths execute in both cases.
            orchestrator = Orchestrator(adapter, registry, state, confirm)

            _turn(orchestrator, "What are the open issues in ACME?")
            _pause(0.5)
            _turn(orchestrator, "Create a ticket: login timeout does not redirect to sign-in page")

        _write("\n")

    finally:
        if recorder:
            sys.stdout = sys.__stdout__
            recorder.save()


if __name__ == "__main__":
    main()
