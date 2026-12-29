from apps.api.job_sources.remoteok import RemoteOKConnector

SAMPLE_ENTRY = {
    "id": "1136055",
    "position": "Backend Engineer",
    "company": "Acme Corp",
    "location": "Worldwide",
    "description": "<p>Build things with <strong>Python</strong>.</p>",
    "apply_url": "https://remoteok.com/remote-jobs/1136055",
    "url": "https://remoteok.com/remote-jobs/1136055",
    "salary_min": 50000,
    "salary_max": 70000,
    "date": "2026-07-01T12:00:00+00:00",
}


def test_normalize_strips_html_and_maps_fields():
    connector = RemoteOKConnector()
    listing = connector._normalize(SAMPLE_ENTRY)

    assert listing.source == "remoteok"
    assert listing.source_job_id == "1136055"
    assert listing.title == "Backend Engineer"
    assert listing.company == "Acme Corp"
    assert listing.remote_type == "remote"
    assert "Build things with" in listing.description_text
    assert "<p>" not in listing.description_text
    assert listing.url == "https://remoteok.com/remote-jobs/1136055"
    assert listing.salary_min == 50000
    assert listing.posted_at is not None


def test_normalize_treats_zero_salary_as_unspecified():
    entry = {**SAMPLE_ENTRY, "salary_min": 0, "salary_max": 0}
    listing = RemoteOKConnector()._normalize(entry)
    assert listing.salary_min is None
    assert listing.salary_max is None


def test_normalize_defaults_location_to_remote_when_missing():
    entry = {**SAMPLE_ENTRY, "location": ""}
    listing = RemoteOKConnector()._normalize(entry)
    assert listing.location == "Remote"
