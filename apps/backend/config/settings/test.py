import os

# CI's settings, not a developer's: of the repo-root .env only DATABASE_URL (the local
# PostgreSQL) is used (base.py). An explicit environment wins.
os.environ.setdefault("DJANGO_READ_DOTENV", "DATABASE_URL")

# Deterministic, non-secret values so the suite runs without a .env.
os.environ.setdefault("DJANGO_SECRET_KEY", "test-secret-key-not-for-production")
# DATABASE_URL: CI sets it; locally the .env value (above) or base.py's default.
os.environ.setdefault("TOKEN_ENCRYPTION_KEYS", "a3xvsSaVgXP5fzzK-ehE3KBhB0NR2UBdgAPViFYjPW8=")

from .base import *  # noqa: F403

CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}

PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]

# Threads get their own database connections, which cannot see a test's transaction.
# Threaded analysis is covered by a transactional test that overrides this.
DISCOVERY_ANALYSIS_CONCURRENCY = 1

GITHUB_RETRY_PAUSE_SECONDS = 0

CELERY_TASK_ALWAYS_EAGER = True
CELERY_TASK_EAGER_PROPAGATES = True

GITHUB_CLIENT_ID = "test-client-id"
GITHUB_CLIENT_SECRET = "test-client-secret"  # noqa: S105
FRONTEND_URL = "http://testserver-frontend"
GITHUB_OAUTH_REDIRECT_URI = "http://testserver/api/v1/auth/github/callback"
CORS_ALLOWED_ORIGINS = ["http://allowed.example"]
CSRF_TRUSTED_ORIGINS = ["http://allowed.example"]
