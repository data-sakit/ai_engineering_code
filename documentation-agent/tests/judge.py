"""Judge: оценивает ответ агента по критериям на естественном языке."""
from dotenv import load_dotenv

load_dotenv(override=True)

from pydantic import BaseModel, Field
from pydantic_ai import Agent

from tests.cost import track
from tests.utils import collect_tools


class JudgeCriterion(BaseModel):
    criterion_description: str = Field(description="Проверяемое требование")
    passed: bool = Field(description="Выполнено ли требование")
    judgement: str = Field(description="Обоснование со ссылкой на факты из ответа")


class JudgeFeedback(BaseModel):
    criteria: list[JudgeCriterion]
    feedback: str = Field(description="Общая оценка")


judge_agent = Agent(
    "openai:gpt-4o-mini",
    instructions=(
        "You are an expert judge evaluating an AI agent's performance. "
        "Be strict and evidence-based: judge only what is in the output and tool calls."
    ),
    output_type=JudgeFeedback,
)

PROMPT_TEMPLATE = """
Evaluate the agent's performance against these criteria:
<CRITERIA>
{criteria}
</CRITERIA>

The agent's final output:
<AGENT_OUTPUT>
{output}
</AGENT_OUTPUT>

Tool calls:
<TOOL_CALLS>
{tool_calls}
</TOOL_CALLS>
""".strip()


async def assert_criteria(result, criteria: list[str]) -> JudgeFeedback:
    """Прогоняет judge и падает, если хоть один критерий не выполнен."""
    tool_calls = collect_tools(result.all_messages())

    prompt = PROMPT_TEMPLATE.format(
        criteria="\n".join(f"- {c}" for c in criteria),
        output=result.output.model_dump_json(),
        tool_calls="\n".join(str(t) for t in tool_calls) or "(нет вызовов)",
    )

    judge_result = await judge_agent.run(prompt)
    track(judge_result)
    verdict = judge_result.output

    print("\njudge feedback:", verdict.feedback)
    for c in verdict.criteria:
        print(f"  [{'OK' if c.passed else 'FAIL'}] {c.criterion_description}: {c.judgement}")
        assert c.passed, f"{c.criterion_description}: {c.judgement}"

    return verdict