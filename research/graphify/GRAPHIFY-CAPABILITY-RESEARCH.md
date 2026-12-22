# Graphify Capability Research & Evaluation — Erasyntech ERP

**Project:** Erasyntech ERP
**Phase:** Phase 2 — Task 2.2 (Research & evaluation only; **no installation; not run against project; no development**)
**Document type:** Official-source research + practical evaluation (not an architecture decision; **not a change to the six-phase roadmap**; **not** installing or authorizing installation)
**Research snapshot date:** 2026-11-30
**Official project evaluated:** **Graphify-Labs/graphify** (official repo `https://github.com/Graphify-Labs/graphify`, branch **v8**; website `https://graphify.com`; docs `https://docs.graphify.com`; **open-source CLI package PyPI `graphifyy`** [double-y], CLI command **`graphify`**; official package only — "Other `graphify*` packages on PyPI are not affiliated"; **hosted product "Graphify"** `https://app.graphify.com`, MCP `https://api.graphify.com/mcp`, separate from open-source CLI).
**Source policy:** official Graphify-Labs sources only — repository files, official docs at `docs.graphify.com`, official project pages. No third-party content relied on. **Nothing invented; unsupported/unverified marked.** **No Graphify installation; no `graphify` run; no package added; no project file modified.**

> Legend: **[Verified]** = read on official page/repo in this pass. **[Inferred]** = reasoning from verified material. **[Unverified]** = not confirmed; not a capability. **[N/A]** = not provided. **[Project]** = Erasyntech-side requirement/assumption, not Graphify fact.
> Project grounding (unchanged): `AGENTS.md` §3 Knowledge Graph **Graphify**; §8 Graphify Guidelines (analyze source-code deps, module relationships, DB relationships, architecture components, documentation dependencies; **generated graph data must be reviewed; not treated as verified business requirements; outputs inside `graphify-out/`**); `README.md`; Phase-1 frozen **v0.2 Initial Draft (Frozen Baseline)** `planning/requirements/REQUIREMENTS-BASELINE-RECORD.md`; SRS **SC-032/SC-033**, **OQ-011**; Task 2.1 `research/tryton/TRYTON-CAPABILITY-RESEARCH.md`. **Six-phase roadmap not changed; no industry research; no DB design; no architecture decision; ADR-003 (Proposed) not decided.**

---

## 1. Purpose and architecture of Graphify

**[Verified]** (`https://github.com/Graphify-Labs/graphify` README; `…/v8/ARCHITECTURE.md`; `https://docs.graphify.com/concepts/architecture`; `https://docs.graphify.com/concepts/how-it-works`; `https://docs.graphify.com/concepts/how-graphify-is-different`)

**Purpose.** "Turn any codebase, with its docs, SQL schemas, configs, and PDFs, into a queryable knowledge graph"; "Shared codebase context for agents and humans"; trace dependencies; understand component connections; give coding agents reusable context across sessions; **not a vector index** ("no embeddings, no vector store: a real graph you traverse"); a **`/graphify` skill** for Claude Code/Cursor/Codex/Gemini CLI/OpenCode/20+ assistants; optional hosted "Graphify" always-on layer. **Fits `AGENTS.md` §8 intent** (analyze code deps, module/db/architecture/doc relationships) **[Project]**, subject to review & not authoritative (SC-033).

**Architecture.** **Python library + skill.** `ARCHITECTURE.md` pipeline:

```
detect() → extract() → build() → cluster() → analyze helpers → report.generate() → export.to_*()
```

- `detect.py` scan summary; `extract.py` per-file tree-sitter AST + specialized extractors → `{nodes, edges}` (+ hyperedges); `build.py` merge/resolve → **NetworkX** graph; `cluster.py` **Leiden** communities (fallback **NetworkX Louvain**; `PYTHONHASHSEED=0` for determinism); `analyze.py` `god_nodes`, `surprising_connections`, `suggest_questions`, `find_import_cycles`, `graph_diff`; `report.py` `GRAPH_REPORT.md`; `export.py` `to_json/to_html/to_obsidian/to_svg/to_graphml/to_canvas/to_cypher`, `to_wiki`, `callflow_html`; `cache.py` semantic/AST cache; `security.py` `validate_url/safe_fetch/validate_graph_path/sanitize_label/redact_secrets`; `validate.py` schema; `serve.py` **MCP** stdio/HTTP; `watch.py` rebuild-on-change; `ingest.py` URL→corpus; `merge`/`merge-graphs`/`global`.
- **Two data paths:** **local deterministic AST/code extraction (no LLM, nothing leaves machine; no API key; `--code-only`; `GRAPHIFY_BACKEND=none`)** vs **semantic extraction** for docs/PDFs/images/video/audio which **may send input to a configured model backend** (see §10 security). 
- **Every edge explained:** `relation` + `confidence`. **Provenance [Verified]:** `EXTRACTED` (explicit in source) / `INFERRED` (derived by resolution or semantic analysis; **not necessarily model-created**; read evidence/confidence) / `AMBIGUOUS` (uncertain; human review). **Direction matters** (`A→B`); `graphify path` respects direction; `--undirected`. **"A path is evidence, not a runtime guarantee."** `graph.schema_version` + `graph.graphify_version`. 
- **Not RAG/vector memory** (how-graphify-is-different); complementary to grep/language-servers/memory; **not formal proof** (formal verification is a separate hosted feature; "Graph traversal itself is not a formal proof"). 

**Practical relevance to Erasyntech ERP [Project].** Offline-local knowledge graph over `tryton-modules/`, Tryton core (Python) if present, `platform/` SaaS control plane, SQL/PostgreSQL schemas, docs/ADRs; aids onboarding, change-impact, caller tracing, module mapping, doc/code sync; **outputs reviewed, not authoritative** (AGENTS §8; SC-032 "verify official docs & compatibility first"; SC-033). **Nothing run; no code exists yet in `tryton-modules/`/`platform/`; recommendation ≠ install.**

