from __future__ import annotations

from pathlib import Path
import json
import re

from .config import Config
from .summariser import extract_first_h1


ENTITY_LINE_RE = re.compile(r"(?:^-\s*)?\*\*(Name|Tool|Service|Person|Concept):\*\*\s*(.+)$")
WIKI_LINK_RE = re.compile(r"\[\[([^\]|#]+)")
HTML_TABLE_RE = re.compile(r"<table[^>]*>(.*?)</table>", re.DOTALL | re.IGNORECASE)
HTML_ROW_RE = re.compile(r"<tr>(.*?)</tr>", re.DOTALL | re.IGNORECASE)
HTML_CELL_RE = re.compile(r"<td>(.*?)</td>", re.DOTALL | re.IGNORECASE)


def build_entities_catalog(config: Config) -> dict:
    files_path = config.catalog_root / "files.jsonl"
    output_path = config.catalog_root / "entities.jsonl"

    count = 0
    with files_path.open("r", encoding="utf-8") as source, output_path.open(
        "w", encoding="utf-8", newline="\n"
    ) as target:
        for line in source:
            record = json.loads(line)
            if record["extension"] != ".md" or record["classification"] != "canonical":
                continue

            path = Path(record["absolute_path"])
            try:
                content = path.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue

            for entity in extract_entities(record["file_id"], path, content):
                target.write(json.dumps(entity, ensure_ascii=True) + "\n")
                count += 1

    return {"entities_written": count}


def extract_entities(source_file_id: str, path: Path, content: str) -> list[dict]:
    entities: list[dict] = []
    seen: set[tuple[str, str]] = set()

    for line in content.splitlines():
        match = ENTITY_LINE_RE.match(line.strip())
        if not match:
            continue
        label, name = match.groups()
        entity_type = label.lower() if label.lower() != "name" else "unknown"
        key = (name.strip(), entity_type)
        if key in seen:
            continue
        seen.add(key)
        entities.append(
            {
                "entity_name": name.strip(),
                "entity_type": entity_type,
                "source_file_id": source_file_id,
                "source_path": str(path),
            }
        )

    for match in WIKI_LINK_RE.finditer(content):
        entity_name = match.group(1).strip()
        key = (entity_name, "unknown")
        if key in seen:
            continue
        seen.add(key)
        entities.append(
            {
                "entity_name": entity_name,
                "entity_type": "unknown",
                "source_file_id": source_file_id,
                "source_path": str(path),
                }
            )

    entities.extend(extract_markdown_table_entities(source_file_id, path, content, seen))
    entities.extend(extract_html_table_entities(source_file_id, path, content, seen))

    path_str = str(path).lower().replace("/", "\\")
    if "\\wiki\\entities\\" in path_str:
        title, _ = extract_first_h1(content)
        entity_name = title or path.stem
        key = (entity_name, "unknown")
        if key not in seen:
            entities.append(
                {
                    "entity_name": entity_name,
                    "entity_type": "unknown",
                    "source_file_id": source_file_id,
                    "source_path": str(path),
                }
            )

    return entities


def extract_markdown_table_entities(source_file_id: str, path: Path, content: str, seen: set[tuple[str, str]]) -> list[dict]:
    entities: list[dict] = []
    lines = content.splitlines()
    for index in range(len(lines) - 2):
        header_line = lines[index].strip()
        separator_line = lines[index + 1].strip()
        if not (header_line.startswith("|") and separator_line.startswith("|")):
            continue
        headers = [cell.strip() for cell in header_line.strip("|").split("|")]
        separators = [cell.strip() for cell in separator_line.strip("|").split("|")]
        if not headers or not separators:
            continue
        if not all(set(cell) <= {"-", ":"} for cell in separators if cell):
            continue

        target_type = None
        if "Tool" in headers:
            target_type = "tool"
            target_index = headers.index("Tool")
        elif "Service" in headers:
            target_type = "service"
            target_index = headers.index("Service")
        else:
            continue

        for row in lines[index + 2 :]:
            stripped = row.strip()
            if not stripped.startswith("|"):
                break
            cells = [cell.strip() for cell in stripped.strip("|").split("|")]
            if target_index >= len(cells):
                continue
            entity_name = cells[target_index]
            if not entity_name:
                continue
            key = (entity_name, target_type)
            if key in seen:
                continue
            seen.add(key)
            entities.append(
                {
                    "entity_name": entity_name,
                    "entity_type": target_type,
                    "source_file_id": source_file_id,
                    "source_path": str(path),
                }
            )
    return entities


def extract_html_table_entities(source_file_id: str, path: Path, content: str, seen: set[tuple[str, str]]) -> list[dict]:
    entities: list[dict] = []
    for table_block in HTML_TABLE_RE.findall(content):
        rows = HTML_ROW_RE.findall(table_block)
        if not rows:
            continue

        header_cells = [clean_html(cell) for cell in HTML_CELL_RE.findall(rows[0])]
        if not header_cells:
            continue

        target_type: str | None = None
        target_index = -1
        if "Tool" in header_cells:
            target_type = "tool"
            target_index = header_cells.index("Tool")
        elif "Service" in header_cells:
            target_type = "service"
            target_index = header_cells.index("Service")
        else:
            continue

        for row in rows[1:]:
            cells = [clean_html(cell) for cell in HTML_CELL_RE.findall(row)]
            if target_index < 0 or target_index >= len(cells):
                continue
            entity_name = cells[target_index]
            if not entity_name:
                continue
            key = (entity_name, target_type)
            if key in seen:
                continue
            seen.add(key)
            entities.append(
                {
                    "entity_name": entity_name,
                    "entity_type": target_type,
                    "source_file_id": source_file_id,
                    "source_path": str(path),
                }
            )

    return entities


def clean_html(value: str) -> str:
    value = re.sub(r"<[^>]+>", " ", value)
    value = re.sub(r"\s+", " ", value)
    return value.strip()
