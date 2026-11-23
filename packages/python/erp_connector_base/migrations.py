"""Verify local SQLite or apply a connector migration on its hosted DataSource."""

import os
from uuid import UUID

from metatables import get_runtime_status, upgrade_application


def migrate_hosted(provider: str, source_setting: str) -> None:
    status = get_runtime_status()
    bootstrap = status.get("bootstrap") or {}
    if (
        status.get("local_mode") is not False
        or status.get("data_source_error")
        or bootstrap.get("active") is not True
        or bootstrap.get("status") != "ready"
    ):
        raise RuntimeError("The connector migration requires a ready hosted DataSource")
    try:
        active_uid = UUID(str((status.get("data_source") or {}).get("uid")))
    except ValueError:
        raise RuntimeError("The active hosted DataSource has no valid UID") from None
    if active_uid.int == 0:
        raise RuntimeError("The active hosted DataSource has no valid UID")
    configured_uid = os.environ.get(source_setting)
    if configured_uid is not None:
        try:
            expected_uid = UUID(configured_uid)
        except ValueError:
            raise RuntimeError(f"{source_setting} must be a UUID") from None
        if expected_uid != active_uid:
            raise RuntimeError("The active hosted DataSource does not match the configured DataSource")
    result = upgrade_application(provider)
    if str(result["data_source_uid"]) != str(active_uid):
        raise RuntimeError("Unexpected migration DataSource")


def require_local_source(expected: UUID | str) -> None:
    state = get_runtime_status()
    source = state.get("data_source") or {}
    bootstrap = state.get("bootstrap") or {}
    if not (
        state.get("local_mode") is True
        and state.get("dialect") == "sqlite"
        and source.get("class_type") == "sqlite"
        and source.get("uid") == str(expected)
        and bootstrap.get("status") == "ready"
        and bootstrap.get("active") is True
        and not state.get("data_source_error")
    ):
        raise RuntimeError(
            "Connector requires the configured ready local SQLite DataSource"
        )
