# C.R.A.P (Code Reader for Assisted Programming)
**C.R.A.P** is a **local-first code analysis CLI** that generates **evidence-backed code explanations**, **risk findings**, and **review reports** for Python, TypeScript, and JavaScript repositories.
It is designed for AI-assisted workflows that still need deterministic, auditable, and trustworthy results.

## Why C.R.A.P?
Most code analysis tools are either too shallow, too opaque, or too dependent on remote AI calls.
C.R.A.P focuses on three non-negotiables:

- **Local-first analysis** by default
- **Evidence-backed output** (file path + line ranges for claims)
- **Read-only source guarantee** (no source rewriting)

This makes C.R.A.P suitable for developer review workflows, pre-merge validation, and CI gates.

## Core Capabilities
- Analyze Python, TypeScript, and JavaScript codebases
- Extract structure: functions, classes, imports
- Detect risky patterns with language-specific rules
- Generate deterministic reports in Markdown and JSON
- Produce a scan manifest with file hashes for auditability
- Run focused diff analysis against a Git base reference
- Enforce quality thresholds via CI-friendly exit codes

## Architecture Overview
C.R.A.P is built as two conceptual layers.

### Layer 1: Truth Engine (deterministic, local)
The Truth Engine performs all factual extraction and analysis.
It reads source files, builds language-aware structure models, runs risk rules, and emits evidence links for each finding.

Key modules:
- `config`: resolves defaults + project config
- `ignore`: combines `.gitignore` and `.crapignore`
- `discovery`: selects supported files
- `reader`: read-only file access + hashing
- `engines`: language-specific extractors and risk detectors
- `pipeline`: orchestrates scan/diff/explain flows
- `reporters`: writes `report.md`, `report.json`, and `manifest.json`

### Layer 2: Narration Engine (optional in future)
Narration can improve wording, but must never invent facts.
In v1, C.R.A.P is deterministic-first and fully usable without AI.
Any future narration layer must consume structured facts and preserve evidence citations.

## Trust and Safety Model
### Read-only guarantee
- C.R.A.P does **not modify source code**
- Output writes are constrained to `.crap/` by default
- Path traversal outside output directory is blocked

### Evidence requirement
Every finding includes:
- rule id
- severity
- human-readable description
- evidence references (`path:start-end`)

### Audit manifest
Each run creates `manifest.json` with:
- scanned file paths
- SHA-256 file hashes
- generated output hashes
- run timestamp and config hash

## Supported Languages and Rules
### Python
- Extraction via built-in Python AST
- Example risk rules: `PY-EVAL-EXEC`, `PY-SUBPROCESS-SHELL`, `PY-BARE-EXCEPT`, `PY-EMPTY-EXCEPT`

### TypeScript
- Deterministic structural extraction for functions/classes/imports
- Example risk rules: `TS-EVAL-FUNCTION`, `TS-CHILD-PROCESS`, `TS-EMPTY-CATCH`

### JavaScript
- Deterministic structural extraction for functions/classes/imports
- Example risk rules: `JS-EVAL-FUNCTION`, `JS-CHILD-PROCESS`, `JS-EMPTY-CATCH`

## CLI Commands
### `crap init`
Initializes project config and ignore scaffolding.

### `crap scan [path]`
Scans repository content and generates:
- `.crap/report.md`
- `.crap/report.json`
- `.crap/manifest.json`

### `crap diff --base <ref>`
Analyzes only files changed against the given Git base.
Outputs diff-focused reports in `.crap/diff_report.*`.

### `crap explain <target>`
Explains a file or line range target.
Examples:
- `crap explain src/main.py`
- `crap explain src/main.py:10-80`

### `crap findings`
Lists findings from latest report with filtering/grouping options.

### `crap check`
CI gate command.
Returns:
- `0` pass
- `1` tool/runtime error
- `2` findings at or above configured threshold

### `crap report`
Renders latest generated report to stdout or file.

### `crap clean`
Removes generated report/cache artifacts from output directory only.

### `crap doctor`
Runs environment and configuration checks.

## Installation
### Recommended (isolated)
```bash path=null start=null
pipx install .
```

### Standard
```bash path=null start=null
pip install .
```

## Quick Start
```bash path=null start=null
crap init
crap scan .
crap findings --severity medium --group-by severity
crap check --fail-on high
```

## Output Files
- `report.md`: readable summary for developers
- `report.json`: structured data for automation
- `manifest.json`: trust receipt (what was scanned + hashes)

## Privacy Notes
C.R.A.P is local-first and deterministic by default.
If optional AI narration is enabled in future versions, only minimum redacted context should be shared, and all narrative claims must stay grounded in evidence.

## SEO Keywords
Local code analysis tool, deterministic code review CLI, evidence-based static analysis, Python TypeScript JavaScript code scanner, AI-assisted code review with citations, read-only developer tooling, CI code quality gate CLI.

## License
Add your project license information here.
