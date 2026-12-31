"""Who sees everybody's and who gives. The administrators do both, and so
does whoever has one of the roles of the product, over whatever it is."""

from flask import current_app
from splent_framework.periods import current_period
from splent_framework.roles import ADMIN_ROLES, roles_anywhere


def setting_list(name: str) -> list[str]:
    value = current_app.config.get(name) or []
    items = value.split(",") if isinstance(value, str) else value
    return [str(item).strip() for item in items if str(item).strip()]


def _has(user, setting: str) -> bool:
    if not user.is_authenticated or not user.active:
        return False
    roles = setting_list(setting)
    return user.has_role(*ADMIN_ROLES, *roles) or bool(
        (roles_anywhere(user) or set()).intersection(roles)
    )


def can_read_all(user) -> bool:
    return _has(user, "CREDITS_READERS")


def can_give(user) -> bool:
    return _has(user, "CREDITS_GIVERS")


def can_limit(user) -> bool:
    """Where there are periods: without them, the product says the limits."""
    return (
        user.is_authenticated
        and user.has_role(*ADMIN_ROLES)
        and current_period() is not None
    )
