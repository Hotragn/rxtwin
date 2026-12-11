# RxTwin: the read-only API and the static site from one container.
# Build: docker build -t rxtwin .    Run: docker run --rm -p 8000:8000 rxtwin    Then open http://localhost:8000

# Stage 1: Relate 1.6.0 from the official release, with the signature, version line and SHA-256 checked.
FROM python:3.13-slim AS relate
RUN apt-get update \
 && apt-get install -y --no-install-recommends ca-certificates curl openssh-client \
 && rm -rf /var/lib/apt/lists/*
COPY scripts/install-relate.sh /tmp/install-relate.sh
RUN bash /tmp/install-relate.sh /opt/relate/bin

# Stage 2: the pinned Python packages in their own virtual environment.
FROM python:3.13-slim AS deps
RUN python -m venv /opt/venv
COPY requirements.txt /tmp/requirements.txt
RUN /opt/venv/bin/pip install --no-cache-dir -r /tmp/requirements.txt

# Stage 3: the runtime. No compilers, no curl, a non-root user, a read-only store.
FROM python:3.13-slim
LABEL org.opencontainers.image.title="RxTwin" \
      org.opencontainers.image.description="Different company. Same plant. A backup-source check on one Relate graph of FDA labels and factories." \
      org.opencontainers.image.licenses="Apache-2.0"
ENV PATH="/opt/venv/bin:/opt/relate/bin:$PATH" \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/srv/rxtwin \
    RXTWIN_STORE=/srv/rxtwin/store/rxtwin.rl \
    RXTWIN_WEB=/srv/rxtwin/web
COPY --from=relate /opt/relate /opt/relate
COPY --from=deps /opt/venv /opt/venv
RUN useradd --system --uid 10001 --home-dir /nonexistent --shell /usr/sbin/nologin rxtwin
WORKDIR /srv/rxtwin
# Owned by root and not writable by the server user: the store is opened read-only, and what-if runs on a temp copy.
COPY pyproject.toml ./
COPY rxtwin/ rxtwin/
COPY store/rxtwin.rl store/rxtwin.rl
COPY web/ web/
USER rxtwin
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
  CMD ["python", "-c", "import json,sys,urllib.request; r=urllib.request.urlopen('http://127.0.0.1:8000/api/health', timeout=4); sys.exit(0 if r.status == 200 and json.load(r).get('relate') else 1)"]
CMD ["uvicorn", "rxtwin.api:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers"]
