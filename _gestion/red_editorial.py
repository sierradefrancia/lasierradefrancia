"""Editorial link graph for rendered Atlas pages (informative, no mutations)."""

from collections import Counter, deque
from html.parser import HTMLParser
import re
from urllib.parse import unquote, urljoin, urlsplit

ORIGIN = "https://lasierradefrancia.es"
# Exclude general map and institutional/legal pages from the editorial graph.
EXCLUDE = {
    "/sitemap/", "/aviso-legal/", "/politica-de-privacidad/",
    "/politica-de-cookies/", "/ai-canon/", "/nosotros/",
    "/valor-global/", "/entidades/",
}


class Anchors(HTMLParser):
    def __init__(self):
        super().__init__()
        self.hrefs = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            href = dict(attrs).get("href")
            if href:
                self.hrefs.append(href)


def main_links(html, source_url):
    """Extract main-content anchors, excluding Just the Docs generated child list."""
    match = re.search(r'<main(?:\s[^>]*)?>(.*?)</main>', html, re.S | re.I)
    if not match:
        return None
    content = match.group(1).split('<h2 class="text-delta">Table of contents</h2>')[0]
    parser = Anchors()
    parser.feed(content)
    targets = set()
    for href in parser.hrefs:
        try:
            target = urlsplit(urljoin(source_url, href))
        except ValueError:
            continue
        if target.scheme not in ("http", "https") or target.netloc != urlsplit(ORIGIN).netloc:
            continue
        path = unquote(target.path or "/")
        if path.endswith("/index.html"):
            path = path[:-10]
        targets.add(path)
    return targets


def summarize(main_outgoing, sitemap_urls):
    """Count unique directed document links and shortest editorial click depth."""
    scope = {unquote(urlsplit(url).path) for url in sitemap_urls} - EXCLUDE
    graph = {}
    incoming = {p: set() for p in scope}
    for path in sorted(scope):
        destinations = set()
        for target in main_outgoing.get(path, set()):
            if target not in scope and target + "/" in scope:
                target += "/"
            if target in scope and target != path:
                destinations.add(target)
                incoming[target].add(path)
        graph[path] = sorted(destinations)
    depth = {"/": 0} if "/" in scope else {}
    queue = deque(depth)
    while queue:
        path = queue.popleft()
        for target in graph.get(path, []):
            if target not in depth:
                depth[target] = depth[path] + 1
                queue.append(target)
    section = lambda p: p.strip("/").split("/")[0] or "/"
    sections = {}
    for p in sorted(scope):
        entry = sections.setdefault(section(p), {
            "pages": 0, "single_incoming": 0, "zero_incoming": 0, "unreachable": 0
        })
        entry["pages"] += 1
        entry["single_incoming"] += len(incoming[p]) == 1
        entry["zero_incoming"] += not incoming[p] and p != "/"
        entry["unreachable"] += p not in depth
    return {
        "scope_pages": len(scope),
        "pages_with_main": len(main_outgoing),
        "missing_main_in_scope": sorted(scope - main_outgoing.keys()),
        "edges": sum(map(len, graph.values())),
        "cross_section_edges": sum(section(p) != section(t) for p, ds in graph.items() for t in ds),
        "zero_incoming": sorted(p for p in scope if p != "/" and not incoming[p]),
        "single_incoming": sorted(p for p in scope if len(incoming[p]) == 1),
        "unreachable": sorted(scope - depth.keys()),
        "depth_histogram": dict(sorted(Counter(depth.values()).items())),
        "sections": sections,
        "pages": {p: {"incoming": sorted(incoming[p]), "outgoing": graph[p], "depth": depth.get(p)} for p in sorted(scope)},
    }
