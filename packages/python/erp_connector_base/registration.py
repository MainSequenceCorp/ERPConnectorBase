"""Publish the connector's current Static Site to the ERP catalog."""

import os
from uuid import UUID

from mainsequence.client import CodeRepositoryBranch, ResourceRelease
from mainsequence.code_repository_context import require_code_repository_branch_context

ERP_REPOSITORY = "MainSequenceCRMAPI"
ERP_RELEASE_NAME = "crm"


def current_site(branch_uid: str, site_name: str) -> ResourceRelease:
    releases = ResourceRelease.filter(name=site_name, release_kind="static_site", timeout=10)
    candidates = [
        release
        for release in releases
        if release.code_repository_branch_uid == branch_uid
        and release.release_kind == "static_site"
        and release.name == site_name
    ]
    if len(candidates) != 1 or not candidates[0].uid:
        raise RuntimeError("The connector branch must declare exactly one registration site")

    site = ResourceRelease.get(pk=candidates[0].uid, timeout=10)
    if (
        site.uid != candidates[0].uid
        or site.code_repository_branch_uid != branch_uid
        or site.release_kind != "static_site"
    ):
        raise RuntimeError("The registration site no longer belongs to this connector branch")
    if not site.active_revision:
        raise RuntimeError("The connector registration site has no active revision")
    return site


def erp_release(environment_uid: str) -> ResourceRelease:
    branches = CodeRepositoryBranch.filter(code_repository_name=ERP_REPOSITORY, timeout=10)
    candidates = [
        branch
        for branch in branches
        if branch.code_repository_name == ERP_REPOSITORY
        and branch.organization_environment_uid == environment_uid
    ]
    if len(candidates) != 1 or not candidates[0].uid:
        raise RuntimeError("The authenticated Environment must have exactly one visible ERP API branch")

    branch_uid = candidates[0].uid
    releases = ResourceRelease.filter_admin(
        name=ERP_RELEASE_NAME,
        code_repository_branch_uid=branch_uid,
        release_kind="fastapi",
        timeout=10,
    )
    if len(releases) != 1:
        raise RuntimeError("The ERP API branch must have exactly one visible registration release")
    release = releases[0]
    if (
        not release.uid
        or release.name != ERP_RELEASE_NAME
        or release.code_repository_branch_uid != branch_uid
        or release.release_kind != "fastapi"
    ):
        raise RuntimeError("ERP API release discovery returned unexpected ownership metadata")
    return release


def optional_references() -> dict[str, str | None]:
    references = {}
    for field, setting in (
        ("mcp_resource_release_uid", "ERP_CONNECTOR_MCP_RESOURCE_RELEASE_UID"),
        ("agent_uid", "ERP_CONNECTOR_AGENT_UID"),
    ):
        value = os.environ.get(setting, "").strip()
        if not value:
            continue
        try:
            references[field] = None if value == "withdraw" else str(UUID(value))
        except ValueError:
            raise RuntimeError(f"{setting} must be a UUID or 'withdraw'") from None
    return references


def register(erp: ResourceRelease, connector_key: str, payload: dict) -> int:
    response = erp.request(
        "PUT",
        f"/api/erp/v1/connector-catalog/{connector_key}/deployment/",
        json=payload,
        timeout=45,
        ready_timeout=60,
        idempotent=True,
        allow_redirects=False,
    )
    if response.status_code != 200:
        raise RuntimeError(f"ERP connector registration returned HTTP {response.status_code}")
    result = response.json()
    if not isinstance(result, dict):
        raise RuntimeError("ERP returned an invalid connector registration response")
    version = result.get("version")
    if type(version) is not int or version < 1:
        raise RuntimeError("ERP returned an invalid connector registration version")
    errors = result.get("optional_errors", {})
    if not isinstance(errors, dict):
        raise RuntimeError("ERP returned invalid optional connector registration errors")
    if errors:
        fields = ", ".join(sorted(field for field in errors if field in payload))
        raise RuntimeError(f"ERP rejected optional connector registration fields: {fields}")
    return version


def publish_deployment(connector_key: str, site_name: str) -> None:
    context = require_code_repository_branch_context("ERP connector registration")
    if (
        not context.is_authenticated_runtime
        or not context.organization_environment_uid
        or not context.code_repository_branch_uid
    ):
        raise RuntimeError("ERP registration requires an authenticated deployment workload")
    try:
        job_run_uid = str(UUID(os.environ["JOB_RUN_UID"]))
    except (KeyError, ValueError):
        raise RuntimeError("ERP registration requires the platform's Job run UID") from None

    site = current_site(context.code_repository_branch_uid, site_name)
    erp = erp_release(context.organization_environment_uid)
    site_payload = {
        "job_run_uid": job_run_uid,
        "site_release_uid": str(UUID(site.uid)),
        "site_revision_uid": str(UUID(site.active_revision)),
    }
    version = register(erp, connector_key, site_payload)
    print(f"ERP connector site registration version {version} is ready.")

    references = optional_references()
    if references:
        # An optional registration failure must not discard the verified site.
        version = register(erp, connector_key, {**site_payload, **references, "expected_version": version})
        print(f"ERP optional connector references registration version {version} is ready.")
