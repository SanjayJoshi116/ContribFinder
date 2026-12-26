from typing import Any

from django.core.management.base import BaseCommand

from services.github.accounts import reencrypt_credentials


class Command(BaseCommand):
    help = (
        "Encrypt every stored GitHub credential with the newest key of TOKEN_ENCRYPTION_KEYS, so "
        "that an old key can be dropped. Prints counts only. Safe to run again."
    )

    def handle(self, *args: Any, **options: Any) -> None:
        counts = reencrypt_credentials()
        self.stdout.write(
            f"{counts['reencrypted']} re-encrypted, {counts['current']} already used the newest "
            f"key, {counts['unreadable']} unreadable (those users must sign in again)."
        )
