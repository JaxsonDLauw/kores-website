from __future__ import annotations

from pathlib import Path
import argparse

from .adapters import generate_adapters, place_adapters, sync_shared
from .catalog import build_catalog
from .chat import run_chat
from .config import load_config
from .entities import build_entities_catalog
from .exporter import export_all, export_demo
from .lint import run_lint
from .objects import build_objects_catalog
from .retrieval import search_all, write_query_report
from .benchmark import run_benchmark
from .runtime import (
    build_warnings,
    ensure_runtime_files,
    write_health_report,
    write_runtime_snapshot,
)
from .skills import build_skills_catalog
from .summariser import summarise_markdown


def default_config_path() -> Path:
    return Path(__file__).resolve().parents[2] / "configs" / "kores-local.json"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="kores-knowledge-os")
    parser.add_argument(
        "--config",
        type=Path,
        default=default_config_path(),
        help="Path to the local JSON config file.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser(
        "install",
        help="Scan this machine for AI tools and projects. Builds ~/.kores/machine.md for cross-project intelligence. Run once on first install. No config file required.",
    )
    subparsers.add_parser(
        "update-machine",
        help="Refresh ~/.kores/machine.md from current machine state.",
    )
    subparsers.add_parser("bootstrap", help="Create runtime files and rebuild the catalog.")
    subparsers.add_parser("build-catalog", help="Rebuild the catalog only.")
    subparsers.add_parser("summarise", help="Build markdown summaries for canonical markdown files.")
    subparsers.add_parser("build-skills", help="Build a catalog of SKILL.md files.")
    subparsers.add_parser("build-entities", help="Build the canonical entities catalog.")
    subparsers.add_parser("build-objects", help="Build typed OORAG objects and relationships.")
    subparsers.add_parser("lint", help="Run governance lint checks.")
    subparsers.add_parser("export-dashboard-data", help="Write sanitized dashboard snapshot JSON files.")
    subparsers.add_parser("export-demo-data", help="Write committed sanitized demo JSON files.")
    subparsers.add_parser("benchmark", help="Run the Kores OS capabilities benchmark.")
    subparsers.add_parser("serve", help="Run the local FastAPI server for the dashboard control surface.")
    subparsers.add_parser(
        "analyse-skills",
        help="Score and cluster all skills. Outputs skills-analysis.md with quality scores, categories, duplicates, and Kores Skills roadmap.",
    )
    subparsers.add_parser(
        "benchmark-kores-skills",
        help="Compare each Kores Skill against its source benchmark using the shared quality scoring.",
    )
    adapter_parser = subparsers.add_parser(
        "generate-adapters",
        help="Output CLAUDE.md, .cursorrules, llms.txt, AGENTS-CODEX.md, ANTIGRAVITY.md",
    )
    adapter_parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Output dir (default: kores-adapters/ in workspace root)",
    )
    subparsers.add_parser(
        "place-adapters",
        help="Copy generated adapter files to workspace root for automatic tool loading.",
    )
    subparsers.add_parser(
        "sync-shared",
        help="Sync high-confidence canonical knowledge to ~/.kores/shared/ for use in new projects.",
    )
    chat_parser = subparsers.add_parser(
        "chat",
        help="Ask a question using your workspace as context.",
    )
    chat_parser.add_argument("query", help="Your question or task")
    chat_parser.add_argument(
        "--limit",
        type=int,
        default=5,
        help="Number of context items to retrieve (default: 5)",
    )
    query_parser = subparsers.add_parser("query", help="Search files, skills, and entities from the local catalog.")
    query_parser.add_argument("query", help="Search query")
    query_parser.add_argument("--limit", type=int, default=10, help="Maximum results per section.")
    report_parser = subparsers.add_parser("query-report", help="Write a markdown report for a query into runtime.")
    report_parser.add_argument("query", help="Search query")
    report_parser.add_argument("--limit", type=int, default=10, help="Maximum results per section.")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command in ("install", "update-machine"):
        from .installer import run_install

        return run_install()

    config = load_config(args.config)

    if args.command == "bootstrap":
        ensure_runtime_files(config)
        stats = build_catalog(config)
        summary_stats = summarise_markdown(config)
        skill_stats = build_skills_catalog(config)
        entity_stats = build_entities_catalog(config)
        object_stats = build_objects_catalog(config)
        lint_stats = run_lint(config)
        warnings = build_warnings(config)
        write_runtime_snapshot(config, stats)
        health_path = write_health_report(
            config,
            stats,
            warnings,
            lint_warning_count=lint_stats["lint_warnings"],
            skills_count=skill_stats["skills_written"],
        )
        export_stats = export_all(config)
        adapter_results = generate_adapters(config, Path(config.workspace_root) / "kores-adapters")
        placed = place_adapters(config, Path(config.workspace_root) / "kores-adapters")
        print(
            "Bootstrapped runtime memory, catalog, summaries, skills, entities, objects, and lint. "
            f"Health report: {health_path}. "
            f"Summaries: {summary_stats['summaries_written']}. "
            f"Skills: {skill_stats['skills_written']}. "
            f"Entities: {entity_stats['entities_written']}. "
            f"Objects: {object_stats['objects_written']}. "
            f"Dashboard exports: {export_stats['exports_written']}."
        )
        print("Adapter outputs:")
        for name, path in adapter_results.items():
            print(f"  Generated {name}: {path}")
        if placed:
            print("Adapters placed at workspace root:")
            for name, path in placed.items():
                print(f"  Placed {name} → {path}")
        return 0

    if args.command == "build-catalog":
        stats = build_catalog(config)
        warnings = build_warnings(config)
        write_runtime_snapshot(config, stats)
        health_path = write_health_report(config, stats, warnings)
        print(f"Catalog rebuilt. Health report: {health_path}")
        return 0

    if args.command == "summarise":
        stats = summarise_markdown(config)
        print(f"Summaries written: {stats['summaries_written']}")
        return 0

    if args.command == "build-skills":
        stats = build_skills_catalog(config)
        print(f"Skills written: {stats['skills_written']}")
        return 0

    if args.command == "build-entities":
        stats = build_entities_catalog(config)
        print(f"Entities written: {stats['entities_written']}")
        return 0

    if args.command == "build-objects":
        stats = build_objects_catalog(config)
        print(
            f"Objects written: {stats['objects_written']} "
            f"(relationships: {stats['relationships_written']})"
        )
        return 0

    if args.command == "lint":
        stats = run_lint(config)
        print(f"Lint warnings: {stats['lint_warnings']} ({stats['lint_path']})")
        return 0

    if args.command == "export-dashboard-data":
        stats = export_all(config)
        print(f"Dashboard exports written: {stats['exports_written']}")
        return 0

    if args.command == "export-demo-data":
        stats = export_demo(config)
        print(f"Demo exports written: {len(stats)}")
        return 0

    if args.command == "benchmark":
        return run_benchmark(config)

    if args.command == "serve":
        import subprocess
        import sys

        api_path = Path(__file__).resolve().parents[2] / "api.py"
        if not api_path.exists():
            print(f"API server not found at {api_path}")
            return 1
        print("Starting Kores OS API server on http://127.0.0.1:7433")
        print("Press Ctrl+C to stop.")
        try:
            subprocess.run([sys.executable, str(api_path)], cwd=api_path.parent)
        except KeyboardInterrupt:
            print("\nServer stopped.")
        return 0

    if args.command == "analyse-skills":
        from .skill_analyser import run_skill_analysis

        return run_skill_analysis(config)

    if args.command == "benchmark-kores-skills":
        from .skill_analyser import run_benchmark_kores_skills

        return run_benchmark_kores_skills(config)

    if args.command == "generate-adapters":
        out = args.output or Path(config.workspace_root) / "kores-adapters"
        results = generate_adapters(config, out)
        for name, path in results.items():
            print(f"  {name}: {path}")
        return 0

    if args.command == "place-adapters":
        out = Path(config.workspace_root) / "kores-adapters"
        placed = place_adapters(config, out)
        for name, path in placed.items():
            print(f"  Placed {name} -> {path}")
        return 0

    if args.command == "sync-shared":
        results = sync_shared(config)
        for name, path in results.items():
            print(f"  Synced {name} -> {path}")
        return 0

    if args.command == "chat":
        return run_chat(config, args.query, args.limit)

    if args.command == "query":
        results = search_all(config, args.query, args.limit)
        print_section("Files", results["files"], render_file_result)
        print_section("Skills", results["skills"], render_skill_result)
        print_section("Entities", results["entities"], render_entity_result)
        return 0

    if args.command == "query-report":
        report_path = write_query_report(config, args.query, args.limit)
        print(f"Query report written: {report_path}")
        return 0

    parser.error(f"Unknown command: {args.command}")
    return 2


def print_section(title: str, items: list[dict], renderer) -> None:
    print(f"== {title} ==")
    if not items:
        print("None")
        print("")
        return
    for index, item in enumerate(items, start=1):
        print(f"{index}. {renderer(item)}")
    print("")


def render_file_result(item: dict) -> str:
    return (
        f"[{item['classification']}] score={item['score']} "
        f"{item['relative_path']} :: {item['title']}"
    )


def render_skill_result(item: dict) -> str:
    return (
        f"[{item['root_name']}] score={item['score']} "
        f"{item['skill_name']} :: {item['title']}"
    )


def render_entity_result(item: dict) -> str:
    return (
        f"[{item['entity_type']}] score={item['score']} "
        f"{item['entity_name']} :: {item['source_path']}"
    )
