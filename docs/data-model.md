# Data Model

The MVP data model covers two concerns: user configuration and runtime session state. There is no database and no local persistence beyond config. Configuration is stored in a local file. Session state is held in memory. Jira is the source of truth for all cross-session context — the agent queries Jira at the start of each session rather than maintaining a local cache.

---

## Config

Stores user-specific settings loaded at agent startup. One instance per user.

| Field | Type | Required | Description |
|---|---|---|---|
| jira_base_url | string | Yes | Base URL of the Jira Cloud instance |
| default_project_key | string | No | Project key used when the user does not specify one |
| credentials_path | string | Yes | Path to the credentials file read by tool scripts. The agent knows the path but has no tool to read the file. Scripts consume credentials internally and must never include them in return output. |
| ai_provider | string | Yes | Identifier for the AI provider (e.g., `claude`) |
| ai_model | string | Yes | Model identifier passed to the AI provider |

**Relationships:** Referenced by the Agent Orchestrator and Config Manager at startup. Passed to tool scripts as a path argument only.

**Example:**
```
jira_base_url:       https://myorg.atlassian.net
default_project_key: PROJ
credentials_path:    ~/.jira-agent/credentials
ai_provider:         claude
ai_model:            claude-sonnet-4-6
```

---

## Message

A single entry in the conversation history. The full history is passed to the AI model on every turn. This is the **internal format** — provider-agnostic. Each AI provider is responsible for converting this format to its own API's wire format.

| Field | Type | Required | Description |
|---|---|---|---|
| message_id | string | Yes | Unique identifier for this message |
| role | enum | Yes | One of: `user`, `assistant`, `tool_result` |
| content | string | No | Text content. Required on `user` messages and text-only `assistant` messages. Null on `assistant` messages that carry `tool_calls`. |
| tool_calls | list[ToolCall] | No | Present on `assistant` messages where the model proposed tool calls. Mutually exclusive with `content`. |
| tool_call_id | string | No | Present on `tool_result` messages; references the originating ToolCall |
| timestamp | datetime | Yes | When this message was created |

**Constraint:** An `assistant` message must have at least one of `content` or `tool_calls`. Both can be present when the model returns text alongside tool calls in the same response (mixed response). Neither being present is invalid.

**Relationships:** Many Messages belong to one Session. An `assistant` Message with `tool_calls` produces one or more ToolCall records. A `tool_result` Message references one ToolCall via `tool_call_id`.

**Provider format conversion:** Each AI provider implements a `_format_messages` method that converts this internal list to its own API format. For example, Anthropic maps `assistant` tool_calls to a content block of type `tool_use`, and `tool_result` to a `user` message with a `tool_result` content block. OpenAI maps them differently. Neither format leaks into the internal representation.

**Multi-tool bundling:** When the model proposes multiple tool calls in one turn, the internal history stores one `assistant` message with multiple entries in `tool_calls`, followed by one `tool_result` message per call. When `_format_messages` converts to Anthropic wire format, all consecutive `tool_result` messages that follow a single `assistant` tool_use message must be bundled into one `user` message containing multiple `tool_result` content blocks. Sending them as separate `user` messages is invalid — the Anthropic API rejects consecutive messages with the same role.

**Examples:**

Text turn:
```
message_id:   msg-001
role:         user
content:      Create a ticket for the login bug and assign it to me
tool_calls:   (none)
tool_call_id: (none)
timestamp:    2026-10-20T10:15:00Z
```

Assistant proposing a tool call (with accompanying text — mixed response):
```
message_id:   msg-002
role:         assistant
content:      "I'll create that ticket now."
tool_calls:   [ tc-042 ]
tool_call_id: (none)
timestamp:    2026-10-20T10:15:01Z
```

Tool result:
```
message_id:   msg-003
role:         tool_result
content:      { "issue_key": "PROJ-201", "url": "https://..." }
tool_calls:   (none)
tool_call_id: tc-042
timestamp:    2026-10-20T10:15:03Z
```

---

## ToolCall

Represents a Jira action proposed by the model, before and after user confirmation.

