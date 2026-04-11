<div align="center">
  <h1>Kores OS</h1>
  <p><em>The operating system for AI-native businesses.</em></p>
  <p>
    <img src="https://img.shields.io/badge/python-3.10+-2D4A3E?style=flat-square" />
    <img src="https://img.shields.io/badge/license-MIT-C4913B?style=flat-square" />
    <img src="https://img.shields.io/badge/dependencies-zero-8BAF9E?style=flat-square" />
    <img src="https://img.shields.io/badge/benchmark-12%2F12-2D4A3E?style=flat-square" />
  </p>
  <p>One command. Your entire workspace becomes a structured, queryable knowledge layer any autonomous agent can read, understand, and execute from.</p>
</div>

---

## The Problem

AI agents fail when injected into a chaotic filesystem. They lose architectural constraints, hallucinate brand voices, and rebuild processes that already exist.

**Kores OS** converts raw Markdown documents and project files into a deterministic Object-Oriented Retrieval Augmented Generation (OORAG) system. It gives agents structured data, strict operational boundaries, and a registry of executable skills.

---

## Architecture

Instead of dumping files directly into context, Kores OS pipelines them through four layers:

<div align="center">
  <img src="./site/architecture.svg" alt="Kores OS Architecture Flow" width="100%" />
</div>

1. **Raw Sources**: Existing Markdown files, Python utilities, scripts, and logs.
2. **Canonical Wiki**: Highly curated, structured Markdown (e.g., `AGENTS.md`, `SKILL-REGISTRY.md`).
3. **Object Graph**: Entities parsed into strict JSON (`objects.json`, `relationships.json`).
4. **Adapters**: The interfaces that agents, humans, and UIs interact with (Dashboard, CLI).

---

## Benchmark

Four real tasks. Warm scores measured from live 
`search_all()` retrieval. Cold scores are estimated 
baseline — an agent with no catalog.

| Task | Cold | Warm |
|------|------|------|
| Lead qualification | 0 / 3 | 3 / 3 |
| Content creation | 1 / 3 | 3 / 3 |
| GTM planning | 0 / 3 | 3 / 3 |
| Tech audit | 1 / 3 | 3 / 3 |
| **Total** | **2 / 12** | **12 / 12** |

Full methodology: [BENCHMARK.md](./BENCHMARK.md)

---

## Quick Start

```bash
git clone https://github.com/JaxsonDLauw/kores-os
cd kores-os/kores-knowledge-os
pip install -e .
cp configs/kores-local.example.json configs/kores-local.json
# Edit kores-local.json — set workspace_root to your path
python run.py bootstrap
```

Then open the dashboard:
```bash
cd ../dashboard
npm install
npm run dev
```

---

## What Gets Generated

Running `bootstrap` writes into `kores-wiki/catalog/` 
and `dashboard/public/data/`:

- `catalog/files.jsonl` — every file, classified
- `catalog/objects.jsonl` — 92 typed entities
- `catalog/relationships.jsonl` — 99 directed edges
- `catalog/skills.jsonl` — your full skills registry
- `dashboard/public/data/` — JSON snapshots for the UI
- `runtime/benchmark.md` — live retrieval scores

---

## LLM Integration

Ask questions against your own workspace context:

```bash
# Local (Ollama — no API costs, full privacy)
ollama serve
python run.py chat "what skills do we have for lead qualification"

# Cloud (any OpenAI-compatible provider)
export KORES_LLM_BASE_URL=https://api.anthropic.com/v1
export KORES_LLM_MODEL=claude-sonnet-4-6
export KORES_LLM_API_KEY=your-key
python run.py chat "plan outreach for Melbourne litigation firms"
```

The chat command retrieves relevant context from your catalog
using the same retrieval engine that powers the benchmark,
then injects it into the model's system prompt.
Your workspace knowledge compounds into every response.

---

## Built by Kores

Built to run kores.com.au — an AI-native digital 
agency in Melbourne, Australia. Every session compounds.
