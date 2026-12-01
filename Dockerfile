# ---- Build stage: install dependencies ----
FROM python:3.12-slim AS builder
WORKDIR /build
COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

# ---- Runtime stage: small image, non-root user ----
FROM python:3.12-slim
WORKDIR /srv
RUN useradd --create-home --uid 1000 appuser
COPY --from=builder /install /usr/local
COPY app/ app/
COPY simulator/ simulator/
USER appuser
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=3s CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')"
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
