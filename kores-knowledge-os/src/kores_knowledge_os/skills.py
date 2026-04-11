from __future__ import annotations

from pathlib import Path
import json
import re

from .config import Config
from .summariser import split_frontmatter, extract_first_h1, extract_first_paragraph


def build_skills_catalog(config: Config) -> dict:
    files_path = config.catalog_root / "files.jsonl"
    output_path = config.catalog_root / "skills.jsonl"

    count = 0
    with files_path.open("r", encoding="utf-8") as source, output_path.open(
        "w", encoding="utf-8", newline="\n"
    ) as target:
        for line in source:
            record = json.loads(line)
            if record["basename"] != "SKILL.md":
                continue

            path = Path(record["absolute_path"])
            try:
                content = path.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue

            frontmatter, body = split_frontmatter(content)
            title, title_line_index = extract_first_h1(body)
            description = extract_first_paragraph(body, title_line_index)[:300]
            tags = extract_tags(frontmatter, body)

            payload = {
                "skill_name": path.parent.name,
                "title": title,
                "description": description,
                "tags": tags,
                "root_name": record["root_name"],
                "absolute_path": record["absolute_path"],
            }
            target.write(json.dumps(payload, ensure_ascii=True) + "\n")
            count += 1

    return {"skills_written": count}


def extract_tags(frontmatter: dict[str, str], body: str) -> list[str]:
    tags: list[str] = []
    if "tags" in frontmatter:
        tags.extend(split_tag_values(frontmatter["tags"]))

    lines = body.splitlines()
    for index, line in enumerate(lines):
        if line.strip().lower() != "## tags":
            continue
        for tag_line in lines[index + 1 :]:
            stripped = tag_line.strip()
            if not stripped:
                if tags:
                    break
                continue
            if stripped.startswith("#"):
                break
            if stripped.startswith(("-", "*")):
                tags.extend(split_tag_values(stripped[1:].strip()))
            else:
                tags.extend(split_tag_values(stripped))
        break

    cleaned = []
    for tag in tags:
        candidate = tag.strip().strip(",")
        if candidate and candidate not in cleaned:
            cleaned.append(candidate)
    return cleaned


def split_tag_values(value: str) -> list[str]:
    value = value.strip()
    if value.startswith("[") and value.endswith("]"):
        value = value[1:-1]
    return [item.strip().strip("'\"") for item in re.split(r"[,\|]", value) if item.strip()]

