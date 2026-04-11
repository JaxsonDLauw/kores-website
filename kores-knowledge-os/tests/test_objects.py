from pathlib import Path
import json
import tempfile
import unittest

from kores_knowledge_os.catalog import build_catalog
from kores_knowledge_os.config import Config, ScanRoot
from kores_knowledge_os.objects import build_objects_catalog


class ObjectCatalogTests(unittest.TestCase):
    def test_agents_produces_config_object_with_properties(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            base = Path(temp_dir)
            workspace = base / "workspace"
            wiki_root = workspace / "kores-wiki"
            workspace.mkdir(parents=True)
            wiki_root.mkdir(parents=True)

            (workspace / "AGENTS.md").write_text(
                "# Kores\n\n"
                "## Brand identity (LOCKED)\n"
                "- Name: Kores\n"
                "- Tagline: Growth, built with care.\n"
                "- Primary: #2D4A3E\n"
                "- Accent: #C4913B\n"
                "- Heading font: Instrument Serif\n"
                "\n"
                "## Confirmed values\n"
                "- Cal.com: https://cal.com/kores/discovery\n"
                "- Email: hello@kores.com.au\n"
                "- GitHub: https://github.com/JaxsonDLauw\n"
                "- Domain: kores.com.au\n",
                encoding="utf-8",
            )

            config = make_config(workspace, wiki_root)
            build_catalog(config)
            build_objects_catalog(config)

            objects = read_jsonl(wiki_root / "catalog" / "objects.jsonl")
            config_object = next(item for item in objects if item["entity_type"] == "config")

            self.assertEqual(config_object["name"], "Kores Configuration")
            self.assertGreaterEqual(len(config_object["properties"]), 5)

    def test_decision_file_produces_decision_object(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            base = Path(temp_dir)
            workspace = base / "workspace"
            wiki_root = workspace / "kores-wiki"
            decision_dir = wiki_root / "wiki" / "decisions"
            decision_dir.mkdir(parents=True)

            (decision_dir / "decision-example.md").write_text(
                "# Decision: Use Cloudflare Pages\n"
                "> Date: 2026-04-11\n"
                "> Status: Approved\n",
                encoding="utf-8",
            )

            config = make_config(workspace, wiki_root)
            build_catalog(config)
            build_objects_catalog(config)

            objects = read_jsonl(wiki_root / "catalog" / "objects.jsonl")
            decision_object = next(item for item in objects if item["name"] == "Use Cloudflare Pages")

            self.assertEqual(decision_object["entity_type"], "decision")
            self.assertEqual(decision_object["properties"]["status"], "Approved")

    def test_wikilinks_create_related_relationships(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            base = Path(temp_dir)
            workspace = base / "workspace"
            wiki_root = workspace / "kores-wiki"
            concept_dir = wiki_root / "wiki" / "concepts"
            concept_dir.mkdir(parents=True)

            (concept_dir / "hubspot.md").write_text("# HubSpot\n", encoding="utf-8")
            (concept_dir / "crm.md").write_text("# CRM\nSee [[HubSpot]] every day.\n", encoding="utf-8")

            config = make_config(workspace, wiki_root)
            build_catalog(config)
            build_objects_catalog(config)

            objects = read_jsonl(wiki_root / "catalog" / "objects.jsonl")
            crm_object = next(item for item in objects if item["name"] == "CRM")
            hubspot_object = next(item for item in objects if item["name"] == "HubSpot")
            relationships = read_jsonl(wiki_root / "catalog" / "relationships.jsonl")

            self.assertIn(hubspot_object["id"], crm_object["relations"]["related"])
            self.assertTrue(
                any(
                    item["from_id"] == crm_object["id"]
                    and item["to_id"] == hubspot_object["id"]
                    and item["relation_type"] == "related"
                    for item in relationships
                )
            )


def make_config(workspace: Path, wiki_root: Path) -> Config:
    return Config(
        name="test",
        workspace_root=workspace,
        wiki_root=wiki_root,
        roots=[ScanRoot(name="workspace", path=workspace, default_classification="working_memory")],
        ignore_dir_names=set(),
        ignore_extensions=set(),
        canonical_path_fragments=("agents.md", "kores-wiki\\wiki\\"),
        working_memory_path_fragments=tuple(),
        volatile_path_fragments=tuple(),
    )


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


if __name__ == "__main__":
    unittest.main()
