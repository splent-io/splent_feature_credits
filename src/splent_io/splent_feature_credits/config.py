"""How the product counts. [tool.splent.config] has the same defaults, and
says what each one means."""

import json
import os


def inject_config(app):
    app.config.update(
        {
            "CREDITS_UNIT": os.getenv("CREDITS_UNIT", ""),
            "CREDITS_UNIT_ONE": os.getenv("CREDITS_UNIT_ONE", ""),
            "CREDITS_MAX": float(os.getenv("CREDITS_MAX", "100")),
            "CREDITS_FROM_MINUTES": os.getenv("CREDITS_FROM_MINUTES", "").lower()
            in ("1", "true", "yes", "on"),
            "CREDITS_LIMITS": json.loads(os.getenv("CREDITS_LIMITS") or "{}"),
            "CREDITS_REQUIRED": os.getenv("CREDITS_REQUIRED", ""),
            "CREDITS_READERS": os.getenv("CREDITS_READERS", ""),
            "CREDITS_GIVERS": os.getenv("CREDITS_GIVERS", ""),
        }
    )
