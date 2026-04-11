from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
import json
import re

from .config import Config
from .summariser import extract_first_h1


FRONTMATTER_RE = re.compile(r"\A---\r?\n(.*?)\r?\n---\r?\n?", re.DOTALL)
WIKI_LINK_RE = re.compile(r"\[\[([^\]|#]+)(?:#[^\]|]+)?(?:\|[^\]]+)?\]\]")
MARKDOWN_LINK_RE = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")
HEADING_RE = re.compile(r"^(#{2,6})\s+(.+?)\s*$")
BLOCKQUOTE_META_RE = re.compile(r"^>\s*([^:]+):\s*(.+?)\s*$")
PROPERTY_LINE_RE = re.compile(r"^\s*-\s*(.+?)\s*:\s*(.+?)\s*$")
PARENT_RE = re.compile(r"^\s*-\s*parent\s*:\s*(.+?)\s*$", re.IGNORECASE)
SUPERSEDES_RE = re.compile(r"^\s*-\s*supersedes\s*:\s*(.+?)\s*$", re.IGNORECASE)

KNOWN_ENTITY_TYPES = {
    "tool",
    "service",
    "person",
    "concept",
    "client",
    "decision",
    "skill",
    "lead",
    "config",
}
STRUCTURED_RELATION_SECTIONS = {"dependencies", "integrations", "related"}
SENSITIVE_PROPERTY_KEYS = {"secret", "token", "password"}


@dataclass
class RAGObject:
    id: str
    entity_type: str
    name: str
    properties: dict
    relations: dict
    metadata: dict


def build_objects_catalog(config: Config) -> dict:
    files_path = config.catalog_root / "files.jsonl"
    objects_path = config.catalog_root / "objects.jsonl"
    relationships_path = config.catalog_root / "relationships.jsonl"

    extracted_at = datetime.now(UTC).isoformat()
    pending: list[tuple[RAGObject, dict[str, list[str]], Path]] = []

    with files_path.open("r", encoding="utf-8") as source:
        for line in source:
            record = json.loads(line)
            if record["extension"] != ".md" or record["classification"] != "canonical":
                continue

            path = Path(record["absolute_path"])
            try:
                content = path.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue

            rag_object, raw_relations = extract_object(
                path=path,
                content=content,
                tags=record.get("tags", []),
                extracted_at=extracted_at,
            )
            pending.append((rag_object, raw_relations, path))

    assign_unique_ids(pending)
    resolve_relations(pending)
    relationship_records = build_relationship_records(pending)

    with objects_path.open("w", encoding="utf-8", newline="\n") as target:
        for rag_object, _, _ in pending:
            target.write(json.dumps(asdict(rag_object), ensure_ascii=True) + "\n")

    with relationships_path.open("w", encoding="utf-8", newline="\n") as target:
        for record in relationship_records:
            target.write(json.dumps(record, ensure_ascii=True) + "\n")

    return {
        "objects_written": len(pending),
        "relationships_written": len(relationship_records),
    }


def extract_object(path: Path, content: str, tags: list[str], extracted_at: str) -> tuple[RAGObject, dict[str, list[str]]]:
    frontmatter, body = split_frontmatter(content)
    title, _ = extract_first_h1(body)
    entity_type = infer_entity_type(path, body, title)
    name = infer_name(path, title, entity_type)
    sections = split_sections(body)

    properties: dict[str, object] = {}
    confidence_source = 0.65

    if frontmatter:
        merge_properties(properties, frontmatter)
        confidence_source = max(confidence_source, 0.95)

    header_properties = extract_blockquote_properties(body)
    if header_properties:
        merge_properties(properties, header_properties)
        confidence_source = max(confidence_source, 0.8)

    section_properties = extract_section_properties(sections)
    if section_properties:
        merge_properties(properties, section_properties)
        confidence_source = max(confidence_source, 0.8)

    agents_properties = extract_agents_properties(path, sections)
    if agents_properties:
        merge_properties(properties, agents_properties)
        confidence_source = max(confidence_source, 0.8)

    overview_properties = extract_overview_properties(path, sections)
    if overview_properties:
        merge_properties(properties, overview_properties)
        confidence_source = max(confidence_source, 0.8)

    raw_relations = extract_raw_relations(body, sections)
    if any(raw_relations.values()):
        confidence_source = max(confidence_source, 0.8)

    rag_object = RAGObject(
        id=build_object_id(entity_type, name),
        entity_type=entity_type,
        name=name,
        properties=properties,
        relations={
            "parent": [],
            "children": [],
            "related": [],
            "superseded_by": [],
        },
        metadata={
            "source_path": str(path),
            "confidence": round(confidence_source, 2),
            "tags": sorted(set(tags)),
            "extracted_at": extracted_at,
        },
    )
    return rag_object, raw_relations


