# CI and publishing

## Local validation

Use Python 3.14.7, uv 0.12.8, Git, Bash and access to PyPI.

```sh
uv python install 3.14.7
bash scripts/validate.sh /tmp/toolframe-sql-sqlite-validated-dist
```

The output directory must be empty or absent. Use a new directory for another run.
The script copies the current non-ignored files into a temporary workspace and
builds the candidate wheel from its sdist. It selects the published SDK from
the candidate's dependency range. Ruff and the complete storage suite run
against the source, including transactions, migrations and backup consistency.

Twine 7.0.0 checks both distributions with `--strict`. The script checks
metadata, compares the packaged LICENSE and NOTICE bytes, then installs the
candidate wheel and its runtime dependencies in a fresh environment. It
verifies imports and plugin discovery and reruns the storage suite outside the
source tree. The output directory receives the verified wheel and sdist.

Static checks, with actionlint 1.7.12 available on `PATH`:

```sh
bash -n scripts/validate.sh
actionlint .github/workflows/*.yml
```

## GitHub Actions

`ci.yml` runs for pull requests, pushes to `main` and manual dispatches, and is
reusable by `publish.yml`. It runs the same script on `ubuntu-24.04` with
Python 3.14.7 and uv 0.12.8, retaining `python-distributions` for seven days after
successful checks.
All actions are pinned to full commit IDs. Default permissions are `contents: read`;
checkout credentials are not persisted. The reusable workflow has no concurrency
group that could cancel its caller.

Package CI runs the Ruff hooks on tracked files, including Python scripts
with a shebang and no filename extension. Dispatch `quality.yml` to run the
same hooks separately.

Package validation keeps Ruff, pytest and pytest-asyncio at their development
lockfile versions. It selects the latest stable published Toolframe versions that
satisfy the candidate wheel and test requirements. The `toolframe-pypi-selection`
artifact contains the selected dependency wheels, their versions and SHA-256
digests in `latest/selection.json`, and the candidate wheel and sdist hashes
in `candidate.sha256`. Set `TOOLFRAME_CI_SELECTION` to a new absolute directory
to retain the dependency selection during a local run.

The latest SDK job verifies and reuses those wheels. The minimum SDK job uses
the declared inclusive SDK floor. It selects compatible test dependencies up to
the versions selected for this run. Both jobs load the candidate in an SDK worker and run package
tests. The weekly workflow tests latest, and a manual compatibility run tests
both endpoints against one candidate. Publishing waits for both and checks the
release files against `candidate.sha256` before upload.

## Publication

See [releasing](releasing.md) for dependency order, Trusted Publisher bindings, version tags and consumer installation checks.
