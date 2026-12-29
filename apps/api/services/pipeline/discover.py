"""Job discovery: runs a search query across every configured/active
connector, dedupes against existing listings, and persists new JobListing
rows -- the same normalized shape manual_paste.py uses, so search results
and pasted jobs flow through the rest of the app identically.
"""

from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from apps.api.db.models.job import JobListing
from apps.api.db.models.job_source import JobSourceConfig
from apps.api.job_sources.base import JobSearchQuery, SourceConfig
from apps.api.job_sources.dedupe import compute_dedupe_hash
from apps.api.job_sources.registry import CONNECTORS
from apps.api.services import crypto


class ConnectorError(RuntimeError):
    def __init__(self, source: str, message: str):
        super().__init__(f"{source}: {message}")
        self.source = source


async def discover_jobs(session: AsyncSession, query: JobSearchQuery) -> tuple[list[JobListing], list[ConnectorError]]:
    configs_by_source = {c.source: c for c in (await session.exec(select(JobSourceConfig))).all()}

    results: list[JobListing] = []
    errors: list[ConnectorError] = []

    for source_name, connector_cls in CONNECTORS.items():
        connector = connector_cls()

        if connector.requires_api_key:
            config_row = configs_by_source.get(source_name)
            if config_row is None or not config_row.is_active:
                continue  # not configured -- skip silently, this connector is opt-in
            source_config = SourceConfig(
                api_key=crypto.decrypt(config_row.encrypted_app_key) if config_row.encrypted_app_key else None,
                extra={"app_id": config_row.app_id, "country": config_row.default_country},
            )
        else:
            source_config = SourceConfig()

        try:
            listings = await connector.fetch_listings(query, source_config)
        except Exception as exc:
            errors.append(ConnectorError(source_name, str(exc)))
            continue

        for normalized in listings:
            dedupe_hash = compute_dedupe_hash(normalized.title, normalized.company, normalized.url)
            existing = (await session.exec(select(JobListing).where(JobListing.dedupe_hash == dedupe_hash))).first()
            if existing is not None:
                results.append(existing)
                continue
            job = JobListing(**normalized.model_dump(), dedupe_hash=dedupe_hash)
            session.add(job)
            results.append(job)

    await session.commit()
    for job in results:
        await session.refresh(job)

    return results, errors
