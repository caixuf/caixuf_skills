#!/usr/bin/env python3
"""Read a public X/Twitter post without login or a browser.

Own implementation (stdlib only), method distilled 2026-12-15 from the
public fallback-ladder idea: FxTwitter -> vxTwitter -> official oEmbed.
Read-only, no credentials, no cookies. Public posts only.

Usage:
  xpost.py tweet <url-or-id> [--json]
  xpost.py batch <file-with-one-url-or-id-per-line> [--json]
"""
import html
import json
import re
import sys
import urllib.parse
import urllib.request

UA = "x-post-reader/1.0 (personal agent; read-only)"
TIMEOUT = 20


def http_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
        return json.load(r)


def parse_id(s):
    s = s.strip()
    m = re.search(r"(?:x\.com|twitter\.com)/[^/\s]+/status/(\d+)", s)
    if m:
        return m.group(1)
    if re.fullmatch(r"\d{5,25}", s):
        return s
    raise ValueError(f"cannot parse post id from: {s!r}")


def from_fxtwitter(pid):
    d = http_json(f"https://api.fxtwitter.com/status/{pid}")
    t = d.get("tweet") or {}
    if not t.get("text") and not t.get("article"):
        raise ValueError("fxtwitter: empty tweet")
    author = t.get("author") or {}
    article = t.get("article") or {}
    text = t.get("text") or ""
    if article:
        # X Article: keep title + preview/body text when present, never invent.
        parts = [article.get("title") or ""]
        body = article.get("content") or article.get("body") or ""
        if isinstance(body, dict):  # Draft.js-style blocks
            blocks = [b.get("text", "") for b in body.get("blocks", [])]
            body = "\n\n".join(b for b in blocks if b)
        if isinstance(body, str) and body:
            parts.append(body)
        elif article.get("preview_text"):
            parts.append(article["preview_text"])
        text = "\n\n".join(p for p in parts if p) or text
    return {
        "source": "fxtwitter",
        "id": str(t.get("id") or pid),
        "url": t.get("url") or f"https://x.com/i/status/{pid}",
        "author_name": author.get("name"),
        "author_handle": author.get("screen_name"),
        "created_at": t.get("created_at"),
        "text": text,
        "likes": t.get("likes"), "reposts": t.get("retweets"),
        "replies": t.get("replies"), "quotes": t.get("quotes"),
        "bookmarks": t.get("bookmarks"), "views": t.get("views"),
        "is_article": bool(article),
        "replying_to": t.get("replying_to"),
    }


def from_vxtwitter(pid):
    d = http_json(f"https://api.vxtwitter.com/status/{pid}")
    if not d.get("text"):
        raise ValueError("vxtwitter: empty text")
    return {
        "source": "vxtwitter",
        "id": pid,
        "url": d.get("tweetURL") or f"https://x.com/i/status/{pid}",
        "author_name": d.get("user_name"),
        "author_handle": d.get("user_screen_name"),
        "created_at": d.get("date"),
        "text": d.get("text") or "",
        "likes": d.get("likes"), "reposts": d.get("retweets"),
        "replies": d.get("replies"), "quotes": None,
        "bookmarks": None, "views": None,
        "is_article": bool(d.get("article")),
        "media_urls": d.get("mediaURLs") or [],
    }


def from_oembed(pid):
    url = "https://publish.twitter.com/oembed?url=" + urllib.parse.quote(
        f"https://x.com/i/status/{pid}", safe="")
    d = http_json(url)
    raw = d.get("html") or ""
    text = html.unescape(re.sub(r"<[^>]+>", " ", raw))
    text = re.sub(r"\s+", " ", text).strip()
    if not text:
        raise ValueError("oembed: empty")
    return {
        "source": "oembed", "id": pid,
        "url": d.get("url") or f"https://x.com/i/status/{pid}",
        "author_name": d.get("author_name"), "author_handle": None,
        "created_at": None, "text": text,
        "likes": None, "reposts": None, "replies": None,
        "quotes": None, "bookmarks": None, "views": None,
        "is_article": False,
    }


def read_post(ref):
    pid = parse_id(ref)
    errors = []
    for fn in (from_fxtwitter, from_vxtwitter, from_oembed):
        try:
            return fn(pid)
        except Exception as e:  # explicit failure, try next rung
            errors.append(f"{fn.__name__}: {e}")
    raise RuntimeError("all fallbacks failed: " + " | ".join(errors))


def render(p):
    head = f"### {p.get('author_name') or '?'} (@{p.get('author_handle') or '?'})"
    meta = [f"URL: {p['url']} (source: {p['source']})"]
    if p.get("created_at"):
        meta.append(f"created: {p['created_at']}")
    stats = " ".join(f"{k}={p[k]}" for k in
                     ("likes", "reposts", "replies", "quotes", "bookmarks", "views")
                     if p.get(k) is not None)
    if stats:
        meta.append(stats)
    return head + "\n" + "\n".join(meta) + "\n\n" + (p.get("text") or "")


def main(argv):
    if len(argv) < 3 or argv[1] not in ("tweet", "batch"):
        print(__doc__)
        return 2
    as_json = "--json" in argv
    refs = []
    if argv[1] == "tweet":
        refs = [argv[2]]
    else:
        with open(argv[2], encoding="utf-8") as f:
            refs = [ln.strip() for ln in f if ln.strip() and not ln.startswith("#")]
    out, failed = [], 0
    for ref in refs:
        try:
            out.append(read_post(ref))
        except Exception as e:
            failed += 1
            out.append({"error": str(e), "ref": ref})
    if as_json:
        print(json.dumps(out if argv[1] == "batch" else out[0],
                         ensure_ascii=False, indent=2))
    else:
        for p in out:
            print(render(p) if "error" not in p else f"ERROR {p['ref']}: {p['error']}")
            print("\n---\n")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
