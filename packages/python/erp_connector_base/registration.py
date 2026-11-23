"""Publish the connector's current Static Site to the ERP catalog."""

import os
from uuid import UUID

from mainsequence.client import CodeRepositoryBranch, Job, JobRun, ResourceRelease, User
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


def authenticated_workload_user(operation: str):
    """Read the workload directory entry for the UID authenticated by the SDK."""
    profile = User.get_authenticated_user_details()
    if not profile.uid:
        raise RuntimeError(f"{operation} requires an authenticated workload")
    user = User.get_by_uid(profile.uid, timeout=15)
    if user.uid != profile.uid or user.identity_type != "workload" or not user.is_active:
        raise RuntimeError(f"{operation} requires an authenticated workload")
    return user


def require_job_context(operation: str):
    """Verify the platform Job run for both runtime and Job-scoped SDK sessions."""
    context = require_code_repository_branch_context(operation)
    try:
        run_uid = str(UUID(os.environ["JOB_RUN_UID"]))
    except (KeyError, ValueError):
        raise RuntimeError(f"{operation} requires the platform's Job run UID") from None
    if not context.code_repository_branch_uid or not context.organization_environment_uid:
        raise RuntimeError(f"{operation} requires a Production or Development Job workload")
    if not context.is_authenticated_runtime:
        user = authenticated_workload_user(operation)
        if not user.job_uid:
            raise RuntimeError(f"{operation} requires an authenticated Job workload")
        job = Job.get(pk=user.job_uid, timeout=15)
        run = JobRun.get(pk=run_uid, timeout=15)
        if (
            job.workload_user_uid != user.uid or job.uid != user.job_uid
            or run.uid != run_uid or run.job_uid != job.uid or run.status != "RUNNING"
            or run.code_repository_branch_uid != context.code_repository_branch_uid
            or run.organization_environment_uid != context.organization_environment_uid
        ):
            raise RuntimeError(f"{operation} requires its own active Job run")
    return context, run_uid


def publish_deployment(connector_key: str, site_name: str) -> None:
    context, job_run_uid = require_job_context("ERP connector registration")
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
