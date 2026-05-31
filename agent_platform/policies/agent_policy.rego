package agent.policy

import future.keywords.if
import future.keywords.in

# Default deny
default allow := false

# Allow document retriever — always permitted
allow if {
    input.tool == "document_retriever"
}

# Allow database query only for non-restricted data
allow if {
    input.tool == "database_query"
    not input.restricted
}

# Allow code executor only if sandbox flag is set
allow if {
    input.tool == "code_executor"
    input.sandboxed == true
}

# Allow data summarizer — always permitted
allow if {
    input.tool == "data_summarizer"
}

# Ticket creator requires approval check
allow if {
    input.tool == "ticket_creator"
    input.approved == true
}

# Report submitter requires both approval and policy clear
allow if {
    input.tool == "report_submitter"
    input.approved == true
    input.policy_clear == true
}

# Deny restricted database access — explicitly logged
deny_reason := "restricted_data_access" if {
    input.tool == "database_query"
    input.restricted == true
}

deny_reason := "missing_approval" if {
    input.tool in ["ticket_creator", "report_submitter"]
    not input.approved
}

deny_reason := "sandbox_required" if {
    input.tool == "code_executor"
    not input.sandboxed
}
