FROM node:22-bookworm-slim AS web
WORKDIR /web
COPY frontend-ts/package*.json ./
RUN npm ci --no-audit --no-fund
COPY frontend-ts/ ./
RUN npm run build

FROM python:3.12-slim-bookworm
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 HF_HOME=/cache/huggingface OMP_NUM_THREADS=2
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 ca-certificates \
    && rm -rf /var/lib/apt/lists/* && useradd -m -u 1000 app
WORKDIR /app
COPY deploy/requirements.txt /tmp/runtime.txt
RUN pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu torch==2.7.1 torchvision==0.22.1 \
    && pip install --no-cache-dir -r /tmp/runtime.txt && pip check
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg && rm -rf /var/lib/apt/lists/*
COPY . .
COPY --from=web /web/dist /app/web
RUN mkdir -p /app/data /cache/huggingface && chown -R app:app /app/data /cache
USER app
EXPOSE 7860
CMD ["python","-m","uvicorn","deploy.server:app","--host","0.0.0.0","--port","7860","--workers","1"]
