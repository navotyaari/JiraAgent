# MVP Overview

The Jira Agent MVP is a command-line tool that accepts natural language instructions from a single user and translates them into Jira Cloud actions. The agent discovers relevant Jira context autonomously, proposes actions to the user for review, and executes only what the user explicitly approves. The AI provider is the Claude API.

---

# Goals

1. Reduce the manual effort of updating Jira by allowing the user to express intent in plain language rather than navigating the Jira UI.
2. Establish a safe, confirmation-gated execution model that prevents unintended changes.
3. Deliver a working agent loop — input, context discovery, action proposal, confirmation, execution — as the foundation for future capabilities.

---

# In-Scope

**Interface**
- CLI invocation. The user starts the agent and interacts with it through a conversational prompt in the terminal.

**Natural Language Understanding**
- The agent interprets free-form user instructions and maps them to one or more Jira actions.

**Jira Actions**
- Create issues
- Update issue fields (summary, description, priority, assignee, labels)
- Transition issue status
- Add comments
- Assign issues
- Link issues

**Context Discovery**
- The agent fetches available Jira projects at the start of a session.
- The agent queries open issues in the relevant project before proposing any action.
- The agent resolves ambiguous references (e.g., "the login bug") by searching for matching issues.

**Confirmation Flow**
- Before executing any Jira action, the agent presents a plain-language summary of what it intends to do and waits for explicit user approval.

**Jira Integration via Tool Scripts**
- All Jira API calls are made through dedicated scripts that the agent invokes as tools. The agent does not handle authentication directly.

**AI Provider**
- Claude API. The provider interface is structured to be replaceable, but no other provider is integrated in the MVP.

**State Persistence**
- The agent retains context within a session (e.g., remembers tickets it created earlier in the conversation).
- The agent persists relevant state to disk so it can resume context in a subsequent session.

**Single User**
- Authentication and configuration are scoped to one user.

---

# Out-of-Scope

- Multi-user support
- Event-driven or scheduled invocation
- Web UI or chat platform integration (Slack, Teams, etc.)
- Integration with any AI provider other than Claude API
- Automated execution without user confirmation
- Jira Server or Jira Data Center support
- Work log management
- Sprint or board management
- Reporting or analytics
- Webhook or automation rule creation

---

# Success Criteria

| Criterion | Description |
|---|---|
| Context discovery | The agent correctly identifies the relevant Jira project and retrieves open issues without manual input from the user. |
| Action accuracy | Given a natural language instruction, the agent proposes the correct Jira action(s) in at least 90% of test cases covering the in-scope action types. |
| Confirmation gate | No Jira action is ever executed without an explicit user confirmation in the same session. |
| Tool script contract | The agent communicates with Jira exclusively through the defined tool scripts. No direct API calls exist in the agent core. |
| Session continuity | The agent correctly references issues created or updated earlier in the same session when the user refers to them implicitly (e.g., "close the ones I just opened"). |
| Cross-session persistence | The agent correctly recalls the context of a previous session when the user resumes work. |
| Single-user operation | The tool runs end-to-end for one configured user with no setup steps required beyond initial configuration. |
