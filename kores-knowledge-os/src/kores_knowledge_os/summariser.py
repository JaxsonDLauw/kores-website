from __future__ import annotations

from pathlib import Path
import json
import re

from .config import Config


FRONTMATTER_RE = re.compile(r"\A---\r?\n(.*?)\r?\n---\r?\n?", re.DOTALL)


def summarise_markdown(config: Config) -> dict:
    files_path = config.catalog_root / "files.jsonl"
    output_path = config.catalog_root / "summaries.jsonl"

    count = 0
    with files_path.open("r", encoding="utf-8") as source, output_path.open(
        "w", encoding="utf-8", newline="\n"
    ) as target:
        for line in source:
            record = json.loads(line)
            if record["kind"] != "text" or record["extension"] != ".md" or record["classification"] != "canonical":
                continue

            path = Path(record["absolute_path"])
            try:
                content = path.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue

            frontmatter, body = split_frontmatter(content)
            title, title_line_index = extract_first_h1(body)
            description = extract_first_paragraph(body, title_line_index)
            sections = extract_h2_sections(body)
            word_count = len(re.findall(r"\b\w+\b", strip_markdown(body)))

            payload = {
                "file_id": record["file_id"],
                "absolute_path": record["absolute_path"],
                "title": title,
                "description": description[:300],
                "sections": sections,
                "frontmatter_keys": sorted(frontmatter.keys()),
                "word_count": word_count,
            }
            target.write(json.dumps(payload, ensure_ascii=True) + "\n")
            count += 1

    return {"summaries_written": count}


def split_frontmatter(content: str) -> tuple[dict[str, str], str]:
    match = FRONTMATTER_RE.match(content)
    if not match:
        return {}, content

    frontmatter: dict[str, str] = {}
    for line in match.group(1).splitlines():
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        frontmatter[key.strip()] = value.strip()
    return frontmatter, content[match.end() :]


def extract_first_h1(content: str) -> tuple[str, int]:
    for index, line in enumerate(content.splitlines()):
        stripped = line.strip()
        if stripped.startswith("# "):
            return stripped[2:].strip(), index
    return "", -1


def extract_first_paragraph(content: str, after_line_index: int) -> str:
    lines = content.splitlines()
    start = after_line_index + 1 if after_line_index >= 0 else 0
    paragraph_lines: list[str] = []

    for line in lines[start:]:
        stripped = line.strip()
        if not stripped:
            if paragraph_lines:
                break
            continue
        if stripped.startswith("#"):
            if paragraph_lines:
                break
            continue
        paragraph_lines.append(stripped)

    return strip_markdown(" ".join(paragraph_lines))


def extract_h2_sections(content: str) -> list[str]:
    sections: list[str] = []
    for line in content.splitlines():
        stripped = line.strip()
        if stripped.startswith("## "):
            sections.append(stripped[3:].strip())
    return sections


def strip_markdown(value: str) -> str:
    value = re.sub(r"`([^`]*)`", r"\1", value)
    value = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", value)
    value = re.sub(r"[*_>#-]+", " ", value)
    value = re.sub(r"\s+", " ", value)
    return value.strip()

