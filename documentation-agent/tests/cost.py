"""Суммарная стоимость API за прогон тестов."""
from decimal import Decimal

TOTAL = {
    "cost": Decimal("0"),
    "requests": 0,
    "input_tokens": 0,
    "output_tokens": 0,
}


def track(result):
    """Добавляет usage одного вызова в суммарный счётчик."""
    usage = result.usage() if callable(result.usage) else result.usage

    TOTAL["cost"] += getattr(usage, "cost", Decimal("0")) or Decimal("0")
    TOTAL["requests"] += getattr(usage, "requests", 0) or 0
    TOTAL["input_tokens"] += getattr(usage, "input_tokens", 0) or 0
    TOTAL["output_tokens"] += getattr(usage, "output_tokens", 0) or 0
    return usage