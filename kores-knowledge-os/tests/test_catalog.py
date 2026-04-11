from pathlib import Path
import json
import tempfile
import unittest

from kores_knowledge_os.catalog import build_catalog
from kores_knowledge_os.config import Config, ScanRoot
from kores_knowledge_os.entities import build_entities_catalog
from kores_knowledge_os.retrieval import search_all, write_query_report
from kores_knowledge_os.skills import build_skills_catalog
from kores_knowledge_os.summariser import summarise_markdown


class CatalogTests(unittest.TestCase):
    def test_build_catalog_writes_outputs(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            base = Path(temp_dir)
            wiki_root = base / "kores-wiki"
            workspace = base / "workspace"
            wiki_root.mkdir(parents=True)
            workspace.mkdir(parents=True)
            (workspace / "AGENTS.md").write_text("rules", encoding="utf-8")
            (workspace / "tmp").mkdir()
            (workspace / "tmp" / "junk.txt").write_text("junk", encoding="utf-8")

            config = Config(
                name="test",
                workspace_root=workspace,
                wiki_root=wiki_root,
                roots=[ScanRoot(name="workspace", path=workspace, default_classification="working_memory")],
                ignore_dir_names=set(),
                ignore_extensions=set(),
                canonical_path_fragments=("agents.md",),
                working_memory_path_fragments=tuple(),
                volatile_path_fragments=("tmp\\",),
            )

            stats = build_catalog(config)

            self.assertEqual(stats["total_files"], 2)
            self.assertTrue((wiki_root / "catalog" / "files.jsonl").exists())
            self.assertTrue((wiki_root / "catalog" / "stats.json").exists())

            lines = (wiki_root / "catalog" / "files.jsonl").read_text(encoding="utf-8").strip().splitlines()
            first = json.loads(lines[0])
            self.assertIn("classification", first)

    def test_phase_two_outputs_exist(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            base = Path(temp_dir)
            wiki_root = base / "kores-wiki"
            workspace = base / "workspace"
            wiki_dir = workspace / "kores-wiki" / "wiki"
            entities_dir = wiki_dir / "entities"
            skills_dir = workspace / "skills" / "demo-skill"
            wiki_root.mkdir(parents=True)
            entities_dir.mkdir(parents=True)
            skills_dir.mkdir(parents=True)

            (workspace / "AGENTS.md").write_text("# Rules", encoding="utf-8")
            (wiki_dir / "index.md").write_text("# Index\nentities/tool.md", encoding="utf-8")
            (entities_dir / "tool.md").write_text("# HubSpot\n- **Tool:** HubSpot\nSee [[Buffer]]", encoding="utf-8")
            (skills_dir / "SKILL.md").write_text("# Demo Skill\n\nUseful skill.\n\n## Tags\n- ops, demo\n", encoding="utf-8")

            config = Config(
                name="test",
                workspace_root=workspace,
                wiki_root=wiki_root,
                roots=[ScanRoot(name="workspace", path=workspace, default_classification="working_memory")],
                ignore_dir_names=set(),
                ignore_extensions=set(),
                canonical_path_fragments=("kores-wiki\\wiki\\", "agents.md"),
                working_memory_path_fragments=("skills\\",),
                volatile_path_fragments=tuple(),
            )

            build_catalog(config)
            summary_stats = summarise_markdown(config)
            skill_stats = build_skills_catalog(config)
            entity_stats = build_entities_catalog(config)

            self.assertGreaterEqual(summary_stats["summaries_written"], 1)
            self.assertGreaterEqual(skill_stats["skills_written"], 1)
            self.assertGreaterEqual(entity_stats["entities_written"], 2)
            self.assertTrue((wiki_root / "catalog" / "summaries.jsonl").exists())
            self.assertTrue((wiki_root / "catalog" / "skills.jsonl").exists())
            self.assertTrue((wiki_root / "catalog" / "entities.jsonl").exists())

    def test_retrieval_returns_relevant_hits(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            base = Path(temp_dir)
            wiki_root = base / "kores-wiki"
            workspace = base / "workspace"
            wiki_dir = workspace / "kores-wiki" / "wiki"
            skills_dir = workspace / "skills" / "hubspot-skill"
            wiki_dir.mkdir(parents=True)
            skills_dir.mkdir(parents=True)
            wiki_root.mkdir(parents=True, exist_ok=True)

            (workspace / "AGENTS.md").write_text("# Kores Rules\nHubSpot and workflow guidance.\n", encoding="utf-8")
            (wiki_dir / "index.md").write_text("# Index\n", encoding="utf-8")
            (wiki_dir / "overview.md").write_text(
                "# Kores Overview\n\nHubSpot CRM workflow for outreach operations.\n",
                encoding="utf-8",
            )
            (skills_dir / "SKILL.md").write_text(
                "# HubSpot Skill\n\nAutomate HubSpot CRM operations for outreach.\n",
                encoding="utf-8",
            )

            config = Config(
                name="test",
                workspace_root=workspace,
                wiki_root=wiki_root,
                roots=[ScanRoot(name="workspace", path=workspace, default_classification="working_memory")],
                ignore_dir_names=set(),
                ignore_extensions=set(),
                canonical_path_fragments=("agents.md", "kores-wiki\\wiki\\"),
                working_memory_path_fragments=("skills\\",),
                volatile_path_fragments=tuple(),
            )

            build_catalog(config)
            summarise_markdown(config)
            build_skills_catalog(config)
            build_entities_catalog(config)

            results = search_all(config, "hubspot outreach", 5)

            self.assertGreater(len(results["files"]), 0)
            self.assertGreater(len(results["skills"]), 0)
            file_paths = [item["relative_path"].lower() for item in results["files"]]
            self.assertTrue(any(path.endswith("overview.md") or path.endswith("agents.md") for path in file_paths))

            report_path = write_query_report(config, "hubspot outreach", 5)
            self.assertTrue(report_path.exists())
            self.assertIn("Files", report_path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
