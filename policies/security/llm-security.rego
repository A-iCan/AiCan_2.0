package security.llm

# OWASP LLM-01: Prompt Injection Prevention
deny contains msg if {
    input.kind == "code"
    contains(input.content, "system:")
    contains(input.content, "ignore previous")
    msg := "Potential prompt injection detected"
}

# OWASP LLM-02: Insecure Output Handling
deny contains msg if {
    input.kind == "output" 
    contains(input.content, "<script>")
    msg := "Insecure output handling: script tags detected"
}

# OWASP LLM-03: Training Data Poisoning Detection
warn contains msg if {
    input.kind == "training_data"
    input.sources[_].verified == false
    msg := "Unverified training data source detected"
}

# OWASP LLM-04: Model DoS Prevention
deny contains msg if {
    input.kind == "request"
    input.tokens > 100000
    msg := "Request exceeds token limit for DoS prevention"
}

# OWASP LLM-05: Supply Chain Vulnerabilities
deny contains msg if {
    input.kind == "dependency"
    input.vulnerability_score > 7.0
    msg := sprintf("High-risk dependency: %s (score: %v)", [input.name, input.vulnerability_score])
}
