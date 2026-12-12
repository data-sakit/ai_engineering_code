"""Оценка правильности ответов судьёй: не «нашёл ли», а «верно ли ответил»."""
import asyncio
import json
import sys
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from pydantic import BaseModel, Field
from pydantic_ai import Agent

from agent import ask
from tools import get_file

QUESTIONS_FILE = Path(__file__).parent / "questions.json"


class QualityVerdict(BaseModel):
    answer_is_supported: bool = Field(description="Ответ опирается на приведённые источники")
    answers_the_question: bool = Field(description="Ответ отвечает именно на заданный вопрос")
    invents_facts: bool = Field(description="Есть ли факты, которых нет в источниках")
    reason: str = Field(description="Короткое обоснование")


judge = Agent(
    "openai:gpt-4o-mini",
    instructions=(
        "You judge whether an assistant's answer is supported by the provided "
        "documentation excerpts. Be strict: any fact not present in sources counts as invented."
    ),
    output_type=QualityVerdict,
)

PROMPT = """
QUESTION:
{question}

ANSWER:
{answer}

SOURCES (excerpts):
{sources}
""".strip()


def load_source(src: str) -> str:
    text = get_file(src)
    if text.startswith("File not found"):
        text = get_file("docs/" + src)
    return text


async def main():
    all_items = json.loads(QUESTIONS_FILE.read_text(encoding="utf-8"))
    items = [i for i in all_items if i["expect_found"]]

    total = Decimal("0")
    results = []

    for item in items:
        result = await ask(item["question"])
        answer = result.output

        u = result.usage() if callable(result.usage) else result.usage
        total += getattr(u, "cost", None) or Decimal("0")

        if not answer.found_answer:
            results.append((item["question"], False, "found_answer=False"))
            print(f"[FAIL] {item['question'][:50]:50} не нашёл ответ")
            continue

        excerpts = []
        for src in answer.sources[:2]:
            excerpts.append(f"--- {src} ---\n{load_source(src)[:2000]}")

        jr = await judge.run(PROMPT.format(
            question=item["question"],
            answer=answer.answer or "",
            sources="\n\n".join(excerpts) or "(нет источников)",
        ))
        u2 = jr.usage() if callable(jr.usage) else jr.usage
        total += getattr(u2, "cost", None) or Decimal("0")

        v = jr.output
        ok = v.answer_is_supported and v.answers_the_question and not v.invents_facts
        results.append((item["question"], ok, v.reason))
        print(f"[{'OK  ' if ok else 'FAIL'}] {item['question'][:50]:50} {v.reason[:70]}")

    good = sum(1 for _, ok, _ in results if ok)
    print("-" * 64)
    print(f"корректных ответов: {good}/{len(results)} = {good / len(results):.0%}")
    print(f"стоимость: ${total}")


if __name__ == "__main__":
    asyncio.run(main())