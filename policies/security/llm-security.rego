package security.llm

# OWASP LLM-01: Prompt Injection Prevention
deny[msg] {
    input.kind == "code"
    contains(input.content, "system:")
    contains(input.content, "ignore previous")
    msg := "Potential prompt injection detected"
}

# OWASP LLM-02: Insecure Output Handling
deny[msg] {
    input.kind == "output" 
    contains(input.content, "<script>")
    msg := "Insecure output handling: script tags detected"
}

# OWASP LLM-03: Training Data Poisoning Detection
warn[msg] {
    input.kind == "training_data"
    input.sources[_].verified == false
    msg := "Unverified training data source detected"
}

# OWASP LLM-04: Model DoS Prevention
deny[msg] {
    input.kind == "request"
    input.tokens > 100000
    msg := "Request exceeds token limit for DoS prevention"
}

# OWASP LLM-05: Supply Chain Vulnerabilities
deny[msg] {
    input.kind == "dependency"
    input.vulnerability_score > 7.0
    msg := sprintf("High-risk dependency: %s (score: %v)", [input.name, input.vulnerability_score])
}
