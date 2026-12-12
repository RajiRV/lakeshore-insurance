# Hugging Face Spaces (Docker SDK) + local. One container: FastAPI API + mock systems + Gradio UI on port 7860.
FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 HF_HOME=/app/.cache/huggingface \
    CHROMA_PATH=/app/chroma_db USE_INPROCESS_MOCKS=1 LLM_PROVIDER=openrouter
WORKDIR /app

# CPU-only torch keeps the image small (no CUDA wheels needed on free Spaces)
COPY requirements.txt .
RUN pip install torch --index-url https://download.pytorch.org/whl/cpu && pip install -r requirements.txt

COPY . .

# Build the search index from the repo's policy wordings at BUILD time, so the live app never depends on anyone's Google Drive.
# This also downloads and caches the embedding model into the image.
RUN python -c "from app import retrieval; print('chunks indexed:', retrieval.build_index(chroma_path='/app/chroma_db'))"

# Spaces runs as user 1000
RUN useradd -m -u 1000 appuser && chown -R appuser /app
USER appuser

EXPOSE 7860
# Secrets (OPENROUTER_API_KEY, LANGFUSE_*) come from environment variables / Space secrets, never from the image.
CMD ["uvicorn", "app.main_all:app", "--host", "0.0.0.0", "--port", "7860"]
