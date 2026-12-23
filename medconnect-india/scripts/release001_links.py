"""Check packaged HTML asset references and public internal links offline."""

import json
from html.parser import HTMLParser
from pathlib import Path
import re
import sys
from urllib.parse import parse_qs, urlsplit
from zipfile import ZipFile


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = set()

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        for field in ("src", "href", "poster"):
            raw = attributes.get(field) or ""
            if raw.startswith("/") and not raw.startswith("//"):
                ref = urlsplit(raw)
                if ref.path == "/_next/image":
                    # Verify the actual packaged file behind the runtime image optimizer.
                    (source,) = parse_qs(ref.query)["url"]
                    if not source.startswith("/") or source.startswith("//"):
                        raise ValueError("Unreviewed external image")
                    ref = urlsplit(source)
                path = ref.path.rstrip("/") or "/"
                self.links.add((tag, path))


def check(archive, next_app):
    with ZipFile(archive) as z:
        files = set(z.namelist())
        if next_app:
            routes = json.loads(z.read(".next/routes-manifest.json"))
            rules = [
                re.compile(r["regex"])
                for kind in ("staticRoutes", "dynamicRoutes")
                for r in routes[kind]
            ]
            pages = [
                n
                for n in files
                if n.startswith(".next/server/app/") and n.endswith(".html")
            ]
        else:
            pages = ["index.html"]
            rules = [
                re.compile(r"/(?:login|register|(?:admin|patient|doctor|lab)(?:/.*)?)?")
            ]
        if not pages:
            raise ValueError("No packaged HTML")
        parser = Page()
        for page in pages:
            parser.feed(z.read(page).decode("utf-8"))
            parser.close()
            parser.reset()
        missing = []
        for tag, path in sorted(parser.links):
            if next_app and path.startswith("/_next/"):
                path = "/.next/" + path[len("/_next/") :]
            if path[1:] in files or (next_app and "public" + path in files):
                continue
            if any(rule.fullmatch(path) for rule in rules):
                continue
            missing.append((tag, path))
        print(
            archive.name,
            len(pages),
            "HTML pages,",
            len(parser.links),
            "distinct root-relative references,",
            len(missing),
            "unmatched",
        )
        for item in missing[:20]:
            print(*item)
        return not missing


if __name__ == "__main__":
    root = Path(sys.argv[1])
    results = [
        check(root / f"AAROGEN-{name}-0.1.0-TEST-ONLY.zip", name == "Next")
        for name in ("Next", "Vite")
    ]
    raise SystemExit(0 if all(results) else 1)
