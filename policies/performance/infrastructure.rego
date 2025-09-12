package performance.infrastructure

# Meta AI Pattern: Distributed Training Requirements
deny contains msg if {
    input.kind == "ml_training"
    input.gpu_memory_gb < 24
    input.distributed == true
    msg := "Distributed training requires minimum 24GB GPU memory per Meta AI standards"
}

# Google Vertex AI: Model Serving Latency
warn contains msg if {
    input.kind == "model_serving"
    input.p99_latency_ms > 500
    msg := sprintf("Model serving P99 latency exceeds 500ms: %vms", [input.p99_latency_ms])
}

# OpenAI Infrastructure: Rate Limiting
deny contains msg if {
    input.kind == "api_client"
    not input.rate_limiting
    msg := "API clients must implement rate limiting per OpenAI best practices"
}
