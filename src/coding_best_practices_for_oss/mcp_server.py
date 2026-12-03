"""MCP server exposing the code-quality checker as tools, calling it as a library.

Installed as the `coding-best-practices-for-oss-mcp` console script (see pyproject.toml):
    coding-best-practices-for-oss-mcp --root /path/to/project          # stdio, for VS Code / Claude
    coding-best-practices-for-oss-mcp --root /path/to/project --http   # HTTP on 127.0.0.1:8000
Without --root, the current working directory is the project root.

Rules are found with the package's own registry (discover_rules) and
described from their Rule attributes (id, name, description, ...).
Analysis runs through core.runner.Runner, read-only (no anchor file created).
"""

import argparse
import dataclasses
import enum
import logging
import sys
from pathlib import Path

from fastmcp import FastMCP
from fastmcp.tools import ToolResult

from coding_best_practices_for_oss.core.registry import discover_rules
from coding_best_practices_for_oss.core.rule import Rule
from coding_best_practices_for_oss.core.runner import Runner, RunResult

# Only paths under this folder may be analyzed. Set by main() from --root
# (VS Code passes ${workspaceFolder}); defaults to the current directory.
ALLOWED_ROOT = Path.cwd().resolve()

# With the stdio transport, stdout carries the MCP protocol. The checker logs
# in-process now, so every log line must go to stderr or it corrupts the stream.
logging.basicConfig(stream=sys.stderr, level=logging.INFO, force=True)

mcp = FastMCP(
    "code-quality-checker",
    instructions=(
        "Runs code-quality and best-practice checks on open-source projects. "
        "Call list_rules to see available rules, run_checks to analyze a project, "
        "and explain_rule for details on a specific rule ID such as DOC001."
    ),
)


# --- Rule discovery --------------------------------------------------------------

def _load_rules() -> dict[str, type[Rule]]:
    """Index the rules found by the package's own registry by their id."""
    return {r.id: r for r in discover_rules()}


RULES = _load_rules()


# --- Serialization -----------------------------------------------------------------

def _to_jsonable(obj):
    """Turn rule metadata and issue objects into plain JSON-friendly values."""
    if obj is None or isinstance(obj, (str, int, float, bool)):
        return obj
    if isinstance(obj, enum.Enum):
        return obj.name
    if isinstance(obj, Path):
        return str(obj)
    if isinstance(obj, dict):
        return {str(k): _to_jsonable(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple, set)):
        return [_to_jsonable(v) for v in obj]
    if hasattr(obj, "to_dict"):
        return _to_jsonable(obj.to_dict())
    if dataclasses.is_dataclass(obj):
        return _to_jsonable(dataclasses.asdict(obj))
    if hasattr(obj, "__dict__"):
        return {k: _to_jsonable(v) for k, v in vars(obj).items() if not k.startswith("_")}
    return str(obj)


def _rule_summary(rule: type[Rule]) -> dict:
    return {
        "id": rule.id,
        "name": rule.name,
        "category": rule.category,
        "default_severity": rule.default_severity,
        "scope": _to_jsonable(rule.scope),
        "description": rule.description,  # HTML
    }


def _issue_line(issue: dict) -> str:
    """Format one serialized issue as a single compact line: severity, rule, location, message."""
    loc = issue.get("location") or {}
    where = str(loc.get("file_path") or "?")
    if loc.get("start_line") is not None:
        where += f":{loc['start_line']}"
        if loc.get("start_column") is not None:
            where += f":{loc['start_column']}"
    severity = issue.get("severity")
    severity = getattr(severity, "name", severity)  # str-based enums would print as "Severity.MAJOR"
    return f"[{severity}] {issue.get('rule_id')} {where} - {issue.get('message')}"


def _rules_text(rules: list[dict]) -> str:
    """Format the rule summaries as a compact text list, one rule per line (no HTML description)."""
    lines = [f"{len(rules)} rule(s):"]
    lines += [f"{r['id']} [{r['default_severity']}] ({r['category']}) {r['name']}" for r in rules]
    return "\n".join(lines)


