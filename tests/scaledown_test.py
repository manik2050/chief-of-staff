#!/usr/bin/env python3
"""Unit tests for core/scaledown.py. No live network. Never prints an API key."""

from __future__ import annotations

import io
import json
import os
import sys
import tempfile
import unittest
from email.message import Message
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "core"))

import scaledown  # noqa: E402


class FakeResponse:
    def __init__(self, payload: dict) -> None:
        self._raw = json.dumps(payload).encode("utf-8")

    def read(self) -> bytes:
        return self._raw

    def __enter__(self) -> "FakeResponse":
        return self

    def __exit__(self, *args: object) -> None:
        return None


class ScaleDownTests(unittest.TestCase):
    def test_missing_key_does_not_call_network(self) -> None:
        env = {k: v for k, v in os.environ.items() if k != "SCALEDOWN_API_KEY"}
        with patch.dict(os.environ, env, clear=True):
            with patch.object(scaledown.ScaleDown, "env_file_candidates", return_value=[]):
                with patch.object(scaledown.urllib.request, "urlopen") as urlopen:
                    with self.assertRaises(scaledown.MissingKeyError) as ctx:
                        scaledown.ScaleDown.classify("hello")
        urlopen.assert_not_called()
        self.assertIn("SCALEDOWN_API_KEY", str(ctx.exception))
        self.assertNotIn("sk-", str(ctx.exception))

    def test_classify_reads_top_label(self) -> None:
        body = {"top_label": "tier1", "scores": {"tier1": 0.9, "tier3": 0.1}}
        with patch.dict(os.environ, {"SCALEDOWN_API_KEY": "test-key-not-real"}):
            with patch.object(
                scaledown.urllib.request, "urlopen", return_value=FakeResponse(body)
            ) as urlopen:
                result = scaledown.ScaleDown.classify("Need the board pack by tomorrow")
        self.assertEqual(result["top_label"], "tier1")
        request = urlopen.call_args[0][0]
        self.assertTrue(str(request.full_url).endswith("/classify"))
        sent = json.loads(request.data.decode("utf-8"))
        self.assertFalse(sent["reasoning"])
        self.assertEqual(len(sent["labels"]), 4)

    def test_extract_parses_json_content(self) -> None:
        inner = {
            "entities": [
                {"text": "Jordan Rivera", "type": "PersonName", "confidence": 0.9}
            ]
        }
        outer = {"choices": [{"message": {"content": json.dumps(inner)}, "finish_reason": "stop"}]}
        with patch.dict(os.environ, {"SCALEDOWN_API_KEY": "test-key-not-real"}):
            with patch.object(
                scaledown.urllib.request, "urlopen", return_value=FakeResponse(outer)
            ):
                result = scaledown.ScaleDown.extract("Jordan Rivera promised a draft")
        self.assertEqual(result["entities"][0]["text"], "Jordan Rivera")

    def test_summarize_reads_summary_field(self) -> None:
        inner = {"summary": "Board pack is due tomorrow."}
        outer = {
            "choices": [
                {"message": {"content": json.dumps(inner)}, "finish_reason": "stop"}
            ]
        }
        with patch.dict(os.environ, {"SCALEDOWN_API_KEY": "test-key-not-real"}):
            with patch.object(
                scaledown.urllib.request, "urlopen", return_value=FakeResponse(outer)
            ):
                result = scaledown.ScaleDown.summarize("long briefing text " * 20)
        self.assertEqual(result["summary"], "Board pack is due tomorrow.")

    def test_retries_then_raises_without_key_in_error(self) -> None:
        err = HTTPError(
            "https://api.scaledown.ai/classify",
            503,
            "unavailable",
            Message(),
            io.BytesIO(b"busy"),
        )
        with patch.dict(os.environ, {"SCALEDOWN_API_KEY": "super-secret-value"}):
            with patch.object(scaledown.time, "sleep", return_value=None):
                with patch.object(scaledown.urllib.request, "urlopen", side_effect=err):
                    with self.assertRaises(scaledown.ScaleDownError) as ctx:
                        scaledown.ScaleDown.classify("x")
        message = str(ctx.exception)
        self.assertIn("503", message)
        self.assertNotIn("super-secret-value", message)

    def test_cli_missing_key_exits_2(self) -> None:
        env = {k: v for k, v in os.environ.items() if k != "SCALEDOWN_API_KEY"}
        with patch.dict(os.environ, env, clear=True):
            with patch.object(scaledown.ScaleDown, "env_file_candidates", return_value=[]):
                stderr = io.StringIO()
                with patch.object(sys, "stderr", stderr):
                    code = scaledown.Cli.run(["classify", "--text", "hello"])
        self.assertEqual(code, 2)
        self.assertIn("SCALEDOWN_API_KEY", stderr.getvalue())

    def test_reads_key_from_dotenv_without_printing_it(self) -> None:
        env = {k: v for k, v in os.environ.items() if k != "SCALEDOWN_API_KEY"}
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / ".env"
            path.write_text("SCALEDOWN_API_KEY=file-key-not-real\n", encoding="utf-8")
            body = {"top_label": "tier3", "scores": {"tier3": 1.0}}
            with patch.dict(os.environ, env, clear=True):
                with patch.object(
                    scaledown.ScaleDown, "env_file_candidates", return_value=[path]
                ):
                    with patch.object(
                        scaledown.urllib.request,
                        "urlopen",
                        return_value=FakeResponse(body),
                    ) as urlopen:
                        result = scaledown.ScaleDown.classify("newsletter")
            request = urlopen.call_args[0][0]
            self.assertEqual(result["top_label"], "tier3")
            sent_key = request.headers.get("x-api-key") or request.get_header("X-api-key")
            self.assertEqual(sent_key, "file-key-not-real")


if __name__ == "__main__":
    raise SystemExit(unittest.main())
