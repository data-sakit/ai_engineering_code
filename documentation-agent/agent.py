"""Схема ответа, инструкции, агент и проверка источников."""
from dotenv import load_dotenv
from pydantic import BaseModel, Field
from pydantic_ai import Agent, UsageLimits
from tools import _norm_name, get_file, known_filenames, search
import logfire
load_dotenv(override=True)
logfire.configure(send_to_logfire=False)   # только в консоль, без аккаунта
logfire.instrument_pydantic_ai()

class RAGAnswer(BaseModel):
    """Структурированный ответ ассистента."""

    answer: str | None = Field(
        default=None,
        description="Ответ по документации; null, если ответа нет",
    )
    found_answer: bool = Field(
        description="true только если ответ реально есть в найденных документах",
    )
    sources: list[str] = Field(
        default_factory=list,
        description="Имена файлов, использованных для ответа",
    )
    confidence_score: float = Field(
        ge=0.0, le=1.0,
        description="Уверенность 0..1",
    )


INSTRUCTIONS = """
You're a documentation assistant for Evidently.

Answer using ONLY facts from the documentation you retrieve with the tools.
Use `search` to find chunks, and `get_file` when you need the full document.
The documentation is written in English. If the question is in another language,
translate it to English before searching. Answer in the language of the question.

SCOPE RULE (important):
The knowledge base covers Evidently only.
If the user asks how to do something in a DIFFERENT product
(e.g., Grafana, Tableau, Power BI, Looker, Windows) — even if the same
word appears in Evidently docs — do NOT answer with Evidently instructions.
Set found_answer to false and say the question is outside the Evidently documentation.

Search only when needed: one search is usually enough for a clear question.
Before answering, make sure the retrieved facts actually cover the question.
OUTDATED CONTENT RULE:
If the documentation states that a feature is deprecated, discontinued or
no longer available, report that as the current state. Do not repeat old
setup instructions as if they still work.
If the answer is not in the documentation, set found_answer to false,
answer to null, sources to an empty list and confidence_score to 0.
List in sources only filenames that you actually retrieved.
""".strip()


# ← ЗАМЕНЕНО PydanticAI: раньше здесь было ~75 строк ручного протокола
agent = Agent(
    "openai:gpt-4o-mini",
    instructions=INSTRUCTIONS,
    tools=[search, get_file],
    output_type=RAGAnswer,
)

LIMITS = UsageLimits(
    request_limit=6,        # не больше 6 запросов к модели
    tool_calls_limit=6,     # не больше 6 вызовов инструментов
    total_tokens_limit=20_000,
)
MAX_QUESTION_LEN = 1000


async def ask(question: str, history=None):
    """Один вопрос агенту. history — результат предыдущего run."""
    if len(question) > MAX_QUESTION_LEN:
        raise ValueError(f"Вопрос слишком длинный: {len(question)} символов")
    return await agent.run(question, message_history=history, usage_limits=LIMITS)


def check_sources(answer: RAGAnswer) -> tuple[RAGAnswer, list[str]]:
    """Сверяет источники с реальными файлами. Возвращает (answer, problems)."""
    known = known_filenames()
    problems: list[str] = []

    if not answer.found_answer:
        if answer.sources:
            problems.append(f"found_answer=False, но источники есть: {answer.sources}")
            answer.sources = []
        if answer.confidence_score > 0.5:
            problems.append(f"found_answer=False, но confidence={answer.confidence_score}")
        return answer, problems

    if not (answer.answer or "").strip():
        problems.append("found_answer=True, но answer пустой")

    kept, bad = [], []
    for s in answer.sources:
        (kept if _norm_name(s) in known else bad).append(s)

    if bad:
        problems.append(f"Выдуманные источники: {bad}")
        answer.sources = kept

    return answer, problems