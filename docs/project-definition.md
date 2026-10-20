# Project Definition: Jira Agent

## Purpose

A CLI-based AI agent that accepts natural language input from the user and executes Jira actions on their behalf. Every action requires explicit user confirmation before it is performed.

## Core Behavior

- The user invokes the agent from the command line and describes a task or mission in natural language.
- The agent discovers relevant Jira context dynamically (projects, open issues, assignees) by calling dedicated tool scripts.
- The agent proposes one or more Jira actions, presents them to the user for approval, and executes only what is approved.
- The agent maintains context within a session and persists relevant state across sessions.

## Jira Integration

- Target platform: Jira Cloud.
- The agent does not call the Jira API directly. It calls a set of dedicated scripts built as part of this project. Those scripts own authentication and API interaction.
- The agent treats these scripts as tools in its tool-use loop.

## AI Layer

- Initial implementation uses the Claude API.
- The AI provider must be configurable so the agent can be switched to another provider with minimal changes.

## Scope Boundaries (MVP)

- Single user only.
- Manual invocation only (no event-driven triggers).
- CLI interface only (no web UI, no chat platform integration).

## Example Interaction

1. User: "Create three tickets for the login refactor and assign them to me."
2. Agent discovers the relevant Jira project and existing issues for context.
3. Agent proposes the three ticket definitions and asks for confirmation.
4. User confirms.
5. Agent calls the creation scripts and reports back with ticket IDs.
6. Later: User: "Close PROJ-101, it is done."
7. Agent proposes the transition and asks for confirmation.
8. User confirms. Agent executes.
