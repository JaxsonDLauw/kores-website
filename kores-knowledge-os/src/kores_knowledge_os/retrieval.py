from __future__ import annotations

from collections import defaultdict
from pathlib import Path
import json
import re

from .config import Config


TOKEN_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_\-\.]+")


def search_all(config: Config, query: str, limit: int = 10) -> dict[str, list[dict]]:
    tokens = tokenize(query)
    return {
        "files": search_files(config, query, tokens, limit),
        "skills": search_skills(config, query, tokens, limit),
        "entities": search_entities(config, query, tokens, limit),
        "objects": search_objects(config, query, tokens, limit),
    }


def search_files(config: Config, query: str, tokens: list[str], limit: int = 10) -> list[dict]:
    files = read_jsonl(config.catalog_root / "files.jsonl")
    summaries = {
        item["file_id"]: item
        for item in read_jsonl(config.catalog_root / "summaries.jsonl")
    }

    ranked: list[dict] = []
    lowered_phrase = query.lower().strip()

    for record in files:
        summary = summaries.get(record["file_id"], {})
        fields = {
            "basename": record["basename"],
            "relative_path": record["relative_path"],
            "tags": " ".join(record.get("tags", [])),
            "title": summary.get("title", ""),
            "description": summary.get("description", ""),
            "sections": " ".join(summary.get("sections", [])),
        }
        score, reasons, matched_tokens, has_phrase = score_fields(tokens, lowered_phrase, fields)
        if score <= 0:
            continue
        if not passes_match_threshold(tokens, matched_tokens, has_phrase):
            continue

        if record["classification"] == "canonical":
            score += 3
            reasons.append("canonical_bonus")
        elif record["classification"] == "volatile_exhaust":
            score -= 2
            reasons.append("volatile_penalty")

        ranked.append(
            {
                "score": round(score, 2),
                "file_id": record["file_id"],
                "classification": record["classification"],
                "absolute_path": record["absolute_path"],
                "relative_path": record["relative_path"],
                "title": summary.get("title", record["basename"]),
                "description": summary.get("description", ""),
                "reasons": sorted(set(reasons)),
            }
        )

    ranked.sort(key=lambda item: (-item["score"], item["relative_path"].lower()))
    return ranked[:limit]


def search_skills(config: Config, query: str, tokens: list[str], limit: int = 10) -> list[dict]:
    skills = read_jsonl(config.catalog_root / "skills.jsonl")
    lowered_phrase = query.lower().strip()
    ranked: list[dict] = []

    for skill in skills:
        fields = {
            "skill_name": skill.get("skill_name", ""),
            "title": skill.get("title", ""),
            "description": skill.get("description", ""),
            "tags": " ".join(skill.get("tags", [])),
            "root_name": skill.get("root_name", ""),
        }
        score, reasons, matched_tokens, has_phrase = score_fields(tokens, lowered_phrase, fields)
        if score <= 0:
            continue
        if not passes_match_threshold(tokens, matched_tokens, has_phrase):
            continue

        if skill.get("root_name") == "antigravity_skills":
            score += 1
            reasons.append("antigravity_bonus")

        ranked.append(
            {
                "score": round(score, 2),
                "skill_name": skill.get("skill_name", ""),
                "title": skill.get("title", ""),
                "description": skill.get("description", ""),
                "root_name": skill.get("root_name", ""),
                "absolute_path": skill.get("absolute_path", ""),
                "reasons": sorted(set(reasons)),
            }
        )

    ranked.sort(key=lambda item: (-item["score"], item["skill_name"].lower(), item["absolute_path"].lower()))
    return ranked[:limit]


def search_entities(config: Config, query: str, tokens: list[str], limit: int = 10) -> list[dict]:
    entities = read_jsonl(config.catalog_root / "entities.jsonl")
    lowered_phrase = query.lower().strip()
    ranked: list[dict] = []

    for entity in entities:
        fields = {
            "entity_name": entity.get("entity_name", ""),
            "entity_type": entity.get("entity_type", ""),
            "source_path": entity.get("source_path", ""),
        }
        score, reasons, matched_tokens, has_phrase = score_fields(tokens, lowered_phrase, fields)
        if score <= 0:
            continue
        if not passes_match_threshold(tokens, matched_tokens, has_phrase):
            continue

        ranked.append(
            {
                "score": round(score, 2),
                "entity_name": entity.get("entity_name", ""),
                "entity_type": entity.get("entity_type", ""),
                "source_file_id": entity.get("source_file_id", ""),
                "source_path": entity.get("source_path", ""),
                "reasons": sorted(set(reasons)),
            }
        )

    ranked.sort(key=lambda item: (-item["score"], item["entity_name"].lower(), item["source_path"].lower()))
    return ranked[:limit]