**Unresolved:** exact CLI version to pin for our use (OQ-011; see §10 version discrepancy); hosted vs local choice; `.graphifyrc`; semantic backend; behavior on actual Tryton/PostgreSQL corpus (not tested). 

---

## 2. How it generates and stores knowledge graphs

**[Verified]** (`…/ARCHITECTURE.md`; `https://docs.graphify.com/concepts/outputs`; `…/concepts/architecture`; `…/concepts/provenance`; README "three files"; `.graphifyignore`; config)

**Generation.** Scan root (honor `.gitignore`, `.graphifyignore`, `--exclude`, `--no-gitignore`, `.graphifyrc`, `node_modules` default exclusion, ignore-change reconciliation); **classify** files; **local tree-sitter AST + specialized extractors**; optional **semantic pass** (docs/PDFs/images/media; model backend); **merge & cross-file symbol/import resolution**; **relationship inference** (clearly tagged); **community detection** (Leiden/Louvain) + labeling (LLM-free hub names; optional model labeling; `label`, `--missing-only`, `.graphify_labels.json.sig`, `--cluster-only`, `--resolution`, `--exclude-hubs`, `--no-label`, `--no-viz`, `--wiki`); **`GRAPHIFY_OUT`** output dir (default `graphify-out/`; **AGENTS requires `graphify-out/`** **[Project]**); `GRAPHIFY_ROOT`; `.graphify_root`; `.graphifyrc`. 

**Stored outputs [Verified]** in `graphify-out/`:
- **`graph.json`** — machine-readable **NetworkX node-link** (`nodes`/`links`, `edges` compat; `directed:false` but **arc order = direction** `_src/_tgt`; restore via `paths.load_node_link_graph`; nodes `id/label/source_file/file_type` + `source_location` + `source` + metadata; edges `relation/calls|imports|inherits|mixes_in|uses|references|…`, `confidence`, confidence score; `graph.schema_version`, `graph.graphify_version`); **`GRAPH_REPORT.md`** (communities/central concepts/surprising connections/suggested questions; `EXTRACTED/INFERRED/AMBIGUOUS`); **`graph.html`** interactive viz (5k-node default; aggregated; `--node-limit`; `export html`; `--no-viz`); **`manifest.json`** (content fingerprints for change detection); **`cache/`** (AST + semantic caches); **`converted/`**; **`cost.json`**; optional **Obsidian vault/SVG/GraphML/Cypher/Mermaid wiki**. **`graphify section`/`get_section`** reads source at query time (confined to project root, `redact_secrets`, not stored in graph.json).
- **Commit/share:** `graph.json` can be committed; **union merge driver** `merge=graphify`, `.gitattributes`, `PYTHONHASHSEED=0`, pre-commit rebuild, `merge-graphs`, `global`; **treat graph with same access controls as source** ("holds names and paths"). **Hosted** keeps graph server-side.
- **`.graphifyrc`** project config (`language.*`, `viz_node_limit`, `query_budget`, `query_depth`, `demote_docs`, `excludes`); **not a formal spec we read at runtime**. 

**`AGENTS.md` alignment [Project].** Store generated outputs inside `graphify-out/`; **review generated data; not verified requirements.** No roadmap change. 

**Limitations [Verified].** **"A graph is a map … Dynamic dispatch, generated code, missing inputs, and stale scans can leave gaps. Inspect source citations before relying on a relationship."** Not every node is a function; not every edge has line number; fields vary; **stale graph unless refreshed**; **`INFERRED`/`AMBIGUOUS` need checking**; **community shifts** require re-label; **"not a formal proof"**; **source-cited evidence still needs human review.** 

**Unresolved:** exact `graph.json` schema per release (`schema_version`); hosted vs local storage; whether Tryton-specific XML/`tryton.cfg` become first-class edges (not verified, §4); retention/commit policy (not decided). 

---

## 3. Supported programming languages and file types

**[Verified]** `https://docs.graphify.com/concepts/supported-inputs` (alias `…/open-source/features/languages`; repo input table; `pyproject.toml`); README "~40 languages"; docs lists **63 grammars** (hosted); **"growing set"; "Parser coverage varies by construct; specialized extractors may require an optional package; support differs by language and construct; framework and dynamic-language coverage varies; some formats use dedicated or heuristic parsers."**

**General-purpose code [Verified]:** Python, JavaScript, TypeScript, Go, Rust, Java, C, C++, Ruby, C#, Kotlin, Scala, PHP, Swift, Lua, Zig, Elixir, Julia, Groovy, PowerShell, Fortran, Verilog, Bash, + web Vue/Svelte/Astro/JSX/TSX, + additional listed. **Python `.py` first-class** (nested classes, `PoolMeta`-style metaclasses parsed as Python; **no Tryton-runtime semantics**). 
**SQL [Verified]:** `.sql`; tables/views/FKs/joins; **`sql` extra**; **works best PostgreSQL & T-SQL**; **Oracle PL/SQL & `.pls/.pks/.pkb/.pck` NOT supported**; **live PostgreSQL schema read-only** (`modules-…databases`, `…/cookbooks/postgres-schema-graph`, `graphify merge…`; tables/views/functions/FKs) — **not connecting here**. 
**Terraform/HCL, OCaml/CLisp, Robot, Apex, Liquid, package & MCP manifests** (`pyproject.toml`,`go.mod`,`pom.xml`,`package.json`,`tsconfig`,`pnpm-workspace`,MCP JSON; **`pyproject.toml` contributes metadata, no symbols**; **`tryton.cfg` NOT listed/verified**; **Tryton XML data (`<data><record>`, `inherit`, `noupdate`, `tryton.rng`) NOT verified**). 
**Documents [Verified]:** Markdown/MDX/reST/text/HTML + **semantic backend**; PDFs (`pdf` extra); Word/Excel (`office`); images; video/audio (`video`; faster-whisper local; semantic separate); Google Workspace (`google-workspace`+`gws`); **web pages via `add`**. **Potentially sensitive files always skipped** (`.env`, keys, certs, SSH, credential dotfiles `.netrc/.npmrc/.pypirc/.git-credentials`); `--code-only`. **Unlisted extensions skipped unless `.graphifyrc language.*`**; shebang for extensionless; non-UTF-8 `errors="replace"`. 

