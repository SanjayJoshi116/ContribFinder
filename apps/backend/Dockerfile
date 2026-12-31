# One image for the API, Celery worker and Celery beat (different commands).
FROM python:3.12-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/opt/venv \
    PATH="/opt/venv/bin:$PATH" \
    DJANGO_SETTINGS_MODULE=config.settings.production

COPY --from=ghcr.io/astral-sh/uv:0.12 /uv /usr/local/bin/uv

WORKDIR /app
COPY pyproject.toml uv.lock ./
# Without the test and lint tools; docker-compose.yml (development) passes its own value.
ARG UV_SYNC_ARGS="--frozen --no-dev"
RUN uv sync $UV_SYNC_ARGS --no-install-project

COPY . .

# The admin's static files, served by the web server. Values for this one command only: it
# connects to nothing.
RUN DJANGO_SECRET_KEY=build REDIS_URL=redis://build python manage.py collectstatic --noinput

RUN useradd --create-home --uid 1000 app && chown -R app /app
USER app

EXPOSE 8000
CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "3"]
