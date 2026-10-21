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
The central coordination component. Receives user input, loads session state, invokes the AI
Adapter with the current context and available tools, receives proposed tool calls from the
model, routes write calls through the Confirmation Handler, and executes approved calls via the
MCP client. Updates state after each turn.

## AI Provider Adapter
An abstraction layer over the AI model API. Connects to an MCP server at session start to
discover available tool schemas, then passes them to the model on every turn. Accepts a
conversation history and a user message. Returns the model's response, including any proposed
tool calls. The Claude API is the concrete implementation for the MVP. The adapter interface is
defined independently of the provider so that a future provider can be substituted by
implementing the same interface.

## Confirmation Handler
Intercepts all write tool calls proposed by the model before execution. Formats each proposed
action as a human-readable description and presents it to the user. Waits for explicit approval
or rejection. Approved calls are forwarded to the MCP client for execution. Rejected calls are
reported back to the model as user feedback. Read tool calls bypass this handler entirely.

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
    |-- sends [history + tools + input] to AI Provider Adapter
    |   (tool schemas discovered from Jira MCP server at session start)
    |
    v
AI Provider Adapter (Claude API)
    |-- returns: text response or proposed tool calls
    |
    v
Agent Orchestrator
    |
    +-- if text response: render to CLI, wait for next input
    |
    +-- if tool call (read): forward to Jira MCP server via MCP client
    |       |
    |       v
    |   Jira MCP Server --> Jira Script --> Jira Cloud --> returns result
    |       |
    |       v
    |   result appended to conversation history
    |
    +-- if tool call (write): route to Confirmation Handler
            |
            v
        Confirmation Handler
            |-- formats human-readable action summary
            |-- presents to user via CLI
            |
            +-- if approved: forward to Jira MCP server via MCP client
            |       |
            |       v
            |   Jira MCP Server --> Jira Script --> Jira Cloud --> returns result
            |       |
            |       v
            |   result appended to history, State Manager updated
            |
            +-- if rejected: rejection recorded in history,
                             model informed, loop continues
```

## Design Agent

```
CLI Interface
    |-- starts Files MCP server subprocess
    |-- Jira MCP server available for task creation
    |
    v
Pipeline
    |-- activates first step (StartStep)
    |
    v
Base Step (active step)
    |-- loads system prompt from prompt file
    |-- sends [history + file tools + input] to AI Provider Adapter
    |   (tool schemas: create_file, edit_file from Files MCP server)
    |
    v
AI Provider Adapter (Claude API)
    |-- returns: text response or file tool call
    |
    v
Base Step
    +-- if text response: render to CLI, wait for next input
    +-- if tool call: forward to Files MCP server (no confirmation)
            |
            v
        Files MCP Server --> File Script --> writes/edits .md file
            |
            v
        result appended to step history

    [step marks itself complete]
    |
    v
Pipeline
    |-- reads completed step's output file
    |-- appends content to accumulated context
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
