from app.application.agent.response_normalizer import normalize_analysis_payload


def test_response_normalizer_builds_analysis_result() -> None:
    normalized = normalize_analysis_payload(
        {
            "meeting_summary": "Summary",
            "decisions": ["Decision 1"],
            "action_items": [],
            "blockers": [],
            "open_questions": [],
            "follow_up_meeting": {
                "required": False,
                "reason": "",
                "title": "",
                "participants": [],
                "duration_minutes": 30,
                "suggested_date_from": None,
                "suggested_date_to": None,
                "confidence": 0.6,
            },
            "global_confidence": 0.8,
        }
    )

    assert normalized.meeting_summary == "Summary"
    assert normalized.global_confidence == 0.8
