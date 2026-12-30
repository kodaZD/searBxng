# syntax=docker/dockerfile:1
# Build stage: searBxng's Blood core (replaces the former Rust core binary).
FROM fedora:44 AS build
RUN dnf install -y --setopt=install_weak_deps=False \
      ca-certificates curl tar gzip git clang lld findutils \
    && dnf clean all
RUN curl -fsSL https://raw.githubusercontent.com/anomalyco/blood/HEAD/tools/install/install.sh -o /tmp/install-blood.sh \
    && sh /tmp/install-blood.sh
ENV PATH="/root/.blood/bin:${PATH}"
WORKDIR /app/blood-core
COPY blood-core/package.blood blood-core/package.lock ./
COPY blood-core/src ./src
RUN mkdir -p /out && blood build -o /out/searbxng

# Runtime stage
FROM fedora:44
RUN dnf install -y --setopt=install_weak_deps=False ca-certificates poppler-utils poppler-data \
    && dnf clean all \
    && useradd --system --uid 10001 --create-home searbxng
WORKDIR /app
COPY --chmod=755 --from=build /out/searbxng /usr/local/bin/searbxng
RUN printf '%s\n' \
    '#!/usr/bin/env bash' \
    'set -euo pipefail' \
    'host="${HEALTHCHECK_HOST:-127.0.0.1}"' \
    'port="${SEARBXNG_PORT:-${SEARXNG_PORT:-29483}}"' \
    'req() {' \
    '  timeout 4 bash -c '\''exec 3<>"/dev/tcp/$1/$2"; printf "GET /%s HTTP/1.0\r\nHost: %s\r\n\r\n" "$3" "$1" >&3; head -n 1 <&3; exec 3<&- 3>&-'\'' _ "$host" "$port" "$1"' \
    '}' \
    's=$(req healthz); [[ "$s" == *" 200 "* ]] || exit 1' \
    's=$(req readyz); [[ "$s" == *" 200 "* || "$s" == *" 503 "* ]] || exit 1' \
    > /usr/local/bin/healthcheck.sh \
 && chmod 755 /usr/local/bin/healthcheck.sh
COPY --chmod=644 LICENSE NOTICE /app/
USER searbxng
ENV SEARBXNG_PORT=29483
ENV SEARXNG_PORT=29483
ENV PORT=29483
EXPOSE 29483
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 CMD ["/usr/local/bin/healthcheck.sh"]
ENTRYPOINT ["/usr/local/bin/searbxng"]
