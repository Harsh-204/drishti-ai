FROM python:3.12-slim
COPY --from=ghcr.io/astral-sh/uv:0.9.26 /uv /bin/uv
RUN apt-get update && apt-get install -y --no-install-recommends tesseract-ocr fonts-noto-core fonts-dejavu-core libpango-1.0-0 libpangoft2-1.0-0 libgomp1 && rm -rf /var/lib/apt/lists/*
WORKDIR /srv/backend
RUN --mount=type=bind,source=.,target=/source \
    cp -R /source/backend/. ./ && \
    cp -R /source/task_packs /source/sample_data /srv/ && \
    mkdir -p /srv/frontend/public /srv/.runtime && \
    cp /source/frontend/public/drishti.svg /srv/frontend/public/ && \
    useradd -m drishti && chown drishti /srv/.runtime && \
    UV_HTTP_TIMEOUT=240 UV_CONCURRENT_DOWNLOADS=6 uv sync --no-cache --frozen --no-dev
USER drishti
ENV PATH="/srv/backend/.venv/bin:$PATH" HF_HOME=/srv/.runtime/models
EXPOSE 8100
CMD ["sh","-c","alembic upgrade head && exec uvicorn app.main:app --host 0.0.0.0 --port 8100 --no-access-log"]
