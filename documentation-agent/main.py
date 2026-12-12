"""CLI: uv run python main.py "How do I create a dashboard?" """
import asyncio
import sys

from agent import ask, check_sources


async def run(question: str) -> int:
    result = await ask(question)
    answer, problems = check_sources(result.output)

    usage = result.usage() if callable(result.usage) else result.usage

    print("=" * 64)
    print("found:  ", answer.found_answer, "| conf:", answer.confidence_score)
    print("sources:", answer.sources or "—")
    print("-" * 64)
    print(answer.answer or "— (ответа в документации нет)")
    print("-" * 64)
    print("usage:  ", usage)
    if problems:
        print("⚠️ проблемы:")
        for p in problems:
            print("  -", p)
    print("=" * 64)

    return 0 if answer.found_answer else 2


def main() -> None:
    question = " ".join(sys.argv[1:]) or "How do I create a dashboard in Evidently?"
    raise SystemExit(asyncio.run(run(question)))


if __name__ == "__main__":
    main()