#!/usr/bin/env python3
"""Free What's On guide puller for the VIP app (no keys, no cost).
Finds every "What's On" PDF on the Linktree page, saves each into guides/ and writes guides/whatson.json.
The VIP page then reads those PDFs itself, exactly as the Apps Script version did."""
import json, re, hashlib, urllib.request, datetime, os, sys

LINKTREE = os.environ.get("LINKTREE_URL", "https://linktr.ee/hponsite")
UA = {"User-Agent": "Mozilla/5.0"}
OUT = sys.argv[1] if len(sys.argv) > 1 else "guides"

def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
        return r.read()

def find_guides(html):
    m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', html, re.S)
    if not m:
        raise SystemExit("Linktree page layout changed: no __NEXT_DATA__")
    out, seen = [], set()
    def walk(o):
        if isinstance(o, dict):
            t, u = o.get("title"), o.get("url")
            if isinstance(t, str) and isinstance(u, str) and re.search(r"what'?s on", t, re.I) and u.lower().split("?")[0].endswith(".pdf"):
                if u not in seen:
                    seen.add(u); out.append((t, u))
            for v in o.values(): walk(v)
        elif isinstance(o, list):
            for v in o: walk(v)
    walk(json.loads(m.group(1)))
    return out

def main():
    guides = find_guides(get(LINKTREE).decode("utf8", "ignore"))
    if not guides:
        raise SystemExit("No What's On PDFs found on the Linktree page")
    os.makedirs(OUT, exist_ok=True)
    items = []
    for title, url in guides:
        data = get(url)
        if not data.startswith(b"%PDF"):
            raise SystemExit("Not a PDF: " + url)
        name = hashlib.sha1(url.encode()).hexdigest()[:10] + ".pdf"
        with open(os.path.join(OUT, name), "wb") as f: f.write(data)
        items.append({"title": title, "url": url, "file": name})
    keep = {i["file"] for i in items}
    for f in os.listdir(OUT):
        if f.endswith(".pdf") and f not in keep: os.remove(os.path.join(OUT, f))
    path = os.path.join(OUT, "whatson.json")
    new = {"items": items}
    try:
        if json.load(open(path)).get("items") == items: print("Listing unchanged")
    except Exception: pass
    new["at"] = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
    json.dump(new, open(path, "w"), indent=1)
    print("Wrote", len(items), "guides")

main()
