# Trendly Agentic Support Assistant

An agentic customer-support prototype for Trendly, a direct-to-consumer fashion retailer. The agent uses Groq function calling to retrieve order data, search the provided policy, make deterministic return/exchange eligibility decisions, create demo return requests, and escalate cases requiring a human.

## What it can do

- Verify and look up an order without leaking another customer's information.
- Explain order status, partial shipments, delayed orders, and lost parcels.
- Answer general policy questions from `data/trendly_policy.md` only.
- Evaluate returns and size exchanges using deterministic Python rules.
- Create an idempotent demo return request only after the customer confirms the item's condition.
- Escalate lost parcels and policy-unknown cases with a usable ticket summary.
- Preserve multi-turn conversation state for the running process.

## Architecture

```text
Next.js chat UI
      |
      v
FastAPI POST /api/v1/chat
      |
      v
SupportAgent (Groq local function-calling loop)
      |
      +-- lookup_order -> OrderRepository -> orders.json
      +-- search_policy -> PolicyRepository (BM25) -> trendly_policy.md
      +-- check_return_eligibility -> deterministic Python policy rules
      +-- create_return_request -> idempotent in-memory action store
      +-- escalate_to_human -> demo escalation ticket
```

The LLM decides which tool to call and explains tool results. Python owns authorization, date calculations, policy enforcement, and state-changing actions.

## Run locally

### 1. Configure the backend

```bash
cd backend
cp .env.example .env
```

Set these values in `backend/.env`:

```env
GROQ_API_KEY=your_groq_api_key
GROQ_MODEL=openai/gpt-oss-20b
```

Never commit `.env` or API keys.

### 2. Start the backend

```bash
cd backend
uv sync
uv run fastapi dev app/main.py
```

The API runs at `http://127.0.0.1:8000`; interactive docs are at `/docs`.

### 3. Start the frontend

In a second terminal:

```bash
cd frontend
cp .env.example .env.local
npm install
npm run dev
```

Open `http://localhost:3000`.

`NEXT_PUBLIC_API_BASE_URL` defaults to `http://127.0.0.1:8000`. If the browser reports a CORS error, allow `http://localhost:3000` in the FastAPI CORS configuration before running the frontend.

## Tests

```bash
cd backend
uv run pytest -q
```

The current tests cover normal returns, expiration, non-returnable categories, final-sale behavior, lost parcels, cancelled orders, the inclusive 30-day deadline, and invalid SKUs.

## Key safety properties

- `orders.json` is read-only and is never mutated.
- Order access requires both order ID and the order-linked email.
- A failed lookup returns one generic error to avoid confirming another customer's order exists.
- Policy answers are grounded in retrieved policy sections; an unknown policy question is escalated rather than guessed.
- Return eligibility and return creation are independently validated in Python.
- Return creation is idempotent in the demo session.
- Bank account, card, and CVV collection is explicitly prohibited.

## Known limitations

- Conversation, escalation, and return-request stores are in memory and reset when the backend restarts.
- The provided dataset has no inventory feed, so exchange availability cannot be confirmed or actioned beyond policy eligibility.
- The current evaluation flow covers normal return/exchange policy; damaged/wrong-item evidence collection would be a dedicated production workflow.
- The frontend requires CORS configuration when served from a different origin than FastAPI.

## AI usage note

AI was used for implementation assistance, code review, architecture discussion, and drafting documentation. The project owner reviewed the architecture and implementation, wrote and validated the core business rules, and can explain or modify the code.

See [PROMPTS.md](PROMPTS.md) for prompt and iteration notes, [SOLUTION.md](SOLUTION.md) for the architecture/trade-offs, [docs/demo-script.md](docs/demo-script.md) for a 3-5 minute demo plan, and [docs/deployment.md](docs/deployment.md) for deployment steps.
