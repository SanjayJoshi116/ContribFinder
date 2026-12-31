## Context

One image runs the API, worker and scheduler. The build argument `UV_SYNC_ARGS` is `--frozen` by default, which includes the development tools; Compose passes the same value itself. `STATIC_ROOT` is set, `collectstatic` is run nowhere. Compose mounts the source over `/app`, so files collected in the image are hidden there; `runserver` serves them in development. With an isolated install without development tools, the production settings and all addresses load (tried), so no hidden dependency is known.

## Goals / Non-Goals

**Goals:** the image that a deployment would use is started for every change.

**Non-Goals:** publishing the image; a production image of the web app; tests inside the image; a worked deployment with a proxy.

## Decisions

**D1. WhiteNoise, in `production.py` only.** Development keeps `runserver`, and tests need no collected files. It stands after `ResponseHeadersMiddleware` in the list, so its answers get the security headers; right after `SecurityMiddleware`, as its manual suggests, they would have no Content Security Policy.
Alternative: a documented step for the web server in front. One more thing to forget, and the admin gets few requests, so speed does not matter.

**D2. Django's plain storage, without hashed names.** Files get a short cache time. Hashed names would make each page fail when a file is missing from the list.

**D3. `collectstatic` is a build step with throwaway values** for `DJANGO_SECRET_KEY` and `REDIS_URL`, given only to that one command. It connects to nothing, and nothing of it stays in the image's environment. `.dockerignore` gets `staticfiles`, so that a local copy never enters.

**D4. The default build argument becomes `--frozen --no-dev`.** Compose passes `--frozen` already and needs no change.

**D5. The CI job uses `docker build` and `docker run --network host`** next to PostgreSQL and Redis as services, as in the backend job. Not Compose: that file is for development, with mounts and `runserver`. The encryption key and the secret key are made in the job. Addresses are `https://app.example.com`, so the job also passes with the stricter start checks of `production-start-safeguards`, in whichever order the two are built.

**D6. One question proves queue, worker and scheduler together.** With `JOB_RECOVERY_INTERVAL_SECONDS=5` the health address reports `background_work: ok` as soon as a scheduled task has run. The job asks for it for up to a minute. The style file is asked for with `X-Forwarded-Proto: https` and `NUM_PROXIES=1`, as behind a proxy.

## Risks / Trade-offs

- [The job cannot be tried on the owner's machine, which has no Docker] → The first run on a pull request is the test. Prove once that it can fail, by a commit on that branch that breaks the worker.
- [One more job that can fail for outside reasons, such as image downloads] → It becomes a required check only after a few quiet weeks, by the owner.
- [The scheduler writes its state file into the working directory] → The job and the README pass a path in `/tmp`, as Compose does.
- [`/static/` must reach Django through the proxy] → One line in the README.
