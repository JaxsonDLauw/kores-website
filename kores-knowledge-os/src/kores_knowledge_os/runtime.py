from __future__ import annotations

from datetime import datetime, UTC
from pathlib import Path
import json

from .config import Config


RUNTIME_TEMPLATES: dict[str, str] = {
    "MEMORY.md": """# Kores Runtime Memory

## Identity
- Workspace: Kores local prototype
- Role: active runtime memory for the Knowledge OS

## Source Of Truth
- `AGENTS.md`
- `kores-wiki/wiki/overview.md`
- `kores-wiki/wiki/index.md`
- `kores-wiki/wiki/decisions/`

## Startup Read Order
1. `AGENTS.md`
2. `kores-wiki/wiki/overview.md`
3. `kores-wiki/wiki/index.md`
4. `kores-wiki/runtime/MEMORY.md`
5. `kores-wiki/runtime/pending.md`
6. `kores-wiki/runtime/wip.md`

## Notes
- Keep this file compact.
- Store durable decisions in `wiki/decisions/`, not here.
""",
    "pending.md": """# Pending

## Active
- Fill this with open work items that survive across sessions.

## Blocked
- None yet.
""",
    "wip.md": """# Work In Progress

## Current Focus
- Bootstrapping Kores Knowledge OS phase 1

## Last Safe Resume Point
- Review `kores-wiki/catalog/summary.md`
- Check `kores-wiki/runtime/health.md`
- Continue with the next prototype phase
""",
}


def ensure_runtime_files(config: Config) -> None:
    runtime_root = config.runtime_root
    feedback_root = runtime_root / "feedback"
    runtime_root.mkdir(parents=True, exist_ok=True)
    feedback_root.mkdir(parents=True, exist_ok=True)

    for filename, content in RUNTIME_TEMPLATES.items():
        target = runtime_root / filename
        if not target.exists():
            target.write_text(content, encoding="utf-8")

    for filename in ("approved.json", "rejected.json"):
        target = feedback_root / filename
        if not target.exists():
            target.write_text("[]\n", encoding="utf-8")


def write_health_report(
    config: Config,
    stats: dict,
    warnings: list[str],
    *,
    lint_warning_count: int = 0,
    skills_count: int = 0,
) -> Path:
    health_path = config.runtime_root / "health.md"
    generated_at = datetime.now(UTC).isoformat()
    lines = [
        "# Health",
        "",
        f"- Generated at: `{generated_at}`",
        f"- Total files indexed: `{stats['total_files']}`",
        f"- Total roots scanned: `{len(stats['roots'])}`",
        f"- Canonical files: `{stats['classification_counts'].get('canonical', 0)}`",
        f"- Working memory files: `{stats['classification_counts'].get('working_memory', 0)}`",
        f"- Volatile exhaust files: `{stats['classification_counts'].get('volatile_exhaust', 0)}`",
        f"- Skills indexed: `{skills_count}`",
        f"- Lint warnings: `{lint_warning_count}`",
        "",
        "## Warnings",
    ]

    if warnings:
        lines.extend(f"- {warning}" for warning in warnings)
    else:
        lines.append("- None")

    lines.extend(
        [
            "",
            "## Root Counts",
        ]
    )
    for root_name, count in stats["root_counts"].items():
        lines.append(f"- `{root_name}`: `{count}`")

    health_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return health_path


def build_warnings(config: Config) -> list[str]:
    warnings: list[str] = []
    expected = config.workspace_root / "leads" / "SKILL-REGISTRY.md"
    alternate = config.workspace_root / "internal" / "leads" / "SKILL-REGISTRY.md"
    if not expected.exists() and alternate.exists():
        warnings.append(
            "Expected `leads/SKILL-REGISTRY.md` is missing while `internal/leads/SKILL-REGISTRY.md` exists."
        )
    elif not expected.exists():
        warnings.append("Expected `leads/SKILL-REGISTRY.md` is missing.")

    return warnings


def write_runtime_snapshot(config: Config, stats: dict) -> None:
    snapshot_path = config.runtime_root / "snapshot.json"
    snapshot = {
        "config": config.name,
        "generated_total_files": stats["total_files"],
        "classification_counts": stats["classification_counts"],
        "root_counts": stats["root_counts"],
    }
    snapshot_path.write_text(json.dumps(snapshot, indent=2) + "\n", encoding="utf-8")
