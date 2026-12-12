"""Сбор вызовов инструментов из истории сообщений агента."""
from dataclasses import dataclass
from typing import Any


@dataclass
class ToolCall:
    name: str
    args: dict[str, Any]


def collect_tools(messages) -> list[ToolCall]:
    """Все вызовы инструментов, кроме final_result (это structured output)."""
    calls = []
    for m in messages:
        for p in m.parts:
            if getattr(p, "part_kind", None) != "tool-call":
                continue
            if p.tool_name == "final_result":
                continue
            calls.append(ToolCall(p.tool_name, p.args))
    return calls