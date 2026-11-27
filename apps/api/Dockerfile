# syntax=docker/dockerfile:1.7
# SkillMatch API + pipeline image. Build context: repository root.
#   docker build -f apps/api/Dockerfile -t skillmatch-api .
# Default is the slim image (no torch), which fits free hosts with 512 MB RAM: matching
# uses TF-IDF/BM25/weighted methods and the skill linker uses fuzzy matching.
# Pass --build-arg WITH_EMBEDDINGS=true for sentence embeddings + FAISS + MLflow.

ARG PYTHON_VERSION=3.12

FROM python:${PYTHON_VERSION}-slim AS builder
ARG WITH_EMBEDDINGS=false
ENV PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1
RUN apt-get update && apt-get install -y --no-install-recommends build-essential \
    && rm -rf /var/lib/apt/lists/*
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"
WORKDIR /src
# Exact, locked versions first (cached layer). CI and the API host must share these so
# pickled indexes built in one load in the other.
COPY requirements.lock ./
RUN pip install --upgrade pip && pip install -r requirements.lock
COPY pyproject.toml README.md ./
COPY core core
COPY pipelines pipelines
COPY ml ml
COPY apps/api/skillmatch_api apps/api/skillmatch_api
RUN pip install --no-deps . \
    && if [ "$WITH_EMBEDDINGS" = "true" ]; then \
         pip install torch --index-url https://download.pytorch.org/whl/cpu \
         && pip install "sentence-transformers>=3.0" "faiss-cpu>=1.8" "mlflow>=2.14"; \
       fi

FROM python:${PYTHON_VERSION}-slim AS runtime
ARG WITH_EMBEDDINGS=false
ENV PATH="/opt/venv/bin:$PATH" \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    SKILLMATCH_ROOT=/app \
    DATA_DIR=/app/data \
    HF_HOME=/app/.cache/huggingface \
    USE_EMBEDDINGS=${WITH_EMBEDDINGS}
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 curl \
    && rm -rf /var/lib/apt/lists/* \
    && groupadd --system --gid 10001 app \
    && useradd --system --uid 10001 --gid app --home /app --shell /usr/sbin/nologin app
WORKDIR /app
COPY --from=builder /opt/venv /opt/venv
COPY --chown=app:app alembic.ini ./
COPY --chown=app:app alembic alembic
COPY --chown=app:app docs docs
COPY --chown=app:app apps/api/docker-entrypoint.sh /usr/local/bin/docker-entrypoint.sh
RUN chmod 0755 /usr/local/bin/docker-entrypoint.sh \
    && mkdir -p /app/data /app/.cache/huggingface \
    && chown -R app:app /app
USER app
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=60s --retries=3 \
  CMD curl -fsS http://localhost:8000/health || exit 1
ENTRYPOINT ["docker-entrypoint.sh"]
CMD ["api"]