def search_objects(config: Config, query: str, tokens: list[str], limit: int = 10) -> list[dict]:
    objects = read_jsonl(config.catalog_root / "objects.jsonl")
    lowered_phrase = query.lower().strip()
    ranked: list[dict] = []

    for item in objects:
        fields = {
            "id": item.get("id", ""),
            "name": item.get("name", ""),
            "entity_type": item.get("entity_type", ""),
            "properties": flatten_string_values(item.get("properties", {})),
        }
        score, reasons, matched_tokens, has_phrase = score_fields(tokens, lowered_phrase, fields)
        if score <= 0:
            continue
        if not passes_match_threshold(tokens, matched_tokens, has_phrase):
            continue

        ranked.append(
            {
                "score": round(score, 2),
                "id": item.get("id", ""),
                "name": item.get("name", ""),
                "entity_type": item.get("entity_type", ""),
                "reasons": sorted(set(reasons)),
            }
        )

    ranked.sort(key=lambda item: (-item["score"], item["name"].lower(), item["id"].lower()))
    return ranked[:limit]


def score_fields(tokens: list[str], phrase: str, fields: dict[str, str]) -> tuple[float, list[str], set[str], bool]:
    weights = {
        "id": 10,
        "name": 10,
        "skill_name": 10,
        "entity_name": 10,
        "title": 9,
        "basename": 8,
        "relative_path": 6,
        "entity_type": 4,
        "properties": 3,
        "tags": 4,
        "root_name": 3,
        "description": 5,
        "sections": 3,
        "source_path": 2,
    }

    score = 0.0
    reasons: list[str] = []
    matched_tokens: set[str] = set()
    normalized_fields = {name: value.lower() for name, value in fields.items() if value}
    has_phrase = False

    for token in tokens:
        for field_name, value in normalized_fields.items():
            if token not in value:
                continue
            weight = weights.get(field_name, 1)
            score += weight
            reasons.append(f"{field_name}:{token}")
            matched_tokens.add(token)

    if phrase:
        for field_name, value in normalized_fields.items():
            if phrase in value:
                score += weights.get(field_name, 1) * 1.5
                reasons.append(f"{field_name}:phrase")
                has_phrase = True

    return score, reasons, matched_tokens, has_phrase


def passes_match_threshold(tokens: list[str], matched_tokens: set[str], has_phrase: bool) -> bool:
    if has_phrase:
        return True
    if len(tokens) <= 1:
        return bool(matched_tokens)
    return len(matched_tokens) >= 2


def tokenize(value: str) -> list[str]:
    return [token.lower() for token in TOKEN_RE.findall(value) if len(token) >= 2]


def read_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def flatten_string_values(value: object) -> str:
    if isinstance(value, str):
        return value
    if isinstance(value, dict):
        return " ".join(part for part in (flatten_string_values(item) for item in value.values()) if part)
    if isinstance(value, list):
        return " ".join(part for part in (flatten_string_values(item) for item in value) if part)
    return ""


def write_query_report(config: Config, query: str, limit: int = 10) -> Path:
    report_path = config.runtime_root / "query-report.md"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    results = search_all(config, query, limit)
    lines = [
        "# Query Report",
        "",
        f"- Query: `{query}`",
        f"- Limit: `{limit}`",
        "",
        "## Files",
    ]

    lines.extend(format_file_results(results["files"]))
    lines.extend(["", "## Skills"])
    lines.extend(format_skill_results(results["skills"]))
    lines.extend(["", "## Entities"])
    lines.extend(format_entity_results(results["entities"]))
    lines.extend(["", "## Objects"])
    lines.extend(format_object_results(results["objects"]))

    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return report_path


def format_file_results(items: list[dict]) -> list[str]:
    if not items:
        return ["- None"]
    lines: list[str] = []
    for item in items:
        lines.append(
            f"- [{item['classification']}] `{item['title']}` -> `{item['relative_path']}` (score `{item['score']}`)"
        )
        if item["description"]:
            lines.append(f"  {item['description']}")
    return lines


def format_skill_results(items: list[dict]) -> list[str]:
    if not items:
        return ["- None"]
    lines: list[str] = []
    for item in items:
        lines.append(
            f"- `{item['skill_name']}` ({item['root_name']}) (score `{item['score']}`)"
        )
        if item["description"]:
            lines.append(f"  {item['description']}")
    return lines


def format_entity_results(items: list[dict]) -> list[str]:
    if not items:
        return ["- None"]
    lines: list[str] = []
    for item in items:
        lines.append(
            f"- `{item['entity_name']}` [{item['entity_type']}] -> `{Path(item['source_path']).name}` (score `{item['score']}`)"
        )
    return lines


def format_object_results(items: list[dict]) -> list[str]:
    if not items:
        return ["- None"]
    lines: list[str] = []
    for item in items:
        lines.append(
            f"- [{item['entity_type']}] `{item['name']}` -> `{item['id']}` (score `{item['score']}`)"
        )
    return lines
