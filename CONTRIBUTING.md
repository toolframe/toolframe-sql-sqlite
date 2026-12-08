# Contributing

## Commit hooks

Install [prek](https://prek.j178.dev/) and enable the repository's hooks:

```sh
uv tool install prek==0.5.5
prek install --allow-missing-config
prek run --all-files
```

The missing-config option allows older worktrees without this configuration to
keep working. Worktrees containing `.pre-commit-config.yaml` still run the checks.
The `pre-commit` hook checks the branch name, Python lint, and formatting. The
`commit-msg` hook checks Conventional Commits. Both Ruff hooks only check files;
they do not rewrite a commit's contents. Fix lint and formatting explicitly:

```sh
uvx ruff==0.16.8 check --fix src tests scripts
uvx ruff==0.16.8 format src tests scripts
prek run --all-files
```

For executable Python scripts without a filename extension, pass the script path
to Ruff to apply fixes.

The Ruff version and checked paths are pinned in
[the hook configuration](.pre-commit-config.yaml); the Python rules remain in
[pyproject.toml](pyproject.toml). Package CI runs these hooks on all matching
tracked files before testing the package.

## Branches and commits

[cchk.toml](cchk.toml) defines the allowed branch and commit types. Work branches
use `feat/`, `fix/`, `release/`, or `chore/`, followed by lowercase ASCII letters
and digits separated by single hyphens. Release versions may also contain dots,
as in `release/v1.2.0-rc.1`; every separator must have an alphanumeric character on
both sides. The default branch `main` is the standalone exception.

Commit types are independent of branch types: for example,
`docs: clarify setup` is valid on `chore/update-docs`. Commit-check uses Conventional
Commits with its default subject length of 5–80 characters. Pull requests check
their commits and title so the title can be used for a Conventional Commit when
squash merging.

On pull requests, `branch-policy` checks branch names and `commit-policy` checks
commits and PR titles. Require `validate` in branch protection to
gate merges on Ruff and the package tests. Dispatch the Code quality workflow
to run the standalone `code-quality` job.
