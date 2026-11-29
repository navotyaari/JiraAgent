# Jira Agent

Two CLI agents that use natural language to interact with Jira Cloud, backed by the Claude API. The **Jira agent** provides a conversational interface for day-to-day Jira management — querying, creating, and updating issues. The **design agent** guides a new project through a structured definition pipeline that produces a full set of design documents and then creates the resulting tasks directly in Jira.

---

## Prerequisites

- Python 3.11 or higher
- A Jira Cloud account with API access
- An Anthropic API key, set as the `ANTHROPIC_API_KEY` environment variable

---

## Installation

```bash
git clone <repository-url>
cd jira-agent
pip install -e ".[dev]"
```

---

## Configuration

### Step 1 — Config file

Copy the example config and fill in your values:

```bash
mkdir -p ~/.jira-agent
cp config.example.yaml ~/.jira-agent/config.yaml
```

Edit `~/.jira-agent/config.yaml`:

| Field | Description |
|---|---|
| `default_project_key` | Project key used when none is specified in a request. Optional. |
| `credentials_path` | Path to the credentials file created in Step 2. |
| `ai_provider` | AI provider identifier. Set to `claude`. |
| `ai_model` | Model identifier passed to the AI provider, e.g. `claude-sonnet-4-6`. |

### Step 2 — Credentials file

Copy the example credentials file, fill in your values, and restrict its permissions:

```bash
cp credentials.example ~/.jira-agent/credentials
chmod 600 ~/.jira-agent/credentials
```

Edit `~/.jira-agent/credentials`:

| Field | Description |
|---|---|
| `jira_url` | Base URL of your Jira Cloud instance, e.g. `https://your-org.atlassian.net` |
| `username` | The email address associated with your Jira account. |
| `api_token` | A Jira API token. Generate one at https://id.atlassian.com/manage-profile/security/api-tokens |

The credentials file lives outside the project directory and is never committed to version control.

---

## Running the Jira Agent

```bash
python -m cli.jira
```

Starts an interactive session where you can describe Jira actions in natural language. The agent uses the available tools to fulfil your request and prints its responses. All write actions (creating, updating, or transitioning issues) require explicit confirmation before execution. Type `exit` to quit.

---

## Running the Design Agent

```bash
python -m cli.design
```

Guides you through a sequential pipeline of seven steps that produces a complete set of project design documents in `docs/`. Each step is a focused conversation with a specialised system prompt. At the end of the pipeline, the agent offers to parse `docs/tasks.md` and create the resulting tasks as Jira issues. Type `exit` to quit at any point.

---

## Demo

A self-contained demo exercises the real agent orchestration, tool dispatch, and confirmation logic against scripted mock responses. The LLM and Jira API are both replaced with fakes — no credentials or network access are required.

![Demo](assets/demo.gif)

> The GIF above is generated from `assets/demo.cast`. To regenerate it, install
> [agg](https://github.com/asciinema/agg/releases) and run:
> ```bash
> python scripts/make_demo_gif.py
> ```

```bash
python demo.py
```

The demo runs two turns:

1. **List open issues** — the agent calls `list_issues` and summarises three in-progress tickets.
2. **Create an issue** — the agent proposes a `create_issue` call, prompts for confirmation, auto-accepts, and reports the new issue key.

```
  Jira Agent -- demo
  mocked LLM and Jira API - no credentials required
  --------------------------------------------------

> What are the open issues in ACME?
Calling list_issues...
Here are the open issues in ACME:
  ACME-42  [In Progress]  Fix session expiry not clearing auth tokens
  ACME-39  [To Do]        Add rate limiting to login endpoint
  ACME-35  [In Progress]  Profile page fails to load with large avatar

> Create a ticket: login timeout does not redirect to sign-in page
Confirm: Create issue 'Login timeout does not redirect to sign-in page' in project ACME? [y/n] y
Calling create_issue...
Done. Created ACME-43: 'Login timeout does not redirect to sign-in page'.
```

To save an [asciinema](https://asciinema.org/) v2 cast file for playback or sharing:

```bash
python demo.py --cast demo.cast
asciinema play demo.cast
```

---

## Running Tests

```bash
pytest
```

All tests mock the Jira and Anthropic APIs. No credentials or network access are required to run the test suite.

---

## Project Structure

```
jira-agent/
├── agents/     # Agent orchestration logic (Jira orchestrator, design pipeline and steps)
├── ai/         # AI provider abstraction and Claude adapter
├── cli/        # CLI entry points (cli.jira and cli.design)
├── config/     # Configuration loading and validation
├── core/       # Shared components (StateManager)
├── docs/       # Design documentation produced by the design agent
├── tests/      # Test suite
└── tools/      # Jira and file tool scripts
```

See `docs/` for full design documentation including architecture, data model, and task breakdown.
