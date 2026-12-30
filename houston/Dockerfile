FROM python:3.15-slim

WORKDIR /app

# System deps for Pillow and healthcheck
# hadolint ignore=DL3008 - slim image; pin drifts with Debian point releases
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    openssl \
    libjpeg62-turbo \
    zlib1g \
    && rm -rf /var/lib/apt/lists/*

# Runtime dependencies only (test deps stay out of the image)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Application code (see .dockerignore – tests and artifacts are excluded)
COPY . .

# Non-root user for security
RUN useradd -m -u 1000 appuser \
    && mkdir -p /app/uploads /app/certs \
    && chown -R appuser:appuser /app \
    && chmod -R a+rX /app
USER appuser

ARG ROOM_VERSION=dev
LABEL org.kidsgalaxy.version="${ROOM_VERSION}"

# The update script of version 1.3.0 does not know the folder houston/. It would start the
# room without its cards, and no tablet could connect. It stops here, before it touches the
# program that runs.
ARG ROOM_SCRIPTS=""
RUN if [ "$ROOM_SCRIPTS" = "kids-galaxy-pi-server" ]; then \
      echo "This room comes from version 1.3.0. It still runs, and nothing changed."; \
      echo "Paste this line to go on: bash scripts/update_room.sh --rebuild"; \
      exit 1; \
    fi

EXPOSE 8000

HEALTHCHECK --interval=10s --timeout=5s --start-period=10s --retries=3 \
  CMD curl -f http://localhost:8000/health || exit 1

# Backstop if a stream is still open when the process is asked to stop.
# The default wait is forever, so Docker's 10s stop timeout SIGKILLs the
# process and can leave the projector holding a silent socket.
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--timeout-graceful-shutdown", "3"]
