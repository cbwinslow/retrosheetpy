"""Download Retrosheet seasons, cache them, and turn them into data tables."""

from retrosheetpy._meta import __version__
from retrosheetpy.artifact import Artifact
from retrosheetpy.cache import Cache
from retrosheetpy.catalog import Product, Resource, resolve
from retrosheetpy.client import Client, http_fetch, iter_zip_members
from retrosheetpy.errors import (
    ArchiveTooLargeError,
    IntegrityError,
    InvalidArchiveError,
    RetrosheetError,
    SeasonNotFoundError,
    UnsafeArchiveMemberError,
)
from retrosheetpy.season import Season

__all__ = [
    "ArchiveTooLargeError",
    "Artifact",
    "Cache",
    "Client",
    "IntegrityError",
    "InvalidArchiveError",
    "Product",
    "Resource",
    "RetrosheetError",
    "Season",
    "SeasonNotFoundError",
    "UnsafeArchiveMemberError",
    "__version__",
    "http_fetch",
    "iter_zip_members",
    "resolve",
]
