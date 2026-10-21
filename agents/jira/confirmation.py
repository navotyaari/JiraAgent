from ai.base import ToolCallProposal


def format_proposal(proposal: ToolCallProposal) -> str:
    args = proposal.arguments
    if proposal.tool_name == "create_issue":
        return f"Create issue '{args.get('summary')}' in project {args.get('project_key')}"
    if proposal.tool_name == "update_issue":
        return f"Update issue {args.get('issue_key')} with fields: {args.get('fields')}"
    if proposal.tool_name == "transition_issue":
        return f"Transition issue {args.get('issue_key')} to '{args.get('target_status')}'"
    if proposal.tool_name == "add_comment":
        return f"Add comment to issue {args.get('issue_key')}: '{args.get('comment_body')}'"
    if proposal.tool_name == "assign_issue":
        return f"Assign issue {args.get('issue_key')} to '{args.get('assignee')}'"
    if proposal.tool_name == "link_issues":
        return (
            f"Link issue {args.get('source_issue_key')} to"
            f" {args.get('target_issue_key')} ({args.get('link_type')})"
        )
    return f"{proposal.tool_name}: {args}"


def confirm(proposal: ToolCallProposal) -> str:
    description = format_proposal(proposal)
    answer = input(f"Confirm: {description}? [y/n] ")
    return "approved" if answer.strip().lower() == "y" else "rejected"


def handle_write_proposals(proposals: list[ToolCallProposal], dispatch_tool) -> list[dict]:
    results = []
    for proposal in proposals:
        if confirm(proposal) == "approved":
            results.append(dispatch_tool(proposal))
        else:
            results.append({"success": True, "rejected": True, "reason": "rejected by user"})
    return results
