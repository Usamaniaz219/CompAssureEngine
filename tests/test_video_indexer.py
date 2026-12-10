from backend.src.services.video_indexer import VideoIndexerService


def test_extract_data_collects_transcript_ocr_and_duration():
    insights = {
        "summarizedInsights": {"duration": {"seconds": 31.5}},
        "videos": [{
            "insights": {
                "transcript": [{"text": "Hello there."}, {"text": "Buy now."}],
                "ocr": [{"text": "50% OFF"}, {"text": "#ad"}],
            }
        }],
    }

    data = VideoIndexerService().extract_data(insights)

    assert data["transcript"] == "Hello there.\nBuy now."
    assert data["ocr_text"] == ["50% OFF", "#ad"]
    assert data["video_metadata"] == {"duration": {"seconds": 31.5}, "platform": "youtube"}


def test_extract_data_handles_a_video_without_speech_or_text():
    data = VideoIndexerService().extract_data({"videos": [{"insights": {}}]})

    assert data["transcript"] == ""
    assert data["ocr_text"] == []