**Exact extension list per installed version** → run `python -c "import graphify.detect…CODE_EXTENSIONS"` officially; **not run here**. **No claim of universal language support; no Tryton-specific support verified.** 

**Practical relevance [Project].** Python backend + Tryton modules covered at AST level; SQL schema + PostgreSQL; Markdown/RST/requirements docs + ADRs; configs `tryton.cfg`/`.tryton*` **only if classifiable** (not verified); `.bak`/archived stale backup should be excluded via `.graphifyignore`; generated `graphify-out/` excluded. **Unsupported/unverified marked.** 

---

## 4. Python project and Tryton module analysis capability

**Python [Verified].** First-class; local tree-sitter; **no eval/exec**; `pyproject.toml` packaging; FastAPI/Django noted (not assumed); nested classes; **`mixes_in`**; `PoolMeta`-style metaclass syntax parsed; **`@` decorators**; `from x import`/`import`; package `__init__` re-exports; `__init__.py`-empty → no symbols; **call-graph second pass `INFERRED`**; **dynamic calls not always resolved; not runtime type-checking.** 

**Tryton relevance [Project + Inferred].** **Tryton is Python** (`trytond`, `modules/*`, `trytond_*`, `PoolMeta`, `register()`, `register_mixin`, `__setup__/__post_setup__`, `ModelSQL/ModelView`, `fields.*`, `@RPC`, `Pool`, `ir.*`, XML data; see Task 2.1). Graphify can **statically map** Tryton Python: **modules, classes, methods, imports, inheritance (`ModelSQL, ModelView`, `PoolMeta`), mixins (`mixes_in`), function references, call graph, communities**, plus **module directories**, docs, `tryton.cfg` (if classified), **`tryton.rng`/XML** (if classified), `register`/`register_mixin` calls. 

**NOT verified / limitations [Unverified].**
- **No Tryton-specific extractor is verified.** **Tryton `tryton.cfg` `depends`/`extras_depend`, `[register]`, `[register_mixin]`, `[tryton]`, XML `noupdate`, `ref`, `inherit`, `groups`, `menuitem`, `ir.model.data`, XML view XPath** are **not proven to become first-class graph edges**; **no automatic reconstruction of the Tryton `Pool`.** 
- **`PoolMeta` dynamic pool registration, `register()` order, runtime `__setup__`, `@RPC` exposure, `Pool` routers, `register_authentication_service`, `register_mixin`, `PoolMeta` extension across modules, conditional `depends` XML** are **static-parse only / unverified**; **`INFERRED` ≠ runtime.** 
- **Module dependency `tryton.cfg depends` ≠ Python import graph**; **module `version` series match (Tryton 8.2)** not modeled; **AGENTS §5 "inspect Tryton first" still required; Task 2.1 not replaced.** 
- **No Graphify run against Tryton core (not present/installed; restriction); no claim Tryton core maps perfectly.** 

**Practical relevance [Project].** Once custom modules exist in `tryton-modules/`, Graphify can aid understanding; **must corroborate Tryton `PoolMeta`/`register`/XML/`tryton.cfg depends` with official Tryton docs + source (`code.tryton.org`; Task 2.1) + review.** 

---

## 5. Module, class, function, import and dependency relationship extraction

**[Verified]** README "Cross-file links `calls`/`imports`/`inherits`/`mixes_in` ~40 languages"; `ARCHITECTURE.md`; `…/concepts/how-graphify-finds-dependencies`; `…/concepts/deduplication`; `…/concepts/follow-calls`; `…/concepts/trace`; `…/concepts/provenance`; MCP `affected`/`shortest_path`; `find_import_cycles`.

**Extracted [Verified]**
- **Modules/files**: file nodes; cross-file; communities; package manifests; `__init__` re-exports; `merge-graphs` cross-repo; `global`. 
- **Classes/types**: `inherits`, `mixes_in`, `method`, nested-type IDs; `PoolMeta` syntax; **`ModelSQL/ModelView`** parents (static). 
- **Functions/methods**: `defines`, `method`, `calls` (`EXTRACTED` direct/`INFERRED` second pass), `references`, caller/callee, **`god_nodes`, `find_import_cycles`, `affected`, `shortest_path`, `graph_diff`, `get_neighbors`, `get_node`, `explain`, `path`, `query`, `surprising_connections`, `suggest_questions`.** 
- **Imports/dependencies**: `imports`, `uses`, `references`, package/lockfile metadata, SQL FK, `imports` resolution + re-exports + aliases (`tsconfig`/`package.json`/`pnpm`, Python guards), **`PoolMeta` Python `import`**, community `merge-graphs`. **`explain` shows Degree/Connections; `affected` reverse traversal "what breaks if you change…"; `path` shortest; weakest-hop confidence.** 

**Confidence & direction [Verified].** `EXTRACTED/INFERRED/AMBIGUOUS`; `INFERRED` not always LLM; **`AMBIGUOUS` human-check; unknown/ambiguous not guessed; not runtime guarantee; not formal proof.** 

**Not verified [Unverified/N/A].** Complete runtime call graph; **dynamic dispatch**; `getattr`, `eval`, `exec`, dynamic `Pool` pool-name resolution, `PoolMeta` runtime effects, **Tryton XML `ref`/`inherit`/`noupdate`, `ir.rule` record-rule graph, `RP-*` permission edges, DB-level runtime**; **no semantic business-requirement extraction guarantee**; **`tryton.cfg depends` edge not verified.** **[Project]** **relationships must be reviewed; not verified business requirements (AGENTS §8; SC-033); exact requirement traceability (RTM) is authoritative for requirements, Graphify complements code/docs.** 

