from apps.api.ai_providers.parsing import (
    parse_application_questions_response,
    parse_cv_response,
    parse_email_response,
    parse_job_response,
    parse_score_response,
)
from apps.api.job_sources.application_form import ApplicationQuestion

_QUESTIONS = [
    ApplicationQuestion(label="Email", required=True, field_type="text"),
    ApplicationQuestion(label="Country", required=True, field_type="select", options=["USA", "Canada"]),
]


class TestParseApplicationQuestionsResponse:
    def test_strict_json_matches_by_label(self):
        text = (
            '[{"label": "Country", "suggested_answer": "Canada"}, '
            '{"label": "Email", "suggested_answer": "ada@example.com"}]'
        )
        result = parse_application_questions_response(text, _QUESTIONS)
        assert [r.label for r in result] == ["Email", "Country"]  # always input order, not model order
        assert result[0].suggested_answer == "ada@example.com"
        assert result[1].suggested_answer == "Canada"
        assert result[0].parse_degraded is False

    def test_always_returns_one_answer_per_question_even_if_model_skips_one(self):
        text = '[{"label": "Email", "suggested_answer": "ada@example.com"}]'
        result = parse_application_questions_response(text, _QUESTIONS)
        assert len(result) == 2
        assert result[1].suggested_answer == ""  # Country wasn't answered -- left blank, not guessed

    def test_compact_fallback(self):
        text = "ANSWER: ada@example.com\nANSWER: Canada"
        result = parse_application_questions_response(text, _QUESTIONS)
        assert result[0].suggested_answer == "ada@example.com"
        assert result[1].suggested_answer == "Canada"
        assert all(r.parse_degraded for r in result)

    def test_strict_json_tolerates_model_echoing_extra_text_around_label(self):
        # Observed live: a model answered "Email (required: True)" instead of
        # just "Email" despite being told not to -- must still match up.
        text = '[{"label": "Email (required: True)", "suggested_answer": "ada@example.com"}]'
        result = parse_application_questions_response(text, _QUESTIONS)
        assert result[0].suggested_answer == "ada@example.com"

    def test_compact_fallback_with_fewer_answers_than_questions(self):
        text = "ANSWER: ada@example.com"
        result = parse_application_questions_response(text, _QUESTIONS)
        assert len(result) == 2
        assert result[1].suggested_answer == ""

    def test_garbage_input_never_raises_and_matches_question_count(self):
        result = parse_application_questions_response("the model rambled", _QUESTIONS)
        assert len(result) == 2
        assert all(r.suggested_answer == "" for r in result)


class TestParseScoreResponse:
    def test_strict_json(self):
        text = '{"fit_score": 85, "rationale_text": "Great fit", "matched_skills": ["Python"], "missing_skills": []}'
        result = parse_score_response(text)
        assert result.fit_score == 85
        assert result.matched_skills == ["Python"]
        assert result.parse_degraded is False

    def test_compact_fallback(self):
        text = "SCORE: 72\nWHY: Good overlap with required skills\nMATCHED: Python, SQL\nMISSING: AWS"
        result = parse_score_response(text)
        assert result.fit_score == 72
        assert result.matched_skills == ["Python", "SQL"]
        assert result.missing_skills == ["AWS"]
        assert result.parse_degraded is True

    def test_garbage_input_never_raises(self):
        result = parse_score_response("the model rambled about something unrelated")
        assert result.fit_score == 0
        assert result.parse_degraded is True


class TestParseEmailResponse:
    def test_strict_json(self):
        text = '{"subject": "Application", "body_text": "Dear team..."}'
        result = parse_email_response(text)
        assert result.subject == "Application"
        assert result.parse_degraded is False

    def test_compact_fallback(self):
        text = "SUBJECT: Application for Engineer\nBODY:\nDear team, I would love to apply.\nBest, Ada"
        result = parse_email_response(text)
        assert result.subject == "Application for Engineer"
        assert "Dear team" in result.body_text
        assert result.parse_degraded is True


class TestParseCvResponse:
    def test_strict_json(self):
        text = '{"full_name": "Ada Lovelace", "skills": ["Math", "Programming"]}'
        result = parse_cv_response(text)
        assert result.full_name == "Ada Lovelace"
        assert result.skills == ["Math", "Programming"]

    def test_compact_fallback(self):
        text = "NAME: Ada Lovelace\nEMAIL: ada@example.com\nSKILLS: Math, Programming\nYEARS: 5"
        result = parse_cv_response(text)
        assert result.full_name == "Ada Lovelace"
        assert result.email == "ada@example.com"
        assert result.years_experience == 5.0
        assert result.parse_degraded is True
        # Weak local models can't reliably produce nested JSON for these via
        # the compact prompt, so the fallback path never guesses at them.
        assert result.work_experience == []
        assert result.education == []

    def test_strict_json_with_work_experience_and_education(self):
        text = """{
            "full_name": "Ada Lovelace",
            "work_experience": [
                {"company": "Analytical Engine Co", "title": "Mathematician", "current": true}
            ],
            "education": [
                {"school": "Home schooled", "degree": null, "field_of_study": "Mathematics"}
            ]
        }"""
        result = parse_cv_response(text)
        assert result.work_experience[0].company == "Analytical Engine Co"
        assert result.work_experience[0].current is True
        assert result.education[0].school == "Home schooled"
        assert result.parse_degraded is False


class TestParseJobResponse:
    def test_strict_json(self):
        text = '{"title": "Engineer", "company": "Acme", "description_text": "Build things"}'
        result = parse_job_response(text)
        assert result.title == "Engineer"
        assert result.company == "Acme"

    def test_compact_fallback(self):
        text = "TITLE: Engineer\nCOMPANY: Acme\nLOCATION: Remote\nDESCRIPTION: Build cool things"
        result = parse_job_response(text)
        assert result.title == "Engineer"
        assert result.company == "Acme"
        assert result.location == "Remote"
