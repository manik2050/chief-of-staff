#!/usr/bin/env python3
"""ScaleDown SLM helpers for Chief of Staff classify / extract / summarize.

Reads SCALEDOWN_API_KEY from the environment. Never writes the key to a file
and never prints it. Standard library only.

TODO(scaledown): UNTUNED DRAFT. Rubrics, entity descriptions, and summary
instructions are drafts until /slm-agent:optimize has a winning prompt.

Usage:
    python3 core/scaledown.py classify --text "..."
    python3 core/scaledown.py extract --text "..."
    python3 core/scaledown.py summarize --text "..."
    printf '%s' "$body" | python3 core/scaledown.py classify --text -
"""

from __future__ import annotations

import argparse
import json
import os
import random
import sys
import time
import urllib.error
import urllib.request
from typing import Any

BASE_URL = "https://api.scaledown.ai"
RETRY_STATUS = frozenset({429, 502, 503})
ENV_KEY = "SCALEDOWN_API_KEY"

# Closed label set for inbound (CLAUDE.md §8). Positive yes/no rubrics, ≤ 20 labels.
# TODO(scaledown): UNTUNED DRAFT.
TRIAGE_LABELS = [
    {
        "name": "escalation",
        "rubric": (
            "Is this a legal notice, security incident, payment failure, "
            "departure, or an unhappy customer?"
        ),
    },
    {
        "name": "tier1",
        "rubric": (
            "Does this block someone else, have a deadline inside 48 hours, "
            "come from an inner contact about committed work, or represent a "
            "commitment already made and not kept?"
        ),
    },
    {
        "name": "tier2",
        "rubric": (
            "Does this advance committed or planned work, or come from an "
            "active collaborator and need a real answer this week?"
        ),
    },
    {
        "name": "tier3",
        "rubric": (
            "Is this FYI, a newsletter, an automated notification, cold "
            "outreach, or work that advances no current goal?"
        ),
    },
]

# TODO(scaledown): UNTUNED DRAFT.
EXTRACT_ENTITIES = {
    "PersonName": "Find the full name of each person mentioned",
    "Commitment": "Find each concrete request or commitment, including who owes it",
    "Deadline": "Find each date, deadline, or time window mentioned",
    "GoalHint": "Find each project, deal, or goal name mentioned",
}

# TODO(scaledown): UNTUNED DRAFT.
SUMMARIZE_SYSTEM = (
    "Be concise. Preserve names, dates, and commitments. No filler. "
    "Do not invent facts that are not in the text."
)


class MissingKeyError(RuntimeError):
    """SCALEDOWN_API_KEY is unset. Safe to show this message to the operator."""


class ScaleDownError(RuntimeError):
    """HTTP or payload failure. Message must never include the API key."""


class ScaleDown:
    """HTTP client for api.scaledown.ai. One class so the contract stays in one place."""

    @staticmethod
    def api_key() -> str:
        key = os.environ.get(ENV_KEY, "")
        if not key.strip():
            raise MissingKeyError(
                f"{ENV_KEY} is not set. Export it in the environment "
                "(https://scaledown.ai/dashboard). Do not write it to a file."
            )
        return key

    @staticmethod
    def post(path: str, body: dict[str, Any], retries: int = 4) -> dict[str, Any]:
        key = ScaleDown.api_key()
        payload = json.dumps(body).encode("utf-8")
        url = BASE_URL + path
        last_error: Exception | None = None
        for attempt in range(retries + 1):
            request = urllib.request.Request(
                url,
                data=payload,
                method="POST",
                headers={
                    "Content-Type": "application/json",
                    "x-api-key": key,
                },
            )
            try:
                with urllib.request.urlopen(request, timeout=60) as response:
                    raw = response.read().decode("utf-8")
                return json.loads(raw) if raw else {}
            except urllib.error.HTTPError as exc:
                status = exc.code
                try:
                    err_body = exc.read().decode("utf-8", errors="replace")
                except OSError:
                    err_body = ""
                if status in RETRY_STATUS and attempt < retries:
                    time.sleep(min(2 ** attempt, 20) + random.random())
                    last_error = exc
                    continue
                raise ScaleDownError(
                    f"ScaleDown HTTP {status} on {path}: {err_body[:500]}"
                ) from None
            except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
                last_error = exc
                if attempt < retries:
                    time.sleep(min(2 ** attempt, 20) + random.random())
                    continue
                raise ScaleDownError(f"ScaleDown request failed on {path}: {exc}") from None
        raise ScaleDownError(f"ScaleDown request failed on {path}: {last_error}")

    @staticmethod
    def chat(model: str, messages: list[dict[str, str]], **extra: Any) -> dict[str, Any]:
        data = ScaleDown.post(
            "/v1/chat/completions",
            {"model": model, "messages": messages, **extra},
        )
        try:
            content = data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise ScaleDownError("ScaleDown chat response missing choices[0].message.content") from exc
        if isinstance(content, dict):
            parsed: Any = content
        else:
            try:
                parsed = json.loads(content)
            except (TypeError, json.JSONDecodeError):
                parsed = {"summary": content}
        if not isinstance(parsed, dict):
            parsed = {"summary": parsed}
        if data.get("choices") and isinstance(data["choices"][0], dict):
            parsed.setdefault("finish_reason", data["choices"][0].get("finish_reason"))
        return parsed

    @staticmethod
    def classify(text: str, labels: list[dict[str, str]] | None = None) -> dict[str, Any]:
        result = ScaleDown.post(
            "/classify",
            {
                "text": text,
                "labels": labels if labels is not None else TRIAGE_LABELS,
                "reasoning": False,
            },
        )
        return result

    @staticmethod
    def extract(text: str, entities: dict[str, str] | None = None) -> dict[str, Any]:
        return ScaleDown.chat(
            "extract",
            [{"role": "user", "content": text}],
            entities=entities if entities is not None else EXTRACT_ENTITIES,
        )

    @staticmethod
    def summarize(text: str, instructions: str | None = None) -> dict[str, Any]:
        result = ScaleDown.chat(
            "summarize",
            [
                {"role": "system", "content": instructions or SUMMARIZE_SYSTEM},
                {"role": "user", "content": text},
            ],
            max_tokens=1000,
        )
        return result


def _read_text(value: str) -> str:
    if value == "-":
        return sys.stdin.read()
    return value


class Cli:
    @staticmethod
    def parser() -> argparse.ArgumentParser:
        parser = argparse.ArgumentParser(
            prog="scaledown.py",
            description="Call ScaleDown classify, extract, or summarize.",
        )
        sub = parser.add_subparsers(dest="command", required=True)
        for name in ("classify", "extract", "summarize"):
            cmd = sub.add_parser(name)
            cmd.add_argument(
                "--text",
                required=True,
                help="Input text, or - to read stdin",
            )
        return parser

    @staticmethod
    def run(argv: list[str] | None = None) -> int:
        args = Cli.parser().parse_args(argv)
        text = _read_text(args.text)
        try:
            if args.command == "classify":
                result = ScaleDown.classify(text)
            elif args.command == "extract":
                result = ScaleDown.extract(text)
            else:
                result = ScaleDown.summarize(text)
        except MissingKeyError as exc:
            print(str(exc), file=sys.stderr)
            return 2
        except ScaleDownError as exc:
            print(str(exc), file=sys.stderr)
            return 1
        print(json.dumps(result, indent=2))
        return 0


if __name__ == "__main__":
    raise SystemExit(Cli.run())
