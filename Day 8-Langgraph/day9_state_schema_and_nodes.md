# Day 9 State Schema and Node Responsibilities

## State Schema

### original_query
Stores the raw user question.

### normalized_query
Stores the cleaned query used for matching and routing.

### classified_intent
Stores whether the query should follow:
- web
- rag
- hybrid

### query_quality
Stores a simple quality estimate:
- low
- medium
- high

### web_results
Stores appended web-style search results.

### rag_results
Stores appended internal knowledge-base results.

### final_response
Stores the synthesized final answer.

### execution_log
Stores step-by-step graph execution messages.

---

## Node Responsibilities

### input_node
Initializes query-related state.

### intent_classifier
Classifies query intent and quality.

### web_search
Finds relevant results from the mock web corpus.

### rag_search
Finds relevant results from the company knowledge base.

### synthesizer
Combines results into a final answer.

### persist_state
Saves final state and verbose execution log to disk.

---

## Reduction Pattern Used

For list-like state such as `execution_log`, the implementation appends new entries instead of replacing old ones.
For scalar values such as `classified_intent` or `final_response`, the implementation replaces the earlier value with the latest one.
