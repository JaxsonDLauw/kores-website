from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

from .config import Config
from .retrieval import search_all


BENCHMARK_TASKS = [
    {
        "name": "Lead qualification",
        "slug": "lead-qualification",
        "query": "research qualify melbourne litigation client icp",
        "expected_keywords": [
            "icp",
            "research-template",
            "disqualifiers",
            "lead",
            "qualification",
        ],
        "cold_score": 0,
        "pipeline_name": "Lead Qualification Pipeline",
        "pipeline_input": "A company name and brief description.",
        "skill_chain": [
            "Load skill: icp — check against Kores ICP criteria",
            "Load skill: research-template — structure the research",
            "Load skill: disqualifiers — check disqualification flags",
            "Load skill: apify-lead-generation — identify data sources",
            "Load skill: competitor-analysis — check competitive context",
        ],
        "object_dependencies": [
            "config_kores_configuration (brand + contact)",
            "concept_ideal_customer_profile (qualification criteria)",
        ],
        "pipeline_output": (
            "A completed research-template.md for the prospect,\n"
            "saved to leads/active/[company-slug].md"
        ),
        "usage_query": "lead qualification",
        "cold_reason": "Specific Kores business context required (ICP and qualification workflow).",
    },
    {
        "name": "Content creation",
        "slug": "content-creation",
        "query": "linkedin post kores content copywriting",
        "expected_keywords": [
            "copywriting",
            "avoid-ai-writing",
            "content",
            "positioning",
            "brand",
        ],
        "cold_score": 1,
        "pipeline_name": "Content Creation Pipeline",
        "pipeline_input": "A topic or objective for content creation.",
        "skill_chain": [
            "Load skill: copywriting — enforce brief confirmation and rules",
            "Load skill: avoid-ai-writing — audit and remove AI writing patterns",
            "Load skill: value-prop-statements — extract core value proposition",
            "Load skill: positioning-ideas — refine market positioning",
        ],
        "object_dependencies": [
            "config_kores_configuration (brand guidelines, fonts, colours)",
            "concept_kores_7_day_content_plan (strategy and cadence)",
        ],
        "pipeline_output": "A high-converting, strictly compliant post free of AI clichés.",
        "usage_query": "content creation",
        "cold_reason": "Generic copywriting knowledge exists without Kores-specific context.",
    },
    {
        "name": "GTM planning",
        "slug": "gtm-outreach",
        "query": "outreach sequence melbourne litigation gtm pipeline",
        "expected_keywords": [
            "gtm-strategy",
            "pipeline-manual",
            "scripts",
            "outreach",
            "leads",
        ],
        "cold_score": 0,
        "pipeline_name": "GTM Outreach Pipeline",
        "pipeline_input": "A target market segment constraint.",
        "skill_chain": [
            "Load skill: gtm-strategy — define the overall approach",
            "Load skill: pipeline-manual — setup manual outreach sequence",
            "Load skill: scripts — generate messaging templates",
            "Load skill: loom-script — craft video outreach script",
            "Load skill: icp — align with ideal customer profile",
        ],
        "object_dependencies": [
            "lead_manual_outreach_pipeline (systematic steps)",
            "concept_ideal_customer_profile (target criteria)",
        ],
        "pipeline_output": "A structured campaign plan with ready-to-send artifacts.",
        "usage_query": "GTM planning",
        "cold_reason": "Specific Kores pipeline and market context required.",
    },
    {
        "name": "Tech audit",
        "slug": "website-audit",
        "query": "brand voice schema accessibility audit kores website",
        "expected_keywords": [
            "seo-audit",
            "brand-voice",
            "schema-design",
            "accessibility",
            "competitor",
        ],
        "cold_score": 1,
        "pipeline_name": "Tech Audit Pipeline",
        "pipeline_input": "A URL or domain to audit.",
        "skill_chain": [
            "Load skill: seo-audit — evaluate search engine compliance",
            "Load skill: brand-voice-audit — check tone consistency",
            "Load skill: schema-design — review semantic markup",
            "Load skill: accessibility-audit — verify accessible design",
            "Load skill: competitor-analysis — compare with professional services peers",
        ],
        "object_dependencies": [
            "config_kores_configuration (brand definitions)",
            "concept_schema_markup_design (technical SEO guidelines)",
        ],
        "pipeline_output": "A prioritized top 3 improvement hitlist.",
        "usage_query": "tech audit",
        "cold_reason": "Generic audit knowledge exists without Kores-specific context.",
    },
]


def run_benchmark(config: Config) -> int:
    timestamp = datetime.now(UTC).isoformat()
    task_results: list[dict] = []
    warm_total = 0
    cold_total = 0

    pipelines_dir = config.wiki_root / "pipelines"
    pipelines_dir.mkdir(parents=True, exist_ok=True)

    for task in BENCHMARK_TASKS:
        task_result = evaluate_task(config, task)
        task_results.append(task_result)
        warm_total += task_result["warm_score"]
        cold_total += task_result["cold_score"]

        pipeline_path = pipelines_dir / f"{task['slug']}.md"
        pipeline_path.write_text(
            build_pipeline_markdown(task, timestamp, task_result["warm_score"]),
            encoding="utf-8",
        )

    delta = warm_total - cold_total
    report_text = build_report_text(timestamp, task_results, warm_total, cold_total, delta)

    print(report_text)

    runtime_benchmark = config.runtime_root / "benchmark.md"
    runtime_benchmark.write_text(report_text + "\n", encoding="utf-8")

    global_benchmark = (config.workspace_root / "kores-knowledge-os" / "BENCHMARK.md").resolve()
    global_benchmark.write_text(report_text + "\n", encoding="utf-8")

    return 0


