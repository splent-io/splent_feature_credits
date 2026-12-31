# splent_feature_credits

What things are worth and to whom, in hours, points or whatever the product counts.

A thing that offers `credits` says who earns it. Whoever may edit it says how much, in its page:

```python
register_target("submission_version", ..., offers={
    "credits": {"earned": pairs, "label": _l("Submissions")},
})
```

`pairs(user_id)` gives `(user id, item id)` for the ones that count, of everybody when it is None. With `"once": True` in the terms, its page also asks for a name, and of the things with the same one somebody earns the largest only.

`"worth": reckon` says what they are worth while nobody does, where `reckon(period_id)` gives `{item id: amount}`.

| Setting | What it is |
| --- | --- |
| `CREDITS_UNIT` | What they are, as `es:horas\|en:hours` |
| `CREDITS_UNIT_ONE` | What a single one is, as `es:hora\|en:hour` |
| `CREDITS_MAX` | Most credits one thing may be worth |
| `CREDITS_FROM_MINUTES` | A credit is an hour: what starts from measured time is worth what it took |
| `CREDITS_LIMITS` | Most credits somebody earns of each kind, as `{ submission_version = 40 }` |
| `CREDITS_REQUIRED` | The kinds that cannot be sent without them |
| `CREDITS_READERS` | The roles that see everybody's |
| `CREDITS_GIVERS` | The roles that give extra credits |

Everybody's are in `/credits/all`, with a CSV. They count in the current period, when the product has periods.
