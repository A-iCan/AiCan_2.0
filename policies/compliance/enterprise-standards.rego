package compliance.enterprise

# Google SRE Pattern: Service Level Objectives
deny contains msg if {
    input.kind == "service"
    not input.slo_defined
    msg := "Service must define SLO per Google SRE practices"
}

# Microsoft Security: Zero Trust Authentication
deny contains msg if {
    input.kind == "api"
    not input.authentication
    not input.authorization
    msg := "API endpoints must implement Zero Trust authentication"
}

# AWS Well-Architected: Cost Optimization
warn contains msg if {
    input.kind == "resource"
    input.estimated_monthly_cost > 1000
    msg := sprintf("High-cost resource detected: $%v/month", [input.estimated_monthly_cost])
}

# NIST Cybersecurity Framework
deny contains msg if {
    input.kind == "data"
    input.classification == "sensitive"
    not input.encryption_at_rest
    not input.encryption_in_transit
    msg := "Sensitive data must be encrypted at rest and in transit"
}
