"""Headless project validation and packaging commands."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from core.deployment import DeploymentManager
from core.project_diff import project_diff
from core.project_loader import load_project
from core.project_packager import create_deployment_archive, package_project
from core.project_verifier import verify_project
from core.runtime_exporter import export_runtime, render_runtime


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="tkinter-studio",
        description="Compare, validate, inspect, export and package Tkinter Studio projects.",
    )
    commands = parser.add_subparsers(dest="command", required=True)

    diff = commands.add_parser("diff", help="Compare two project files")
    diff.add_argument("before", type=Path)
    diff.add_argument("after", type=Path)
    diff.add_argument("--json", action="store_true", help="Print full change records as JSON")

    validate = commands.add_parser("validate", help="Validate a .tksp project")
    validate.add_argument("project", type=Path)
    validate.add_argument("--json", action="store_true", help="Print JSON result")

    check = commands.add_parser(
        "check",
        help="Validate a project and syntax-check its generated runtime",
    )
    check.add_argument("project", type=Path)
    check.add_argument("--json", action="store_true", help="Print JSON result")

    inspect = commands.add_parser("inspect", help="Print project summary")
    inspect.add_argument("project", type=Path)

    export = commands.add_parser("export", help="Export a standalone Python runtime")
    export.add_argument("project", type=Path)
    export.add_argument("--output", "-o", type=Path, required=True)

    package = commands.add_parser("package", help="Create a portable project directory")
    package.add_argument("project", type=Path)
    package.add_argument("--output", "-o", type=Path, required=True)

    archive = commands.add_parser("archive", help="Create a checksummed .tar.gz deployment")
    archive.add_argument("project", type=Path)
    archive.add_argument("--output", "-o", type=Path, required=True)

    verify = commands.add_parser("verify-package", help="Validate a deployment package")
    verify.add_argument("package", type=Path)
    return parser


def run(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        if args.command == "verify-package":
            errors = DeploymentManager().validate(args.package)
            if errors:
                for error in errors:
                    print(f"ERROR: {error}", file=sys.stderr)
                return 1
            print(f"Package valid: {args.package}")
            return 0

        if args.command == "diff":
            before = load_project(args.before)
            after = load_project(args.after)
            changes = project_diff(before.snapshot(), after.snapshot())
            if args.json:
                print(json.dumps({
                    "before": str(args.before),
                    "after": str(args.after),
                    "change_count": len(changes),
                    "changes": changes,
                }, indent=2))
            elif changes:
                print(f"{len(changes)} changed path(s):")
                for change in changes:
                    print(f"  {change['path']}")
            else:
                print("No differences.")
            return 1 if changes else 0

        project = load_project(args.project)
        report = verify_project(project)
        if args.command == "check":
            runtime_result: dict[str, str] = {"status": "skipped"}
            if report["valid"]:
                try:
                    compile(render_runtime(project), str(args.project), "exec")
                    runtime_result = {"status": "passed"}
                except (SyntaxError, TypeError, ValueError) as exc:
                    runtime_result = {"status": "failed", "error": str(exc)}
            else:
                runtime_result["reason"] = "Project validation failed"

            result = {
                "valid": bool(report["valid"] and runtime_result["status"] == "passed"),
                "project": report,
                "runtime_syntax": runtime_result,
            }
            if args.json:
                print(json.dumps(result, indent=2))
            else:
                print(f"Project validation: {'passed' if report['valid'] else 'failed'}")
                for error in report["errors"]:
                    print(f"ERROR: {error}", file=sys.stderr)
                status = runtime_result["status"]
                print(f"Generated runtime syntax: {status}")
                if "error" in runtime_result:
                    print(f"ERROR: {runtime_result['error']}", file=sys.stderr)
                elif "reason" in runtime_result:
                    print(runtime_result["reason"])
            return 0 if result["valid"] else 1

        if args.command == "validate":
            if args.json:
                print(json.dumps(report, indent=2))
            elif report["valid"]:
                print(
                    f"Valid: {project.name} "
                    f"({report['component_count']} components, "
                    f"{report['tag_count']} tags, {report['screen_count']} screens)"
                )
            else:
                for error in report["errors"]:
                    print(f"ERROR: {error}", file=sys.stderr)
            return 0 if report["valid"] else 1

        if args.command == "inspect":
            print(json.dumps({
                "name": project.name,
                "schema_version": project.schema_version,
                "width": project.width,
                "height": project.height,
                **report,
                "alarms": len(project.alarms),
                "bindings": len(project.bindings),
                "events": len(project.events),
                "workflows": len(project.workflows),
            }, indent=2))
            return 0

        if not report["valid"]:
            for error in report["errors"]:
                print(f"ERROR: {error}", file=sys.stderr)
            return 1

        if args.command == "export":
            export_runtime(project, args.output)
            print(f"Runtime exported: {args.output}")
        elif args.command == "package":
            package_project(project, args.output)
            print(f"Project packaged: {args.output}")
        elif args.command == "archive":
            create_deployment_archive(project, args.output)
            print(f"Deployment archive created: {args.output}")
        return 0
    except (OSError, ValueError, TypeError, KeyError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


def main() -> None:
    raise SystemExit(run())
