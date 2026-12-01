from typing import override

from django.apps import AppConfig


class FinanceConfig(AppConfig):
    name = "apps.finance"

    @override
    def ready(self) -> None:
        from apps.condominiums.creation_hooks import register_after_creation

        from . import audit
        from .services.ensure_conta_normal import ensure_conta_normal

        audit.register()
        register_after_creation(ensure_conta_normal)
