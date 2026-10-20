# High-Level Architecture

The system is composed of four layers: a CLI interface, an agent core, a tool layer, and an external integration layer. The agent core coordinates all activity. It never calls Jira directly — every interaction with Jira passes through the tool layer.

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
         |
         v
+--------+---------+
|   Tool Layer     |
|  (Jira Scripts)  |
+--------+---------+
         |
         v
+--------+---------+
|   Jira Cloud     |
+------------------+
```

---

# Components and Responsibilities

## CLI Interface
The entry point for the user. Accepts free-form text input, forwards it to the Agent Orchestrator, and renders responses back to the terminal. Manages the interactive session loop (start, continue, exit).

## Agent Orchestrator
The central coordination component. Receives user input, loads session state, invokes the AI Adapter with the current context and available tools, receives proposed tool calls from the model, routes them through the Confirmation Handler, executes approved calls via the Tool Registry, and updates state after each turn.

## AI Provider Adapter
An abstraction layer over the AI model API. Accepts a conversation history, a tool schema list, and a user message. Returns the model's response, including any proposed tool calls. The Claude API is the concrete implementation for the MVP. The adapter interface is defined independently of the provider so that a future provider can be substituted by implementing the same interface.

## Confirmation Handler
Intercepts all tool calls proposed by the model before execution. Formats each proposed action as a human-readable description and presents it to the user. Waits for explicit approval or rejection. Approved calls are passed to the Tool Registry. Rejected calls are reported back to the model as user feedback.

## Tool Registry
Maintains the catalog of available tool scripts. Maps tool names to their corresponding scripts. Provides the tool schema definitions used to inform the AI model of what actions are available. Executes tool calls by invoking the corresponding script with the provided arguments and returning the result.

## Jira Tool Scripts
A collection of discrete scripts, each responsible for one category of Jira interaction. Scripts are divided into two types:

- **Read scripts**: List projects, list issues in a project, search issues by keyword or filter, get issue details. These are called without confirmation as they are non-destructive.
- **Write scripts**: Create issue, update issue fields, transition status, add comment, assign issue, link issues. These always go through the Confirmation Handler.

Each script owns its own authentication logic (API token from config) and returns structured data to the Tool Registry. The agent core has no knowledge of credentials.

## State Manager
Manages in-session state only. Holds the full conversation history for the current session, including tool call results, in memory. Allows the model to reference earlier actions within the same session.

Cross-session context is not stored locally. Jira is the source of truth. At the start of each session the agent queries Jira via the read scripts to retrieve current project and issue state.

## Config Manager
Reads user configuration from a local config file. Provides the Jira base URL, default project key, and the path to credentials used by the tool scripts. Never exposes credentials to the agent core or the AI model.

---

# Data Flow

```
User input
    |
    v
CLI Interface
    |
    v
Agent Orchestrator
    |-- loads session state (State Manager)
    |-- sends [history + tools + input] to AI Provider Adapter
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
    +-- if tool call (read): execute directly via Tool Registry
    |       |
    |       v
    |   Tool Script --> Jira Cloud --> returns result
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
            +-- if approved: Tool Registry executes script
            |       |
            |       v
            |   Tool Script --> Jira Cloud --> returns result
            |       |
            |       v
            |   result appended to history, State Manager updated
            |
            +-- if rejected: rejection recorded in history,
                             model informed, loop continues
```

---

# Future Considerations

**Multi-user support.** The Config Manager and tool scripts currently assume a single set of credentials. Supporting multiple users would require per-user config profiles and a session identity model.

**Additional AI providers.** The AI Provider Adapter interface is designed for substitution. Connecting a second provider (e.g., OpenAI) requires only a new concrete implementation of the adapter; the orchestrator does not change.

**Event-driven invocation.** The current design is request-response. Adding event triggers (e.g., a CI pipeline result, a Git push) would require an event listener component that feeds into the Agent Orchestrator, leaving the core loop unchanged.

**Expanded tool coverage.** The tool script model scales naturally. New Jira capabilities (sprint management, work logging, reporting) are added as new scripts registered in the Tool Registry without changes to the agent core.

**Read call confirmation.** Currently read calls bypass confirmation as non-destructive. If the agent is extended to work with sensitive projects, a configurable policy for read confirmation could be added to the Confirmation Handler.
