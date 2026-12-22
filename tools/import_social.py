#!/usr/bin/env python3
"""Import standalone Mastodon/Bluesky posts as new blog entries (two-way crossposting).

Scans each social account for original posts (not replies, not reposts) that don't
already have a matching blog post, and creates a new content/blog/YYYY/MM/DD/ entry
for each. The existing crosspost.py then handles syndicating the new post to the
other network.

Usage:
  python tools/import_social.py              # import from both networks
  python tools/import_social.py --dry-run    # preview what would be imported
  python tools/import_social.py --days 7     # only scan the last 7 days
  python tools/import_social.py bluesky      # only Bluesky
  python tools/import_social.py mastodon     # only Mastodon

Environment:
  BLUESKY_HANDLE, BLUESKY_APP_PASSWORD   required for posting back; ok if absent
                                         (uses public API for reading only)
  MASTODON_INSTANCE, MASTODON_TOKEN      same
"""

import datetime as dt
import hashlib
import io
import json
import os
import pathlib
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import uuid

CONTENT = pathlib.Path("content/blog")
USER_AGENT = "juanvisbal-crosspost/1.0 (+https://juanvisbal.com/blog/)"
# DID for juanvisbal.com on Bluesky (from existing front matter)
BSKY_DID = "did:plc:oe7zju6lj6ggta4rfpqq6mzy"
SITE_URL = os.environ.get("SITE_URL", "https://juanvisbal.com")
DRY_RUN = os.environ.get("DRY_RUN") == "1" or "--dry-run" in sys.argv

# ── Helpers ────────────────────────────────────────────────────────────────


def request(method, url, *, headers=None, data=None, json_body=None, timeout=60,
            text_response=False, follow_redirects=True):
    headers = {"User-Agent": USER_AGENT, **(headers or {})}
    if json_body is not None:
        data = json.dumps(json_body).encode()
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, method=method, headers=headers)
    open_url = urllib.request.urlopen if follow_redirects else urllib.request.build_opener(urllib.request.HTTPRedirectHandler).open
    for attempt in range(1, 4):
        try:
            with open_url(req, timeout=timeout) as r:
                body = r.read()
                if text_response:
                    return r.status, body.decode("utf-8")
                return r.status, json.loads(body) if body else {}
        except urllib.error.HTTPError as e:
            with e:
                body = e.read().decode(errors="replace")[:500]
                raise RuntimeError(f"{method} {url} -> {e.code}: {body}") from None
        except urllib.error.URLError as e:
            if attempt == 3:
                raise
            time.sleep(attempt * 10)


def graphemes(text):
    return sum(1 for ch in text if not (unicodedata.combining(ch) or ch in "\u200d\ufe0f\ufe0e"))


def slugify(text, maxlen=60):
    """Slug from text: lowercase ASCII alphanumeric, hyphens for spaces."""
    s = text.lower().strip()
    s = re.sub(r"[^a-z0-9]+", "-", s)
    s = s.strip("-")[:maxlen].strip("-")
    return s or uuid.uuid4().hex[:8]


def download_image(url, target_dir):
    """Download an image into the post's page bundle and return its filename."""
    # Sanitize filename from URL
    parsed = urllib.parse.urlparse(url)
    name = pathlib.Path(parsed.path).name
    if not name:
        name = uuid.uuid4().hex[:12] + ".jpg"
    if "." not in name:
        name += ".jpg"
    # Limit name length to avoid filesystem issues
    name = re.sub(r"[^a-zA-Z0-9._-]", "", name)[:48]
    target = target_dir / name
    if target.exists():
        return name
    target_dir.mkdir(parents=True, exist_ok=True)
    r = request("GET", url, follow_redirects=True)
    _, raw = r
    target.write_bytes(raw)
    return name


# ── Bluesky importer ───────────────────────────────────────────────────────