def split_frontmatter(content: str) -> tuple[dict[str, object], str]:
    match = FRONTMATTER_RE.match(content)
    if not match:
        return {}, content

    parsed: dict[str, object] = {}
    active_list_key: str | None = None
    for raw_line in match.group(1).splitlines():
        line = raw_line.rstrip()
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if active_list_key and stripped.startswith("- "):
            current = parsed.setdefault(active_list_key, [])
            if isinstance(current, list):
                current.append(parse_scalar(stripped[2:].strip()))
            continue
        if ":" not in line:
            active_list_key = None
            continue
        key, raw_value = line.split(":", 1)
        normalized_key = normalize_key(key)
        value = raw_value.strip()
        if not value:
            parsed[normalized_key] = []
            active_list_key = normalized_key
            continue
        parsed[normalized_key] = parse_scalar(value)
        active_list_key = None
    return parsed, content[match.end() :]


def split_sections(content: str) -> dict[str, list[str]]:
    sections: dict[str, list[str]] = {}
    current_key = "__root__"
    sections[current_key] = []

    for line in content.splitlines():
        match = HEADING_RE.match(line.strip())
        if match:
            level = len(match.group(1))
            if level == 2:
                current_key = normalize_heading(match.group(2))
                sections.setdefault(current_key, [])
                continue
        sections.setdefault(current_key, []).append(line)

    return sections


def extract_blockquote_properties(content: str) -> dict[str, object]:
    properties: dict[str, object] = {}
    for line in content.splitlines():
        match = BLOCKQUOTE_META_RE.match(line.strip())
        if not match:
            if properties and line.strip() and not line.strip().startswith(">"):
                break
            continue
        key = normalize_key(match.group(1))
        properties[key] = clean_inline_value(match.group(2))
    return properties


def extract_section_properties(sections: dict[str, list[str]]) -> dict[str, object]:
    properties: dict[str, object] = {}
    for section_name in ("properties", "details"):
        lines = sections.get(section_name, [])
        for key, value in parse_property_lines(lines).items():
            properties.setdefault(key, value)
    return properties


def extract_agents_properties(path: Path, sections: dict[str, list[str]]) -> dict[str, object]:
    if path.name != "AGENTS.md":
        return {}

    properties: dict[str, object] = {}
    for section_name in ("brand_identity", "confirmed_values"):
        for key, value in parse_property_lines(sections.get(section_name, [])).items():
            if should_skip_property(key):
                continue
            properties.setdefault(key, value)
    return properties


def extract_overview_properties(path: Path, sections: dict[str, list[str]]) -> dict[str, object]:
    if path.name != "overview.md":
        return {}

    properties: dict[str, object] = {}
    prefixed_sections = {
        "current_state": "current_state",
        "tech_stack": "tech_stack",
        "target_market": "target_market",
    }
    for section_name, prefix in prefixed_sections.items():
        lines = sections.get(section_name, [])
        for key, value in parse_property_lines(lines, prefix=prefix).items():
            properties.setdefault(key, value)
    return properties


def extract_raw_relations(content: str, sections: dict[str, list[str]]) -> dict[str, list[str]]:
    relations = {
        "parent": [],
        "children": [],
        "related": [],
        "superseded_by": [],
    }

    relations["related"].extend(extract_wikilinks(content))

    blockquote_properties = extract_blockquote_properties(content)
    depends_on = blockquote_properties.get("depends_on")
    if isinstance(depends_on, str):
        relations["related"].extend(extract_reference_candidates(depends_on))

    for line in content.splitlines():
        parent_match = PARENT_RE.match(line.strip())
        if parent_match:
            relations["parent"].extend(extract_reference_candidates(parent_match.group(1)))
        supersedes_match = SUPERSEDES_RE.match(line.strip())
        if supersedes_match:
            relations["superseded_by"].extend(extract_reference_candidates(supersedes_match.group(1)))

    for section_name in STRUCTURED_RELATION_SECTIONS:
        for line in sections.get(section_name, []):
            relations["related"].extend(extract_reference_candidates(line))

    return {key: unique_preserving_order(values) for key, values in relations.items()}


