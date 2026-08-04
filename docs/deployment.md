# Deployment guide

Deploy the backend first so the frontend can be configured with its public URL.

## Backend: Render

1. Create a new **Web Service** from this GitHub repository.
2. Set the root directory to `backend`.
3. Use the build command:

   ```bash
   pip install uv && uv sync --frozen --no-dev
   ```

4. Use the start command:

   ```bash
   uv run --no-sync uvicorn app.main:app --host 0.0.0.0 --port $PORT
   ```

5. Add environment variables in Render:

   ```text
   GROQ_API_KEY=...
   GROQ_MODEL=openai/gpt-oss-20b
   ```

6. Confirm `https://<your-backend>.onrender.com/health` returns `{"status":"ok"}`.

## Frontend: Vercel

1. Import the same GitHub repository into Vercel.
2. Set the root directory to `frontend`.
3. Add this environment variable, using the deployed Render URL:

   ```text
   NEXT_PUBLIC_API_BASE_URL=https://<your-backend>.onrender.com
   ```

4. Deploy and open the Vercel URL.

## Required CORS update

Before the deployed frontend can call the API, add the exact Vercel production URL (for example, `https://trendly-support.vercel.app`) to the FastAPI `allow_origins` list in `backend/app/main.py`, then redeploy the backend. Do not use `"*"` because the API enables credentials.

## Final smoke test

From the deployed frontend, test one policy question, one authorized order lookup, and one return eligibility request. Confirm the browser shows no CORS error and that no API keys are present in the repository or frontend environment variables.
