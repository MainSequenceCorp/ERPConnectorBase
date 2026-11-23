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
        site = SimpleNamespace(uid=str(uuid4()), active_revision=str(uuid4()))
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
            register_connector.publish_deployment("sample", "Fixture configuration")
        current_site.assert_called_once_with(self.branch.uid, "Fixture configuration")
        erp_release.assert_called_once_with(self.environment)
        self.release.request.assert_called_once_with(
            "PUT",
            "/api/erp/v1/connector-catalog/sample/deployment/",
            json={
                "job_run_uid": run_uid,
                "site_release_uid": site.uid,
                "site_revision_uid": site.active_revision,
            },
            timeout=45,
            ready_timeout=60,
            idempotent=True,
            allow_redirects=False,
        )

    def test_job_authentication_accepts_only_its_own_active_run(self):
        run_uid, job_uid, actor_uid = (str(uuid4()) for _ in range(3))
        context = SimpleNamespace(is_authenticated_runtime=False, code_repository_branch_uid=self.branch.uid,
                                  organization_environment_uid=self.environment)
        user = SimpleNamespace(uid=actor_uid, identity_type="workload", is_active=True, job_uid=job_uid)
        job = SimpleNamespace(uid=job_uid, workload_user_uid=actor_uid)
        run = SimpleNamespace(uid=run_uid, job_uid=job_uid, status="RUNNING", code_repository_branch_uid=self.branch.uid,
                              organization_environment_uid=self.environment)
        with (
            patch.dict(register_connector.os.environ, {"JOB_RUN_UID": run_uid}, clear=True),
            patch.object(register_connector, "require_code_repository_branch_context", return_value=context),
            patch.object(register_connector.User, "get_authenticated_user_details", return_value=SimpleNamespace(uid=actor_uid)),
            patch.object(register_connector.User, "get_by_uid", return_value=user),
            patch.object(register_connector.Job, "get", return_value=job),
            patch.object(register_connector.JobRun, "get", return_value=run),
        ):
            self.assertEqual(register_connector.require_job_context("Test"), (context, run_uid))
            for obj, key, value in ((user, "identity_type", "human"), (job, "workload_user_uid", str(uuid4())),
                                    (run, "job_uid", str(uuid4())), (run, "status", "FAILED"),
                                    (run, "organization_environment_uid", str(uuid4()))):
                with self.subTest(key=key), patch.object(obj, key, value), self.assertRaises(RuntimeError):
                    register_connector.require_job_context("Test")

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
                register_connector.publish_deployment("sample", "Fixture configuration")
            current_site.assert_not_called()