def parse_property_lines(lines: list[str], prefix: str | None = None) -> dict[str, object]:
    properties: dict[str, object] = {}
    for raw_line in lines:
        stripped = raw_line.strip()
        match = PROPERTY_LINE_RE.match(stripped)
        if not match:
            continue
        raw_key, raw_value = match.groups()
        key = normalize_key(strip_markdown(raw_key))
        if prefix:
            key = f"{prefix}_{key}"
        if should_skip_property(key):
            continue
        properties[key] = clean_inline_value(raw_value)
    return properties


def infer_entity_type(path: Path, content: str, title: str) -> str:
    lower_path = str(path).lower().replace("/", "\\")
    if path.name == "AGENTS.md":
        return "config"
    if "\\wiki\\decisions\\" in lower_path:
        return "decision"
    if "\\skills\\" in lower_path and path.name == "SKILL.md":
        return "skill"
    if "\\leads\\" in lower_path:
        if "client" in path.stem.lower() or "company" in path.stem.lower():
            return "client"
        return "lead"
    if "\\wiki\\concepts\\" in lower_path or path.name == "overview.md":
        return "concept"
    if "\\wiki\\entities\\" in lower_path:
        from_name = infer_type_from_filename(path.stem)
        if from_name:
            return from_name
        from_title = infer_type_from_title(title)
        if from_title:
            return from_title
    from_title = infer_type_from_title(title)
    if from_title:
        return from_title
    return "concept"


def infer_name(path: Path, title: str, entity_type: str) -> str:
    if path.name == "AGENTS.md":
        return "Kores Configuration"
    candidate = title.strip() if title else humanize_slug(path.stem)
    if entity_type == "decision" and candidate.lower().startswith("decision:"):
        candidate = candidate.split(":", 1)[1].strip()
    typed_title_match = re.match(
        r"^(tool|service|person|concept|client|decision|skill|lead|config)\s*:\s*(.+)$",
        candidate,
        re.IGNORECASE,
    )
    if typed_title_match:
        return typed_title_match.group(2).strip()
    return candidate


def infer_type_from_filename(stem: str) -> str | None:
    prefix = re.split(r"[-_]", stem, maxsplit=1)[0].lower()
    if prefix in KNOWN_ENTITY_TYPES:
        return prefix
    return None


def infer_type_from_title(title: str) -> str | None:
    match = re.match(
        r"^(tool|service|person|concept|client|decision|skill|lead|config)\s*:",
        title.strip(),
        re.IGNORECASE,
    )
    if not match:
        return None
    return match.group(1).lower()


def assign_unique_ids(pending: list[tuple[RAGObject, dict[str, list[str]], Path]]) -> None:
    counts: dict[str, int] = {}
    for rag_object, _, path in pending:
        base_id = rag_object.id
        count = counts.get(base_id, 0)
        counts[base_id] = count + 1
        if count:
            rag_object.id = f"{base_id}_{slugify(path.stem)}"


def resolve_relations(pending: list[tuple[RAGObject, dict[str, list[str]], Path]]) -> None:
    lookup: dict[str, str] = {}
    for rag_object, _, path in pending:
        for candidate in build_lookup_candidates(rag_object, path):
            lookup.setdefault(candidate, rag_object.id)

    children_by_parent: dict[str, list[str]] = {}
    for rag_object, raw_relations, _ in pending:
        for relation_type, references in raw_relations.items():
            resolved_ids = [
                resolve_relation_target(reference, lookup)
                for reference in references
            ]
            resolved_ids = [
                resolved_id
                for resolved_id in unique_preserving_order(resolved_ids)
                if resolved_id and resolved_id != rag_object.id
            ]
            rag_object.relations[relation_type] = resolved_ids
            if relation_type == "parent":
                for parent_id in resolved_ids:
                    children_by_parent.setdefault(parent_id, []).append(rag_object.id)

    for rag_object, _, _ in pending:
        rag_object.relations["children"] = unique_preserving_order(children_by_parent.get(rag_object.id, []))


def build_relationship_records(pending: list[tuple[RAGObject, dict[str, list[str]], Path]]) -> list[dict[str, object]]:
    records: list[dict[str, object]] = []
    seen: set[tuple[str, str, str]] = set()
    for rag_object, _, _ in pending:
        confidence = rag_object.metadata.get("confidence", 0.65)
        for relation_type, target_ids in rag_object.relations.items():
            for target_id in target_ids:
                key = (rag_object.id, target_id, relation_type)
                if key in seen:
                    continue
                seen.add(key)
                records.append(
                    {
                        "from_id": rag_object.id,
                        "to_id": target_id,
                        "relation_type": relation_type,
                        "confidence": confidence,
                    }
                )
    return records


