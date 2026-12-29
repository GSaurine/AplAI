"""Registry of API-backed job source connectors used for search/discovery.

The manual-paste path (job_sources/manual_paste.py) is wired directly into
the jobs router since it's user-triggered on a single job, not a search
across a connector, so it isn't listed here.
"""

from apps.api.job_sources.adzuna import AdzunaConnector
from apps.api.job_sources.base import JobSourceConnector
from apps.api.job_sources.remoteok import RemoteOKConnector

CONNECTORS: dict[str, type[JobSourceConnector]] = {
    "adzuna": AdzunaConnector,
    "remoteok": RemoteOKConnector,
}
