#!/usr/bin/env python3
"""Run this skill against any OpenAI-compatible chat endpoint.

Works with Ollama, LM Studio, vLLM, Mistral, Qwen (DashScope), OpenAI and any
other provider that exposes /v1/chat/completions. Standard library only.

    python3 run.py my-document.md
    cat my-document.md | python3 run.py

Settings come from flags or environment variables:
    LLM_BASE_URL   default http://localhost:11434/v1   (Ollama)
    LLM_MODEL      required, for example qwen2.5:14b or mistral-small-latest
    LLM_API_KEY    optional for local servers
"""
import argparse
import json
import os
import pathlib
import sys
import urllib.error
import urllib.request

HERE = pathlib.Path(__file__).resolve().parent


def load_prompt(path):
    """Return the skill body, dropping the YAML front matter if present."""
    text = pathlib.Path(path).read_text(encoding="utf-8")
    if text.startswith("---"):
        parts = text.split("---", 2)
        if len(parts) == 3:
            text = parts[2]
    return text.strip()


def build_request(prompt, user_text, model, temperature):
    return {
        "model": model,
        "temperature": temperature,
        "messages": [
            {"role": "system", "content": prompt},
            {"role": "user", "content": user_text},
        ],
    }


def call_llm(base_url, api_key, payload):
    request = urllib.request.Request(
        base_url.rstrip("/") + "/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            **({"Authorization": f"Bearer {api_key}"} if api_key else {}),
        },
    )
    with urllib.request.urlopen(request, timeout=300) as response:
        return json.load(response)["choices"][0]["message"]["content"]


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("input", nargs="?", help="file to analyse; reads stdin if omitted")
    parser.add_argument("--skill", default=str(HERE / "SKILL.md"), help="skill file to use as the system prompt")
    parser.add_argument("--base-url", default=os.environ.get("LLM_BASE_URL", "http://localhost:11434/v1"))
    parser.add_argument("--model", default=os.environ.get("LLM_MODEL"))
    parser.add_argument("--temperature", type=float, default=0.2)
    args = parser.parse_args()

    if not args.model:
        sys.exit("Set a model with --model or LLM_MODEL, for example: LLM_MODEL=qwen2.5:14b")
    user_text = pathlib.Path(args.input).read_text(encoding="utf-8") if args.input else sys.stdin.read()
    if not user_text.strip():
        sys.exit("No input text provided.")

    payload = build_request(load_prompt(args.skill), user_text, args.model, args.temperature)
    try:
        print(call_llm(args.base_url, os.environ.get("LLM_API_KEY"), payload))
    except urllib.error.HTTPError as error:
        sys.exit(f"The server returned {error.code}: {error.read().decode('utf-8', 'replace')[:500]}")
    except urllib.error.URLError as error:
        sys.exit(f"Could not reach {args.base_url}: {error.reason}")


if __name__ == "__main__":
    main()
