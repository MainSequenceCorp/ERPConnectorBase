import os
import unittest
from unittest.mock import Mock, patch
from uuid import uuid4

from erp_connector_base import migrations, registration
from erp_connector_base.manifest import connector_manifest


class ConnectorContract(unittest.TestCase):
    def test_manifest_preserves_capability_and_extension_fields(self):
        capabilities = {"example.records": {"operations": ["preview"]}}
        self.assertEqual(connector_manifest("example", capabilities, adapters=[]), {
            "connector_key": "example", "contract_version": "erp.connector@v1",
            "capabilities": capabilities, "adapters": [],
        })

    def test_local_guard_requires_ready_sqlite_and_exact_source(self):
        source_uid = str(uuid4())
        state = {"local_mode": True, "dialect": "sqlite", "data_source": {"class_type": "sqlite", "uid": source_uid},
                 "bootstrap": {"active": True, "status": "ready"}}
        with patch.object(migrations, "get_runtime_status", return_value=state):
            migrations.require_local_source(source_uid)
            with self.assertRaises(RuntimeError):
                migrations.require_local_source(str(uuid4()))
        for override in ({"local_mode": False}, {"dialect": "postgresql"}, {"data_source_error": "unavailable"},
                         {"bootstrap": {"active": False, "status": "ready"}}):
            with self.subTest(override=override), patch.object(migrations, "get_runtime_status", return_value=state | override):
                with self.assertRaises(RuntimeError):
                    migrations.require_local_source(source_uid)

    def test_optional_fields_preserve_or_withdraw_independently(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertEqual(registration.optional_references(), {})
        agent = str(uuid4())
        with patch.dict(os.environ, {"ERP_CONNECTOR_MCP_RESOURCE_RELEASE_UID": "withdraw", "ERP_CONNECTOR_AGENT_UID": agent}):
            self.assertEqual(registration.optional_references(), {"mcp_resource_release_uid": None, "agent_uid": agent})

    def test_duplicate_publication_sends_the_same_idempotent_request(self):
        erp = Mock()
        erp.request.return_value = Mock(status_code=200, json=lambda: {"version": 3, "optional_errors": {}})
        payload = {"site_release_uid": str(uuid4()), "site_revision_uid": str(uuid4()), "job_run_uid": str(uuid4())}
        for _ in range(2):
            self.assertEqual(registration.register(erp, "example", payload), 3)
        first, second = erp.request.call_args_list
        self.assertEqual(first, second)
        self.assertTrue(first.kwargs["idempotent"])

    def test_optional_reference_failure_is_reported(self):
        erp = Mock()
        erp.request.return_value = Mock(status_code=200, json=lambda: {"version": 5, "optional_errors": {"agent_uid": "unavailable"}})
        with self.assertRaisesRegex(RuntimeError, "agent_uid"):
            registration.register(erp, "example", {"agent_uid": str(uuid4())})
