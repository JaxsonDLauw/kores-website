<div align="center">

# Kores OS

**Cross-tool context persistence. Pre-built workflow skills. A knowledge layer that ties them together.**

*Built in Melbourne. MIT licensed. Zero dependencies.*

[![python](https://img.shields.io/badge/python-3.10+-2D4A3E?style=flat-square)](https://python.org)
[![license](https://img.shields.io/badge/license-MIT-C4913B?style=flat-square)](./LICENSE)
[![stdlib only](https://img.shields.io/badge/stdlib_only-zero_deps-8BAF9E?style=flat-square)](#quick-start)
[![benchmark](https://img.shields.io/badge/benchmark-12%2F12_warm-C4913B?style=flat-square)](./BENCHMARK.md)
[![status](https://img.shields.io/badge/status-developer_preview-8BAF9E?style=flat-square)](#)

**[kores-os.pages.dev](https://kores-os.pages.dev) — docs, live demo, setup wizard**

</div>

---

Most AI sessions start blank. You re-explain your stack, your decisions, your workflows — every time, from scratch.

Kores OS fixes that at the source. One bootstrap command builds a knowledge layer from your actual workspace and writes the right context file for every AI tool on your machine. CLAUDE.md for Claude. .cursorrules for Cursor. AGENTS.md for Codex. All current. All automatic.

It also ships with pre-built, benchmarked workflow skills — copywriting, research, SEO, outreach, site building — tested against real tasks on real data. A cold agent with no context scores 2/12 on those tasks. With Kores OS it scores 12/12.

Context that persists. Skills that work. A knowledge layer that ties them together.

---

## Benchmark

| Task | Cold agent | Kores OS |
|------|-----------|---------|
| Lead qualification | 0 / 3 | 3 / 3 |
| Content creation | 1 / 3 | 3 / 3 |
| GTM planning | 0 / 3 | 3 / 3 |
| Tech audit | 1 / 3 | 3 / 3 |
| **Total** | **2 / 12** | **12 / 12** |

Warm scores from live `search_all()` retrieval against real workspace data.
Cold scores are estimated baseline — no catalog, no context.
Full methodology: [BENCHMARK.md](./BENCHMARK.md)

---

## Quick start

```bash
git clone https://github.com/JaxsonDLauw/kores-os
cd kores-os/kores-knowledge-os
pip install -e .
pip install -e '.[api]'  # For the local API server (enables full dashboard)
python run.py install        # scan your machine, build ~/.kores/
cp configs/kores-local.example.json configs/kores-local.json
# edit kores-local.json — set workspace_root to your project path
python run.py bootstrap      # catalog your workspace, generate adapters
```

Adapter files are placed at your workspace root automatically.

**Claude Desktop users:** go to Settings → Profile → Personal Preferences and add:
> "At the start of every conversation, read CLAUDE.md and AGENTS.md from your workspace root using your filesystem tools."

That's it. Claude reads your context on every new session from that point forward.

**LLM chat against your workspace:**
```bash
ollama serve  # or set KORES_LLM_BASE_URL + KORES_LLM_API_KEY
python run.py chat "what should I work on today?"
```

**Dashboard:**
```bash
cd ../dashboard && npm install && npm run dev
```

---

## Pre-built skills

Five workflow skills built from the best source logic, tested against real tasks, not synthetic evals.

| Skill | What it does |
|-------|-------------|
| `kores-copywriter` | Conversion copy with a 21-pattern AI-writing audit built in |
| `kores-researcher` | Deep research with competitor and market intelligence |
| `kores-seo` | Audit-first SEO — schema, meta, accessibility, rankings |
| `kores-outreach` | Signal-led outbound sequences, not blast-and-pray |
| `kores-site-builder` | Strategy-first site builds, not layout generation |

Skills live in `kores-knowledge-os/skills/` and load automatically on bootstrap.
Run `python run.py benchmark-kores-skills` to see how each one scores against its source.

---

## Commands

| Command | What it does |
|---------|-------------|
| `install` | Scan your machine, detect AI tools, build `~/.kores/` |
| `bootstrap` | Full rebuild — catalog, skills, objects, lint, adapters |
| `generate-adapters` | CLAUDE.md, .cursorrules, llms.txt, ANTIGRAVITY.md |
| `place-adapters` | Re-place adapter files at workspace root without full rebuild |
| `query "topic"` | Search files, skills, entities from catalog |
| `chat "question"` | Ask against workspace context (needs LLM) |
| `sync-shared` | Push canonical knowledge to `~/.kores/shared/` for new projects |
| `benchmark` | 4-task retrieval test — prints warm vs cold score |
| `benchmark-kores-skills` | Score each Kores skill against source benchmark |
| `lint` | Check for contradictions, staleness, exposed secrets |

---

## How it works

Kores OS is not a RAG system. There are no embeddings, no vector searches, no inference latency at query time.

Bootstrap runs once and compiles your workspace into static context files. When an agent opens your project, it reads a file — the same way it reads any file. No lookup. No search. Deterministic every time.

The knowledge layer is the catalog — a structured, queryable index of your files, skills, decisions, and typed objects. The adapters are just that catalog translated into the format each tool expects.

---

## Why not just write a CLAUDE.md by hand?

You could. The problem is keeping it current. As soon as you add a file, make a decision, or change your stack, a hand-written file is stale.

Kores OS regenerates everything on every bootstrap run. The files are always a reflection of the actual workspace, not a snapshot you made three weeks ago.

---

*A product of [Kores](https://kores.com.au) — Melbourne, Australia.*
