# Changelog

## 0.2.2

- A unit takes a third `status`: `user`, for a unit a person wrote. An agent never sets
  it; the CMSIS Developer Assistant 2.10.0 counts it as trusted, as it does `reviewed`.
  Format and schema of the index are unchanged.

## 0.2.1

- The units of a workspace are in `.cmsis/kb/` (was `.cmsis/units/`), as the CMSIS
  Developer Assistant 2.10.0 reads them. The format of the units and of the index is
  unchanged (format 2, schema 1); the `path` an index records for a unit follows the
  folder. `--workspace` on a folder that has `.cmsis/units/` and no `.cmsis/kb/` ends
  with the hint to rename it.
- The home folder takes the layout of a workspace, for a user's knowledge that holds
  in every project: `cmsis-knowledge build --workspace ~` reads `~/.cmsis/kb/` and
  writes `~/.cmsis/knowledge.db`, which the assistant 2.10.0 reads in every window.
- A file that is an Agent Skill (frontmatter `name` and `description`, none of the
  fields of a unit) gets one error that says so, instead of five, one for each field
  it lacks.
- The README installs the package from a release of this repository (the tag, or
  the wheel of the release). The package is on neither PyPI nor TestPyPI, so the
  commands of the earlier README did not work.

## 0.2.0

Format 2 (`info.format_version`); the index layout stays schema 1, so readers of
0.1.0 indexes read these too.

- `--workspace`: check and build the knowledge of a project, units in
  `.cmsis/units/`, the index `.cmsis/knowledge.db`, no PDSC. Nothing is scoped
  (`info.scope = workspace`, no `scoped_to`, no `info.pack`); `applies_to` names are
  written in the form a project yields, without a warning, and a `--known` index that
  has the entity confirms them. The CMSIS Developer Assistant 2.9.5 builds the same
  index itself.
- The relation `runs`: the tools a procedure tells the agent to run, as `tool:<name>`
  (`tool:csolution`, `tool:cmsis_action`), as the core index of the assistant has it.
  A tool it names becomes a `tool` entity; it filters nothing.
- `info` also has `nodes`, `edges` and, per licence of the units, `license_<id>` with
  the count (`license_unknown` for units without one), as the core index has them.
- A `--known` index also confirms `applies_to` names: a name it has is not listed in
  `unresolved`.

## 0.1.0

First release.

- `cmsis-knowledge check`, `build` and `info`: check the knowledge units of a CMSIS pack
  (`.knowledge/units/*.md`) and write the index the CMSIS Developer Assistant reads
  (`.knowledge/knowledge.db`, schema 1).
- Every problem with its file and line, also as GitHub Actions annotations; `--strict`
  for CI.
- `applies_to` names checked against the PDSC of the pack and of the packs it requires
  (pack root, local repository, index cache, or downloaded with `--fetch`); a name that
  cannot be checked is written with a warning, never dropped.
- Every unit scoped to its pack (`scoped_to`, `info.scope = pack`); parts mounted on a
  board as `part:` entities.
- The same input gives the same file; `SOURCE_DATE_EPOCH` dates a build.