def bluesky_posts(days):
    """Yield dicts for standalone Bluesky posts by the blog's author, newest first."""
    since = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=days)
    get = "https://public.api.bsky.app/xrpc/app.bsky.feed.getAuthorFeed"
    cursor = None
    yielded = 0
    max_yield = 100
    while yielded < max_yield:
        params = f"actor={BSKY_DID}&limit=30"
        if cursor:
            params += f"&cursor={urllib.parse.quote(cursor)}"
        _, data = request("GET", f"{get}?{params}")
        items = data.get("feed", [])
        if not items:
            break
        cursor = data.get("cursor")
        for item in items:
            p = item["post"]
            record = p.get("record") or {}
            text = (record.get("text") or "").strip()
            created = record.get("createdAt")
            if not created or not text:
                continue
            # Only standalone posts (not replies)
            if record.get("reply"):
                continue
            # Reposts have a 'reason' like app.bsky.feed.defs#reasonRepost
            if item.get("reason"):
                continue
            # Skip if it points to this site (already cross-posted from blog)
            if "juanvisbal.com/" in text or f"{SITE_URL.lower()}/" in text.lower():
                continue
            created_dt = dt.datetime.fromisoformat(created.replace("Z", "+00:00"))
            if created_dt < since:
                continue
            # Extract any embedded images/video
            images = []
            facets = record.get("facets", [])
            embed = record.get("embed")
            if embed and embed.get("$type") == "app.bsky.embed.images":
                for img in embed.get("images", []):
                    if img.get("image", {}).get("ref", {}).get("$link"):
                        blob_url = f"https://bsky.social/xrpc/com.atproto.sync.getBlob?did={BSKY_DID}&cid={img['image']['ref']['$link']}"
                        images.append((blob_url, img.get("alt", "")))
            # Detect link cards (app.bsky.embed.external)
            link_card = None
            if embed and embed.get("$type") == "app.bsky.embed.external":
                link_card = embed["external"].get("uri")
            rkey = p["uri"].rsplit("/", 1)[1]
            did = BSKY_DID
            yield {
                "network": "bluesky",
                "id": p.get("cid", ""),
                "uri": p["uri"],
                "rkey": rkey,
                "did": did,
                "handle": "juanvisbal.com",
                "link": f"https://bsky.app/profile/{did}/post/{rkey}",
                "date": created_dt,
                "text": text,
                "facets": facets,
                "images": images,
                "link_card": link_card,
            }
            yielded += 1
        if not cursor:
            break
        # Keep going if we haven't reached the since date yet
        if yielded >= max_yield:
            break


# ── Mastodon importer ──────────────────────────────────────────────────────


def mastodon_posts(days):
    """Yield dicts for standalone Mastodon posts by the blog's author."""
    instance = os.environ.get("MASTODON_INSTANCE", "social.lol")
    token = os.environ.get("MASTODON_TOKEN", "")
    base = f"https://{instance}"

    if not token:
        print("  Mastodon: no MASTODON_TOKEN set, using public-only profile API", file=sys.stderr)
        # Fallback: public profile statuses (limited but works without auth)
        acct_url = f"{base}/api/v1/accounts/lookup?acct=juan@{instance}"
        _, me = request("GET", acct_url)
        my_id = me.get("id")
        if not my_id:
            print("  Could not look up Mastodon account ID", file=sys.stderr)
            return
        url = f"{base}/api/v1/accounts/{my_id}/statuses?exclude_replies=true&limit=40"
        _, data = request("GET", url,
                          headers={"Authorization": f"Bearer {token}"} if token else {})
    else:
        _, me = request("GET", f"{base}/api/v1/accounts/verify_credentials",
                        headers={"Authorization": f"Bearer {token}"})
        my_id = me.get("id")
        url = f"{base}/api/v1/accounts/{my_id}/statuses?exclude_replies=true&limit=40"
        _, data = request("GET", url,
                          headers={"Authorization": f"Bearer {token}"})

    since = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=days)
    for s in data:
        # Skip boosts (reblogs)
        if s.get("reblog"):
            continue
        # Skip replies
        if s.get("in_reply_to_id"):
            continue
        # Skip if it links to the site (already cross-posted)
        text = s.get("content", "")
        if "juanvisbal.com/" in text or f"{SITE_URL.lower()}/" in text.lower():
            continue
        created = s.get("created_at")
        if not created:
            continue
        created_dt = dt.datetime.fromisoformat(created.replace("Z", "+00:00"))
        if created_dt < since:
            continue
        # Strip HTML from content
        plain = re.sub(r"<[^>]+>", "", text) if text else ""
        if not plain.strip():
            continue
        # Images
        images = []
        for att in s.get("media_attachments", []):
            url = att.get("url") or att.get("remote_url")
            if url:
                images.append((url, att.get("description", "")))
        yield {
            "network": "mastodon",
            "id": str(s["id"]),
            "uri": s.get("url") or s.get("uri", ""),
            "username": "juan",
            "hostname": instance,
            "link": s.get("url") or s.get("uri", ""),
            "date": created_dt,
            "text": plain.strip(),
            "content_html": text,
            "images": images[:4],
            "link_card": None,
        }


