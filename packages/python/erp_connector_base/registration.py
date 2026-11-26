"""Publish the connector's current Static Site to the ERP catalog."""

import os
from typing import ClassVar
from uuid import UUID

from mainsequence.client import CodeRepositoryBranch, Job, JobRun, ResourceRelease, User
from mainsequence.client.utils import make_request
from mainsequence.code_repository_context import require_code_repository_branch_context

ERP_REPOSITORY = "MainSequenceCRMAPI"
ERP_RELEASE_NAME = "crm"


class ConfigurationSite(ResourceRelease):
    CLASS_NAME: ClassVar[str] = "ResourceRelease"
    public_url: str


def current_site(branch_uid: str, site_name: str) -> ConfigurationSite:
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

    site = ConfigurationSite.get(pk=candidates[0].uid, timeout=10)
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


def worker_run_receipt(job, run_uid):
    """Called by the connector API after its signed worker admission check."""
    from fastapi import HTTPException

    actor = User.get_logged_user()
    if User.get_requester() is not None or not actor.uid or str(job.workload_user_uid) != str(actor.uid):
        raise HTTPException(403, "The Job workload is required")
    run = JobRun.get(pk=str(run_uid), timeout=15)
    if (
        str(run.uid) != str(run_uid) or str(run.job_uid) != str(job.uid)
        or run.status != "RUNNING" or run.code_repository_branch_uid != job.code_repository_branch_uid
        or run.organization_environment_uid != job.organization_environment_uid
    ):
        raise HTTPException(403, "The Job workload must own the active run")
    return {"ready": True, "job_run_uid": str(run.uid), "workload_uid": str(actor.uid)}


def _verify_connector_job(context, run_uid, readiness_path):
    user = User.get_authenticated_user_details()
    if not user.uid or user.is_active is not True:
        raise RuntimeError("Worker readiness requires an active workload")
    response = make_request(
        s=JobRun.build_session(), loaders=JobRun.LOADERS, r_type="GET", time_out=15,
        url=f"{JobRun.get_object_url()}/{run_uid}/startup-state/",
    )
    response.raise_for_status()
    state = response.json()
    branch = state["runtime_code_repository_context"]
    if (
        state["job_run_uid"] != run_uid or state.get("already_succeeded") or state.get("already_failed")
        or branch["code_repository_branch_uid"] != context.code_repository_branch_uid
        or branch["organization_environment_uid"] != context.organization_environment_uid
    ):
        raise RuntimeError("The worker requires an active run on its branch and Environment")
    releases = [
        release for release in ResourceRelease.filter(release_kind="fastapi", timeout=12)
        if release.release_kind == "fastapi" and release.code_repository_branch_uid == context.code_repository_branch_uid
    ]
    if len(releases) != 1:
        raise RuntimeError("Expected one connector API on the worker's branch")
    receipt = releases[0].request(
        "GET", readiness_path, params={"job_run_uid": run_uid}, timeout=30,
        ready_timeout=60, idempotent=True, allow_redirects=False,
    )
    receipt.raise_for_status()
    if receipt.json() != {"ready": True, "job_run_uid": run_uid, "workload_uid": str(user.uid)}:
        raise RuntimeError("The connector API could not verify the workload and its run")


def require_job_context(operation: str, *, readiness_path: str | None = None):
    """Verify the platform Job run for both runtime and Job-scoped SDK sessions."""
    context = require_code_repository_branch_context(operation)
    try:
        run_uid = str(UUID(os.environ["JOB_RUN_UID"]))
    except (KeyError, ValueError):
        raise RuntimeError(f"{operation} requires the platform's Job run UID") from None
    if not context.code_repository_branch_uid or not context.organization_environment_uid:
        raise RuntimeError(f"{operation} requires a Production or Development Job workload")
    if not context.is_authenticated_runtime and readiness_path:
        _verify_connector_job(context, run_uid, readiness_path)
    elif not context.is_authenticated_runtime:
        user = User.get_authenticated_user_details()
        run = JobRun.get(pk=run_uid, timeout=15)
        job = Job.get(pk=run.job_uid, timeout=15)
        if (
            not user.uid or user.is_active is False or job.workload_user_uid != user.uid
            or run.uid != run_uid or run.job_uid != job.uid or run.status != "RUNNING"
            or run.code_repository_branch_uid != context.code_repository_branch_uid
            or run.organization_environment_uid != context.organization_environment_uid
        ):
            raise RuntimeError(f"{operation} requires its own active Job run")
    return context, run_uid


def publish_deployment(connector_key: str, site_name: str, *, required_module_keys: list[str]) -> None:
    context = require_code_repository_branch_context("ERP connector registration")
    site = current_site(context.code_repository_branch_uid, site_name)
    erp = erp_release(context.organization_environment_uid)
    site_payload = {
        "site_origin": site.public_url,
        "site_release_uid": str(UUID(site.uid)),
        "site_revision_uid": str(UUID(site.active_revision)),
        "required_module_keys": required_module_keys,
    }
    version = register(erp, connector_key, site_payload)
    print(f"ERP connector site registration version {version} is ready.")

    references = optional_references()
    if references:
        # An optional registration failure must not discard the verified site.
        version = register(erp, connector_key, {**site_payload, **references, "expected_version": version})
        print(f"ERP optional connector references registration version {version} is ready.")