| Field | Type | Required | Description |
|---|---|---|---|
| tool_call_id | string | Yes | Unique identifier, assigned by the AI model |
| tool_name | string | Yes | Name of the tool script to invoke |
| arguments | map | Yes | Key-value pairs passed to the tool script |
| is_write | boolean | Yes | True if this call modifies Jira; false if read-only |
| status | enum | Yes | One of: `pending`, `approved`, `rejected`, `executed`, `failed` |

**Relationships:** One ToolCall produces one ToolResult upon execution. Write ToolCalls pass through the Confirmation Handler before execution.

**Example:**
```
tool_call_id: tc-042
tool_name:    create_issue
arguments:    { project_key: "PROJ", summary: "Fix login bug", assignee: "navotyaari" }
is_write:     true
status:       approved
```

---

## ToolResult

The structured output returned by a tool script after execution. Scripts must never include credential values in this payload, including in error messages.

| Field | Type | Required | Description |
|---|---|---|---|
| tool_call_id | string | Yes | References the originating ToolCall |
| tool_name | string | Yes | Name of the tool script that was invoked |
| success | boolean | Yes | Whether the script completed without error |
| data | map | No | Structured response payload from the script (e.g., created issue key) |
| error_message | string | No | Present only when `success` is false. Must be sanitized — no credential values. |

**Relationships:** One ToolResult belongs to one ToolCall. The result is appended to the conversation history as a `tool_result` Message.

**Example:**
```
tool_call_id:  tc-042
tool_name:     create_issue
success:       true
data:          { issue_key: "PROJ-201", url: "https://myorg.atlassian.net/browse/PROJ-201" }
error_message: (none)
```

---

## IssueRef

A lightweight reference to a Jira issue. Used in both in-session context and cross-session persistence. Not a full issue representation — only the fields the agent needs to reason about.

| Field | Type | Required | Description |
|---|---|---|---|
| issue_key | string | Yes | Jira issue identifier (e.g., `PROJ-201`) |
| summary | string | Yes | Issue title |
| status | string | Yes | Current status (e.g., `To Do`, `In Progress`, `Done`) |
| assignee | string | No | Display name or account ID of the assignee |

**Relationships:** Many IssueRefs belong to a ProjectContext (discovered issues). IssueRefs are also held in memory within a Session to allow the model to reference tickets created or modified earlier in the same session.

**Example:**
```
issue_key: PROJ-201
summary:   Fix login bug
status:    To Do
assignee:  Navot Yaari
```

---

## ProjectContext

Represents the Jira project context discovered at session start. Held in memory for the duration of the session.

| Field | Type | Required | Description |
|---|---|---|---|
| project_key | string | Yes | Jira project key |
| project_name | string | Yes | Human-readable project name |
| open_issues | list of IssueRef | Yes | Issues retrieved at session start, used for context resolution |
| fetched_at | datetime | Yes | When this context was last retrieved from Jira |

**Relationships:** One ProjectContext belongs to one Session. Contains many IssueRefs.

**Example:**
```
project_key:  PROJ
project_name: Login Refactor
open_issues:  [ { PROJ-198, "Auth token expiry bug", In Progress, Navot Yaari }, ... ]
fetched_at:   2026-10-20T10:14:55Z
```

---

## Session

The in-memory state for one agent run. Created at startup, discarded after the session ends (summary is persisted as a SessionRecord).

| Field | Type | Required | Description |
|---|---|---|---|
| session_id | string | Yes | Unique identifier for this session |
| started_at | datetime | Yes | Session start time |
| messages | list of Message | Yes | Full conversation history for this session |
| project_context | ProjectContext | No | Cached Jira context for the active project |

**Relationships:** One Session contains many Messages and one ProjectContext. Session state is discarded when the session ends. No local record is written — Jira holds the authoritative state.

**Example:**
```
session_id:      sess-2026-10-20-001
started_at:      2026-10-20T10:14:50Z
messages:        [ msg-001, msg-002, ... ]
project_context: { PROJ, Login Refactor, [...] }
```

