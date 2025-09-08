```mermaid
flowchart TD subgraph AiCan["AiCan Fly System"] FS[Flight Search API] MR[Model Router] FR[Flight Results] end subgraph Models["AI Models"] PERP[Perplexity] GEM[Gemini Pro] GPT5[GPT-5] end subgraph Notion["Notion Integration"] NDB[(Built Apps DB)] NCHG[(Changelog DB)] NMERM[Mermaid Diagrams] end FS --> MR MR --> PERP MR --> GEM MR --> GPT5 PERP --> FR GEM --> FR GPT5 --> FR FR --> NDB FR --> NCHG NCHG --> NMERM
```
