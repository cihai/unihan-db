# Contributing

Thanks for looking. unihan-db is pre-1.0, so a bug report with a
reproduction, or a pull request that fixes one verified problem, is the most
useful thing right now.

How this project writes prose — README, `CHANGES`, commit messages,
docstrings, and source comments — is set out separately in
[WRITING.md](WRITING.md). Read that before changing any of it. The
constraints every change is held to, and the map of what is where, are in
[AGENTS.md](../AGENTS.md); architectural ownership and review criteria are in
[REVIEW.md](../REVIEW.md).

unihan-db also follows the
[cihai contributing guide](https://cihai.git-pull.com/project/contributing/)
for conventions shared across the cihai family — the same `pytest`,
`sphinx`, `ruff`, and `tmuxp` tooling applies there too.

## Getting set up

```console
$ uv sync --all-extras --dev
```

`just --list` shows every available command. `just watch-ty` uses ty's
native watcher. `just watch-ruff` and `just watch-docs` use
[`entr`](https://eradman.com/entrproject/).

## The gates

Format:

```console
$ uv run ruff format .
```

Lint:

```console
$ uv run ruff check . --fix --show-fixes
```

Type-check the package, tests, examples, and project configuration:

```console
$ uv run ty check .
```

Test:

```console
$ uv run pytest
```

Documentation is a gate, not a courtesy. Examples in docstrings and
documentation pages are executed by `pytest`; the doctest flags live in
`pyproject.toml`, so there is no separate doctest step and a green `pytest`
is the proof. Which blocks qualify, and the one mistake that silently
removes a test, are in
[WRITING.md](WRITING.md#documented-examples-that-run).

Check declared upstream workarounds in `.github/workarounds.toml` against
`uv.lock`.

CI runs the shared
[check-workarounds](https://github.com/libtmux/.github/tree/main/actions/check-workarounds)
action for this. To run it locally, set `CHECK_WORKAROUNDS` to
`actions/check-workarounds/check_workarounds.py` in a checkout of
`libtmux/.github`:

```console
$ python3 -B "${CHECK_WORKAROUNDS:?path to check_workarounds.py}" --root .
```

Before claiming a test or a gate works, show it failing. A gate that has
never been red is an assumption.

CI runs these gates on Python 3.11 and 3.15. Each job sets `UV_PYTHON`
to its matrix version for dependency installation and tests, and passes
that version to ty with `--python-version`. Locally, ty uses the minimum
Python version in `requires-python`. Ruff requires parameter and return
annotations.

### Import conventions

Every module starts with `from __future__ import annotations` — ruff's
isort rule (`required-imports` in `pyproject.toml`) adds it automatically on
`ruff check . --fix`, so this is enforced, not a style reminder. Import the
standard library through a namespace (`import typing as t`) rather than
`from typing import X`; third-party packages may use `from X import Y`.

## Tests

Tests never touch the network. `bootstrap_unihan()` against real UNIHAN data
downloads from unicode.org; the suite instead zips the fixture files under
`tests/fixtures/` and points `unihan_options` at the zip, so the importer
sees the same shape of data offline.

Prefer these fixtures over ad-hoc setup — all in `tests/conftest.py`
except `project_root`, which is in the root `conftest.py`:

| Fixture          | Provides                                        |
| ---------------- | ------------------------------------------------ |
| `engine`         | session-scoped in-memory SQLite `Engine`          |
| `session`        | a `ScopedSession` inside a rolled-back transaction |
| `unihan_options` | ETL options pointed at the zipped fixture data    |
| `zip_file`       | the zipped `UNIHAN_FILES` fixture archive         |
| `project_root`   | the repository root, for loading `examples/`      |

The root `conftest.py`'s autouse fixtures set `HOME` and the working
directory to a fresh temporary path for every test and doctest, so a test
can write files without touching a real home directory. If you add a
doctest, it inherits this automatically — see
[WRITING.md](WRITING.md#documented-examples-that-run) for what a doctest may
assume.

`pytest-rerunfailures` is installed, but `addopts` sets `--reruns=0` — a red
test is red, not flaky. Do not silence a failure by asking for a rerun.

**Debugging.** `bootstrap`'s logger defaults to `INFO`, which already
streams download and import progress — reach for that instead of adding
`print()`. If ORM objects look stale mid-test, recreate the session or
re-run `Base.metadata.create_all()` against the test engine rather than
reusing state across tests.

`examples/01_bootstrap.py` is exercised directly by `tests/test_example.py`,
and `tests/test_docs_examples.py` asserts that `docs/index.md` embeds that
same script via `{literalinclude}` rather than a hand-copied snippet that
could drift out of sync.

### Verifying test bite

For bug fixes and behavioral changes, show that the regression test fails
inside the real owner call once modified non-test production files are back at
`origin/master` (or `<pre_fix_head>` when fixing a defect introduced earlier in
the same pull request) and newly added production files are gone:

```console
$ : "${BITE_TEST:?set BITE_TEST to the regression test}" && \
  wt=$(mktemp -d) && \
  git worktree add --quiet --detach "$wt" HEAD && \
  ( cd "$wt" && \
    base=${BITE_BASE:-origin/master} && \
    git diff --name-only --no-renames "$base" HEAD | \
    grep -E '\.py$' | \
    grep -Ev '(^|/)tests?/|(^|/)conftest\.py$|(^|/)test_[^/]*\.py$|_test\.py$' \
      > bite.files && \
    git restore --source="$base" --worktree \
      --pathspec-from-file=bite.files && \
    { uv run pytest -rf "$BITE_TEST" 2>&1 | tee bite.log; \
      grep -E '^FAILED ' bite.log | \
        grep -F -- "$BITE_TEST" | \
        grep -Ev 'ImportError|ModuleNotFoundError'; } ); \
  bite=$?; \
  git worktree remove --force "$wt"; \
  test "$bite" -eq 0
```

This runs in a disposable `git worktree` at `HEAD`, so the checkout and any
uncommitted edit stay untouched; commit the change first. Set `BITE_TEST` to a
pytest node id such as `tests/test_x.py::test_name`. `BITE_BASE` defaults to
`origin/master`; set it to the pre-fix commit when the defect was introduced
earlier in the same pull request. The command succeeds only when the runner
reports that test as failed, and it prints the failure line. A missing runner,
a build error or an import error prints no such line, so it is not a bite.
Check that the printed failure is the assertion that describes the defect.

## Documentation

```console
$ just build-docs
```

builds the HTML site (`docs/justfile html`) and then runs the Sphinx
doctest builder (`docs/justfile doctest`) against every
```` ```{doctest} ```` block under `docs/`. Requires
[`just`](https://just.systems/) in addition to `uv`.

`docs/api/*.md` are hand-written pages that call `.. automodule::` — edit
them directly; nothing under `docs/` is generated. `docs/_build/` is build
output and is gitignored.

`docs/redirects.txt` feeds the `rediraffe` extension. After renaming or
removing a documentation page, regenerate the diff instead of hand-editing
guesses:

```console
$ just -f docs/justfile redirects
```

## Releasing

Never create tags. Never push tags. The owner handles tagging and tag
pushes, because a tag triggers the publish workflow. See
[Release commits](WRITING.md#release-commits).

unihan-db is pre-1.0: APIs may change between minor versions. To cut a
release, update `CHANGES` with the new version and date, bump the version in
`src/unihan_db/__about__.py` and `pyproject.toml`, commit, then tag
`v<version>` and push the tag. The tag push triggers
`.github/workflows/tests.yml`'s `release` job, which builds the package and
publishes to PyPI over trusted publishing (OIDC) — there is no separate
manual upload step. Full checklist:
[docs/project/releasing.md](https://github.com/cihai/unihan-db/blob/master/docs/project/releasing.md).

## Pull requests

One subject per pull request. Unrelated cleanup found along the way belongs
in its own commit, and usually in its own pull request.

Discuss a substantial change via an issue before making it.

Commit format is in [WRITING.md](WRITING.md#commits).

You may merge the pull request once you have the sign-off of one other
developer. If you do not have permission to do that, you may request a
reviewer to merge it for you.

## Decorum

- Participants will be tolerant of opposing views.
- Participants must ensure that their language and actions are free of
  personal attacks and disparaging personal remarks.
- When interpreting the words and actions of others, participants should
  always assume good intentions.
- Behaviour which can be reasonably considered harassment will not be
  tolerated.

Based on
[Ruby's Community Conduct Guideline](https://www.ruby-lang.org/en/conduct/).

## Security

Please do not open a public issue for a vulnerability. Report it through
[GitHub's private vulnerability reporting](https://github.com/cihai/unihan-db/security/advisories/new)
for this repository.
