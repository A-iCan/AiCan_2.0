# Bridge Ingest Policy (OPA Rego)
# Validates incoming directives for the zero-relay bridge publisher

package bridge.ingest

import future.keywords.if
import future.keywords.in

# Default deny all
default allow = false

# Allow if all checks pass
allow if {
    valid_signature
    valid_envelope
    valid_directive_type
    valid_timestamps
    not is_replay
}

# Signature validation
valid_signature if {
    input.signature
    input.signature.alg == "HMAC-SHA256"
    input.signature.hmac
    input.signature.format in ["hex", "b64"]
}

# Envelope validation
valid_envelope if {
    input.type
    input.lane
    input.ts
    input.nonce
    input.source
}

# Directive type validation
valid_directive_type if {
    input.type in ["VAR", "DIRECTIVE", "GH_DIRECTIVE"]
}

# Timestamp validation - must be within 5 minutes
valid_timestamps if {
    # This is a simplified check; real implementation would compare with current time
    input.ts
    # Add time window check in actual implementation
}

# Replay protection - check nonce uniqueness
# This is a placeholder; real implementation would check against a nonce store
is_replay if {
    false  # Placeholder - integrate with actual replay store
}

# Directive content validation
valid_content if {
    input.body
    count(input.body) > 0
    count(input.body) <= 1048576  # 1MB max
}

# Target path validation
valid_target if {
    input.target_path
    count(input.target_path) > 0
    count(input.target_path) <= 1024
}

# Either body or target_path must be present
has_required_content if {
    valid_content
}

has_required_content if {
    valid_target
}

# Correlation ID validation (optional but recommended)
has_correlation if {
    input.correlation_id
    count(input.correlation_id) > 0
}

# Policy violations for debugging
violations[msg] {
    not valid_signature
    msg := "Invalid or missing signature"
}

violations[msg] {
    not valid_envelope
    msg := "Missing required envelope fields (type, lane, ts, nonce, source)"
}

violations[msg] {
    not valid_directive_type
    msg := "Invalid directive type - must be VAR, DIRECTIVE, or GH_DIRECTIVE"
}

violations[msg] {
    not has_required_content
    msg := "Missing required content - must have body or target_path"
}
