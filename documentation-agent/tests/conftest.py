"""Загружаем .env до создания агентов во время импорта тестов."""
from dotenv import load_dotenv
import pytest
from tests.cost import TOTAL
load_dotenv(override=True)

@pytest.fixture(scope="session", autouse=True)
def report_cost():
    yield
    print("\n" + "=" * 50)
    print("СТОИМОСТЬ ПРОГОНА")
    print(f"  запросов:   {TOTAL['requests']}")
    print(f"  токенов:    {TOTAL['input_tokens']} in / {TOTAL['output_tokens']} out")
    print(f"  стоимость:  ${TOTAL['cost']}")
    print("=" * 50)