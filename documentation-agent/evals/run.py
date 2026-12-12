
"""Пакетный прогон: доля правильных ответов на наборе вопросов."""
import asyncio
import json
import sys
from decimal import Decimal
from pathlib import Path

# Корень проекта в sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from agent import ask, check_sources
from tools import _norm_name

QUESTIONS_FILE = Path(__file__).parent / "questions.json"


async def run_one(item):
    result = await ask(item["question"])
    answer, problems = check_sources(result.output)

    usage = result.usage() if callable(result.usage) else result.usage
    cost = getattr(usage, "cost", None) or Decimal("0")

    expect_found = item["expect_found"]
    found_ok = answer.found_answer == expect_found

    expected = item.get("expected_sources")
    if expected is None and item.get("expected_source"):
        expected = [item["expected_source"]]

    source_ok = True
    if expected and expect_found:
        sources = {_norm_name(s) for s in answer.sources}
        source_ok = any(_norm_name(e) in sources for e in expected)

    return {
        "question": item["question"],
        "found": answer.found_answer,
        "found_ok": found_ok,
        "source_ok": source_ok,
        "sources": answer.sources,
        "problems": problems,
        "cost": cost,
    }


async def main():
    items = json.loads(QUESTIONS_FILE.read_text(encoding="utf-8"))
    rows = []

    for item in items:
        row = await run_one(item)
        rows.append(row)

        mark = "OK  " if row["found_ok"] and row["source_ok"] else "FAIL"

        print(
            f"[{mark}] {row['question'][:52]:52} "
            f"found={row['found']} sources={len(row['sources'])}"
        )

    total = len(rows)
    found_ok = sum(r["found_ok"] for r in rows)
    source_ok = sum(r["source_ok"] for r in rows)
    cost = sum((r["cost"] for r in rows), Decimal("0"))

    print("-" * 64)
    print(f"точность found_answer: {found_ok}/{total} = {found_ok / total:.0%}")
    print(f"проверка источников:   {source_ok}/{total} = {source_ok / total:.0%}")
    print(f"стоимость прогона:     ${cost}")

    fails = [r for r in rows if not (r["found_ok"] and r["source_ok"])]

    if fails:
        print("\nпровалы:")

        for r in fails:
            print(f"  - {r['question']}")
            print(f"    found={r['found']} sources={r['sources']}")

            for p in r["problems"]:
                print(f"    ⚠️ {p}")


if __name__ == "__main__":
    asyncio.run(main())
