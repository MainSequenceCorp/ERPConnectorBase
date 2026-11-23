import unittest
from unittest.mock import patch
from uuid import uuid4

from erp_connector_base import migrations as migrate


class MigrationJob(unittest.TestCase):
    def setUp(self):
        self.source_uid = str(uuid4())
        self.status = {
            "local_mode": False,
            "bootstrap": {"active": True, "status": "ready"},
            "data_source": {"uid": self.source_uid},
        }

    def test_uses_ready_hosted_data_source_with_or_without_matching_pin(self):
        for settings in ({}, {"FIXTURE_SOURCE_UID": self.source_uid}):
            with (
                self.subTest(settings=settings),
                patch.dict(migrate.os.environ, settings, clear=True),
                patch.object(migrate, "get_runtime_status", return_value=self.status),
                patch.object(
                    migrate, "upgrade_application", return_value={"data_source_uid": self.source_uid}
                ) as upgrade,
            ):
                migrate.migrate_hosted("fixture.migrations:migration", "FIXTURE_SOURCE_UID")
            upgrade.assert_called_once_with("fixture.migrations:migration")

    def test_mismatched_pin_blocks_migration(self):
        with (
            patch.dict(
                migrate.os.environ, {"FIXTURE_SOURCE_UID": str(uuid4())}, clear=True
            ),
            patch.object(migrate, "get_runtime_status", return_value=self.status),
            patch.object(migrate, "upgrade_application") as upgrade,
            self.assertRaisesRegex(RuntimeError, "does not match the configured DataSource"),
        ):
            migrate.migrate_hosted("fixture.migrations:migration", "FIXTURE_SOURCE_UID")
        upgrade.assert_not_called()

    def test_local_and_unready_runtime_block_migration(self):
        cases = (
            {**self.status, "local_mode": True},
            {**self.status, "bootstrap": {"active": False, "status": "ready"}},
            {**self.status, "data_source_error": "unavailable"},
        )
        for status in cases:
            with (
                self.subTest(status=status),
                patch.dict(migrate.os.environ, {}, clear=True),
                patch.object(migrate, "get_runtime_status", return_value=status),
                patch.object(migrate, "upgrade_application") as upgrade,
                self.assertRaisesRegex(RuntimeError, "requires a ready hosted DataSource"),
            ):
                migrate.migrate_hosted("fixture.migrations:migration", "FIXTURE_SOURCE_UID")
            upgrade.assert_not_called()

    def test_rejects_migration_result_from_different_data_source(self):
        with (
            patch.dict(migrate.os.environ, {}, clear=True),
            patch.object(migrate, "get_runtime_status", return_value=self.status),
            patch.object(
                migrate, "upgrade_application", return_value={"data_source_uid": str(uuid4())}
            ),
            self.assertRaisesRegex(RuntimeError, "Unexpected migration DataSource"),
        ):
            migrate.migrate_hosted("fixture.migrations:migration", "FIXTURE_SOURCE_UID")