# ── Existing-post detection ────────────────────────────────────────────────


def existing_social_ids():
    """Return two sets: {bluesky_uri}, {mastodon_id} from every blog post's front matter."""
    bsky = set()
    masto = set()
    for path in sorted(CONTENT.glob("[0-9][0-9][0-9][0-9]/**/*.md")):
        raw = path.read_text(encoding="utf-8")
        m = re.match(r"^---\n(.*?)\n---\n", raw, re.S)
        if not m:
            continue
        front = m.group(1)

        # Network blocks (`bluesky:` / `mastodon:` followed by indented keys) hold the
        # original's id; key order varies (import_social writes id before url), so
        # search the whole block rather than the line after the key.
        for block_m in re.finditer(r"^(bluesky|mastodon):[^\n]*\n((?:[ \t]+[^\n]*|[ \t]*)(?:\n(?:[ \t]+[^\n]*|[ \t]*))*)", front, re.M):
            block = block_m.group(2)
            if block_m.group(1) == "bluesky":
                bsky_m = re.search(r"^\s+url:\s*\"(at://[^\"]+)\"", block, re.M)
                if bsky_m:
                    bsky.add(bsky_m.group(1))
            else:
                masto_m = re.search(r"^\s+id:\s*\"(\d+)\"", block, re.M)
                if masto_m:
                    masto.add(masto_m.group(1))

    return bsky, masto


def slug_exists(slug):
    """Check if any blog post already uses this slug in its URL."""
    for path in CONTENT.glob("[0-9][0-9][0-9][0-9]/**/*.md"):
        if slug in path.name or slug == path.parent.name:  # index.md inside a bundle
            return True
    return False


# ── Post creation ──────────────────────────────────────────────────────────


def render_text(text, facets):
    """Convert Bluesky text+facets to Markdown."""
    if not facets:
        return text
    # Sort by byte offset
    bytes_data = text.encode("utf-8")
    sorted_f = sorted(facets, key=lambda f: f["index"]["byteStart"])
    parts = []
    pos = 0
    for f in sorted_f:
        start, end = f["index"]["byteStart"], f["index"]["byteEnd"]
        if start < pos or end > len(bytes_data):
            continue
        # Text before this facet
        parts.append(bytes_data[pos:start].decode("utf-8"))
        label = bytes_data[start:end].decode("utf-8")
        features = f.get("features", [])
        if features:
            ft = features[0]
            t = ft.get("$type", "")
            if t == "app.bsky.richtext.facet#link":
                href = ft.get("uri", "")
                parts.append(f"[{label}]({href})")
            elif t == "app.bsky.richtext.facet#mention":
                did = ft.get("did", "")
                parts.append(f"[{label}](https://bsky.app/profile/{did})")
            elif t == "app.bsky.richtext.facet#tag":
                tag = ft.get("tag", "")
                parts.append(f"[{label}](https://bsky.app/hashtag/{urllib.parse.quote(tag)})")
            else:
                parts.append(label)
        else:
            parts.append(label)
        pos = end
    parts.append(bytes_data[pos:].decode("utf-8"))
    return "".join(parts)


