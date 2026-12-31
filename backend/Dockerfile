# Build from the repository root:  docker build -f backend/Dockerfile -t campuscycle-api .
FROM python:3.13-slim
ENV PYTHONUNBUFFERED=1 FASTEMBED_CACHE_PATH=/srv/models
WORKDIR /srv
COPY backend/requirements.txt .
COPY data/raw/train.csv data/raw/train.csv
COPY knowledge knowledge
RUN pip install --no-cache-dir -r requirements.txt
# Download the embedding model into the image; the app falls back to keyword search if this fails.
RUN python -c "from fastembed import TextEmbedding; TextEmbedding('BAAI/bge-small-en-v1.5')" || echo "model download skipped"
COPY backend/app backend/app
COPY knowledge knowledge
WORKDIR /srv/backend
EXPOSE 8000
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
