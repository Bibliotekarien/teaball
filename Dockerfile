# uv från den officiella imagen, låst som tagg@digest (OCI-index):
# oföränderlig och ingen pip i kedjan. Ett eget FROM-steg och inte
# COPY --from=<image>, eftersom Dependabots docker-post bara läser FROM-rader;
# så bumpas uv som andra images.
FROM ghcr.io/astral-sh/uv:0.13.10@sha256:a3ea1357342c1a4bf9a0c53a3deb1b55379aefa037338d8113d5771efa01774f AS uv

# Pinnad på digest (3.12-slim, hämtad 2026-08-25) — bumpa medvetet, inte via
# oannonserad :latest-glidning.
FROM python:3.12-slim@sha256:5e2bdb1b0d542d5039cffb8181c65930093949194a65c365dfb1b0fe13a4fa5b

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    UV_NO_CACHE=1 \
    UV_PYTHON_DOWNLOADS=never \
    PATH="/srv/teaball/.venv/bin:$PATH"

WORKDIR /srv/teaball

# WeasyPrint (PDF-exporten) renderar text via Pango; slim-imagen saknar både
# biblioteken och typsnitt. Liberation Sans ger rapporterna Arial-metrik.
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
       libpango-1.0-0 libpangoft2-1.0-0 libharfbuzz-subset0 fonts-liberation \
    && rm -rf /var/lib/apt/lists/*

# Beroendena installeras exakt från uv.lock — samma versioner som CI provar
# (uv sync --locked i .github/workflows/tests.yml). --locked avbryter bygget
# om låsfilen inte stämmer med pyproject.toml i stället för att lösa om.
# UV_PYTHON_DOWNLOADS=never håller imagens egen Python 3.12 som tolk.
# venv:en ligger först i PATH, så CMD:ns uvicorn, healthcheckens python3 och
# `docker compose exec web python scripts/...` alla kör med de låsta paketen.
#
# uv-binären kommer från steget "uv" överst (se kommentaren där).
COPY --from=uv /uv /usr/local/bin/uv

# Beroendelagret cachas tills pyproject.toml/uv.lock ändras.
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-install-project

COPY app ./app
COPY db ./db
COPY static ./static
COPY scripts ./scripts
# Bundled seed data (DiVA members etc.) so the import scripts work in the
# container. .dockerignore keeps local dev databases in data/ out of the image.
COPY data ./data

# Projektet självt (package = false i pyproject: inget att installera i dag,
# men steget kontrollerar låsfilen igen och följer grib-ranker:s mönster).
RUN uv sync --locked --no-dev

# Service user per platform convention (SERVER_LAYOUT.md UID allocation).
# Appen skriver bara i /data (DB_PATH i båda compose-filerna). Kod och venv
# ägs av root och är bara läsbara för appuser, så en komprometterad process
# kan inte skriva om installerade paket.
RUN mkdir -p /data \
    && groupadd --gid 1505 appuser \
    && useradd --uid 1505 --gid 1505 --no-create-home appuser \
    && chown -R appuser:appuser /data
USER appuser

EXPOSE 8000
# --proxy-headers: scheme/host from the edge (Secure cookies, Matomo URLs).
# Which peers may set X-Forwarded-For is FORWARDED_ALLOW_IPS, read by uvicorn
# itself. With "*" uvicorn takes the LEFTMOST address — right behind
# edge-Caddy (which overwrites the header), with no host ports, as in
# docker-compose.prod.yml. With a list of addresses
# or networks it walks from the right and takes the first untrusted one,
# which holds even behind a proxy that appends to a client-sent header;
# docker-compose.standalone.yml sets that. The login throttle and Matomo
# count per client IP, so this decides whether a client can fake its own.
# The access log is on: members' tokens in GET /svara/<token> are masked by
# app/accesslog.py before the line is written (the platform pattern — mask,
# don't turn off; bibliotekarien-platform LOGGNING.md).
ENV FORWARDED_ALLOW_IPS="*"
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", \
     "--proxy-headers"]
