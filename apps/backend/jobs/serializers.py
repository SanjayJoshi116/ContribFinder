from typing import Any

from django.utils import timezone
from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from services.job_guard import is_stalled, is_waiting
from services.job_progress import step_progress
from services.jobs import STEPS_BY_JOB_TYPE

from .models import SyncJob


class JobProgressSerializer(serializers.Serializer[dict[str, int]]):
    done = serializers.IntegerField()
    total = serializers.IntegerField()


class SyncJobSerializer(serializers.ModelSerializer[SyncJob]):
    """Public view of a job. ``metadata`` and ``error_detail`` stay internal. ``stalled``: RUNNING
    with no heartbeat for ``SYNC_STALE_AFTER_SECONDS`` (its worker died); reading changes
    nothing, recovery still resumes it. ``waiting``: due for over a minute and not picked up.
    ``retry_at``: when a RETRYING job runs again, or from when a job that failed on a rate limit is
    worth starting again. ``progress``: units done of the running step, the only part of
    ``metadata`` shown; null for a step without units."""

    steps = serializers.DictField(child=serializers.ChoiceField(choices=SyncJob.StepState.choices))
    stalled = serializers.SerializerMethodField()
    waiting = serializers.SerializerMethodField()
    progress = serializers.SerializerMethodField()

    class Meta:
        model = SyncJob
        fields = [
            "id",
            "job_type",
            "status",
            "steps",
            "attempts",
            "error_code",
            "created_at",
            "started_at",
            "completed_at",
            "retry_at",
            "stalled",
            "waiting",
            "progress",
        ]
        read_only_fields = fields

    @extend_schema_field(serializers.BooleanField())
    def get_stalled(self, instance: SyncJob) -> bool:
        return is_stalled(instance, timezone.now())

    @extend_schema_field(serializers.BooleanField())
    def get_waiting(self, instance: SyncJob) -> bool:
        return is_waiting(instance, timezone.now())

    @extend_schema_field(JobProgressSerializer(allow_null=True))
    def get_progress(self, instance: SyncJob) -> dict[str, int] | None:
        return step_progress(instance)

    def to_representation(self, instance: SyncJob) -> dict[str, Any]:
        data = super().to_representation(instance)
        # Jobs created before a step existed report it as pending, in step order.
        order = STEPS_BY_JOB_TYPE.get(instance.job_type, ())
        data["steps"] = {**dict.fromkeys(order, SyncJob.StepState.PENDING.value), **data["steps"]}
        return data


class SyncCoverageSerializer(serializers.Serializer[dict[str, object]]):
    """What the last completed sync read. ``repositories_truncated``: GitHub's list was cut off,
    so the total is a minimum. ``contributions_incomplete``: GitHub's search for them timed out.
    Null counts: the step ended before it knew them."""

    repositories_total = serializers.IntegerField()
    repositories_read = serializers.IntegerField()
    repositories_unreadable = serializers.IntegerField()
    repositories_truncated = serializers.BooleanField()
    manifests_total = serializers.IntegerField(allow_null=True)
    manifests_read = serializers.IntegerField(allow_null=True)
    contributed_total = serializers.IntegerField(allow_null=True)
    contributed_read = serializers.IntegerField(allow_null=True)
    contributions_incomplete = serializers.BooleanField()
    unfinished_steps = serializers.ListField(child=serializers.CharField())


class SyncStatusSerializer(serializers.Serializer[dict[str, object]]):
    """``analysis``: the latest analysis that ran on its own, outside a sync."""

    job = SyncJobSerializer(allow_null=True)
    analysis = SyncJobSerializer(allow_null=True)
    last_synced_at = serializers.DateTimeField(allow_null=True)
    coverage = SyncCoverageSerializer(allow_null=True)


class DataVersionsSerializer(serializers.Serializer[object]):
    """When each derived data area last changed; null when the area holds no data."""

    github = serializers.DateTimeField(allow_null=True)
    profile = serializers.DateTimeField(allow_null=True)
    recommendations = serializers.DateTimeField(allow_null=True)
