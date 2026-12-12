"""Данные, чанки, индекс и инструменты.

CORE  — не меняется при переносе в другой проект.
DOMAIN — меняется под предметную область (источник документов).
"""
import json
import re
from pathlib import Path

from gitsource import GithubRepositoryDataReader
from minsearch import Index

CHUNK_SIZE = 3000
CHUNK_STEP = 1500
NUM_RESULTS = 5

CACHE = Path(".cache")
DOCS_JSON = CACHE / "docs.json"


def _norm_name(name: str) -> str:
    """Приводит имя файла к сравнению: без ./ и docs/, в нижнем регистре."""
    s = (name or "").strip().replace("\\", "/").lower()
    s = re.sub(r"^(\./)+", "", s)
    s = re.sub(r"^docs/", "", s)
    return s


def download_documentation_data(force: bool = False) -> list[dict]:
    """Скачивает документацию и парсит её. Второй запуск — из .cache/."""
    if DOCS_JSON.exists() and not force:
        return json.loads(DOCS_JSON.read_text(encoding="utf-8"))

    reader = GithubRepositoryDataReader(
        repo_owner="evidentlyai",
        repo_name="docs",
        allowed_extensions={"md", "mdx"},
    )
    docs = [f.parse() for f in reader.read()]

    CACHE.mkdir(exist_ok=True)
    DOCS_JSON.write_text(json.dumps(docs, ensure_ascii=False), encoding="utf-8")
    return docs


def sliding_window(text: str, size: int = CHUNK_SIZE, step: int = CHUNK_STEP) -> list[dict]:
    chunks, start = [], 0
    while start < len(text):
        chunks.append({"start": start, "content": text[start:start + size]})
        if start + size >= len(text):
            break
        start += size - step
    return chunks


def build_chunks(docs: list[dict]) -> list[dict]:
    """Документы → чанки с сохранением метаданных файла."""
    chunks = []
    for doc in docs:
        content = doc.get("content")
        if not content:
            continue
        base = {k: v for k, v in doc.items() if k != "content"}
        for i, ch in enumerate(sliding_window(content)):
            chunks.append({**base, **ch, "chunk_id": i})
    return chunks


_index = None
_chunks = None
_files = None


def get_index():
    """Строит индекс при первом вызове. Возвращает объект Index."""
    global _index, _chunks, _files
    if _index is None:
        docs = download_documentation_data()
        _chunks = build_chunks(docs)
        _index = Index(
            text_fields=["title", "description", "content"],
            keyword_fields=["filename"],
        )
        _index.fit(_chunks)
        _files = {d["filename"]: d["content"] for d in docs}
    return _index


def known_filenames() -> set[str]:
    """Реальные имена файлов — для проверки источников."""
    get_index()
    return {_norm_name(f) for f in _files}


def search(query: str, num_results: int = NUM_RESULTS) -> list[dict]:
    """Search the Evidently documentation by keyword.

    Returns the top chunks with filename, title and content.
    """
    return get_index().search(query, num_results=num_results)


def get_file(filename: str) -> str:
    """Return the full text of a documentation file by its exact filename."""
    get_index()
    return _files.get(filename, f"File not found: {filename}")