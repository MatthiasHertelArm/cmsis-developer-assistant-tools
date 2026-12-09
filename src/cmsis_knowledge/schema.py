# Copyright (c) 2026 Arm Limited (or its affiliates). All rights reserved.
# SPDX-License-Identifier: Apache-2.0
"""The contract with the readers of a pack's or a workspace's knowledge: where it lives, what a unit may say, and
the layout of the index file.

The CMSIS Developer Assistant reads the index with Node's SQLite (``src/core/knowledge/store.ts``). A change here
that a reader would notice raises ``SCHEMA_VERSION``; readers refuse an index of another major version. The
extension builds a workspace's index itself (``src/core/knowledge/indexer.ts``), to this same contract.
"""

#: Major version of the index layout (``info.schema_version``).
SCHEMA_VERSION = 1
#: Version of the unit format and the folder layout (``info.format_version``). 2: the ``runs`` relation, the
#: workspace layout, and the counts and licences in ``info``.
FORMAT_VERSION = 2

#: The folder of a pack that holds its knowledge, next to the PDSC.
KNOWLEDGE_DIR = ".knowledge"
#: The units, one Markdown file each, below ``KNOWLEDGE_DIR``.
UNITS_DIR = "units"
#: The built index, below ``KNOWLEDGE_DIR``.
INDEX_NAME = "knowledge.db"

#: The folder of a workspace (a project) that holds its knowledge: the units in ``kb/``, the index in
#: ``knowledge.db``. The CMSIS Developer Assistant reads ``.cmsis/knowledge.db`` of every workspace folder, and of
#: the user's home folder, whose units hold for every workspace.
WORKSPACE_DIR = ".cmsis"
#: The units of a workspace, below ``WORKSPACE_DIR``.
WORKSPACE_UNITS_DIR = "kb"
#: The name of that folder in 0.2.0, which only previews of the assistant read. Found without ``kb``, it gets a hint.
WORKSPACE_UNITS_DIR_BEFORE = "units"
#: The index of a workspace, below ``WORKSPACE_DIR``.
WORKSPACE_INDEX_NAME = "knowledge.db"

KNOWLEDGE_TYPES = ("concept", "procedure", "rule", "pattern", "troubleshooting")
#: ``draft``: not yet read by a person; ``reviewed``: read by one; ``user``: written by a person (an agent never sets it).
STATUSES = ("draft", "reviewed", "user")
#: Relations a unit names in its frontmatter, each a list of unit ids; ``runs`` takes tool ids instead.
RELATIONS = ("requires", "refines", "conflicts_with", "supersedes", "constrains", "produces", "consumes", "references",
             "runs")
#: The relation from a procedure to the tools it tells the agent to run (``tool:<name>``). Unlike ``applies_to``
#: with the key ``tool`` it filters nothing.
RUNS_RELATION = "runs"
#: Keys of ``applies_to``. ``compiler`` is another name for ``toolchain``.
APPLIES_KEYS = ("device", "family", "board", "part", "core", "component", "api", "pack", "toolchain", "compiler", "tool")
TOOLCHAINS = ("AC6", "GCC", "CLANG", "IAR")
#: Tools a unit usually names; another name is allowed with a warning, since a typo would never match.
KNOWN_TOOLS = (
    "csolution", "cbuild", "cpackget", "cbridge", "cbuild2cmake", "packchk", "svdconv", "packgen", "vcpkg",
    "gen-pack", "cmsis-solution", "cmsis-debugger", "pyocd", "jlink", "openocd", "gdb", "daplink", "fvp", "west", "vela",
    "uv2csolution",
)
#: A summary is what a search returns; longer ones eat the agent's token budget.
SUMMARY_MAX_WORDS = 40

#: Frontmatter fields that are columns of ``nodes``; every other field is kept in ``nodes.meta``.
COLUMN_FIELDS = ("id", "type", "domain", "title", "summary")

#: Relation of every unit of a pack to that pack: the unit is offered only to projects that use the pack.
SCOPE_RELATION = "scoped_to"
#: Relation of a board to a part mounted on it (``<mountedPart>``).
PART_RELATION = "has_part"

#: Info keys every index carries; a pack's index also has ``pack``, and each licence of its units a
#: ``license_<id>`` row with the count (``license_unknown`` for units without one).
INFO_KEYS = ("schema_version", "format_version", "builder", "builder_version", "scope", "units", "nodes", "edges")
#: ``info.scope``: a pack's units are offered only to projects that use the pack, a workspace's to every project.
SCOPES = ("pack", "workspace")

DDL = """
CREATE TABLE nodes(id TEXT PRIMARY KEY, kind TEXT, type TEXT, domain TEXT, title TEXT,
                   summary TEXT, body TEXT, meta JSON);
CREATE TABLE edges(src TEXT, rel TEXT, dst TEXT, qual JSON, PRIMARY KEY(src, rel, dst));
CREATE TABLE unresolved(src TEXT, key TEXT, value TEXT);
CREATE TABLE info(key TEXT PRIMARY KEY, value TEXT);
CREATE VIRTUAL TABLE nodes_fts USING fts5(id UNINDEXED, title, summary, body, symptoms, triggers,
                                          tokenize='porter unicode61');
CREATE INDEX edges_dst ON edges(dst, rel);
"""
