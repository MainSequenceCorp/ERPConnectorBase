import json
import unittest
from contextlib import redirect_stdout
from importlib.metadata import version
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory

from mainsequence.scaffold_skills import ScaffoldSkillCopyBlocked

from erp_connector_base.skills import copy_skills, main


class ConnectorSkillsTest(unittest.TestCase):
    def test_preview_install_and_refresh_in_a_consumer(self):
        with TemporaryDirectory() as directory:
            target = Path(directory)
            skills = target / ".agents/skills"
            stdout = StringIO()
            with redirect_stdout(stdout):
                self.assertEqual(main(["copy-skills", "--path", directory, "--dry-run", "--json"]), 0)
            plan = json.loads(stdout.getvalue())
            self.assertEqual(plan["skills"], ["build-connector-ui", "build-erp-connectors"])
            self.assertFalse(skills.exists())

            other = skills / "provider/SKILL.md"
            other.parent.mkdir(parents=True)
            other.write_text("Provider-owned guidance")
            installed = copy_skills(target)
            self.assertEqual(installed.destination_root, skills / "erp_connector_base")
            self.assertEqual(str(installed.destination_root), plan["destination_root"])
            self.assertIn(f"pinned_version={version('erp-connector-base')}\n", installed.sentinel_path.read_text())
            skill = installed.destination_root / "build-erp-connectors"
            self.assertIn("name: build-erp-connectors", (skill / "SKILL.md").read_text())
            repo = Path(__file__).resolve().parents[1]
            ui = installed.destination_root / "build-connector-ui"
            self.assertIn("name: build-connector-ui", (ui / "SKILL.md").read_text())
            self.assertEqual(
                (ui / "examples/configuration.tsx").read_bytes(),
                (repo / "examples/configuration.tsx").read_bytes(),
            )
            for local, original in [
                ("references/build-a-connector.md", "docs/build-a-connector.md"),
                ("references/proposed-connection-lifecycle.md", "docs/proposed-connection-lifecycle.md"),
                ("examples/connector.yaml", "examples/connector.yaml"),
            ]:
                self.assertEqual((skill / local).read_bytes(), (repo / original).read_bytes())

            obsolete = installed.destination_root / "retired/SKILL.md"
            obsolete.parent.mkdir()
            obsolete.write_text("Retired skill")
            copy_skills(target)
            self.assertFalse(obsolete.exists())
            self.assertEqual(other.read_text(), "Provider-owned guidance")

    def test_source_checkout_is_protected_even_when_invoked_from_its_subdirectory(self):
        repo = Path(__file__).resolve().parents[1]
        with self.assertRaises(ScaffoldSkillCopyBlocked):
            copy_skills(repo / "packages/python", dry_run=True)
