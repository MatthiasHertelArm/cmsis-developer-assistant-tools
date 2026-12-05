# Copyright (c) 2026 Arm Limited (or its affiliates). All rights reserved.
# SPDX-License-Identifier: Apache-2.0
"""A workspace's index: units in .cmsis/kb, no PDSC, nothing scoped, names written unconfirmed; and `runs`."""

from __future__ import annotations

import shutil
import sqlite3
from contextlib import closing
from pathlib import Path

import pytest

from cmsis_knowledge import __version__
from cmsis_knowledge.build import BuildError, Options, build
from cmsis_knowledge.cli import main
from cmsis_knowledge.schema import FORMAT_VERSION, SCHEMA_VERSION

from conftest import FIXTURES, unit_text


@pytest.fixture
def workspace(tmp_path: Path) -> Path:
    target = tmp_path / "blinky"
    shutil.copytree(FIXTURES / "workspace", target)
    return target


def rows(db: Path, sql: str, *args: object) -> list[tuple]:
    with closing(sqlite3.connect(db)) as con:
        return con.execute(sql, args).fetchall()


def write(workspace: Path, name: str, text: str) -> None:
    path = workspace / ".cmsis" / "kb" / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def test_the_fixture_workspace_builds_clean(workspace: Path) -> None:
    result = build(Options(workspace, workspace=True))
    assert result.written and not result.report.errors, result.report.lines()
    # The one warning is on purpose: a unit without a licence counts as license_unknown.
    assert result.report.lines() == [".cmsis/kb/debug/ts-blinky-hardfault.md:2: warning: no 'license': name the "
                                     "licence of the unit's text (an SPDX identifier)"]
    db = workspace / ".cmsis" / "knowledge.db"
    assert result.out == db
    info = dict(rows(db, "SELECT key, value FROM info"))
    assert info == {"schema_version": str(SCHEMA_VERSION), "format_version": str(FORMAT_VERSION),
                    "builder": "cmsis-knowledge", "builder_version": __version__, "scope": "workspace", "units": "3",
                    "nodes": "5", "edges": "10", "license_Apache-2.0": "1", "license_MIT": "1",
                    "license_unknown": "1"}


def test_a_workspace_scopes_nothing_and_writes_no_pack(workspace: Path) -> None:
    build(Options(workspace, workspace=True))
    db = workspace / ".cmsis" / "knowledge.db"
    assert rows(db, "SELECT count(*) FROM edges WHERE rel='scoped_to'") == [(0,)]
    assert rows(db, "SELECT value FROM info WHERE key='pack'") == []


def test_workspace_names_take_the_ids_a_project_yields_and_stay_unconfirmed(workspace: Path) -> None:
    build(Options(workspace, workspace=True))
    db = workspace / ".cmsis" / "knowledge.db"
    applies = rows(db, "SELECT src, dst FROM edges WHERE rel='applies_to' ORDER BY src, dst")
    assert applies == [
        ("concept-blinky-wiring", "board:STMicroelectronics::NUCLEO-F429ZI"),
        ("concept-blinky-wiring", "component:ARM::CMSIS:CORE"),
        ("concept-blinky-wiring", "device:STM32F429ZITx"),
        ("proc-blinky-release", "pack:Keil::STM32F4xx_DFP"),
        ("proc-blinky-release", "toolchain:AC6"),
        ("ts-blinky-hardfault", "core:Cortex-M4"),
    ]
    unresolved = rows(db, "SELECT src, key FROM unresolved ORDER BY src, key")
    assert unresolved == [("concept-blinky-wiring", "board"), ("concept-blinky-wiring", "component"),
                          ("concept-blinky-wiring", "device"), ("proc-blinky-release", "pack")]


