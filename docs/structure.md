# Project Structure

The project is a single monorepo containing two agents: the Jira agent (conversational, day-to-day
Jira management) and the design agent (sequential pipeline for project definition). Shared
infrastructure lives outside both agent directories.

The structure assumes Python as the implementation language.

```
JiraAgent/
│
├── cli/
│   ├── jira.py                  # Entry point for Jira agent: python -m cli.jira
│   └── design.py                # Entry point for design agent: python -m cli.design
│
├── agents/
│   ├── jira/                    # Jira agent — conversational loop
│   │   ├── orchestrator.py
│   │   └── confirmation.py
│   └── design/                  # Design agent — sequential pipeline
│       ├── pipeline.py          # Runs steps in order, manages step transitions
│       ├── task_creator.py      # Parses tasks.md and bulk-creates Jira issues
│       └── steps/               # One class per pipeline step
│           ├── base.py          # Base Step: loads prompt file, loop, file save, completion check
│           ├── start.py
│           ├── mvp.py
│           ├── architecture.py
│           ├── data_model.py
│           ├── structure.py
│           ├── tasks.py
│           ├── cursor_prompts.py
│           └── prompts/         # System prompt .md files — edit here to change step behaviour
│               ├── start.md
│               ├── mvp.md
│               ├── architecture.md
│               ├── data_model.md
│               ├── structure.md
│               ├── tasks.md
│               └── cursor_prompts.md
│
├── core/                        # Shared agent infrastructure
│   ├── state.py                 # StateManager — used by both agents
│   └── agent_loop.py            # AgentLoop — shared inner turn loop, used by both agents
│
├── ai/                          # Shared AI provider abstraction
│   ├── base.py                  # AIProvider abstract interface
│   └── claude.py                # Claude API concrete implementation
│
├── tools/
│   ├── jira/                    # Jira API scripts — shared between both agents
│   │   ├── registry.py          # Tool Registry for Jira tools
│   │   ├── server.py            # MCP server — exposes all ten tools over stdio
│   │   ├── read/                # Read-only (no confirmation required)
│   │   │   ├── list_projects.py
│   │   │   ├── list_issues.py
│   │   │   ├── get_issue.py
│   │   │   └── search_issues.py
│   │   └── write/               # Write scripts (confirmation required)
│   │       ├── create_issue.py
│   │       ├── update_issue.py
│   │       ├── transition_issue.py
│   │       ├── add_comment.py
│   │       ├── assign_issue.py
│   │       └── link_issues.py
│   └── files/                   # MD file scripts — design agent only
│       ├── server.py            # MCP server — exposes create_file and edit_file over stdio
│       ├── create_file.py
│       └── edit_file.py
│
├── config/                      # Shared config manager
│   └── manager.py
│
├── tests/
│   ├── agents/
│   │   ├── jira/                # Jira agent tests
│   │   └── design/              # Design agent tests
│   ├── core/                    # StateManager tests
│   ├── ai/                      # AI provider tests
│   ├── tools/
│   │   ├── jira/
│   │   │   ├── read/
│   │   │   └── write/
│   │   └── files/
│   └── config/
│
├── docs/                        # Design documents
│   ├── project-definition.md
│   ├── mvp.md
│   ├── architecture.md
│   ├── data-model.md
│   ├── structure.md
│   ├── tasks.md
│   └── cursor-prompts.md
│
├── config.example.yaml
├── pyproject.toml
└── .gitignore
```

**Runtime data (not in the project directory)**

```
~/.jira-agent/
├── config.yaml     # User config (points to credentials file)
└── credentials     # Jira API token and user email (owner read-only, chmod 600)
```

---

**Key layout decisions**

- `core/state.py` and `core/agent_loop.py` are shared. Both agents maintain per-session
  conversation history using the same StateManager. Both agents run their inner turn loop
  through the same AgentLoop, which accepts a `dispatch_tool` callback to allow different
  gating behaviours without duplicating the loop logic. The design agent creates one
  StateManager and one AgentLoop instance per step.

- `tools/jira/server.py` is the Jira MCP server. It exposes all ten Jira scripts as MCP tools
  over stdio. Both agents connect to it: the Jira agent for all ten tools, the design agent's
  task creator for `create_issue` only. No agent calls Jira scripts directly — all execution
  routes through this server.

- `tools/files/server.py` is the files MCP server. It exposes `create_file` and `edit_file`
  as MCP tools over stdio. Used exclusively by the design agent's base Step. The Jira agent
  never connects to it.

- Both CLI entry points start their required MCP servers as subprocesses before the agent loop
  begins. `cli/jira.py` starts the Jira MCP server. `cli/design.py` starts the files MCP server
  and connects to the Jira MCP server for task creation. Servers shut down cleanly on exit.

- `agents/design/steps/base.py` contains all step logic. Individual step files contain only
  a prompt file path and an output file path — no additional logic. System prompts live in
  `agents/design/steps/prompts/` as `.md` files and can be edited there to change step
  behaviour without touching any Python file.

- `cli/jira.py` and `cli/design.py` are the only two entry points. They wire up dependencies,
  start MCP servers, and launch the respective agent loops.
