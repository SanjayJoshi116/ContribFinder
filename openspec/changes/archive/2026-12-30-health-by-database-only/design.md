## Context

`HealthView` answers 503 when the database or Redis is not reachable. `recover_stale_jobs` stores the time of its run in the cache, and `check_background_work` compares it with three intervals. `CELERY_BEAT_SCHEDULE` holds six tasks, each with a plain number of seconds as its interval: every 5, 15, 30 and 60 minutes, and two once a day.

## Goals / Non-Goals

**Goals:** a load balancer keeps a web server that works; a periodic task that stopped is noticed.

**Non-Goals:** a page or command that lists the last runs, separate addresses for "alive" and "ready", alerting, telling whether a task that succeeded did something useful (without GitHub credentials the backlog task succeeds and does nothing; it logs a warning).

## Decisions

**D1. 503 only when the database is unavailable.** `status` stays `degraded` when either is, so a monitor that reads the body sees both.

**D2. One Celery signal records every periodic task.** A `task_success` receiver in `config/celery.py`, next to the startup signals, stores the time for tasks named in `CELERY_BEAT_SCHEDULE`. A failed or expired run sends no such signal. The call in `recover_stale_jobs` goes away. A new periodic task is covered without a further step.
Alternative: a call in each task. Five more lines, and the next task forgets it.

**D3. The job recovery starts the clock of the others.** When it is recorded, it also stores the current time for every periodic task without a record (`cache.add`, which never replaces one). So a task that never succeeded turns late after three of its intervals, a fresh deployment is `ok`, and an emptied cache starts counting again. The job recovery itself gets no such start: without a real run the answer stays `unknown`.
Alternative: start the clock when the scheduler starts. Then a missing worker would look fine for the first 15 minutes.

**D4. The answer reads all times in one request to the cache (`get_many`).** No second wait when Redis is down, as today.

**D5. The job recovery logs a warning with the names of late tasks,** every five minutes while it lasts. Logging in the health answer would write a line per probe, and anyone can trigger that.

## Risks / Trade-offs

- [A monitor that alerts on 503 no longer notices a Redis outage] → The README says to read `status`; nothing is deployed yet.
- [A computer that was off for days] → The scheduler keeps its last runs in a file and starts overdue tasks at once, so `late` lasts minutes.
- [Tests that call the task function directly record nothing, as no signal is sent] → They run the task through Celery (`apply`).

## Migration Plan

None. The old cache key is no longer read; `background_work` is `unknown` until the first job recovery, at most five minutes.
