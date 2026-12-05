# Code and architecture review (`cihai/unihan-db`)

Posture: `experimental` (pre-1.0 SQLAlchemy ORM schema, importer, and bootstrap
helpers for Unicode UNIHAN data).

[Posture](https://github.com/cihai/.github/blob/HEAD/CONTRIBUTING.md#posture)
defines `experimental`, `stable` and `private`.

Review the complete change against `<base>`, including untracked files. Report
all findings in one pass without editing files. Follow
[.github/WRITING.md](.github/WRITING.md) and
[cihai/.github/WRITING.md](https://github.com/cihai/.github/blob/HEAD/WRITING.md).

## Module and ecosystem ownership

| Module / package | Owns | Must not own |
| --- | --- | --- |
| `src/unihan_db/tables.py` | Typed SQLAlchemy `DeclarativeBase` (`Base`), `Unhn` core table (`__tablename__ = "Unhn"`), and field-specialized polymorphic child tables | Engine/session creation, download orchestration, or CLI output |
| `src/unihan_db/importer.py` | Mapping normalized `unihan_etl` records onto every ORM relationship declared on `Unhn` (including all IRG source columns) | Re-parsing raw Unihan text syntax already normalized by `cihai/unihan-etl` |
| `src/unihan_db/bootstrap.py`, `src/unihan_db/__init__.py` | SQLAlchemy engine/session setup, `bootstrap_unihan()`, `is_bootstrapped()`, and `to_dict()` row serialization | Import-time `setup_logger()` or directory creation side effects, hardcoded table names diverging from `Unhn.__tablename__`, or cross-package `_internal` imports |
| Upstream `cihai/unihan-etl` / sibling `cihai/cihai` | Raw UNIHAN archive extraction and field normalization (`unihan-etl`); application-level character lookup and plugin container (`cihai`) | Unverified claims in docs that `cihai` depends on `unihan-db` unless `cihai/pyproject.toml` declares `unihan-db` |

### Adapter versus duplicated rule

`unihan_db.importer` and `unihan_db.bootstrap` adapt normalized `unihan_etl`
records into typed SQLAlchemy ORM rows defined in `unihan_db.tables`. Block
when `unihan_db` duplicates `unihan_etl` field parsers, hardcodes schema names
owned by `tables.py`, or imports `unihan_etl._internal` symbols in new code.

### Changing the map

Do not `BLOCK` against `<base>:REVIEW.md`'s prior owner row when a pull request
migrates an invariant cleanly to a single owner, updates callers, tests, and
`REVIEW.md` in the same diff, and states the old and new owner in the pull
request description. Before blocking on placement, state the strongest case
that the change is a valid boundary adapter or ownership transfer and explain
why that case fails.

### Rejected here

- **Divergent table names and omitted ORM column mappings**
  ([`3bba5cb`](https://github.com/cihai/unihan-db/commit/3bba5cb)):
  `bootstrap.py` carried `TABLE_NAME = "Unihan"` while `tables.py` defined
  `Unhn.__tablename__ = "Unhn"`, and `importer.py` omitted `kIRG_SSource` and
  `kIRG_UKSource` relationships declared on `Unhn` as trunk migration debt.
  Derive table names from `Unhn.__tablename__`, cover every `Unhn` relationship
  in `importer.py`, and verify round-trip `is_bootstrapped()` state in offline
  fixture tests.
- **Import-time logging configuration and filesystem side effects**
  ([`3bba5cb`](https://github.com/cihai/unihan-db/commit/3bba5cb)):
  `bootstrap.py` called `setup_logger()` and `__init__.py` created
  `dirs.user_data_dir` at module import on trunk. Keep library imports pure
  (`NullHandler` only, per [src/unihan_db/AGENTS.md](src/unihan_db/AGENTS.md))
  and defer directory creation and handler setup to explicit bootstrap or CLI
  entry points.
- **Cross-package `_internal` imports and unverified dependency claims**
  ([`3bba5cb`](https://github.com/cihai/unihan-db/commit/3bba5cb)): Do not add
  imports from `unihan_etl._internal` (trunk `__init__.py` carries a legacy
  `unihan_etl._internal.app_dirs` import as migration debt), and do not state
  that `cihai` builds on `unihan-db` unless `cihai/pyproject.toml` lists
  `unihan-db` as a dependency.
- **Untested type narrowing or suppressed diagnostics**: Never add bare
  `# type: ignore` or `# noqa`, silent `except Exception: pass` blocks, or
  `TypeGuard` / `TypeIs` functions that return `True` without checking runtime
  fields.

## Regression baseline and decision

1. For bug fixes and behavioral changes, prove the regression test fails on
   `<base>` (or on `<pre_fix_head>` when fixing a defect introduced earlier in
   the same open pull request) using the offline zipped fixtures under
   `tests/fixtures/` without network calls or mocking the owning module.
2. Run the production-only revert check (for behavioral changes),
   `uv run ruff check .`, `uv run ruff format . --check`, `uv run ty check .`,
   `uv run pytest`, and the shared `check-workarounds` action in CI.
3. Require temporary upstream workarounds to be declared in
   `.github/workarounds.toml` with a pinned issue URL, a
   `pypi:<pkg>>=<version>` removal predicate (or `issue_only = true` with
   `reason_no_lock`), and the workaround `id` cited in source, verified by the
   shared `check-workarounds` action in CI.
4. Emit `BLOCK` or `NO FINDINGS` (plus optional non-blocking `NOTE` items).
   Every `BLOCK` must cite the file and rule or failing input and state a
   concrete test, command, or code observation that would prove the finding
   wrong.

## Verdict

These rules decide which findings block.

- **Base run**: A finding that code misbehaves shows its check run on `<base>`
  and on the change, with one line of output from each.
- **Existing and separate**: Behavior `<base>` already has does not block.
  Report it as a `NOTE`, unless the change adds a promise the behavior breaks;
  then the broken promise is the finding.
- **Unverified**: A gate nobody ran is unverified. Name the command that would
  run it. It holds the merge until someone runs it, and it does not make the
  verdict `BLOCK`.
- **Behavior defects**: A behavior defect blocks when a caller can reach it in
  a supported environment, or when it breaks a promise in the pull request
  description, a docstring, help text or the changelog. Otherwise it is a
  `NOTE`.
- **Checks and claims**: A weakened check, a rule written in a second place and
  a behavior claimed as tested with no test that bites block whether or not a
  caller reaches them.
