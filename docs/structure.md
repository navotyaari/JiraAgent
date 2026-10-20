# Project Structure

The project is organized to mirror the architectural components defined in `docs/architecture.md`. Each directory owns exactly one concern. The Jira tool scripts are separated from the agent core so either can change independently.

The structure assumes Python as the implementation language.

```
JiraAgent/
│
├── cli/                        # CLI Interface
│   └── main.py                 # Entry point, interactive session loop
│
├── agent/                      # Agent Core
│   ├── orchestrator.py         # Main agent loop, coordinates all components
│   ├── confirmation.py         # Confirmation Handler, user approval flow
│   └── state.py                # In-session state, conversation history
│
├── ai/                         # AI Provider Layer
│   ├── base.py                 # AIProvider abstract interface
│   └── claude.py               # Claude API concrete implementation
│
├── tools/                      # Tool Layer
│   ├── registry.py             # Tool Registry, schema aggregation, dispatch
│   ├── read/                   # Read-only Jira scripts (no confirmation required)
│   │   ├── list_projects.py
│   │   ├── list_issues.py
│   │   ├── get_issue.py
│   │   └── search_issues.py
│   └── write/                  # Write Jira scripts (confirmation required)
│       ├── create_issue.py
│       ├── update_issue.py
│       ├── transition_issue.py
│       ├── add_comment.py
│       ├── assign_issue.py
│       └── link_issues.py
│
├── config/                     # Config Manager
│   └── manager.py              # Loads and validates config file
│
├── tests/                      # Tests, mirroring source structure
│   ├── agent/
│   ├── ai/
│   ├── tools/
│   └── config/
│
├── docs/                       # Design documents
│   ├── project-definition.md
│   ├── mvp.md
│   ├── architecture.md
│   ├── data-model.md
│   └── structure.md
│
├── config.example.yaml         # Example config, safe to commit
├── pyproject.toml
└── .gitignore
```

**Runtime data (not in the project directory)**

The credentials file and user config live outside the project directory so they are never accidentally committed. There is no local session store — Jira is the source of truth for all cross-session context.

```
~/.jira-agent/
├── config.yaml     # User config (points to credentials file)
└── credentials     # Jira API token and user email (owner read-only, chmod 600)
```

---

**Key layout decisions**

- `tools/read/` and `tools/write/` are separated because the confirmation routing in `agent/orchestrator.py` depends on this distinction. A read script is never routed through the Confirmation Handler; a write script always is.
- `ai/base.py` defines the provider interface. Swapping providers means adding a new file in `ai/` and updating config — nothing else changes.
- There is no `persistence/` module. Session state is discarded at the end of each run. Jira is queried fresh at the start of each session.
- `config.example.yaml` is committed. `~/.jira-agent/config.yaml` is not — it is user-local.
- There is no `src/` wrapper. The project is small enough that a flat top-level layout is readable.
