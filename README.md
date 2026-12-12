# Lakeshore FNOL Assistant (FDE Crash Course starter repo)

A first-notice-of-loss (FNOL) assistant for **Lakeshore Mutual**, a fictional auto and home insurer. You build it, test it, deploy it, and show it. Everything is free-tier: Google Colab, an OpenRouter free model (or Ollama), Langfuse Cloud, Hugging Face Spaces and GitHub. All people, policies and claims are synthetic.

> Status: Phase 1 (reference app) built: extraction, clause retrieval, coverage with citations, triage rules, tools and adapters, guardrails, approval gate, FastAPI, Gradio. Evals runner started (`python evals/run_evals.py --suite golden`). Still to come: judge graders, CI workflow, Dockerfile, Spaces deploy, section notebooks.

## Quick start (Colab)
1. Open `notebooks/01_setup.ipynb` in Colab and run it top to bottom.
2. Add Colab Secrets: `OPENROUTER_API_KEY`, then (lecture 1.5) `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`, `LANGFUSE_HOST`.
3. Read `docs/client-brief.md`.

## Quick start (laptop)
```
pip install -r requirements.txt
cp .env.example .env     # add your keys
python scripts/check_setup.py
pytest -q                # runs offline using LLM_PROVIDER=stub
```

## Model access (free Google AI Studio key)
1. Go to aistudio.google.com/apikey, sign in with your Google account, and click **Create API key**.
2. In Colab, add these Colab Secrets (key icon, notebook access on): `LLM_PROVIDER` = `custom`, `LLM_BASE_URL` = `https://generativelanguage.googleapis.com/v1beta/openai/`, `LLM_API_KEY` = your key.
3. Default model is `gemini-3.5-flash-lite`; backups `gemini-3.5-flash` and `gemini-3.1-flash-lite` (set `MODEL` and `FALLBACK_MODELS` to change; checked Dec 2026, re-check before recording).

Switching model is one line. Other OpenAI-compatible providers work with the same three variables. OpenRouter (`LLM_PROVIDER=openrouter`) and Ollama (`LLM_PROVIDER=ollama`) are still supported, but OpenRouter's free tier is capped at 50 requests a day, too few for the labs.

Free-tier note: on the free tier Google may use your prompts to improve its products. The course data is synthetic. Never paste real customer data into any free model.

## Free-tier limits to know
- **Google AI Studio free tier:** per-minute and per-day request limits that change over time. When we checked (Dec 2026), `gemini-3.5-flash-lite` allowed **500 requests per day**, counted per model. One course notebook uses roughly 100 to 200 calls, so spread long runs across days. When one model's daily quota is used up, the client moves to the next model in `FALLBACK_MODELS` (each has its own quota). The quota resets daily. Check your usage at https://ai.dev/rate-limit.
- **Long loops:** set `LLM_MIN_INTERVAL=4` (seconds between calls) to stay under the per-minute limit.
- **Langfuse Cloud free plan:** monthly usage limit; traces beyond it are dropped.
- **Hugging Face Spaces (free):** sleeps when idle; first visit takes about 30 seconds.
- **Colab:** sessions end; your Chroma index lives in `MyDrive/fde-course/chroma/` so it survives.

## Run the app
```
python scripts/check_setup.py
uvicorn app.main_all:app --port 7860      # API + mock systems + Gradio UI at http://localhost:7860
python evals/run_evals.py --suite retrieval
python evals/run_evals.py --suite golden --limit 5
```
The first start builds the Chroma index from `data/policies/` (about 20 seconds).

## Layout
`notebooks/` one per section | `app/` core logic | `api/` FastAPI | `ui/` Gradio | `mock_systems/` fake policy and claims systems | `data/` synthetic data | `evals/` test sets and graders | `characters/` AI client prompts | `docs/` your scope, decision record, client note, runbook | `scripts/` data generation and checks

## Data
`python scripts/generate_data.py` rebuilds everything in `data/` deterministically; `python scripts/validate_data.py` checks it. `data/capstone/` is held back for Section 11.
