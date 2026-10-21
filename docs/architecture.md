# High-Level Architecture

The system is composed of five layers: a CLI interface, an agent core, an MCP layer, a tool
layer, and an external integration layer. The agent core coordinates all activity. It never
calls Jira or the filesystem directly — every tool interaction passes through an MCP server.

```
+------------------+
|   User (CLI)     |
+--------+---------+
         |
         v
+--------+---------+
|  Agent Core      |
|  - Orchestrator  |
|  - AI Adapter    |
|  - Confirmation  |
|  - State Manager |
+--------+---------+
         |  (MCP over stdio)
         v
+----------------------------+
|   MCP Servers              |
|  - Jira MCP Server         |
|  - Files MCP Server        |
+----------------------------+
         |
         v
+----------------------------+
|   Tool Scripts             |
|  (Jira read/write, files)  |
+----------------------------+
         |
         v
+----------------------------+
|  Jira Cloud / File System  |
+----------------------------+
```

---

# Components and Responsibilities

## CLI Interface
The entry point for the user. Starts the required MCP server subprocesses, wires up
dependencies, and launches the agent loop. Accepts free-form text input, forwards it to the
Agent Orchestrator, and renders responses back to the terminal. Shuts down MCP servers cleanly
on exit or Ctrl+C.

## Agent Orchestrator
The central coordination component for the Jira agent. Receives user input, loads session
state, and delegates the turn loop to the AgentLoop with a confirmation-gated dispatch
callback. The Orchestrator's callback routes read calls directly to the Jira MCP client and
write calls through the Confirmation Handler before execution.

The Orchestrator passes its system prompt via the `system_prompt` parameter on every AI Adapter
call. It never injects a system message into the conversation history.

## AgentLoop
A shared component used by both agents. Owns the inner loop that runs on each user turn:

1. Sends conversation history, tool schemas, system prompt, and current input to the AI Adapter.
2. Renders any text content in the response to the CLI immediately.
3. If the response also contains tool calls, stores the assistant tool_use message in state,
   invokes the caller-provided `dispatch_tool` callback for each call, and bundles all results
   into state. Text and tool calls are not mutually exclusive — both can be present in the same
   response. Steps 2 and 3 are always applied independently to the same response object.
4. If the response contained tool calls, loops back to step 1 with updated history.
   If the response contained no tool calls, exits the loop.
5. Returns the final text response to the caller.

The `dispatch_tool` callback is the only thing that differs between agents: the Jira agent's
callback applies confirmation gating; the design agent's callback dispatches directly. The loop
logic itself is identical and lives in one place.

## AI Provider Adapter
An abstraction layer over the AI model API. Connects to an MCP server at session start to
discover available tool schemas, then passes them to the model on every turn. Accepts a
conversation history, a system prompt, and the current input. Returns the model's response,
which may contain text, tool calls, or both simultaneously. The Claude API is the concrete
implementation for the MVP. The adapter interface is defined independently of the provider so
that a future provider can be substituted by implementing the same interface.

## Confirmation Handler
Intercepts write tool calls proposed by the model before execution. When the model proposes
multiple tool calls in one turn, each call is handled independently:

- Approved calls are forwarded to the Jira MCP client for execution.
- Rejected calls produce a rejection result without executing.

After all calls in the turn are resolved, all results — both executed and rejected — are bundled
into a single response sent back to the model. This ensures the conversation history remains
valid regardless of the mix of approvals and rejections. Read tool calls bypass this handler
entirely.

## MCP Servers
Two stdio MCP servers expose the project's tools to the agents:

- **Jira MCP Server** (`tools/jira/server.py`): exposes all ten Jira tools — four read and
  six write. Write tools carry `is_write: true` metadata used by the Confirmation Handler.
  Used by the Jira agent (all ten tools) and the design agent task creator (`create_issue` only).

- **Files MCP Server** (`tools/files/server.py`): exposes `create_file` and `edit_file`.
  Used exclusively by the design agent's base Step. No confirmation required for file operations.

Each MCP server delegates all execution to the underlying tool scripts. It contains no Jira API
or filesystem logic itself.

## Jira Tool Scripts
A collection of discrete scripts, each responsible for one category of Jira interaction:

- **Read scripts**: List projects, list issues, search issues, get issue details. Non-destructive;
  executed without confirmation.
- **Write scripts**: Create issue, update issue fields, transition status, add comment, assign
  issue, link issues. Always routed through the Confirmation Handler.

Each script owns its own authentication logic, reads credentials from `credentials_path`
internally, and returns structured data. Credentials are never surfaced to the agent core or
the AI model.

## File Scripts
Two scripts used exclusively by the design agent: `create_file` and `edit_file`. They write
and modify the Markdown output documents produced by each pipeline step.

## State Manager
Manages in-session state only. Holds the full conversation history for the current session,
including tool call results, in memory. Allows the model to reference earlier actions within
the same session.

Cross-session context is not stored locally. Jira is the source of truth. At the start of each
session the agent queries Jira via the read scripts to retrieve current project and issue state.

## Config Manager
Reads user configuration from a local config file. Provides the Jira base URL, default project
key, and the path to credentials used by the tool scripts. Never exposes credentials to the
agent core or the AI model.

---

# Data Flow

## Jira Agent

