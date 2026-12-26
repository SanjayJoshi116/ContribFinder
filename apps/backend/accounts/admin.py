from typing import Any

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.db.models import QuerySet
from django.http import HttpRequest

from core.admin import NoAddDeleteAdmin
from services import accounts
from services.github.accounts import signs_in_with_github

from .models import AuditEvent, User


@admin.register(User)
class AppUserAdmin(UserAdmin[User]):
    """Django's user admin, except that a user who signs in with GitHub is never deleted or
    renamed here (the name is the sign-in key, and deleting would skip the revocation and the
    anonymized audit trail). Deactivating and reactivating go through the service."""

    actions = ("deactivate", "reactivate")

    def get_readonly_fields(self, request: HttpRequest, obj: Any = None) -> Any:
        fields = tuple(super().get_readonly_fields(request, obj))
        if obj is not None and signs_in_with_github(obj):
            fields += ("username", "is_active")
        return fields

    def has_delete_permission(self, request: HttpRequest, obj: Any = None) -> bool:
        if obj is not None and signs_in_with_github(obj):
            return False
        return super().has_delete_permission(request, obj)

    def get_actions(self, request: HttpRequest, *args: Any, **kwargs: Any) -> Any:
        # Django checks a bulk delete without looking at each user.
        actions = super().get_actions(request, *args, **kwargs)
        actions.pop("delete_selected", None)
        return actions

    @admin.action(description="Deactivate and revoke GitHub access", permissions=["change"])
    def deactivate(self, request: HttpRequest, queryset: QuerySet[User]) -> None:
        self._each(
            request, queryset.filter(is_active=True), accounts.deactivate_user, "Deactivated"
        )

    @admin.action(description="Reactivate", permissions=["change"])
    def reactivate(self, request: HttpRequest, queryset: QuerySet[User]) -> None:
        self._each(
            request, queryset.filter(is_active=False), accounts.reactivate_user, "Reactivated"
        )

    def _each(self, request: HttpRequest, users: QuerySet[User], change: Any, done: str) -> None:
        changed = [user for user in users if signs_in_with_github(user)]
        for user in changed:
            change(user)
            self.log_change(request, user, f"{done}.")  # who did it
        self.message_user(request, f"{done} {len(changed)} GitHub user(s).")


@admin.register(AuditEvent)
class AuditEventAdmin(NoAddDeleteAdmin[AuditEvent]):
    """An audit trail: read-only for staff."""

    list_display = ("created_at", "action", "outcome", "user")
    list_filter = ("action", "outcome")
    list_select_related = ("user",)
    readonly_fields = ("user", "action", "outcome", "metadata", "ip_hash", "created_at")
