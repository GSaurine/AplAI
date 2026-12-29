from apps.api.job_sources.dedupe import compute_dedupe_hash


def test_same_listing_hashes_identically_regardless_of_case_and_spacing():
    a = compute_dedupe_hash("Senior  Engineer", "Acme Corp", "https://acme.example/job/1")
    b = compute_dedupe_hash("senior engineer", "ACME CORP", "https://acme.example/job/1")
    assert a == b


def test_different_listings_hash_differently():
    a = compute_dedupe_hash("Senior Engineer", "Acme Corp", "https://acme.example/job/1")
    b = compute_dedupe_hash("Senior Engineer", "Acme Corp", "https://acme.example/job/2")
    assert a != b