def test_a_known_index_confirms_names(workspace: Path, tmp_path: Path) -> None:
    base = tmp_path / "base.db"
    with closing(sqlite3.connect(base)) as con:
        con.execute("CREATE TABLE nodes(id TEXT PRIMARY KEY)")
        con.executemany("INSERT INTO nodes VALUES(?)", [("device:STM32F429ZITx",), ("pack:Keil::STM32F4xx_DFP",)])
        con.commit()
    build(Options(workspace, workspace=True, known=[base]))
    keys = rows(workspace / ".cmsis" / "knowledge.db", "SELECT key FROM unresolved ORDER BY key")
    assert keys == [("board",), ("component",)]


def test_runs_links_a_procedure_to_tool_nodes(workspace: Path) -> None:
    build(Options(workspace, workspace=True))
    db = workspace / ".cmsis" / "knowledge.db"
    assert rows(db, "SELECT dst FROM edges WHERE rel='runs' ORDER BY dst") == [("tool:cmsis_action",), ("tool:csolution",)]
    assert rows(db, "SELECT id, kind, type FROM nodes WHERE type='tool' ORDER BY id") == [
        ("tool:cmsis_action", "entity", "tool"), ("tool:csolution", "entity", "tool")]


def test_runs_takes_tool_ids_only(workspace: Path) -> None:
    write(workspace, "proc-bad.md", unit_text("proc-bad", type_="procedure", extra="runs: [csolution]\n"))
    result = build(Options(workspace, workspace=True))
    assert not result.written
    assert any("runs 'csolution'" in line for line in result.report.lines())


def test_paths_are_relative_to_the_workspace_folder(workspace: Path) -> None:
    build(Options(workspace, workspace=True))
    paths = rows(workspace / ".cmsis" / "knowledge.db",
                 "SELECT id, json_extract(meta, '$.path') FROM nodes WHERE kind='knowledge' ORDER BY id")
    assert paths == [("concept-blinky-wiring", ".cmsis/kb/concept-blinky-wiring.md"),
                     ("proc-blinky-release", ".cmsis/kb/proc-blinky-release.md"),
                     ("ts-blinky-hardfault", ".cmsis/kb/debug/ts-blinky-hardfault.md")]


def test_family_and_component_without_vendor_are_errors_in_a_workspace(workspace: Path) -> None:
    write(workspace, "concept-x.md", unit_text("concept-x", extra="applies_to:\n  family: [STM32F4]\n  component: [CMSIS:CORE]\n"))
    result = build(Options(workspace, workspace=True))
    messages = [d.message for d in result.report.errors]
    assert any("family 'STM32F4'" in m for m in messages) and any("component 'CMSIS:CORE'" in m for m in messages)


def test_a_workspace_without_units_cannot_be_built(tmp_path: Path) -> None:
    with pytest.raises(BuildError, match=r"\.cmsis/kb/"):
        build(Options(tmp_path, workspace=True))


def test_the_folder_name_of_0_2_0_gets_a_hint(workspace: Path) -> None:
    (workspace / ".cmsis" / "kb").rename(workspace / ".cmsis" / "units")
    with pytest.raises(BuildError, match=r"keeps its units in \.cmsis/kb/; this one has \.cmsis/units/, the name of the "
                                         r"folder before 0\.2\.1: rename it"):
        build(Options(workspace, workspace=True))


def test_the_home_folder_is_a_workspace_like_any_other(tmp_path: Path, workspace: Path) -> None:
    home = tmp_path / "home"
    shutil.copytree(workspace / ".cmsis" / "kb", home / ".cmsis" / "kb")
    result = build(Options(home, workspace=True))
    assert result.written and result.out == home / ".cmsis" / "knowledge.db"
    assert rows(result.out, "SELECT value FROM info WHERE key='scope'") == [("workspace",)]


def test_the_cli_builds_a_workspace(workspace: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["build", "--workspace", str(workspace)]) == 0
    out = capsys.readouterr().out
    assert "\nworkspace: 3 units" in out and (workspace / ".cmsis" / "knowledge.db").is_file()
