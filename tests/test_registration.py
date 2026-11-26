import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch
from uuid import uuid4

from erp_connector_base import registration as register_connector


class Registration(unittest.TestCase):
    def setUp(self):
        self.environment = str(uuid4())
        self.branch = SimpleNamespace(
            uid=str(uuid4()),
            code_repository_name=register_connector.ERP_REPOSITORY,
            organization_environment_uid=self.environment,
        )
        self.release = SimpleNamespace(
            uid=str(uuid4()),
            name=register_connector.ERP_RELEASE_NAME,
            code_repository_branch_uid=self.branch.uid,
            release_kind="fastapi",
        )

    def test_discovers_erp_on_exact_same_environment_branch(self):
        other_environment = SimpleNamespace(
            uid=str(uuid4()),
            code_repository_name=self.branch.code_repository_name,
            organization_environment_uid=str(uuid4()),
        )
        with (
            patch.object(
                register_connector.CodeRepositoryBranch,
                "filter",
                return_value=[other_environment, self.branch],
            ) as branches,
            patch.object(
                register_connector.ResourceRelease, "filter_admin", return_value=[self.release]
            ) as releases,
        ):
            self.assertIs(register_connector.erp_release(self.environment), self.release)
        branches.assert_called_once_with(code_repository_name="MainSequenceCRMAPI", timeout=10)
        releases.assert_called_once_with(
            name="crm",
            code_repository_branch_uid=self.branch.uid,
            release_kind="fastapi",
            timeout=10,
        )

    def test_rejects_missing_or_ambiguous_same_environment_branch(self):
        duplicated_branch = SimpleNamespace(**{**vars(self.branch), "uid": str(uuid4())})
        for branches in ([], [self.branch, duplicated_branch]):
            with (
                self.subTest(branches=branches),
                patch.object(register_connector.CodeRepositoryBranch, "filter", return_value=branches),
                patch.object(register_connector.ResourceRelease, "filter_admin") as releases,
                self.assertRaisesRegex(RuntimeError, "exactly one visible ERP API branch"),
            ):
                register_connector.erp_release(self.environment)
            releases.assert_not_called()

    def test_rejects_release_outside_selected_branch(self):
        self.release.code_repository_branch_uid = str(uuid4())
        with (
            patch.object(
                register_connector.CodeRepositoryBranch, "filter", return_value=[self.branch]
            ),
            patch.object(
                register_connector.ResourceRelease, "filter_admin", return_value=[self.release]
            ),
            self.assertRaisesRegex(RuntimeError, "unexpected ownership metadata"),
        ):
            register_connector.erp_release(self.environment)

    def test_active_site_is_required(self):
        site = SimpleNamespace(
            uid=str(uuid4()),
            name="Fixture configuration",
            code_repository_branch_uid=self.branch.uid,
            release_kind="static_site",
            active_revision=None,
        )
        with (
            patch.object(register_connector.ResourceRelease, "filter", return_value=[site]),
            patch.object(register_connector.ResourceRelease, "get", return_value=site),
            self.assertRaisesRegex(RuntimeError, "no active revision"),
        ):
            register_connector.current_site(self.branch.uid, "Fixture configuration")

    def test_site_detail_can_omit_the_display_name(self):
        site = SimpleNamespace(
            uid=str(uuid4()),
            code_repository_branch_uid=self.branch.uid,
            release_kind="static_site",
            active_revision=str(uuid4()),
        )
        summary = SimpleNamespace(**vars(site), name="Fixture configuration")
        with (
            patch.object(register_connector.ResourceRelease, "filter", return_value=[summary]),
            patch.object(register_connector.ResourceRelease, "get", return_value=site),
        ):
            self.assertIs(register_connector.current_site(self.branch.uid, "Fixture configuration"), site)

    def test_registers_site_with_no_catalog_release_uid_or_provider_settings(self):
        site = SimpleNamespace(uid=str(uuid4()), active_revision=str(uuid4()), public_url="https://site.example.test")
        run_uid = str(uuid4())
        self.release.request = Mock(return_value=Mock(status_code=200, json=lambda: {"version": 1}))
        context = SimpleNamespace(
            is_authenticated_runtime=True,
            organization_environment_uid=self.environment,
            code_repository_branch_uid=self.branch.uid,
        )
        with (
            patch.dict(register_connector.os.environ, {"JOB_RUN_UID": run_uid}, clear=True),
            patch.object(
                register_connector, "require_code_repository_branch_context", return_value=context
            ),
            patch.object(register_connector, "current_site", return_value=site) as current_site,
            patch.object(register_connector, "erp_release", return_value=self.release) as erp_release,
            patch("builtins.print"),
        ):
            register_connector.publish_deployment("sample", "Fixture configuration", required_module_keys=["finance"])
        current_site.assert_called_once_with(self.branch.uid, "Fixture configuration")
        erp_release.assert_called_once_with(self.environment)
        self.release.request.assert_called_once_with(
            "PUT",
            "/api/erp/v1/connector-catalog/sample/deployment/",
            json={
                "site_origin": site.public_url,
                "site_release_uid": site.uid,
                "site_revision_uid": site.active_revision,
                "required_module_keys": ["finance"],
            },
            timeout=45,
            ready_timeout=60,
            idempotent=True,
            allow_redirects=False,
        )

    def test_worker_requires_matching_platform_run_and_signed_connector_receipt(self):
        run_uid, actor_uid = str(uuid4()), str(uuid4())
        branch = {"code_repository_branch_uid": self.branch.uid, "organization_environment_uid": self.environment}
        context = SimpleNamespace(is_authenticated_runtime=False, **branch)
        state = {"job_run_uid": run_uid, "runtime_code_repository_context": branch}
        response = Mock()
        response.json.return_value = state
        receipt = {"ready": True, "job_run_uid": run_uid, "workload_uid": actor_uid}
        self.release.request = Mock()
        self.release.request.return_value.json.return_value = receipt
        self.release.code_repository_branch_uid = self.branch.uid
        path = "/api/connector/v1/test/readiness/"
        with (
            patch.dict(register_connector.os.environ, {"JOB_RUN_UID": run_uid}, clear=True),
            patch.object(register_connector, "require_code_repository_branch_context", return_value=context),
            patch.object(register_connector.User, "get_authenticated_user_details",
                         return_value=SimpleNamespace(uid=actor_uid, is_active=True)),
            patch.object(register_connector.JobRun, "get_object_url", return_value="https://platform.test/job-runs"),
            patch.object(register_connector, "make_request", return_value=response) as read,
            patch.object(register_connector.ResourceRelease, "filter", return_value=[self.release]),
        ):
            self.assertEqual(register_connector.require_job_context("Test", readiness_path=path), (context, run_uid))
            self.assertEqual(read.call_args.kwargs["url"], f"https://platform.test/job-runs/{run_uid}/startup-state/")
            self.assertEqual(self.release.request.call_args.kwargs["params"], {"job_run_uid": run_uid})
            for changes in ({"job_run_uid": str(uuid4())}, {"already_failed": True}, {"already_succeeded": True},
                            {"runtime_code_repository_context": {**branch, "organization_environment_uid": str(uuid4())}}):
                with self.subTest(changes=changes), patch.dict(state, changes), self.assertRaises(RuntimeError):
                    register_connector.require_job_context("Test", readiness_path=path)
            with patch.dict(receipt, {"workload_uid": str(uuid4())}), self.assertRaises(RuntimeError):
                register_connector.require_job_context("Test", readiness_path=path)

    def test_connector_api_binds_the_active_run_to_its_authenticated_worker(self):
        from fastapi import HTTPException

        actor_uid, job_uid, run_uid = (str(uuid4()) for _ in range(3))
        branch = {"code_repository_branch_uid": self.branch.uid, "organization_environment_uid": self.environment}
        job = SimpleNamespace(uid=job_uid, workload_user_uid=actor_uid, **branch)
        run = SimpleNamespace(uid=run_uid, job_uid=job_uid, status="RUNNING", **branch)
        with (
            patch.object(register_connector.User, "get_requester", return_value=None) as requester,
            patch.object(register_connector.User, "get_logged_user", return_value=SimpleNamespace(uid=actor_uid)),
            patch.object(register_connector.JobRun, "get", return_value=run),
        ):
            self.assertEqual(register_connector.worker_run_receipt(job, run_uid),
                             {"ready": True, "job_run_uid": run_uid, "workload_uid": actor_uid})
            for field, value in (("job_uid", str(uuid4())), ("status", "FAILED"),
                                 ("organization_environment_uid", str(uuid4())), ("code_repository_branch_uid", str(uuid4()))):
                with self.subTest(field=field), patch.object(run, field, value), self.assertRaises(HTTPException):
                    register_connector.worker_run_receipt(job, run_uid)
            with patch.object(job, "workload_user_uid", str(uuid4())), self.assertRaises(HTTPException):
                register_connector.worker_run_receipt(job, run_uid)
            requester.return_value = SimpleNamespace(uid=actor_uid)
            with self.assertRaises(HTTPException):
                register_connector.worker_run_receipt(job, run_uid)

    def test_missing_or_invalid_job_run_uid_stops_before_discovery(self):
        context = SimpleNamespace(
            is_authenticated_runtime=True,
            organization_environment_uid=self.environment,
            code_repository_branch_uid=self.branch.uid,
        )
        for settings in ({}, {"JOB_RUN_UID": "invalid"}):
            with (
                self.subTest(settings=settings),
                patch.dict(register_connector.os.environ, settings, clear=True),
                patch.object(
                    register_connector, "require_code_repository_branch_context", return_value=context
                ),
                patch.object(register_connector, "current_site") as current_site,
                self.assertRaisesRegex(RuntimeError, "requires the platform's Job run UID"),
            ):
                register_connector.require_job_context("Scheduled worker")
            current_site.assert_not_called()