---

## 6. Architecture visualization and impact analysis

**[Verified]** README; `…/outputs`, `…/graph.html`, `…/exports`, `…/callflow`, `…/concepts/check-impact`, `…/concepts/follow-calls`, `…/concepts/what-is-formal-verification`, `…/platform/verification`, `…/open-source/features/pr-impact`, `…/test-impact`, `…/reviews`, `…/community-detection`, `…/multi-repo`.

**Visualization.** `graph.html` interactive force-directed + click/filter/search; communities colors; `GRAPH_REPORT.md`; `export html|callflow-html|…`; `to_obsidian/to_svg/to_graphml/to_cypher`; `to_wiki`; **`GRAPHIFY_VIZ_NODE_LIMIT`/5k cap; aggregated; `--node-limit`; `--no-viz`; `GRAPHIFY_OUT`**; **not generating anything here.** 

**Impact analysis [Verified].** `graphify query`, `path`, `explain`, **`affected`** (MCP reverse traversal; `A calls B` vs `B calls A`; `--undirected`); `find_import_cycles`; `graph_diff`; **`graphify prs`** (PR dashboard/impact/`--conflicts`/`--triage`, `get_pr_impact`, `list_prs`); **PR review** (hosted `@graphify review`, review_status, colliding PRs; confidence score; **not formal proof**); **test impact** (affected tests; not run); **formal verification** (**hosted** "prove changed functions behave same"; separate; **not graph traversal**; "**A path is evidence, not a runtime guarantee**"). **Change-impact/architecture queries fit AGENTS §8 [Project].** 

**Limitations.** "Dynamic dispatch, generated code, missing inputs, stale scans leave gaps; inspect source citations." **No proof of safe change; no runtime; not requirement/tenant/security proof; no test execution in core CLI verified; formal verification separate hosted feature.** 

---

## 7. Incremental graph updates and large-project scalability

**[Verified]** README `--update`, `--cluster-only`, `--force`, `--exclude-hubs`, `hook`, `watch`, `merge-graphs`; `…/incremental-updates`, `…/keep-the-graph-fresh`, `…/community-detection`, `…/outputs`, `…/shared-team-graph`, `…/multi-repo`, `BENCHMARKS.md`; `ARCHITECTURE.md`; `…/team-workflows`.

