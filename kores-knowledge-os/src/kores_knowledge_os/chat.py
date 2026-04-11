from __future__ import annotations

import json
import os
import urllib.error
import urllib.request

from .config import Config
from .retrieval import search_all


DEFAULT_OLLAMA_URL = "http://localhost:11434/v1"
DEFAULT_OLLAMA_MODEL = "llama3.2"
DEFAULT_API_URL = "https://api.anthropic.com/v1"


def resolve_provider(config: Config) -> tuple[str, str, str | None]:
    """
    Returns (base_url, model, api_key).
    api_key is None for local Ollama (no auth needed).
    """
    base_url = (
        os.environ.get("KORES_LLM_BASE_URL")
        or config.llm_base_url
        or DEFAULT_OLLAMA_URL
    )
    model = (
        os.environ.get("KORES_LLM_MODEL")
        or config.llm_model
        or DEFAULT_OLLAMA_MODEL
    )
    api_key = (
        os.environ.get("KORES_LLM_API_KEY")
        or config.llm_api_key
    )
    return base_url, model, api_key


def build_context(config: Config, query: str, limit: int = 5) -> str:
    """
    Runs search_all() and formats the top results as a
    context block to inject into the system prompt.
    """
    results = search_all(config, query, limit)

    lines: list[str] = ["## Workspace Context\n"]
    lines.append("The following information was retrieved from this workspace's")
    lines.append("Kores OS catalog based on the user's query.\n")

    files = results.get("files", [])
    skills = results.get("skills", [])
    entities = results.get("entities", [])

    if files:
        lines.append("### Relevant Documents")
        for item in files[:3]:
            lines.append(f"- **{item['title'] or item['relative_path']}**")
            if item.get("description"):
                lines.append(f"  {item['description']}")
        lines.append("")

    if skills:
        lines.append("### Relevant Skills")
        for item in skills[:3]:
            lines.append(f"- **{item['skill_name']}**: {item.get('description', '')[:120]}")
        lines.append("")

    if entities:
        lines.append("### Relevant Objects")
        for item in entities[:3]:
            lines.append(f"- {item['entity_type']}: **{item['entity_name']}**")
        lines.append("")

    if not files and not skills and not entities:
        lines.append("No directly relevant context found in the catalog.")
        lines.append("Responding based on general knowledge.\n")

    return "\n".join(lines)


SYSTEM_PROMPT_TEMPLATE = """\
You are an AI assistant operating inside a Kores OS workspace.
Kores OS is a local-first knowledge operating system that classifies
files, extracts typed objects, and catalogs skills across a workspace.

Your role:
- Answer the user's question using the workspace context provided
- Reference specific documents, skills, or objects when relevant
- Be direct and specific - use actual names from the context
- If the context doesn't cover the question, say so clearly

{context}
"""


def call_llm(
    base_url: str,
    model: str,
    api_key: str | None,
    system: str,
    user_message: str,
) -> str:
    """
    Calls any OpenAI-compatible /v1/chat/completions endpoint.
    Works with Ollama, Claude (via proxy), GPT, Gemini, etc.
    No external dependencies - uses stdlib urllib only.
    """
    endpoint = base_url.rstrip("/") + "/chat/completions"

    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user_message},
        ],
        "stream": False,
    }

    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    data = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(endpoint, data=data, headers=headers, method="POST")

    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            body = json.loads(response.read().decode("utf-8"))
            return body["choices"][0]["message"]["content"]
    except urllib.error.HTTPError as error:
        error_body = error.read().decode("utf-8", errors="replace")
        raise RuntimeError(
            f"LLM API error {error.code}: {error_body[:300]}"
        ) from error
    except urllib.error.URLError as error:
        raise RuntimeError(
            f"Cannot reach LLM at {endpoint}.\n"
            "If using Ollama: run 'ollama serve' first.\n"
            f"Error: {error.reason}"
        ) from error


def run_chat(config: Config, query: str, limit: int = 5) -> int:
    """
    Full chat flow:
    1. Detect provider from env/config
    2. Retrieve context via search_all()
    3. Build system prompt with context
    4. Call LLM
    5. Print response
    """
    base_url, model, api_key = resolve_provider(config)
    is_local = "localhost" in base_url or "127.0.0.1" in base_url

    provider_label = f"Ollama ({model})" if is_local else f"{base_url} ({model})"
    print(f"Provider: {provider_label}")
    print(f"Query: {query}")
    print("Retrieving context...")

    context = build_context(config, query, limit)

    results = search_all(config, query, limit)
    found = (
        len(results.get("files", []))
        + len(results.get("skills", []))
        + len(results.get("entities", []))
    )
    print(f"Context: {found} items retrieved from catalog")
    print("Calling LLM...\n")

    system = SYSTEM_PROMPT_TEMPLATE.format(context=context)

    try:
        response = call_llm(base_url, model, api_key, system, query)
    except RuntimeError as error:
        print(f"Error: {error}")
        return 1

    print("-" * 60)
    print(response)
    print("-" * 60)
    return 0