def create_post(post_dict):
    """Create a content/blog/YYYY/MM/DD/<slug>/ page bundle (index.md + images).

    Returns the path of the created file, or None if it was a no-op (duplicate).
    """
    network = post_dict["network"]
    uid = post_dict["id"]
    date = post_dict["date"]
    text = post_dict["text"]

    # Generate a short slug from the text
    base = slugify(text)
    slug = f"from-{network}-{uid[:8]}"
    # If we can make a meaningful slug from the text, prefer that
    if base and len(base) > 3:
        slug = f"from-{network}-{base[:50]}"

    # Check for duplicate slug
    if slug_exists(slug):
        alt = f"from-{network}-{uid[:12]}"
        if slug_exists(alt):
            alt = f"from-{network}-{uid[:16]}"
        slug = alt

    # Build bundle path
    # CONTENT is content/blog itself; the URL path gets the extra /blog prefix.
    rel_dir = f"{date.year}/{date.month:02d}/{date.day:02d}"
    bundle = CONTENT / rel_dir / slug
    target = bundle / "index.md"
    if target.exists():
        print(f"  {target} already exists; skipping")
        return None

    # Convert text to markdown, handling facets
    facets = post_dict.get("facets", [])
    body = render_text(text, facets)

    # Handle images
    images = post_dict.get("images", [])
    for img_url, alt in images:
        name = download_image(img_url, bundle)
        body += f"\n{{{{< img src=\"{name}\"" + (f" alt=\"{alt}\"" if alt else "") + " >}}\n"

    # Handle link cards (Bluesky external embeds without photos)
    link_card = post_dict.get("link_card")
    if link_card and not images:
        body += f"\n{link_card}\n"

    # Build front matter
    handle = post_dict.get("handle", "juanvisbal.com")
    hostname = post_dict.get("hostname", "bsky.social")
    did = post_dict.get("did", BSKY_DID)
    link = post_dict.get("link", "")

    front = f"---\ndate: {date.isoformat()}\nurl: \"/blog/{rel_dir}/{slug}.html\"\n"
    if network == "bluesky":
        front += f"bluesky:\n  id: \"{uid}\"\n  url: \"{post_dict['uri']}\"\n  link: \"{link}\"\n  handle: \"{handle}\"\n  hostname: \"{hostname}\"\n  did: \"{did}\"\n"
    elif network == "mastodon":
        front += f"mastodon:\n  id: \"{uid}\"\n  username: \"{post_dict.get('username', 'juan')}\"\n  hostname: \"{hostname}\"\n"
    front += "---\n\n"

    if DRY_RUN:
        print(f"  would create: {target}")
        print(f"  title: \"{text[:80]}…{" " if len(text) > 80 else ""}\"")
        return None

    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(front + body.strip() + "\n", encoding="utf-8")
    print(f"  created: {target}")
    return target


# ── CLI ────────────────────────────────────────────────────────────────────


def main():
    global DRY_RUN
    days = 30  # default: look back 30 days

    sources = []
    for arg in sys.argv[1:]:
        if arg == "--dry-run":
            DRY_RUN = True
        elif arg == "--days" and len(sys.argv) > sys.argv.index(arg) + 1:
            try:
                days = int(sys.argv[sys.argv.index(arg) + 1])
            except ValueError:
                pass
        elif arg in ("bluesky", "mastodon"):
            sources.append(arg)

    print(f"Scanning up to {days} days back for new posts to import...")

    # Existing IDs for dedup
    existing_bsky, existing_masto = existing_social_ids()
    print(f"  already imported: {len(existing_bsky)} Bluesky, {len(existing_masto)} Mastodon posts")

    created = 0
    skipped = 0

    for source in (sources or ["bluesky", "mastodon"]):
        if source == "bluesky":
            print(f"\n=== Bluesky ({BSKY_DID}) ===")
            try:
                for post in bluesky_posts(days):
                    post_uri = post["uri"]
                    if post_uri in existing_bsky:
                        skipped += 1
                        continue
                    p = create_post(post)
                    if p:
                        created += 1
                    else:
                        skipped += 1
            except Exception as e:
                print(f"  Bluesky failed: {e}", file=sys.stderr)

        elif source == "mastodon":
            instance = os.environ.get("MASTODON_INSTANCE", "social.lol")
            print(f"\n=== Mastodon (@juan@{instance}) ===")
            try:
                for post in mastodon_posts(days):
                    post_id = post["id"]
                    if post_id in existing_masto:
                        skipped += 1
                        continue
                    p = create_post(post)
                    if p:
                        created += 1
                    else:
                        skipped += 1
            except Exception as e:
                print(f"  Mastodon failed: {e}", file=sys.stderr)

    print(f"\nDone: {created} posts created, {skipped} already imported or filtered out.")
    return 0 if created > 0 or skipped > 0 else 1


if __name__ == "__main__":
    sys.exit(main())