def _safe_path(path: str) -> Path:
    """Resolve a user-supplied path and refuse anything outside ALLOWED_ROOT."""
    p = Path(path) if Path(path).is_absolute() else ALLOWED_ROOT / path
    p = p.resolve()
    if not p.is_relative_to(ALLOWED_ROOT):
        raise ValueError(f"Path must be inside {ALLOWED_ROOT}")
    if not p.is_dir():
        raise ValueError(f"Not a folder: {p}")
    return p


# --- Analysis ----------------------------------------------------------------------

def _analyze(project: Path, rule_ids: list[str] | None = None) -> RunResult:
    """Run the checks on a project with the package's own Runner.

    A fresh Runner per call, so no state is shared between tool calls.
    Rules are instantiated by the Runner itself; rule_ids restricts the run
    (case-insensitive) and raises LookupError for unknown ids.
    create_anchor_file=False keeps the analysis read-only: the server must
    not write files into the analyzed project.
    """
    runner = Runner(project, rule_ids=rule_ids, create_anchor_file=False)
    return runner.run()


# --- Tools -------------------------------------------------------------------------

@mcp.tool
def list_rules(category: str | None = None) -> ToolResult:
    """List available rules with their ID, name, category, default severity and description.

    The text content is a compact list (id, severity, category, name); the structured
    content, {"result": [...]}, also holds the HTML description of each rule.

    Args:
        category: Optional filter, e.g. "documentation".
    """
    rules = RULES.values()
    if category:
        rules = [r for r in rules if r.category == category]
    summaries = [_rule_summary(r) for r in sorted(rules, key=lambda r: r.id)]
    return ToolResult(content=_rules_text(summaries), structured_content={"result": summaries})


@mcp.tool
def explain_rule(rule_id: str) -> dict:
    """Return everything known about one rule: description, severity, impacts
    and estimated remediation effort.

    Args:
        rule_id: The rule ID, e.g. "DOC001".
    """
    rule = RULES.get(rule_id.upper())
    if rule is None:
        raise ValueError(f"Unknown rule {rule_id!r}. Use list_rules to see valid IDs.")
    return {
        **_rule_summary(rule),
        "effort_minutes": rule.effort_minutes,
        "impacts": _to_jsonable(rule.impacts),
    }


@mcp.tool
def run_checks(path: str = ".", rules: list[str] | None = None) -> ToolResult:
    """Analyze a project folder and return the issues found.

    The text content is a compact summary with one line per issue; the structured
    content holds the full details (impacts, effort, secondary locations, ...).

    Args:
        path: Project folder, absolute or relative to the workspace root.
            Defaults to the workspace root itself.
        rules: Optional rule IDs to run (e.g. ["DOC001"]); all enabled rules if omitted.
    """
    result = _analyze(_safe_path(path), rules)
    issues = _to_jsonable(result.issues)
    data = {
        "project": result.display_path,
        "summary": result.summary(),
        "rules_run": [rule.id for rule in result.rules],
        "rules_disabled_by_config": result.disabled,
        "rule_errors": result.errors,
        "files_checked": result.files_checked,
        "duration_seconds": round(result.duration, 3),
        "issue_count": len(result.issues),
        "issues": issues,
    }
    lines = [f"Project: {data['project']}", f"Summary: {data['summary']}"]
    if data["rules_disabled_by_config"]:
        lines.append(f"Disabled by config: {_to_jsonable(data['rules_disabled_by_config'])}")
    if data["rule_errors"]:
        lines.append(f"Rule errors: {_to_jsonable(data['rule_errors'])}")
    lines += [_issue_line(issue) for issue in issues]
    return ToolResult(content="\n".join(lines), structured_content=_to_jsonable(data))


def main() -> None:
    global ALLOWED_ROOT
    parser = argparse.ArgumentParser(description="MCP server for the code-quality checker")
    parser.add_argument("--root", default=".", help="project folder to analyze (default: current directory)")
    parser.add_argument("--http", action="store_true", help="serve over HTTP instead of stdio")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    a = parser.parse_args()

    ALLOWED_ROOT = Path(a.root).expanduser().resolve()
    if not ALLOWED_ROOT.is_dir():
        parser.error(f"--root is not a folder: {ALLOWED_ROOT}")
    logging.getLogger(__name__).info("Workspace root: %s", ALLOWED_ROOT)

    if a.http:
        mcp.run(transport="http", host=a.host, port=a.port)
    else:
        mcp.run()


if __name__ == "__main__":
    main()
