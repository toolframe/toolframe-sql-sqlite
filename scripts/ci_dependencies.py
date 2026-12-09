"""Resolve this plugin's test dependencies and run the shared SDK worker checks."""

import argparse
import json
import os
import subprocess
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SELECTOR = ROOT / "scripts/pypi_selection.py"


def verify(wheel, directory, constraints):
    subprocess.run(
        [
            sys.executable,
            SELECTOR,
            "verify",
            "--directory",
            directory,
            "--candidate-wheel",
            wheel,
            "--wheel-constraints",
            constraints,
        ],
        check=True,
    )


def select(wheel, directory, *, minimum=False, install_constraints=None):
    document = tomllib.loads((ROOT / "pyproject.toml").read_text())
    requirements = list(document["dependency-groups"]["dev"])
    for values in document["project"].get("optional-dependencies", {}).values():
        requirements.extend(values)
    tool_pins = []
    if install_constraints is not None:
        lock = tomllib.loads((ROOT / "uv.lock").read_text())
        for package in lock["package"]:
            if package["name"] in {"pytest", "pytest-asyncio", "ruff"}:
                tool_pins.append(f"{package['name']}=={package['version']}")
        requirements.extend(tool_pins)
    if minimum:
        from packaging.requirements import Requirement
        from packaging.utils import canonicalize_name

        declared = {
            canonicalize_name(requirement.name): requirement
            for requirement in map(
                Requirement, [*document["project"]["dependencies"], *requirements]
            )
        }
        (floor,) = (
            spec.version
            for spec in declared["toolframe-sdk"].specifier
            if spec.operator == ">="
        )
        requirements.append(f"toolframe-sdk=={floor}")
        latest = json.loads((directory.parent / "latest/selection.json").read_text())
        # A new peer release between jobs must not move the minimum endpoint ahead of this run.
        for name, package in latest["packages"].items():
            if name != "toolframe-sdk" and name in declared:
                requirements.append(f"{name}<={package['version']}")
    command = [
        sys.executable,
        SELECTOR,
        "resolve",
        "--candidate-wheel",
        wheel,
        "--output",
        directory,
    ]
    for requirement in requirements:
        command.extend(["--requirement", requirement])
    subprocess.run(command, check=True)
    if install_constraints is not None:
        verify(wheel, directory, install_constraints)
        with install_constraints.open("a") as stream:
            for pin in tool_pins:
                print(pin, file=stream)


def check_sdk(args):
    selected = args.selections / args.mode
    if args.mode == "minimum":
        select(args.wheel, selected, minimum=True)
    constraints = args.selections / f"{args.mode}-wheels.txt"
    verify(args.wheel, selected, constraints)
    wheels = {
        name: Path.from_uri(uri)
        for line in constraints.read_text().splitlines()
        for name, uri in [line.split(" @ ", 1)]
    }
    sdk = wheels.pop("toolframe-sdk")
    command = [
        sys.executable,
        args.runner,
        "--project",
        ROOT,
        "--mode",
        args.mode,
        "--wheel",
        args.wheel,
        "--sdk-wheel",
        sdk,
        "--output",
        args.output,
    ]
    for dependency in wheels.values():
        command.extend(["--dependency-wheel", dependency])
    subprocess.run(
        command,
        check=True,
        env={**os.environ, "UV_CONSTRAINT": str(constraints.resolve())},
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    resolve = commands.add_parser("select", help="Resolve published test dependencies")
    resolve.add_argument("wheel", type=Path)
    resolve.add_argument("directory", type=Path)
    resolve.add_argument(
        "--install-constraints",
        type=Path,
        help="Write verified local wheel references and locked test tool versions",
    )
    check = commands.add_parser(
        "check-sdk", help="Verify the SDK endpoint with the selected wheels"
    )
    check.add_argument("--mode", choices=("latest", "minimum"), required=True)
    for flag in ("wheel", "selections", "runner", "output"):
        check.add_argument(f"--{flag}", required=True, type=Path)
    args = parser.parse_args()
    if args.command == "select":
        select(args.wheel, args.directory, install_constraints=args.install_constraints)
    else:
        check_sdk(args)


if __name__ == "__main__":
    main()
