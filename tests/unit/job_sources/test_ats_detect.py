from apps.api.job_sources.ats_detect import detect_ats


def test_detects_greenhouse_job_boards_domain():
    match = detect_ats("https://job-boards.greenhouse.io/gitlab/jobs/8503792002")
    assert match is not None
    assert match.ats == "greenhouse"
    assert match.identifiers == {"token": "gitlab", "job_id": "8503792002"}


def test_detects_greenhouse_legacy_boards_domain():
    match = detect_ats("https://boards.greenhouse.io/stripe/jobs/12345")
    assert match is not None
    assert match.ats == "greenhouse"
    assert match.identifiers == {"token": "stripe", "job_id": "12345"}


def test_detects_lever():
    match = detect_ats("https://jobs.lever.co/gohighlevel/9a2d5190-b337-409b-a856-a512d04212c2")
    assert match is not None
    assert match.ats == "lever"
    assert match.identifiers == {"site": "gohighlevel", "posting_id": "9a2d5190-b337-409b-a856-a512d04212c2"}


def test_returns_none_for_unrecognized_url():
    assert detect_ats("https://remoteok.com/remote-jobs/12345") is None


def test_returns_none_for_empty_url():
    assert detect_ats("") is None
