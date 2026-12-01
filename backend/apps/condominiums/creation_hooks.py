"""What other apps do when a condominium is created through `create_condominium` (spec 073).

`condominiums` knows nothing about them: each app registers its function in `AppConfig.ready()`, as the person
modules do (`persons.modules`), so a new condominium gets what the administradora's standard asks for (finance: the
Conta Normal) without this app importing finance.
"""

from collections.abc import Callable

from apps.condominiums.models import Condominium

_after_creation: list[Callable[[Condominium], object]] = []


def register_after_creation(hook: Callable[[Condominium], object]) -> None:
    if hook not in _after_creation:
        _after_creation.append(hook)


def run_after_creation(condominium: Condominium) -> None:
    for hook in _after_creation:
        _ = hook(condominium)
