from decimal import Decimal, InvalidOperation

from flask import current_app
from flask_babel import format_decimal
from flask_babel import gettext as _
from splent_framework.i18n import localized


class CreditRefused(ValueError):
    """What is wrong, in words for whoever tried."""


def unit() -> str:
    return localized(current_app.config.get("CREDITS_UNIT"), _("credits"))


def number(amount) -> str:
    """``2,5``."""
    return format_decimal(amount, "#,##0.##")


def shown(amount) -> str:
    """``2,5 horas``, and ``1 hora``."""
    one = localized(current_app.config.get("CREDITS_UNIT_ONE"), "")
    if not one and not current_app.config.get("CREDITS_UNIT"):
        one = _("credit")
    return f"{number(amount)} {one if one and amount == 1 else unit()}"


def read_amount(text, most: Decimal | None = None) -> Decimal:
    """What was written, with a comma or a point, to the hundredth."""
    try:
        amount = Decimal(str(text or "").strip().replace(",", "."))
    except InvalidOperation:
        raise CreditRefused(_("Write how much, as 2.5.")) from None
    if most is None:
        most = Decimal(str(current_app.config["CREDITS_MAX"]))
    if not amount.is_finite():
        raise CreditRefused(_("Write how much, as 2.5."))
    if not 0 <= amount <= most:
        raise CreditRefused(_("It goes from 0 to %(most)s.", most=shown(most)))
    if amount != amount.quantize(Decimal("0.01")):
        raise CreditRefused(_("Write how much, as 2.5."))
    return amount