```
User input
    |
    v
CLI Interface (Jira MCP server already running)
    |
    v
Agent Orchestrator
    |-- loads session state (State Manager)
    |-- constructs confirmation-gated dispatch_tool callback
    |
    v
AgentLoop (shared)
    |-- receives: history, tools, input, system_prompt, dispatch_tool callback
    |
    [inner loop — repeats until response has no tool calls]
    |
    |-- sends [history + tools + input + system_prompt] to AI Provider Adapter
    |   (tool schemas discovered from Jira MCP server at session start)
    |
    v
AI Provider Adapter (Claude API)
    |-- returns: text, tool calls, or both
    |
    v
AgentLoop
    |   [steps 1 and 2 both apply to the same response — not mutually exclusive]
    |
    |-- (1) if text in response: render to CLI immediately
    |
    |-- (2) if tool calls in response:
    |   |-- store assistant tool_use message in state (append_tool_calls)
    |   |
    |   |-- for each tool call in the turn, invoke dispatch_tool callback:
    |   |   +-- if read: forward to Jira MCP server, collect result
    |   |   +-- if write: route to Confirmation Handler
    |   |           |-- formats human-readable action summary
    |   |           |-- presents to user via CLI
    |   |           +-- if approved: execute via Jira MCP, collect result
    |   |           +-- if rejected: collect rejection result (not executed)
    |   |
    |   |-- bundle ALL results for this turn into state as tool_result messages
    |   |-- loop back to AI Provider with updated history
    |
    |-- (3) if no tool calls in response: exit inner loop, return final text to Orchestrator
    |
    v
Agent Orchestrator
    |-- waits for next user input
```

## Design Agent

```
CLI Interface
    |-- starts Files MCP server subprocess
    |-- Jira MCP server available for task creation
    |
    v
Pipeline — startup
    |
    +-- if no output files exist:
    |       start fresh (step 1 active)
    |
    +-- if some output files exist:
    |       show completed steps to user
    |       prompt: "Resume (continue from step N), or restart from an earlier step?"
    |       |
    |       +-- resume:
    |       |       mark steps 1..N-1 as skipped
    |       |       load their output files as accumulated context
    |       |       set active step = first incomplete step
    |       |
    |       +-- restart from step K:
    |               load steps 1..K-1 output files as accumulated context
    |               call provide_context on step K through last step
    |               set active step = step K
    |               (output files for steps K onward are overwritten when those steps complete)
    |
    v
Base Step (active step)
    |-- loads system prompt from prompt_file at init
    |
    [provide_context(docs) — called by Pipeline before step becomes active]
    |-- if docs non-empty:
    |       injects synthetic conversation turn into this step's history:
    |         user message:      "Previous steps produced the following documents:\n<docs>"
    |         assistant message: "I've reviewed the previous steps' output. I'm ready."
    |-- if docs empty (first step or fresh start): no-op
    |
    [user turn loop — step waits for user input]
    |
    User input
        |
        +-- if user types "done":
        |       step marks itself complete, exits user turn loop
        |       control returns to Pipeline
        |
        v
    AgentLoop (shared)
        |-- receives: history, file tools, user_input, system_prompt, direct dispatch_tool
        |
        [inner loop — repeats until response has no tool calls]
        |
        |-- sends [history + file tools + user_input + system_prompt] to AI Provider Adapter
        |
        v
    AI Provider Adapter (Claude API)
        |-- returns: text, tool calls, or both
        |
        v
    AgentLoop
        |   [steps 1 and 2 both apply to the same response — not mutually exclusive]
        |
        |-- (1) if text in response: render to CLI immediately
        |
        |-- (2) if tool calls in response:
        |   |-- store assistant tool_use message in state (append_tool_calls)
        |   |-- for each tool call, invoke dispatch_tool callback:
        |   |       forward to Files MCP server (no confirmation)
        |   |           |
        |   |           v
        |   |       Files MCP Server --> File Script --> writes/edits .md file
        |   |
        |   |-- bundle ALL results into state as tool_result messages
        |   |-- loop back to AI Provider with updated history
        |
        |-- (3) if no tool calls in response: exit inner loop, return final text to Base Step
        |
        v
    Base Step
        |-- wait for next user input or "done"

    [step completes when user types "done"]
    |
    v
Pipeline
    |-- reads completed step's output file
    |-- appends content to accumulated context list
    |-- calls next_step.provide_context(accumulated_context)
    |-- advances active step pointer
    |
    [repeats until all seven steps complete]
    |
    v
Task Creator
    |-- parses docs/tasks.md
    |-- presents all tasks to user for bulk confirmation
    |-- for each approved task: calls create_issue via Jira MCP server
```

---

# Future Considerations

**Config-driven pipeline.** Because each design agent step is fully described by two file paths
(`prompt_file`, `output_file`), the pipeline could eventually be assembled from a YAML config
listing those paths in order. Adding or reordering steps would require only a config edit, not
a code change. The MCP server model supports this — tool schemas are discovered at runtime, not
hardcoded.

**Multi-user support.** The Config Manager and tool scripts currently assume a single set of
credentials. Supporting multiple users would require per-user config profiles and a session
identity model.

**Additional AI providers.** The AI Provider Adapter interface is designed for substitution.
Connecting a second provider requires only a new concrete implementation; the orchestrator does
not change.

**Event-driven invocation.** The current design is request-response. Adding event triggers
(e.g., a CI pipeline result, a Git push) would require an event listener component that feeds
into the Agent Orchestrator, leaving the core loop unchanged.

**Expanded tool coverage.** New Jira capabilities are added as new scripts registered in the
Jira MCP server without changes to the agent core. New agent types can connect to either MCP
server or introduce their own.