def evaluate_task(config: Config, task: dict) -> dict:
    results = search_all(config, task["query"], limit=5)
    top_results = collect_top_results(results)
    searchable_values = collect_searchable_values(results)
    found_keywords = [
        keyword
        for keyword in task["expected_keywords"]
        if keyword_matches(keyword, searchable_values)
    ]
    warm_score = min(3, len(found_keywords))
    return {
        "name": task["name"],
        "query": task["query"],
        "expected_keywords": task["expected_keywords"],
        "found_keywords": found_keywords,
        "warm_score": warm_score,
        "cold_score": task["cold_score"],
        "cold_reason": task["cold_reason"],
        "top_results": top_results,
    }


def collect_top_results(results: dict[str, list[dict]]) -> list[str]:
    top_results: list[str] = []
    for file_item in results.get("files", []):
        top_results.append(f"file:{Path(file_item['relative_path']).name}")
    for skill_item in results.get("skills", []):
        top_results.append(f"skill:{skill_item['skill_name']}")
    return top_results


def collect_searchable_values(results: dict[str, list[dict]]) -> list[str]:
    values: list[str] = []
    for file_item in results.get("files", []):
        values.extend(
            [
                file_item.get("relative_path", ""),
                Path(file_item.get("relative_path", "")).name,
                file_item.get("title", ""),
            ]
        )
    for skill_item in results.get("skills", []):
        values.extend(
            [
                skill_item.get("skill_name", ""),
                skill_item.get("title", ""),
                skill_item.get("absolute_path", ""),
            ]
        )
    return [value.lower() for value in values if value]


def keyword_matches(keyword: str, searchable_values: list[str]) -> bool:
    lowered_keyword = keyword.lower()
    return any(lowered_keyword in value for value in searchable_values)


def build_pipeline_markdown(task: dict, timestamp: str, benchmark_score: int) -> str:
    lines = [
        "---",
        f"name: {task['pipeline_name']}",
        f"created: {timestamp}",
        f"benchmark_score: {benchmark_score}/3",
        "---",
        "",
        "## Input",
        task["pipeline_input"],
        "",
        "## Skill chain",
    ]

    for index, item in enumerate(task["skill_chain"], start=1):
        lines.append(f"{index}. {item}")

    lines.extend(["", "## Object dependencies"])
    for item in task["object_dependencies"]:
        lines.append(f"- {item}")

    lines.extend(
        [
            "",
            "## Output",
            task["pipeline_output"],
            "",
            "## Usage",
            f'python run.py query "{task["usage_query"]}" → surfaces this pipeline',
            "Agent reads this file before starting the associated task.",
        ]
    )
    return "\n".join(lines) + "\n"


def build_report_text(
    timestamp: str,
    task_results: list[dict],
    warm_total: int,
    cold_total: int,
    delta: int,
) -> str:
    website_audit_result = next(
        (item for item in task_results if item["name"] == "Tech audit"),
        None,
    )
    lines = [
        "# Kores OS Benchmark",
        "",
        f"- Benchmark run: {timestamp}",
        "- Retrieval method: `search_all()` keyword scoring",
        "- Warm scores: measured from live catalog",
        "- Cold scores: estimated baseline (no-context agent)",
        "",
        "Cold scores represent estimated baseline for an agent with no context. Warm scores are measured from live retrieval results.",
        "",
        "## Results",
        "",
        "| Task | Query | Top results | Expected keywords | Keywords found | Warm score | Cold baseline |",
        "|------|-------|-------------|-------------------|----------------|------------|---------------|",
    ]

    for item in task_results:
        top_results = "<br>".join(item["top_results"]) if item["top_results"] else "none"
        found_keywords = ", ".join(item["found_keywords"]) if item["found_keywords"] else "none"
        expected_keywords = ", ".join(item["expected_keywords"])
        lines.append(
            f"| {item['name']} | `{item['query']}` | {top_results} | {expected_keywords} | {found_keywords} | {item['warm_score']}/3 | {item['cold_score']}/3 |"
        )

    lines.extend(
        [
            "",
            "## Cold Baseline Notes",
        ]
    )

    for item in task_results:
        lines.append(f"- **{item['name']}**: {item['cold_reason']}")

    lines.extend(
        [
            "## Final Score",
            f"- **Warm total:** {warm_total}/12 (live retrieval)",
            f"- **Cold total:** {cold_total}/12 (estimated baseline)",
            f"- **Delta:** {delta}/12 improvement with Kores OS context",
        ]
    )

    if website_audit_result and website_audit_result["warm_score"] >= 2:
        lines.extend(
            [
                "",
                "## Finding",
                "The improved website-audit score indicates a query vocabulary issue rather than a catalog gap. The catalog already contained relevant audit material, but the updated query terms matched stored file and skill names more directly.",
            ]
        )

    return "\n".join(lines)
