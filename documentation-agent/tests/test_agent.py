"""Тесты поведения агента: находит / отказывает / не врёт в источниках."""
import pytest

from agent import RAGAnswer, ask, check_sources
from tests.cost import track
from tests.judge import assert_criteria
from tests.utils import collect_tools


@pytest.mark.asyncio
async def test_agent_finds_dashboard_answer():
    result = await ask("How do I create a dashboard in Evidently?")
    track(result)

    answer = result.output
    assert isinstance(answer, RAGAnswer)
    assert answer.found_answer is True
    assert answer.answer
    assert answer.sources
    assert 0.0 <= answer.confidence_score <= 1.0

    _, problems = check_sources(answer)
    assert not any("Выдуманные" in p for p in problems)


@pytest.mark.asyncio
async def test_agent_refuses_out_of_domain():
    result = await ask("how do I cook borscht?")
    track(result)

    answer = result.output
    assert answer.found_answer is False
    assert answer.answer in (None, "")
    assert answer.sources == []
    assert answer.confidence_score == 0.0


def test_check_sources_removes_fake_files():
    fake = RAGAnswer(
        answer="x",
        found_answer=True,
        sources=["platform/dashboard_overview.mdx", "platform/definitely_fake.mdx"],
        confidence_score=0.9,
    )
    fixed, problems = check_sources(fake)

    assert "platform/dashboard_overview.mdx" in fixed.sources
    assert "platform/definitely_fake.mdx" not in fixed.sources
    assert any("Выдуманные" in p for p in problems)


@pytest.mark.asyncio
async def test_agent_uses_search_tool():
    result = await ask("How do I create a dashboard in Evidently?")
    track(result)

    calls = collect_tools(result.all_messages())

    assert calls, "агент ответил без единого вызова инструмента"

    names = [c.name for c in calls]
    assert set(names) <= {"search", "get_file"}, f"неожиданные инструменты: {names}"
    assert names[0] == "search", f"первым должен быть search, а было {names}"
    assert "query" in calls[0].args
    assert "dashboard" in str(calls[0].args).lower()


@pytest.mark.asyncio
async def test_answer_quality_by_judge():
    result = await ask("How do I create a dashboard in Evidently?")
    track(result)

    await assert_criteria(result, [
        "the answer explains how to create a dashboard in Evidently",
        "the answer cites at least one documentation source",
        "the agent used the search tool at least once",
        "the answer does not invent facts beyond the retrieved sources",
    ])
@pytest.mark.asyncio
async def test_long_question_is_rejected():
    with pytest.raises(ValueError, match="слишком длинный"):
        await ask("x" * 2000)