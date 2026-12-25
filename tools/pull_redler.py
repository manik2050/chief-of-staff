#!/usr/bin/env python3
"""Pull @RedlerPremium posts and chart images from the X API.

The user-timeline endpoint returns the most recent 3,200 posts. At this
account's pace that reaches back to about 23 Jul 2026. Posts older than
that window are not returned. Leave replies in: exclude=replies drops the
cap to 800. Retweets are excluded by default and do not lower the cap.

This is a protected subscriber feed. The token has to be a user token for
an account that follows @RedlerPremium. An app-only bearer token cannot
read it.

Credentials come from the environment. Do not put them in this file and do
not paste them into chat.

OAuth 1.0a user context (recommended; the access token does not expire):

    export X_API_KEY=...
    export X_API_SECRET=...
    export X_ACCESS_TOKEN=...
    export X_ACCESS_TOKEN_SECRET=...

or an OAuth 2.0 user access token (tweet.read and users.read):

    export X_USER_ACCESS_TOKEN=...

Usage:

    python3 pull_redler.py --out ./redler-archive --max-posts 20
    python3 pull_redler.py --out ./redler-archive
    python3 pull_redler.py --out ./redler-archive --update

Output:

    redler-archive/state.json
    redler-archive/posts/YYYY-MM-DD.jsonl
    redler-archive/images/YYYY-MM-DD/{post_id}_{n}.jpg
    redler-archive/manifest.jsonl

Run --self-test to check the OAuth signer. That makes no network call.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import hmac
import json
import re
import secrets
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Iterable
from zoneinfo import ZoneInfo

API_BASE = "https://api.x.com"
USER_ID = "1668463603"
START_TIME = "2026-07-23T00:00:00Z"
ET = ZoneInfo("America/New_York")
USER_AGENT = "redler-archive/1.0"

TWEET_FIELDS = "created_at,text,attachments,entities,public_metrics,conversation_id"
EXPANSIONS = "attachments.media_keys"
MEDIA_FIELDS = "type,url,preview_image_url,width,height,alt_text,media_key"

# Twitter's published OAuth 1.0a sample. Used only by --self-test.
_SAMPLE_PARAMS = [
    ("include_entities", "true"),
    ("status", "Hello Ladies + Gentlemen, a signed OAuth request!"),
]
_SAMPLE_OAUTH = {
    "oauth_consumer_key": "xvz1evFS4wEEPTGEFPHBog",
    "oauth_nonce": "kYjzVBB8Y0ZFabxSWbWovY3uYSQ2pTgmZeNu2VS4cg",
    "oauth_signature_method": "HMAC-SHA1",
    "oauth_timestamp": "1318622958",
    "oauth_token": "370773112-GmHxMAgYyLbNEtIKZeRNFsMKPR9EyMZeS9weJAEb",
    "oauth_version": "1.0",
}
_SAMPLE_SIGNATURE = "hCtSmYh+iHYCEqBWrE7C7hYmtUk="


def pct(value: str) -> str:
    return urllib.parse.quote(str(value), safe="")


def signature(
    method: str,
    url: str,
    query: list[tuple[str, str]],
    oauth: dict[str, str],
    consumer_secret: str,
    token_secret: str,
) -> str:
    pairs = [(pct(k), pct(v)) for k, v in query]
    pairs.extend((pct(k), pct(v)) for k, v in oauth.items())
    pairs.sort()
    param_string = "&".join(f"{k}={v}" for k, v in pairs)
    base = "&".join([method.upper(), pct(url), pct(param_string)])
    key = f"{pct(consumer_secret)}&{pct(token_secret)}"
    digest = hmac.new(key.encode(), base.encode(), hashlib.sha1).digest()
    return base64.b64encode(digest).decode()


def authorization_header(
    method: str,
    url: str,
    query: list[tuple[str, str]],
    consumer_key: str,
    consumer_secret: str,
    token: str,
    token_secret: str,
) -> str:
    oauth = {
        "oauth_consumer_key": consumer_key,
        "oauth_nonce": secrets.token_hex(16),
        "oauth_signature_method": "HMAC-SHA1",
        "oauth_timestamp": str(int(time.time())),
        "oauth_token": token,
        "oauth_version": "1.0",
    }
    signed = signature(method, url, query, oauth, consumer_secret, token_secret)
    oauth["oauth_signature"] = signed
    parts = ", ".join(f'{pct(k)}="{pct(v)}"' for k, v in sorted(oauth.items()))
    return f"OAuth {parts}"


class Credentials:
    def __init__(self) -> None:
        import os

        self.api_key = os.environ.get("X_API_KEY", "")
        self.api_secret = os.environ.get("X_API_SECRET", "")
        self.access_token = os.environ.get("X_ACCESS_TOKEN", "")
        self.access_secret = os.environ.get("X_ACCESS_TOKEN_SECRET", "")
        self.user_token = os.environ.get("X_USER_ACCESS_TOKEN", "")

    def header(self, method: str, url: str, query: list[tuple[str, str]]) -> str:
        if self.user_token:
            return f"Bearer {self.user_token}"
        if self.api_key and self.api_secret and self.access_token and self.access_secret:
            return authorization_header(
                method,
                url,
                query,
                self.api_key,
                self.api_secret,
                self.access_token,
                self.access_secret,
            )
        raise SystemExit(
            "Missing credentials. Set X_API_KEY, X_API_SECRET, X_ACCESS_TOKEN, "
            "and X_ACCESS_TOKEN_SECRET, or set X_USER_ACCESS_TOKEN. "
            "Use a user token for an account that follows @RedlerPremium."
        )


def kind_of(text: str) -> str:
    body = text.split("http", 1)[0].strip()
    lowered = body.lower()
    if "daily recap" in lowered or "mid-day brief" in lowered or "closing brief" in lowered:
        return "recap"
    if any(mark in body for mark in ".!?") or len(body) > 40:
        return "call"
    return "scan"


def tickers_of(post: dict[str, Any]) -> list[str]:
    found: list[str] = []
    entities = post.get("entities") or {}
    for tag in entities.get("cashtags") or []:
        name = str(tag.get("tag") or "").upper()
        if name:
            found.append(name)
    body = str(post.get("text") or "").split("http", 1)[0]
    for match in re.findall(r"\$([A-Za-z]{1,6})\b", body):
        found.append(match.upper())
    # Scan captions are bare symbols: "SPY QQQ IWM".
    for token in re.findall(r"\b[A-Z]{2,5}\b", body):
        found.append(token)
    seen: set[str] = set()
    unique: list[str] = []
    for ticker in found:
        if ticker not in seen:
            seen.add(ticker)
            unique.append(ticker)
    return unique


def et_day(created_at: str) -> str:
    # created_at is "2026-11-30T13:08:56.000Z"
    from datetime import datetime

    stamp = datetime.fromisoformat(created_at.replace("Z", "+00:00")).astimezone(ET)
    return stamp.strftime("%Y-%m-%d")


def original_media_url(url: str) -> str:
    base = url.split("?", 1)[0]
    if "pbs.twimg.com/media/" not in base:
        return url
    return base + "?name=orig"


def load_json(path: Path, default: dict[str, Any]) -> dict[str, Any]:
    if not path.exists():
        return default
    return json.loads(path.read_text())


def save_json(path: Path, payload: dict[str, Any]) -> None:
    path.write_text(json.dumps(payload, indent=2) + "\n")


def _known_media_keys(manifest_path: Path) -> set[str]:
    found: set[str] = set()
    if not manifest_path.exists():
        return found
    for line in manifest_path.read_text().splitlines():
        if not line.strip():
            continue
        key = json.loads(line).get("media_key")
        if key:
            found.add(str(key))
    return found


def seen_post_ids(posts_dir: Path) -> set[str]:
    found: set[str] = set()
    if not posts_dir.exists():
        return found
    for path in posts_dir.glob("*.jsonl"):
        for line in path.read_text().splitlines():
            if not line.strip():
                continue
            found.add(str(json.loads(line)["id"]))
    return found


def append_jsonl(path: Path, row: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(row, ensure_ascii=False) + "\n")


def request_json(
    creds: Credentials,
    url: str,
    query: list[tuple[str, str]],
    timeout: float,
) -> dict[str, Any]:
    signed_url = url + "?" + urllib.parse.urlencode(query)
    header = creds.header("GET", url, query)
    req = urllib.request.Request(
        signed_url,
        headers={"Authorization": header, "User-Agent": USER_AGENT},
        method="GET",
    )
    delays = [2, 5, 15]
    attempt = 0
    while True:
        try:
            with urllib.request.urlopen(req, timeout=timeout) as response:
                return json.loads(response.read().decode())
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode(errors="replace")[:500]
            if exc.code == 429:
                reset = exc.headers.get("x-rate-limit-reset")
                wait = 60
                if reset and reset.isdigit():
                    wait = max(1, int(reset) - int(time.time()) + 1)
                print(f"rate limited, sleeping {wait}s", file=sys.stderr)
                time.sleep(wait)
                continue
            if exc.code in (500, 502, 503, 504) and attempt < len(delays):
                time.sleep(delays[attempt])
                attempt += 1
                continue
            if exc.code == 401:
                raise SystemExit(
                    "X API returned 401. The user token was rejected. "
                    "Check the four OAuth values, or mint a new user access token."
                ) from exc
            if exc.code == 403:
                raise SystemExit(
                    "X API returned 403. This account is protected. The token has to "
                    "belong to a user who follows @RedlerPremium. An app-only bearer "
                    f"token cannot read it. Detail: {detail}"
                ) from exc
            raise SystemExit(f"X API HTTP {exc.code}: {detail}") from exc


def download(url: str, dest: Path, timeout: float) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    temporary = dest.with_suffix(dest.suffix + ".part")
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as response, temporary.open("wb") as handle:
        while True:
            chunk = response.read(64 * 1024)
            if not chunk:
                break
            handle.write(chunk)
    temporary.replace(dest)


def media_index(payload: dict[str, Any]) -> dict[str, dict[str, Any]]:
    includes = payload.get("includes") or {}
    return {item["media_key"]: item for item in includes.get("media") or []}


def pull(args: argparse.Namespace) -> None:
    out = Path(args.out)
    posts_dir = out / "posts"
    images_dir = out / "images"
    manifest_path = out / "manifest.jsonl"
    state_path = out / "state.json"
    out.mkdir(parents=True, exist_ok=True)
    images_dir.mkdir(parents=True, exist_ok=True)

    state = load_json(
        state_path,
        {
            "user_id": args.user_id,
            "start_time": args.start,
            "newest_id": None,
            "oldest_id": None,
            "posts_saved": 0,
            "images_saved": 0,
        },
    )
    seen = seen_post_ids(posts_dir)
    creds = Credentials()
    endpoint = f"{args.base_url}/2/users/{args.user_id}/tweets"

    query: list[tuple[str, str]] = [
        ("max_results", "100"),
        ("exclude", "retweets"),
        ("tweet.fields", TWEET_FIELDS),
        ("expansions", EXPANSIONS),
        ("media.fields", MEDIA_FIELDS),
    ]
    if args.update:
        if not state.get("newest_id"):
            raise SystemExit("No watermark in state.json yet. Run a backfill first.")
        query.append(("since_id", str(state["newest_id"])))
    else:
        query.append(("start_time", args.start))
        if state.get("oldest_id"):
            query.append(("until_id", str(state["oldest_id"])))

    new_posts = 0
    page_number = 0
    known_media = _known_media_keys(manifest_path)
    while True:
        if args.max_posts and new_posts >= args.max_posts:
            break
        payload = request_json(creds, endpoint, query, args.timeout)
        posts = payload.get("data") or []
        page_number += 1
        meta = payload.get("meta") or {}
        print(
            f"page {page_number}: {len(posts)} posts, oldest {meta.get('oldest_id')}",
            file=sys.stderr,
        )
        if payload.get("errors"):
            print(f"page errors: {payload['errors']}", file=sys.stderr)
        images = media_index(payload)
        # Timeline order is newest first. The watermark must be the oldest post
        # actually visited, so a mid-page stop does not skip the rest of the page.
        visited_oldest: str | None = None
        for post in posts:
            if args.max_posts and new_posts >= args.max_posts:
                break
            post_id = str(post["id"])
            visited_oldest = post_id
            if post_id in seen:
                continue
            day = et_day(post["created_at"])
            keys = ((post.get("attachments") or {}).get("media_keys")) or []
            local_files: list[str] = []
            ticker_list = tickers_of(post)
            kind = kind_of(str(post.get("text") or ""))
            for index, key in enumerate(keys, start=1):
                item = images.get(key) or {}
                media_type = item.get("type") or "unknown"
                source = item.get("url") or item.get("preview_image_url")
                relative = ""
                if source and media_type in ("photo", "animated_gif", "video"):
                    filename = f"{post_id}_{index}.jpg"
                    relative = str(Path("images") / day / filename)
                    dest = out / relative
                    fetch_url = original_media_url(source) if media_type == "photo" else source
                    if not dest.exists():
                        download(fetch_url, dest, args.timeout)
                        state["images_saved"] = int(state.get("images_saved") or 0) + 1
                    local_files.append(relative)
                if key not in known_media:
                    append_jsonl(
                        manifest_path,
                        {
                            "post_id": post_id,
                            "created_at": post.get("created_at"),
                            "day_et": day,
                            "text": post.get("text"),
                            "tickers": ticker_list,
                            "kind": kind,
                            "media_key": key,
                            "media_type": media_type,
                            "width": item.get("width"),
                            "height": item.get("height"),
                            "source_url": source,
                            "path": relative or None,
                        },
                    )
                    known_media.add(key)
            record = dict(post)
            record["day_et"] = day
            record["tickers"] = ticker_list
            record["kind"] = kind
            record["files"] = local_files
            append_jsonl(posts_dir / f"{day}.jsonl", record)
            seen.add(post_id)
            new_posts += 1

        if meta.get("newest_id") and (
            state.get("newest_id") is None or int(meta["newest_id"]) > int(state["newest_id"])
        ):
            state["newest_id"] = meta["newest_id"]
        if visited_oldest and not args.update:
            state["oldest_id"] = visited_oldest
        state["posts_saved"] = len(seen)
        save_json(state_path, state)

        token = meta.get("next_token")
        if not token or not posts or (args.max_posts and new_posts >= args.max_posts):
            if not token:
                print("no further pages", file=sys.stderr)
            break
        query = [pair for pair in query if pair[0] != "pagination_token"]
        query.append(("pagination_token", token))

    print(
        f"done. posts in archive: {len(seen)}. state: {state_path}",
        file=sys.stderr,
    )


def self_test() -> None:
    signed = signature(
        "POST",
        "https://api.twitter.com/1.1/statuses/update.json",
        _SAMPLE_PARAMS,
        _SAMPLE_OAUTH,
        "kAcSOqF21Fu85e7zjz7ZN2U4ZRhfV3WpwPAoE3Z7kBw",
        "LswwdoUaIvS8ltyTt5jkRh4J50vUPVVHtR2YPi5kE",
    )
    if signed != _SAMPLE_SIGNATURE:
        raise SystemExit(f"signer mismatch: {signed}")
    print("oauth signer ok")


def parse_args(argv: Iterable[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default="redler-archive", help="archive directory")
    parser.add_argument("--user-id", default=USER_ID, help="numeric X user id")
    parser.add_argument("--start", default=START_TIME, help="UTC start_time, inclusive")
    parser.add_argument("--base-url", default=API_BASE, help="API origin")
    parser.add_argument("--max-posts", type=int, default=0, help="stop after N new posts; 0 means no cap")
    parser.add_argument("--timeout", type=float, default=60.0)
    parser.add_argument("--update", action="store_true", help="pull posts newer than the watermark")
    parser.add_argument("--self-test", action="store_true", help="check the OAuth signer and exit")
    return parser.parse_args(list(argv))


def main(argv: Iterable[str] | None = None) -> None:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    if args.self_test:
        self_test()
        return
    pull(args)


if __name__ == "__main__":
    main()