def build_lookup_candidates(rag_object: RAGObject, path: Path) -> list[str]:
    candidates = [
        normalize_lookup_token(rag_object.name),
        normalize_lookup_token(path.stem),
        normalize_lookup_token(path.name),
        normalize_lookup_token(path.as_posix()),
    ]
    return [candidate for candidate in candidates if candidate]


def resolve_relation_target(reference: str, lookup: dict[str, str]) -> str:
    normalized = normalize_lookup_token(reference)
    candidates = [normalized]
    if "/" in reference or "\\" in reference:
        candidates.append(normalize_lookup_token(Path(reference).stem))
        candidates.append(normalize_lookup_token(Path(reference).name))
    if reference.endswith(".md"):
        candidates.append(normalize_lookup_token(Path(reference).stem))

    for candidate in candidates:
        if candidate in lookup:
            return lookup[candidate]

    guessed_type = infer_type_from_filename(reference.replace(".md", "")) or "concept"
    return build_object_id(guessed_type, humanize_slug(Path(reference).stem or reference))


def extract_wikilinks(content: str) -> list[str]:
    return [match.group(1).strip() for match in WIKI_LINK_RE.finditer(content)]


def extract_reference_candidates(value: str) -> list[str]:
    wikilinks = extract_wikilinks(value)
    if wikilinks:
        return wikilinks

    markdown_links = [
        target if target.endswith(".md") else text
        for text, target in MARKDOWN_LINK_RE.findall(value)
    ]
    if markdown_links:
        return [clean_inline_value(item) for item in markdown_links if clean_inline_value(item)]

    cleaned = clean_inline_value(value)
    if not cleaned:
        return []
    if cleaned.startswith("- "):
        cleaned = cleaned[2:].strip()
    return [
        fragment
        for fragment in (part.strip() for part in re.split(r",|\band\b", cleaned))
        if fragment and fragment.lower() not in {"path", "reference"}
    ]


def merge_properties(target: dict[str, object], incoming: dict[str, object]) -> None:
    for key, value in incoming.items():
        target.setdefault(key, value)


def normalize_heading(value: str) -> str:
    value = strip_markdown(value)
    value = re.sub(r"\(.*?\)", "", value)
    return normalize_key(value)


def normalize_key(value: str) -> str:
    value = strip_markdown(value)
    value = value.replace("&", " and ")
    value = re.sub(r"[^a-zA-Z0-9]+", "_", value.lower())
    return value.strip("_")


def normalize_lookup_token(value: str) -> str:
    value = value.strip()
    value = value.replace("\\", "/")
    value = re.sub(r"\.md$", "", value, flags=re.IGNORECASE)
    value = strip_markdown(value)
    value = re.sub(r"[^a-zA-Z0-9]+", "_", value.lower())
    return value.strip("_")


def clean_inline_value(value: str) -> str:
    value = strip_markdown(value)
    value = re.sub(r"\s+", " ", value)
    return value.strip().strip('"').strip("'")


def parse_scalar(value: str) -> object:
    cleaned = clean_inline_value(value)
    if cleaned.startswith("[") and cleaned.endswith("]"):
        items = [item.strip() for item in cleaned[1:-1].split(",") if item.strip()]
        return items
    return cleaned


def should_skip_property(key: str) -> bool:
    return any(token in key for token in SENSITIVE_PROPERTY_KEYS) or key.endswith("_key")


def strip_markdown(value: str) -> str:
    value = value.replace("**", "").replace("__", "").replace("`", "")
    value = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", value)
    value = re.sub(r"\[\[([^\]|#]+)(?:#[^\]|]+)?(?:\|([^\]]+))?\]\]", lambda match: (match.group(2) or match.group(1)), value)
    return value.strip()


def build_object_id(entity_type: str, name: str) -> str:
    return f"{entity_type}_{slugify(name)}"


def slugify(value: str) -> str:
    value = value.lower()
    value = re.sub(r"[^a-z0-9]+", "_", value)
    value = re.sub(r"_+", "_", value)
    return value.strip("_") or "unknown"


def humanize_slug(value: str) -> str:
    value = value.replace("-", " ").replace("_", " ")
    value = re.sub(r"\s+", " ", value).strip()
    return value.title() if value else "Untitled"


def unique_preserving_order(items: list[str]) -> list[str]:
    seen: set[str] = set()
    ordered: list[str] = []
    for item in items:
        if not item or item in seen:
            continue
        seen.add(item)
        ordered.append(item)
    return ordered
