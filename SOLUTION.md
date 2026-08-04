# Solution note: Trendly Agentic Support Assistant

## Architecture

The solution uses a Next.js chat interface and a FastAPI backend. The FastAPI `SupportAgent` implements a local function-calling loop against Groq's OpenAI-compatible API. It sends the model tool definitions, executes the requested local tools, adds structured results to the conversation, and asks the model for the next step or final response.

This creates a clear separation of responsibilities. The LLM understands customer language, chooses tools, carries a conversation, and presents answers empathetically. Deterministic Python code handles authorization, policy calculations, validation, and state-changing actions.

`OrderRepository` reads the supplied `orders.json` file without modifying it. An order is returned only when both order ID and the email on the order match; otherwise the system gives the same generic response for a missing or unauthorized order. This avoids data leakage.

`PolicyRepository` reads the supplied Markdown policy and chunks it by policy section. A small in-memory BM25 index retrieves the top evidence sections for general policy questions. The agent is instructed to use only those returned sections when answering policy questions and to escalate when retrieval yields no evidence.

`ReturnEligibilityService` applies order state, delivery date, the inclusive 30-day window, category restrictions, final-sale restrictions, exchange requirements, and footwear conditions in Python. `create_return_request` independently repeats authorization and eligibility validation, then records a separate idempotent demo request. The original orders data remains read-only.

## Why these trade-offs

For one small, structured policy document, section-aware BM25 was preferred to a vector database. It is transparent, fast, free, easy to inspect, and avoids a local embedding-model download and vector-index deployment risk. The LLM still performs real tool selection; BM25 is only the implementation inside the policy-search tool.

For a production system with many policies and paraphrastic queries, I would use hybrid retrieval: BM25 plus embeddings in pgvector/FAISS, a reranker, retrieval score thresholds, policy version metadata, and citation/evaluation logging.

Return eligibility is deterministic rather than an LLM decision because it contains non-negotiable rules: date calculations, final-sale restrictions, non-returnable categories, and human-only lost-parcel claims. A schema-constrained LLM response can still make a policy mistake; deterministic code cannot be persuaded into offering an unauthorized exception.

The demo uses in-memory stores for conversations, return requests, and escalations. That keeps the one-day implementation focused on behavior while still exposing state and idempotency. A production version would use Postgres for tickets/actions, Redis for short-lived conversation state and locks, user authentication instead of emailed identity verification, inventory integration for exchange availability, and asynchronous carrier/warehouse integrations.

## Known limitations

The supplied data has no inventory information, so size-exchange availability is not confirmed. The app can determine policy eligibility, but a real exchange action would need inventory data and a second-exchange history. Likewise, damaged/wrong-item claims require photo evidence and a reporting timestamp; a production flow would include an evidence-upload and review workflow.

The system relies on the policy and order dataset being the source of truth. Policy changes should be versioned, reindexed, and regression-tested before release. Agent and retrieval traces should be stored for observability and evaluator review.

## Discovery questions for Trendly operations

1. What authenticated customer identity signal should replace email-based verification, and how should shared family-email orders be handled?
2. Which systems own live carrier tracking, inventory availability, return pickup slots, and refund settlement status?
3. What actions may the agent take automatically, and what monetary or exception thresholds require supervisor approval?
4. What evidence, fraud checks, and service-level targets are required for damaged/wrong-item claims and lost parcels?
5. Which metrics define success: containment rate, escalation quality, return-processing time, CSAT, refund leakage, or policy-compliance rate?