**Incremental [Verified].**
- `graphify update .`, `/graphify . --update`, `graphify extract` **incremental**; **`manifest.json` content fingerprints**; **AST cache**; **semantic cache**; re-extract only changed files; **`--force` full rescan; `GRAPHIFY_FORCE=1`; `update --force` shrink-guard override; `--no-cluster`; `cluster-only`; `label --missing-only`; `check-update` (cron-safe)**; `watch .` (+`watch` extra); **git hooks** `hook install/status/uninstall` (commit/branch/merge/rebase/`git pull`; background → briefly stale; `GRAPHIFY_SKIP_HOOK`); **code vs semantic separate** (code-only update **doesn't** refresh docs; `/graphify --update` for docs); **JS/TS re-resolve triggers full AST batch reconciliation**; **`PYTHONHASHSEED=0` deterministic; `extracted_sources/failed_sources` shrink guards; incomplete→retry; `--force` recovery.** 
- **Not re-reading docs for code-only update**; **re-clustering may reshuffle communities → re-label**; **hooks async briefly stale.** 

**Scalability [Verified].** Large-project mechanisms: `.gitignore`/`.graphifyignore`/`--exclude`; `node_modules` exclusion; `--code-only`; AST/semantic caches; incremental; **8 workers**; batching (`--batch-size` 100, ~16k ctx; `GRAPHIFY_VIZ_NODE_LIMIT`; query `--budget`/`--depth` 1-6; `query_budget`/`query_depth`; `--exclude-hubs`); **viz cap 5k; shrink guards; `GRAPHIFY_OUT` per worktree; `merge-graphs`/`global` for multi-repo; hosted monorepo/cross-repo + always-on.** 

**Benchmarks [Verified but vendor-reported; not independent].** `BENCHMARKS.md` + docs: e.g. **recall@10 0.497 / QA 45.3% LOCOMO**, **76% LongMemEval-S**, **ERPNext cross-tool 82.0% key-fact coverage vs 70.8%**, **0 LLM credits build**, token-reduction claims, PR-review **71% vs 56%**, **judge validated (90.6%, κ=0.81)**; **"Your counts will differ"; reproduction commands; not run here.** **Not proof for Erasyntech/Tryton scale.** 

**Not verified [Unverified].** No official hard size limits for Erasyntech; no `tryton.core` full test; no RAM/CPU/time guarantees; **Windows/WSL performance** not run; **semantic cost**; **community instability at scale.** **[Project]** keep scope small first (AGENTS §8); outputs reviewed. 

---

## 8. Compatibility: VS Code, OpenCode, Windows 11 + WSL2

**[Verified]** README "One install, any assistant, any OS… Windows"; `https://docs.graphify.com/open-source/installation`; `…/agents/vscode`, `…/agents/other`, `…/integrations/vscode`, `…/cookbooks/opencode`, `…/open-source/agents/codex`, `…/make-agents-use-the-graph`, `…/mcp-server`, `…/self-host`, `…/troubleshooting`; `SECURITY.md`.

**Coding agents.** 20+ assistants; **`graphify install`** detects; **`--project`**; per-platform `graphify <platform> install`; **VS Code + Copilot** (`graphify` VS Code integration + Copilot CLI; **`graphify <platform>`**; MCP; always-on via instruction files); **OpenCode** ("Graphify CLI for other coding agents… OpenCode…"; **"Set up Graphify with OpenCode" `docs…/cookbooks/opencode`**; **instruction-file `AGENTS.md`** + skill `.agents/skills/graphify/…` + `.agents/skills`; `graphify install`/`graphify … opencode install` **[exact per-platform command name for OpenCode not separately quoted; see official OpenCode page; do not invent]**; **note our `AGENTS.md` already exists; Graphify docs warn `graphify install` writes instruction files — instructs user; would not run now**); Codex/Cursor/Claude/Gemini; **local CLI `graphify query/path/explain`** vs **MCP** (local `graphify-mcp` stdio; `graphifyy[mcp]`; optional HTTP `--transport http` `127.0.0.1` `--host 0.0.0.0`; **don't expose 0.0.0.0 insecurely**; hosted MCP `api.graphify.com/mcp`; choose which graph MCP queries; **"neither block establishes universal precedence"**; **"before changing config/project file tell user and wait for yes"** **[docs agent rule; we are not doing it]**). 

**Environment.** **Python 3.11.5–3.14**; **`uv`/`pipx`/`pip`** (`uv tool install graphifyy`; `pipx install graphifyy`; `pip install graphifyy`; extras `graphifyy[mcp/watch/sql/pdf/office/video/terraform/ocaml/commonlisp/robot/leiden/google…]`; `GRAPHIFY_BACKEND`/keys; **no install performed**); **CLI `graphify`**; **no network listener default; stdio**. 
- **Windows 11:** supported; `winget install astral-sh.uv`; uv-managed Python; **PowerShell quoting**; `uvx`; `command not found`; `uv tool update-shell`; **PATH**; **Windows shell drive-path handling**; `PYTHONHASHSEED=0`; **merge-driver PATH for GUI git**; **`.gitattributes`**; project says **Windows 11 + WSL2 Ubuntu + VS Code + OpenCode + Git + D:\ + `/mnt/d`** (AGENTS §10/SC-023/024/025/026/027; **not inventing; no assumption production==local**; **nothing installed; not run**). 
- **WSL2:** Debian/Ubuntu `apt`+`pipx`/`uv`; Linux; **D on D: `/mnt/d/Erasyntech-ERP`; `GRAPHIFY_OUT`; `GRAPHIFY_ROOT`; `.graphify_root`; `.graphify_root` inside `graphify-out`; `GRAPHIFY_OUT` sibling marker `.graphify_root`; `.graphifyrc`; symlink rules; `os.walk(followlinks=False)`; LF/CRLF `PYTHONHASHSEED=0`; Docker `Dockerfile`; `hatch-tryton` irrelevant.** **Cross `C:` vs `D:` no large deps on C (AGENTS §10; project keeps outputs `graphify-out/`).** 

**Not verified [Unverified].** No Graphify run in this env; exact OpenCode per-platform token; WSL↔Windows PATH quirks; version pin; no claim it doesn't touch files **when actually run later** (docs say it writes `graphify-out/` + optional instruction files + hooks + MCP config; **would need explicit approval; not done**). 

---

## 9. CLI / API / workflow integration options

**[Verified]** README full command reference; `https://docs.graphify.com/open-source/configuration/cli`, `…/reference/overview`, `…/mcp-server`, `…/mcp-tools`, `…/open-source/features/mcp-tools`, `…/features/headless-extraction`, `…/features/exports`, `…/features/multi-repo`, `…/guides/pr-impact`, `…/pr-impact`, `…/agents/*`, `…/self-host`, `ARCHITECTURE.md`, `…/concepts/outputs`. 

**CLI [Verified].** `graphify extract/update/watch/check-update/label/cluster-only/query/path/explain/section/export/merge-graphs/global/add/uninstall/install/<platform>/hook/prs/merge-driver/benchmark…`; `/graphify` skill; `--update/--cluster-only/--force/--no-cluster/--no-viz/--wiki/--code-only/--no-gitignore/--exclude/--no-label/--no-tests/--undirected/--budget/--depth/--graph/--resolution/--exclude-hubs/--batch-size/--missing-only/--project/--platform/--purge/--host/--transport…`; exit codes query `0/3/4`. **Headless** `graphify extract` (no IDE; `GEMINI/GOOGLE/ANTHROPIC/OPENAI/DEEPSEEK/MOONSHOT`/Ollama/Bedrock/`claude`/`GRAPHIFY_BACKEND=none`; `--code-only` no key). 

**Library API [Verified].** `graphify` Python library: `extract`, `collect_files`, `build`, `build_from_json`, `cluster`, `god_nodes`, `surprising_connections`, `suggest_questions`, `find_import_cycles`, `graph_diff`, `report.generate`, `export.*`, `to_wiki`, `write_callflow_html`, `ingest`, `cache.*`, `validate_extraction/assert_valid`, `serve`, `serve_http`, `watch`, `check_update`, `run_benchmark`, `security.*`, `paths.load_node_link_graph`, etc. **`extract(paths, root=…)` list + keyword `root`.** **Not an Erasyntech-used API; not run; no version pinned.** 

**MCP [Verified].** `graphify-mcp`; tools `query_graph`, `affected`, `shortest_path`, `get_node`, `get_neighbors`, `get_community`, `god_nodes`, `get_section`, `graph_stats`, `list_prs`, `get_pr_impact`, `triage_prs`; `query_graph` `seeds`; `--no-tests`/`--exclude`; **`graphify-mcp` `.graphifyrc`**; `graphify-out/` confinement `validate_graph_path`. **OpenCode support (§8).** 

**Git/CI/hooks [Verified].** git hooks; merge driver `python -m graphify merge-driver`; `merge-graphs`; `global`; `PYTHONHASHSEED=0`; `GRAPHIFY_SKIP_HOOK`; `check-update` cron; **headless CI**; PR impact comments; hosted GitHub/GitLab apps (hosted; **not used**); **no Graphify GitHub Action we read; no CI added.** 

**Other [Verified].** exports to **Neo4j Cypher**; GraphML/Obsidian/SVG/Mermaid/wiki; `GRAPHIFY_OUT`; `.graphifyrc`; env vars; `__queue__` N/A; **memory/work-memory** (hosted/local feature; not used); **wiki**. 

**Project relevance [Project].** Could call CLI in `scripts/`, read `graphify-out/graph.json`, query MCP from OpenCode/VS Code, or embed library; **must keep generated `graphify-out/` outputs reviewed (AGENTS §8; SC-033); secrets `.gitignore`; not commit secrets; not change `AGENTS.md`/`README.md`/`scripts/validate_requirements.py`; not affect requirement validation; six-phase roadmap unchanged.** **No integration implemented.** 

---

## 10. Limitations, security considerations, maintenance status

**Limitations [Verified].** 
- **Static, not runtime:** dynamic dispatch/generated code/missing inputs/stale scans; **`INFERRED`/`AMBIGUOUS`** need checking; **not formal proof; not requirement proof; not a security proof; not tenant-isolation proof; not DB-runtime proof.** 
- **Not vector RAG**; query quality depends on graph; names ambiguous → refused (candidates); `INFERRED≠LLM`; **"Use grep for exact strings"**; **not verified for Tryton Pool/XML; no Tryton-specific module verified.** 
- **Coverage:** unlisted extensions skipped; unknown/ambiguous unlinked; no exhaustive language guarantee; **`tryton.cfg`/Tryton-XML not verified**; **oracle SQL unsupported; PostgreSQL/T-SQL best.** 
- **Semantic pass** may need model backend & **send docs/media to provider**; **code-only local** alternative; **`GRAPHIFY_BACKEND=none`/`ollama`.** 
- **Staleness/incremental edge cases** (docs separate; re-cluster re-label; hooks async; shrink-guard `--force`; incomplete retry; cache schema migration rebuild `graphify extract . --code-only --force` / `update . --force`). 
- **Viz limits; query budgets; labeling batch; `INFERRED` review; shrink `force`.** 
- **Multi-repo merge; no isolation; treat graph like source access.** 

**Security [Verified `SECURITY.md` + README Privacy + ARCHITECTURE Security].** **Local dev tool**; **no telemetry/tracking/analytics; no credential storage; not storing API keys; secrets `redact_secrets()`; skip sensitive files; `<untrusted_source>` + anti-injection + `sanitize_label`; `_yaml_str`; `errors="replace"`; `os.walk(followlinks=False)`; `uninstall --purge` guard; `_load_graph` recovery.** **Network boundaries:** AST local; semantic→configured provider (Gemini/Kimi/Claude/OpenAI/DeepSeek/Azure/Bedrock/Ollama/claude; `GRAPHIFY_BACKEND`; Kimi→Moonshot China; Bedrock IAM; data-residency choice); `ingest` explicit fetch; `safe_fetch` http/https-only + block private/loopback/link-local + metadata + no embedded creds + revalidate redirects + size caps (50MB/10MB) + non-2xx; `_NoFileRedirectHandler`; watch local; **optional HTTP MCP `127.0.0.1` default; `0.0.0.0` opt-in; `--transport http`; no default network listener; stdio; `validate_graph_path` `graphify-out/`; `sanitize_label` 256; no `shell=True`; no code exec; hosted MCP OAuth; `GRAPHIFY_QUERY_LOG_DISABLE=1`; query log `~/.cache/graphify-queries.log` no full subgraphs default.** **No network listener default.** 

**Not claimed [N/A/Unverified].** No independent security audit read; no guarantee injection impossible ("table-stakes… requires evasion"); no guarantee secrets never in any custom flow; no runtime sandbox; no verified **tenant-isolation** analysis; **not storing API keys but user envs not inspected; nothing committed.** 

**Maintenance status [Verified].** Official **Graphify-Labs/graphify v8**; **Apache-2.0 + MIT**; ~155k stars/14.9k forks/3.3k commits; active issues/PRs/Discussions/CI; `CHANGELOG.md`, `RELEASING.md`, `CONTRIBUTING.md`, `SUPPORT.md`, `SECURITY.md` (**private vuln reporting; don't public-issue**); **semantic versioning not fully proven**; **NOTE vs PyPI.** 

**Version discrepancy [Verified].** **Repo branch `v8`** vs `SECURITY.md` "Supported Versions Latest 0.9.x / <0.9 No" vs docs examples `Graphify CLI 0.9.97/0.9.123` vs `graph.schema_version` vs hosted docs; PyPI `graphifyy`. **Cannot infer exact pinned supported version from these pages alone; must verify releases/`CHANGELOG`/package metadata + `SECURITY.md` before any real adoption (OQ-011; SC-032).** 

**Project obligations [Project].** **Generated graph data must be reviewed; not verified business requirements (AGENTS §8; SC-033); outputs `graphify-out/`; nothing in `graphify-out/` created; not authoritative for architecture; ADR-001/002 Accepted, ADR-003 Proposed unchanged; Phase-1 frozen unchanged; six-phase roadmap unchanged; no install; no run.** 

---

## 11. Can Graphify help analyze… ? (verified vs inferred vs project; no capability invented)

**[Project] relevance map. Source URLs in §13. [Verified]=Graphify capability read; [Inferred]=likely application; [Unverified]=not confirmed; [N/A]. Nothing run.**

### 11.1 Tryton core and modules
- **[Verified]** Tryton is Python; Graphify maps Python modules/classes/methods/imports/calls/inheritance; communities; docs; SQL. **[Inferred]** Can assist reading **`trytond`** + official `modules/*` (`account`,`stock`,`sale`,`purchase`,`production`,`company`,`currency`,`res`,`ir`,…; Task 2.1) once present/locally available (**not installed; not run; official Tryton source `code.tryton.org` blocked in Task 2.1**); **review output.** **[Unverified]** No Tryton-specific extractor; **`tryton.cfg depends`, `PoolMeta`, `register`, `register_mixin`, XML `noupdate/ref/inherit`, `ir.*` not proven; not authoritative; official Tryton docs+source required.** **No claim Tryton core is analyzed here.**

### 11.2 Erasyntech custom modules
- **[Inferred]** `tryton-modules/` custom `PoolMeta` modules; `register`; `register_mixin`; `fields`; `@RPC`; custom `ir.*`; XML; `tryton.cfg`; ADR-001 hybrid/customization; **[Project] FR-053–057/BR-012/BRule-007/SC-014**; reviewed. **[Unverified]** `tryton-modules/` **currently empty; nothing to analyze; not run.** 

### 11.3 SaaS control plane
- **[Inferred]** `platform/` (empty) custom SaaS **central control DB; tenant registry/lifecycle; server-side tenant resolution; provisioning; module entitlements; subscription/entitlements; admin; API**; **[Project ADR-002 not Tryton core; multi-company≠DB-per-tenant Task2.1; ADR-003 not decided]**; Python call graph + API/DB mapping + review. **[Unverified]** No control-plane code; **not inferring tenant/security correctness; no runtime; no ADR change.** 

### 11.4 Tenant isolation dependencies
- **[Verified]** `affected`, `path`, `query`, `find_import_cycles`, `graph_diff`, `explain`, record-rule data **[static]**; **[Project AGENTS §4; ADR-002; SRS NFR-001/002/004/008/009/011/012/DR-011/012/024; FR-021/025; RP-009–018; SC-009/010/017/018/019/020/021/022; AC-006–010; BR-006/BR-007; `RP-*`; Tryton `ir.rule`**. **[Unverified/N/A]** **Graphify is NOT tenant-isolation verification; not security proof; cannot verify server-side authorization; cannot verify database-per-customer; `ir.rule` runtime/DB not proven; multi-company≠isolation (Task2.1); no code; not run.** **[Project] output reviewed; requirement security analysis separate; no architecture decision.** 

### 11.5 Database and API relationships
- **[Verified]** SQL `.sql` tables/views/FK/joins; **live PostgreSQL read-only**; package manifests; SQL→Neo4j; **static** `trytond` RPC/REST/`@RPC`/route Python references **[if parsed; not Tryton-specific-verified]**; **[Project ADR-002 PostgreSQL + separate per-customer + central control; DR-001…DR-062; §4.4/§4.5; FR-072–076; `trytond` JSON-RPC/XML-RPC/REST Task2.1; NOT DB design].** **[Unverified/N/A]** **No live DB here; no API schema runtime; no verification of `ir.rule`/company isolation; no DB design; no ADR-003; no PostgreSQL connection; nothing run.** 

---

## 12. Limitations & unresolved questions

**Limitations (consolidated).** Static not runtime; `INFERRED/AMBIGUOUS`; dynamic dispatch/generated code/stale scans; not formal proof; not requirement/security/tenant/DB-runtime proof; no Tryton-specific; `tryton.cfg`/Tryton-XML/`PoolMeta` runtime not verified; not vector RAG; no exhaustive language guarantee; unlisted skipped; semantic provider data-residency; viz/query caps; re-cluster; async hooks; shrink `--force`; cache-schema rebuild; multi-repo merge; no independent audit; no independent benchmark; no hard size guarantee; no runtime tested; no installation. 

**Unresolved questions.**
- **OQ-011 / SC-032 / SC-033:** verify **official Graphify-Labs** docs + **compatibility** + exact **CLI version to pin** + **license** + **security model** + **storage `graphify-out/`** + **review process** before adoption; **resolve version discrepancy (v8 vs 0.9.x vs schema vs hosted); `graphifyy` vs `graphify`; not decided.** 
- **Environment:** Python 3.11.5–3.14 vs project; WSL2+Windows+VSCode+OpenCode exact per-platform; WSL↔Windows PATH; no run. 
- **Tryton:** no Tryton-specific; `tryton.cfg depends`; `PoolMeta`/`register`/XML `noupdate/ref/inherit`; Tryton 8.2; `code.tryton.org` blocked Task2.1; no Tryton installed; no core. 
- **Tenant isolation / DB:** can't verify ADR-002/tenant security; no live PostgreSQL; no DB design; no runtime; no ADR. 
- **Semantic backend/data residency:** which provider/Ollama; keys; no secrets; `--code-only`. 
- **Outputs/governance:** commit vs ignore `graph.json`; union merge; `PYTHONHASHSEED=0`; review; `graphify-out/`; **would write files + instruction/hooks/MCP if run later — explicit approval; not now.** 
- **ADR-003:** not decided. **Six-phase roadmap:** not changed. **Phase-1 baseline:** unchanged. 

---

## 13. Recommendation

**Recommendation: `evaluate further`** (not `adopt` automatically; not `reject`).

**Rationale [Project + Verified].** Graphify matches `AGENTS.md` §3/§8 intent and offers strong **offline, deterministic, source-cited code-graph** capabilities (tree-sitter; ~40–63 langs incl. Python; `PoolMeta` Python; SQL/PostgreSQL; incremental + caches + watch + git hooks; communities; `affected`/`path`/`query`; CLI + MCP + library; VS Code + **OpenCode** + **Windows + WSL2**; `.graphifyrc`; secure defaults; active maintenance; permissive license; reviewed outputs in `graphify-out/`). It would help **Tryton core + custom modules + SaaS control plane + tenant-isolation dependency review + DB/API relationship exploration**, **and** **documentation dependency analysis (incl. requirements/ADRs)**, consistent with Phase-1 traceability goals. 

**Why not `adopt` now.** (1) **Restriction: do not install / not run; no application code yet** (`tryton-modules/`,`platform/` empty); nothing to graph. (2) **No Tryton-specific support verified**; `tryton.cfg`/PoolMeta/XML runtime not proven; must corroborate with official Tryton + Task 2.1. (3) **Not authoritative / not formal proof / not security or tenant-isolation proof** (SC-033; AGENTS §8; provenance). (4) **Version discrepancy** (v8 vs 0.9.x vs schema; `graphifyy`); **OQ-011 unresolved; SC-032 verify official + compatibility first.** (5) **Semantic path data-residency**; secrets; no install. (6) **No independent benchmark for Erasyntech/Tryton scale**; vendor benchmarks not proof. 

**Suggested next (only if separately approved; NOT authorizing installation; not a roadmap change; no Phase-2 architecture decision; no ADR-003).** When application code exists and a separate task approves it: pin an official `graphifyy` version verified against **Graphify-Labs** + `SECURITY.md` + `CHANGELOG`; install into isolated env on **D:`/mnt/d`**; **first local `--code-only`, `GRAPHIFY_BACKEND=none`, `.graphifyignore` (exclude `planning/archive`, `graphify-out`, `.env`, secrets, `*.bak`, generated); `GRAPHIFY_OUT=graphify-out/`; `PYTHONHASHSEED=0`; small scope** (one Tryton module); **review output; not feed to requirements/ADRs; keep `scripts/validate_requirements.py` authoritative; nothing committed without review.** 

**The recommendation does NOT automatically authorize installation, running Graphify, modifying files, changing the roadmap, architecture, or Phase 1 baseline, or starting Phase 2 development.**

---

## 14. Official source list (Graphify-Labs only; no third-party relied on)

1. `https://github.com/Graphify-Labs/graphify` (official repo, **v8**; `README.md`, `ARCHITECTURE.md`, `BENCHMARKS.md`, `CHANGELOG.md`, `CONTRIBUTING.md`, `RELEASING.md`, `SECURITY.md`, `SUPPORT.md`, `CODE_OF_CONDUCT.md`, `LICENSE`, `LICENSE-MIT`, `NOTICE`, `Dockerfile`, `pyproject.toml`, `uv.lock`, `AGENTS.md`, `GEMINI.md`, `skills/graphify`, `.claude-plugin`, `.codex-plugin`, `docs/`, `graphify/`, `hooks/`, `scripts/`, `tests/`, `tools/`, `worked/`)
2. `https://raw.githubusercontent.com/Graphify-Labs/graphify/v8/ARCHITECTURE.md`
3. `https://raw.githubusercontent.com/Graphify-Labs/graphify/v8/SECURITY.md`
4. `https://graphify.com`
5. `https://docs.graphify.com` + `https://docs.graphify.com/llms.txt` + `…/llms-full.txt` (+ `…/for-agents.md`, `…/mcp`, `…/feedback`, docs-MCP `https://docs.graphify.com/mcp`)
6. `https://docs.graphify.com/concepts/{architecture,how-it-works,how-graphify-is-different,how-graphify-finds-dependencies,supported-inputs,provenance,outputs,follow-calls,check-impact,what-is-formal-verification,keep-the-graph-fresh,bring-your-stack}` + `…/open-source/features/languages`
7. `https://docs.graphify.com/open-source/{overview,quickstart,installation,mcp-server,self-host,vibe-coding}` + `…/open-source/agents/{overview,claude-code,cursor,codex,vscode,gemini-cli,other,…}` + `…/open-source/configuration/{cli,environment-variables,llm-providers,graphifyrc,ignoring-files}` + `…/open-source/features/{languages,documents-and-media,databases,deduplication,community-detection,incremental-updates,keep-the-graph-fresh,querying,trace,work-memory,pr-impact,exports,headless-extraction,mcp-tools,token-benchmark,honest-token-savings,multi-repo}` + `…/open-source/troubleshooting`
8. `https://docs.graphify.com/guides/{querying,team-workflows,pr-impact,pull-requests}` + `…/guides/team-workflows.md`
9. `https://docs.graphify.com/cookbooks/{opencode,shared-team-graph,postgres-schema-graph,neo4j-export,plan-a-safe-refactor,fastapi-and-django,…}` + `…/cookbooks/opencode`
10. `https://docs.graphify.com/integrations/{vscode,other-agents,claude-code,cursor,codex,github,gitlab,…}` + `…/integrations/vscode`
11. `https://docs.graphify.com/platform/{overview,quickstart,graphify-mcp,verify-connection,graphify-vs-local,reviews,verification,test-impact,memory,wiki,multi-repo…,support/security,support/pricing,support/rate-limits,…}` + `https://app.graphify.com` + `https://api.graphify.com/mcp` (**hosted; NOT used**)
12. `https://docs.graphify.com/changelog/{local,highlights,platform,console}` + `https://github.com/Graphify-Labs/graphify/blob/v8/CHANGELOG.md`
13. `https://pypi.org/project/graphifyy/` (**official package name `graphifyy`; other `graphify*` not affiliated**) + `https://docs.graphify.com/for-agents.md`
14. `https://discuss.tryton.org/c/third-party-modules` referenced for context only **not** used as Graphify source. (Tryton sources for comparison: Task 2.1 file `research/tryton/TRYTON-CAPABILITY-RESEARCH.md`; `https://docs.tryton.org/8.2/…`; `https://code.tryton.org/tryton`.)

**Only official Graphify-Labs sources are relied on for Graphify facts; [Project]/[Inferred]/[Unverified] marks Erasyntech applicability and gaps; nothing invented; no installation; no run.**

---

## 15. Confirmation

- **Only output created:** `research/graphify/GRAPHIFY-CAPABILITY-RESEARCH.md`.
- **No existing files modified;** no `AGENTS.md`/`README.md`/`planning/…` frozen Phase-1 docs/ADRs/`scripts/`/archived backup/roadmap changed; **no `graphify-out/` created; no Graphify outputs; no installation; no `graphify` execution; no package added; no secrets; no industry research; no database design; no architecture decisions; no ADR-003; no Phase-2 development; no six-phase roadmap change.**
- **Recommendation `evaluate further`; does NOT automatically authorize installation.**
