# Split-bus experiment (Command vs Data)
This is a local-only experiment to measure whether separating control messages (Command) from high-volume logs (Data) improves reliability and latency under SOP v22 gates.
- Command: strict schema, verified append, low latency target
- Data: append-only, high-throughput, eventual processing
No claims are valid without artifacts and measurements under five minutes of freshness.
