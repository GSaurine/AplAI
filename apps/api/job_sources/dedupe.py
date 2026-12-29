import hashlib
import re


def compute_dedupe_hash(title: str, company: str, url: str) -> str:
    normalize = lambda s: re.sub(r"\s+", " ", s.strip().lower())
    key = f"{normalize(title)}|{normalize(company)}|{normalize(url)}"
    return hashlib.sha256(key.encode()).hexdigest()
