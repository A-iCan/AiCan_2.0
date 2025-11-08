# Architecture Patterns (RAG and Agents)

**Reference:** Google Cloud Architecture Center  
**Topologies:** Proven patterns for RAG and Agent orchestration

## RAG Reference Architecture

**Pattern:** Agentspace + Vertex AI + Vector Search/AlloyDB

**Components:**
1. **Data Preparation:** Document processing, chunking, embeddings
2. **Vector Store:** AlloyDB or Vertex AI Vector Search
3. **Retrieval:** Semantic search with relevance scoring
4. **Generation:** LLM with grounded context
5. **Evaluation:** Quality metrics, hallucination detection

**Requirements:**
- Lineage tracking (data → retrieval → generation)
- Evaluation hooks (offline + online)
- Canary rollout capability
- Rollback readiness

## Agent Orchestration Patterns

**Current Implementation:**
- File-based bus (JSONL)
- S²3G envelope protocol
- C³ coordination (Communicate → Coordinate → Collaborate)
- Event-driven (not polling)

**Future Enhancements:**
- Google Agentspace integration
- Agent Engine for complex workflows
- Multi-agent coordination with safety harness
