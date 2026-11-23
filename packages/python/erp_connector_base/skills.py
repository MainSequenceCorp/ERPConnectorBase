"""Install this distribution's agent skills into a connector checkout."""

import argparse
import json
import sys
from importlib.metadata import version
from pathlib import Path

from mainsequence.scaffold_skills import (
    ScaffoldSkillCopyBlocked,
    ScaffoldSkillCopyResult,
    copy_scaffold_skills,
)

DISTRIBUTION = "erp-connector-base"
COMMAND = "erp-connector-base copy-skills"


def _source_checkout_guard(target: Path) -> str | None:
    for root in (target, *target.parents):
        if (root / "packages/python/erp_connector_base/skills.py").is_file():
            return "Choose a consumer checkout. ERPConnectorBase owns the source skill bundle."
    return None


def copy_skills(path: Path, *, dry_run: bool = False) -> ScaffoldSkillCopyResult:
    source = Path(__file__).with_name("_skills")
    if not (source / "build-erp-connectors/SKILL.md").is_file():
        raise FileNotFoundError(f"The installed {DISTRIBUTION} authoring skill is missing from {source}")
    return copy_scaffold_skills(
        code_repository_dir=path,
        library_name=DISTRIBUTION,
        skills_path=source,
        pinned_version=version(DISTRIBUTION),
        command=COMMAND,
        dry_run=dry_run,
        code_repository_guard=_source_checkout_guard,
    )


def main(argv: list[str] | None = None) -> int:
    cli = argparse.ArgumentParser(prog=DISTRIBUTION)
    commands = cli.add_subparsers(dest="command", required=True)
    copy = commands.add_parser("copy-skills", help="Install connector-building skills for project agents.")
    copy.add_argument("--path", type=Path, default=Path("."), help="Consumer checkout (default: current directory).")
    copy.add_argument("--dry-run", action="store_true", help="Preview the copy.")
    copy.add_argument("--json", action="store_true", help="Print a machine-readable result.")
    args = cli.parse_args(argv)
    try:
        result = copy_skills(args.path, dry_run=args.dry_run)
    except (ScaffoldSkillCopyBlocked, OSError, ValueError) as exc:
        if args.json:
            print(json.dumps({"error": str(exc)}))
        else:
            print(str(exc), file=sys.stderr)
        return 1

    skills = [item.name for item in result.copied]
    if args.json:
        print(json.dumps({
            "destination_root": str(result.destination_root),
            "pinned_version": result.pinned_version,
            "dry_run": result.dry_run,
            "skills": skills,
        }))
    else:
        action = "Would install" if result.dry_run else "Installed"
        print(f"{action} {', '.join(skills)} from {DISTRIBUTION} {result.pinned_version} in {result.destination_root}")
    return 0
