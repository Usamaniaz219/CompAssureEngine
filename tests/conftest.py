"""Shared fakes: every Azure service is replaced, so the tests run offline and free."""
from unittest.mock import MagicMock

import pytest

import backend.src.graph.nodes as nodes
from backend.src.graph.workflow import create_graph


def llm_reply(content: str) -> MagicMock:
    llm = MagicMock()
    llm.invoke.return_value = MagicMock(content=content)
    return llm


@pytest.fixture
def azure(monkeypatch):
    """Fake Video Indexer, Azure OpenAI and Azure AI Search; returns the fakes to configure."""
    indexer = MagicMock()
    indexer.download_youtube_video.return_value = "does-not-exist.mp4"
    indexer.upload_video.return_value = "az-123"
    indexer.wait_for_processing.return_value = {"videos": []}
    indexer.extract_data.return_value = {
        "transcript": "This cream removes wrinkles in one day, guaranteed.",
        "ocr_text": ["#ad"],
        "video_metadata": {"duration": 30, "platform": "youtube"},
    }
    search = MagicMock()
    search.similarity_search.return_value = [
        MagicMock(page_content="Claims must be supported by competent evidence.")
    ]
    fakes = {
        "indexer": indexer,
        "search": search,
        "llm": llm_reply('{"compliance_results": [], "status": "PASS", "final_report": "No issues."}'),
    }
    monkeypatch.setattr(nodes, "VideoIndexerService", lambda: fakes["indexer"])
    monkeypatch.setattr(nodes, "AzureChatOpenAI", lambda **kw: fakes["llm"])
    monkeypatch.setattr(nodes, "AzureOpenAIEmbeddings", lambda **kw: MagicMock())
    monkeypatch.setattr(nodes, "AzureSearch", lambda **kw: fakes["search"])
    return fakes


@pytest.fixture
def graph():
    return create_graph()


def initial_state(url="https://youtu.be/abc123", **extra):
    return {"video_url": url, "video_id": "vid_test", "compliance_results": [], "errors": [], **extra}
