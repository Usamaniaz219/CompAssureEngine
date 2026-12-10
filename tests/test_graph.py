"""The LangGraph DAG end to end (indexer -> auditor) with Azure faked out."""
from tests.conftest import initial_state, llm_reply

VIOLATION_JSON = """```json
{
  "compliance_results": [
    {"category": "Claim Validation", "severity": "CRITICAL",
     "description": "Guaranteed results are not substantiated."}
  ],
  "status": "FAIL",
  "final_report": "One critical violation."
}
```"""


def test_clean_video_passes(azure, graph):
    out = graph.invoke(initial_state())

    assert out["final_status"] == "PASS"
    assert out["compliance_results"] == []
    assert out["final_report"] == "No issues."
    assert out["azure_video_id"] == "az-123"


def test_violations_are_reported_even_inside_a_markdown_code_fence(azure, graph):
    azure["llm"] = llm_reply(VIOLATION_JSON)

    out = graph.invoke(initial_state())

    assert out["final_status"] == "FAIL"
    assert out["compliance_results"] == [{
        "category": "Claim Validation",
        "severity": "CRITICAL",
        "description": "Guaranteed results are not substantiated.",
    }]


def test_auditor_sends_retrieved_rules_transcript_and_ocr_to_the_llm(azure, graph):
    graph.invoke(initial_state())

    system, human = azure["llm"].invoke.call_args.args[0]
    assert "Claims must be supported by competent evidence." in system.content
    assert "removes wrinkles in one day" in human.content
    assert "#ad" in human.content
    query = azure["search"].similarity_search.call_args.args[0]
    assert "removes wrinkles" in query and "#ad" in query


def test_unsupported_url_fails_with_the_reason(azure, graph):
    out = graph.invoke(initial_state(url="https://vimeo.com/123"))

    assert out["final_status"] == "FAIL"
    assert any("Only YouTube URLs are supported" in e for e in out["errors"])
    assert "Only YouTube URLs are supported" in out["final_report"]
    azure["llm"].invoke.assert_not_called()


def test_duplicate_upload_reuses_the_existing_azure_video(azure, graph):
    azure["indexer"].upload_video.side_effect = Exception(
        "Azure Upload Failed: ALREADY_EXISTS, video id: 'az-existing'"
    )

    out = graph.invoke(initial_state())

    azure["indexer"].wait_for_processing.assert_called_once_with("az-existing")
    assert out["azure_video_id"] == "az-existing"
    assert out["final_status"] == "PASS"


def test_known_azure_video_id_skips_download_and_upload(azure, graph):
    out = graph.invoke(initial_state(azure_video_id="az-known"))

    azure["indexer"].download_youtube_video.assert_not_called()
    azure["indexer"].upload_video.assert_not_called()
    azure["indexer"].wait_for_processing.assert_called_once_with("az-known")
    assert out["final_status"] == "PASS"


def test_unparseable_llm_output_fails_safely(azure, graph):
    azure["llm"] = llm_reply("Sorry, I cannot help with that.")

    out = graph.invoke(initial_state())

    assert out["final_status"] == "FAIL"
    assert out["errors"]
