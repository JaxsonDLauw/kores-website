from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import json


@dataclass(slots=True)
class ScanRoot:
    name: str
    path: Path
    default_classification: str


@dataclass(slots=True)
class Config:
    name: str
    workspace_root: Path
    wiki_root: Path
    roots: list[ScanRoot]
    ignore_dir_names: set[str]
    ignore_extensions: set[str]
    canonical_path_fragments: tuple[str, ...]
    working_memory_path_fragments: tuple[str, ...]
    volatile_path_fragments: tuple[str, ...]
    llm_base_url: str | None = None
    llm_model: str | None = None
    llm_api_key: str | None = None

    @property
    def runtime_root(self) -> Path:
        return self.wiki_root / "runtime"

    @property
    def catalog_root(self) -> Path:
        return self.wiki_root / "catalog"


def load_config(path: Path) -> Config:
    raw = json.loads(path.read_text(encoding="utf-8"))
    roots = [
        ScanRoot(
            name=item["name"],
            path=Path(item["path"]),
            default_classification=item["default_classification"],
        )
        for item in raw["roots"]
    ]
    return Config(
        name=raw["name"],
        workspace_root=Path(raw["workspace_root"]),
        wiki_root=Path(raw["wiki_root"]),
        llm_base_url=raw.get("llm_base_url"),
        llm_model=raw.get("llm_model"),
        llm_api_key=raw.get("llm_api_key"),
        roots=roots,
        ignore_dir_names={item.lower() for item in raw.get("ignore_dir_names", [])},
        ignore_extensions={item.lower() for item in raw.get("ignore_extensions", [])},
        canonical_path_fragments=tuple(item.lower() for item in raw.get("canonical_path_fragments", [])),
        working_memory_path_fragments=tuple(item.lower() for item in raw.get("working_memory_path_fragments", [])),
        volatile_path_fragments=tuple(item.lower() for item in raw.get("volatile_path_fragments", [])),
    )
