FROM python:3.12-slim-bookworm
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PLAYWRIGHT_BROWSERS_PATH=/opt/playwright-browsers
WORKDIR /opt/keyless
COPY pyproject.toml README.md LICENSE THIRD_PARTY.md ./
COPY src ./src
RUN apt-get update && apt-get install -y --no-install-recommends libatomic1 \
    && pip install --no-cache-dir . && python -m playwright install --with-deps chromium \
    && useradd --create-home --uid 10001 --shell /bin/sh keyless \
    && mkdir -p /work && chown keyless:keyless /work \
    && rm -rf /var/lib/apt/lists/*
USER keyless
WORKDIR /work
ENTRYPOINT ["keyless-browser"]
CMD ["doctor"]
