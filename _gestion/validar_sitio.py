"""Read-only audit of Jekyll output; report findings without changing content."""
import json
import re
import sys
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit, urljoin, unquote
import xml.etree.ElementTree as ET
from red_editorial import main_links, summarize as summarize_editorial
from red_metadatos import summarize as summarize_metadata
from red_redirecciones import Evidence, audit as audit_redirects, registry_from_rows
import yaml

root = Path(sys.argv[1] if len(sys.argv) > 1 else "_site")
origin = "https://lasierradefrancia.es"
issues = []
titles = {}
descriptions = {}
canonicals = {}
inventory = []
incoming = {}
main_outgoing = {}
sitemap_urls = set()
image_references = {}
noindex_urls = set()
rendered_entities = {}
html_anchors = {}
fragment_links = set()
redirect_observations = {}
redirect_sources = {}
sitemap_verified = False
llms_verified = False
map_verified = False
search_verified = False
try:
    redirect_registry = registry_from_rows(yaml.safe_load(Path("_data/redirecciones.yml").read_text(encoding="utf-8")), origin)
except (OSError, ValueError, yaml.YAMLError) as exc:
    redirect_registry = {}
    issues.append(f"Redirect registry invalid/unreadable: {exc}")
for alias in redirect_registry:
    source_path = Path(urlsplit(alias).path.lstrip("/")) / "index.md"
    try:
        raw = source_path.read_text(encoding="utf-8")
        if not raw.startswith("---\n"):
            raise ValueError("front matter missing")
        redirect_sources[alias] = yaml.safe_load(raw.split("---", 2)[1])
    except (OSError, ValueError, IndexError, yaml.YAMLError):
        redirect_sources[alias] = None
class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.canonicals = []
        self.links = []
        self.anchors = set()
        self.scripts = []
        self.capture = False
        self.buf = ""
        self.title = ""
        self.in_title = False
        self.description = ""
        self.robots = ""
        self.lang = ""
        self.images = []
        self.h1_count = 0
        self.viewport = False
        self.refreshes = []
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if a.get('id'):
            self.anchors.add(a['id'])
        if tag == 'a' and a.get('name'):
            self.anchors.add(a['name'])
        if tag == "img":
            self.images.append(a)
        if tag == "h1":
            self.h1_count += 1
        if tag == "meta" and (a.get("http-equiv") or "").strip().lower() == "refresh":
            self.refreshes.append(a.get("content") or "")
        if tag == "meta" and a.get("name", "").lower() == "viewport":
            self.viewport = True
        if tag == "title" and not getattr(self, "title_seen", False):
            self.in_title = True
            self.title_seen = True
        if tag == "html":
            self.lang = a.get("lang", "")
        if tag == "meta" and a.get("name", "").lower() == "description":
            self.description = a.get("content", "")
        if tag == "meta" and a.get("name", "").lower() == "robots":
            self.robots = a.get("content", "")
        if tag == "link" and a.get("rel") == "canonical":
            self.canonicals.append(a.get("href"))
        if tag == "a" and a.get("href"):
            self.links.append(a["href"])
        if tag == "script" and a.get("type") == "application/ld+json":
            self.capture = True
            self.buf = ""
    def handle_data(self, data):
        if self.in_title:
            self.title += data
        if self.capture:
            self.buf += data
    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False
        if tag == "script" and self.capture:
            self.scripts.append(self.buf)
            self.capture = False

def exists(url):
    u = urlsplit(url)
    if u.netloc and u.netloc != urlsplit(origin).netloc:
        return True
    if u.scheme not in ("", "https", "http"):
        return True
    p = root / unquote(u.path).lstrip("/")
    return p.is_file() or (p / "index.html").is_file()

pages = sorted(root.rglob("*.html"))
for f in pages:
    rel = f.relative_to(root).as_posix()
    url = origin + "/" + (rel[:-10] if rel.endswith("index.html") else rel)
    p = Page()
    raw_html = f.read_text(encoding="utf-8")
    p.feed(raw_html)
    if url in redirect_registry or p.refreshes:
        redirect_observations[url] = Evidence(raw_html)
    editorial_links = main_links(raw_html, url)
    if editorial_links is not None:
        main_outgoing[unquote(urlsplit(url).path)] = editorial_links
    html_anchors[rel] = p.anchors
    if rel != "404.html" and len(p.canonicals) != 1:
        issues.append(f"{rel}: canonical count {len(p.canonicals)}")
    inventory.append({"url": url, "title": p.title.strip(), "description": p.description, "canonical": p.canonicals, "robots": p.robots, "lang": p.lang})
    inventory[-1].update({"html_bytes": f.stat().st_size, "images": len(p.images), "h1_count": p.h1_count, "viewport": p.viewport})
    # Los aliases declarados tienen su propio contrato exhaustivo. Un
    # refresh no registrado conserva TODAS las comprobaciones normales.
    if rel != "404.html" and url not in redirect_registry:
        if not p.viewport:
            issues.append(f"{rel}: missing mobile viewport")
        if p.h1_count != 1:
            issues.append(f"{rel}: review H1 count {p.h1_count}")
        for image in p.images:
            if image.get("src"):
                image_url = urlsplit(urljoin(url, image["src"]))
                if image_url.netloc == urlsplit(origin).netloc:
                    image_references.setdefault(unquote(image_url.path).lstrip("/"), set()).add(url)
            if "alt" not in image:
                issues.append(f"{rel}: image without alt attribute: {image.get('src', '')}")
            if image.get("src") and not exists(urljoin(url, image["src"])):
                issues.append(f"{rel}: missing image: {image['src']}")
        for label, value, registry in (("title", p.title.strip(), titles), ("description", p.description.strip(), descriptions)):
            if not value:
                issues.append(f"{rel}: missing {label}")
            else:
                registry.setdefault(value, []).append(rel)
        if not p.lang.lower().startswith("es"):
            issues.append(f"{rel}: unexpected language {p.lang}")
        for canonical in p.canonicals:
            canonicals.setdefault(canonical, []).append(rel)
            if canonical != url:
                issues.append(f"{rel}: canonical differs from generated URL: {canonical}")
    for s in p.scripts:
        try:
            data = json.loads(s)
            if isinstance(data, dict) and str(data.get("@id", "")).endswith("#entity"):
                rendered_entities.setdefault(data["@id"], []).append((url, data))
            if isinstance(data, dict) and data.get("@type") == "BreadcrumbList":
                items = data.get("itemListElement", [])
                targets = [i.get("item") for i in items]
                if len(items) < 2 or [i.get("position") for i in items] != list(range(1, len(items)+1)) or len(set(targets)) != len(targets) or targets[-1] != url or targets[0] != origin + "/" or any(not t or not exists(t) for t in targets):
                    issues.append(f"{rel}: invalid breadcrumb chain")
                inventory[-1]["breadcrumb"] = targets
        except ValueError as e:
            issues.append(f"{rel}: invalid JSON-LD: {e}")
    # Compare rendered breadcrumbs with actual visible HTML anchor destinations.
    chain = inventory[-1].get("breadcrumb", [])
    if len(chain) > 2:
        parent = chain[-2]
        destinations = {urljoin(url, href).split("#", 1)[0].split("?", 1)[0].rstrip("/") for href in p.links}
        inventory[-1]["breadcrumb_parent_link"] = parent.rstrip("/") in destinations
    if "noindex" in p.robots.lower():
        noindex_urls.add(url)
    for href in set(p.links):
        target = urlsplit(urljoin(url, href))
        if target.netloc == urlsplit(origin).netloc:
            path = target.path or "/"
            if path.endswith("/index.html"):
                path = path[:-10]
            elif not path.endswith("/") and (root / unquote(path).lstrip("/") / "index.html").is_file():
                path += "/"
            normalized = origin + path
            if normalized != url:
                incoming.setdefault(normalized, set()).add(url)
        if target.netloc == urlsplit(origin).netloc and target.scheme in ("http", "https") and target.fragment and not target.fragment.startswith(":~:"):
            dest = root / unquote(target.path).lstrip("/")
            if dest.is_dir():
                dest = dest / "index.html"
            if dest.is_file() and dest.suffix.lower() == ".html":
                fragment_links.add((rel, dest.relative_to(root).as_posix(), unquote(target.fragment.split(":~:", 1)[0])))
        if not exists(urljoin(url, href)):
            issues.append(f"{rel}: missing internal link {href}")
missing_fragments = []
for source, dest, fragment in sorted(fragment_links):
    if fragment and fragment not in html_anchors.get(dest, set()):
        missing_fragments.append({"source": source, "target": dest, "fragment": fragment})
        issues.append(f"{source}: missing HTML fragment {dest}#{fragment}")
print(f"FRAGMENT checks: {len(fragment_links)}; missing: {len(missing_fragments)}")
for label, registry in (("title", titles), ("description", descriptions), ("canonical", canonicals)):
    for value, paths in registry.items():
        if len(paths) > 1:
            issues.append(f"Duplicate {label}: {value}: {', '.join(paths)}")
for name in ("sitemap.xml", "robots.txt", "llms.txt"):
    if not (root / name).is_file():
        issues.append(f"Missing {name}")
if (root / "sitemap.xml").is_file():
    try:
        tree = ET.parse(root / "sitemap.xml")
        sitemap_verified = True
        for entry in tree.findall(".//{*}url"):
            loc = entry.find("{*}loc")
            if loc is None:
                issues.append("Sitemap entry without loc")
                continue
            if loc.text:
                if loc.text in sitemap_urls:
                    issues.append(f"Duplicate sitemap URL: {loc.text}")
                sitemap_urls.add(loc.text)
            if entry.find("{*}lastmod") is None and loc.text != origin + "/sitemap/":
                issues.append(f"Sitemap lastmod absent: {loc.text}")
            if not loc.text or not exists(loc.text):
                issues.append(f"Sitemap target missing: {loc.text}")
    except ET.ParseError as e:
        issues.append(f"Invalid sitemap: {e}")
if (root / "llms.txt").is_file():
    t = (root / "llms.txt").read_text(encoding="utf-8")
    llms_verified = bool(t.strip()) and not ("{%" in t or "{{" in t or t.startswith("---"))
    if not llms_verified:
        issues.append("llms.txt contains unrendered template")
    llms_targets = re.findall(r"\]\((https://lasierradefrancia\.es/[^)\s]*)\)", t)
    for target in sorted(set(llms_targets)):
        if not exists(target):
            issues.append(f"llms.txt missing target: {target}")
        if target in noindex_urls:
            issues.append(f"llms.txt noindex target: {target}")
    llms_set = set(llms_targets)
    sitemap_only = sorted(sitemap_urls - llms_set)
    llms_only = sorted(llms_set - sitemap_urls)
    print(f"LLMS unique local targets: {len(llms_set)}")
    for target in sitemap_only:
        print(f"SITEMAP_ONLY {target}")
    for target in llms_only:
        print(f"LLMS_ONLY {target}")
    print(f"INDEX comparison: sitemap-only {len(sitemap_only)}; llms-only {len(llms_only)}")
    if origin + "/ai-canon/" not in t:
        issues.append("llms.txt missing Canon link")
for entry in inventory:
    url = entry["url"]
    entry["incoming_pages"] = len(incoming.get(url, set()))
    entry["in_sitemap"] = url in sitemap_urls
    if url.endswith("/404.html"):
        continue
    if url in noindex_urls and url in sitemap_urls:
        issues.append(f"Noindex URL in sitemap: {url}")
    if url in sitemap_urls and url != origin + "/" and not incoming.get(url):
        issues.append(f"Sitemap URL without detected incoming links: {url}")
# Registry-to-rendered coverage, with actual YAML parsing.
registry = yaml.safe_load(Path("_data/entidades.yml").read_text(encoding="utf-8"))
registered_ids = set()
matched = 0
for entity in registry:
    identifier = entity["id"]
    target = origin + entity["url"]
    key = target + "#entity"
    if identifier in registered_ids:
        issues.append(f"Duplicate registry identifier: {identifier}")
    registered_ids.add(identifier)
    records = rendered_entities.get(key, [])
    if len(records) != 1:
        issues.append(f"Entity coverage {identifier}: {len(records)} rendered records")
        continue
    page_url, data = records[0]
    expected = {"identifier": identifier, "@type": entity["type"], "name": entity["name"], "url": target}
    if page_url != target or any(data.get(k) != v for k, v in expected.items()):
        issues.append(f"Entity mismatch: {identifier}")
        continue
    parent = entity.get("parent_url")
    if parent and data.get("containedInPlace", {}).get("@id") != origin + parent + "#entity":
        issues.append(f"Entity parent mismatch: {identifier}")
        continue
    matched += 1
print(f"ENTITY registry: {len(registry)}; matched: {matched}; rendered IDs: {len(rendered_entities)}")
if not pages:
    issues.append("No generated HTML pages")
resources = []
for f in sorted(root.rglob("*")):
    if f.is_file() and f.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp", ".avif", ".gif", ".svg", ".css", ".js", ".woff", ".woff2"}:
        size = f.stat().st_size
        resources.append({"path": f.relative_to(root).as_posix(), "bytes": size})
        if f.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp", ".avif", ".gif"} and size > 500000:
            path = f.relative_to(root).as_posix()
            refs = sorted(image_references.get(path, set()))
            resources[-1]["html_image_references"] = refs
            issues.append(f"Review image over 500 KB: {path} ({size} bytes; img references: {len(refs)})")
            for ref in refs:
                print(f"LARGE_IMAGE_REFERENCE {path} {ref}")
parent_checks = [entry for entry in inventory if "breadcrumb_parent_link" in entry]
missing_parent_links = [entry["url"] for entry in parent_checks if not entry["breadcrumb_parent_link"]]
print(f"BREADCRUMB parent anchor checks: {len(parent_checks)}; missing: {len(missing_parent_links)}")
for target in missing_parent_links:
    print(f"BREADCRUMB_PARENT_REVIEW {target}")
# Structural editorial contract: source declarations versus rendered output.
structural = {}
for section in ("parque-natural", "flora-fauna", "geografia"):
    for source in Path(section).rglob("*.md"):
        raw = source.read_text(encoding="utf-8")
        if not raw.startswith("---\n"):
            continue
        meta = yaml.safe_load(raw.split("---", 2)[1]) or {}
        if meta.get("editorial_status") != "structural":
            continue
        route = meta.get("permalink") or "/" + source.parent.as_posix() + "/"
        target = origin + route
        if target in structural:
            issues.append(f"Structural duplicate permalink: {target}")
        structural[target] = source.as_posix()
        for field, expected in (("sitemap", False), ("search_exclude", True), ("nav_exclude", True)):
            if meta.get(field) is not expected:
                issues.append(f"Structural flag mismatch {source}: {field}")
rendered_by_url = {entry["url"]: entry for entry in inventory}
llms_text = (root / "llms.txt").read_text(encoding="utf-8") if (root / "llms.txt").is_file() else ""
llms_index = set(re.findall(r"\]\((https://lasierradefrancia\.es/[^)\s]*)\)", llms_text))
html_map = Page()
if (root / "sitemap/index.html").is_file():
    html_map.feed((root / "sitemap/index.html").read_text(encoding="utf-8"))
    map_verified = bool(html_map.links)
map_targets = {urljoin(origin + "/sitemap/", href).split("#", 1)[0] for href in html_map.links}
search_path = root / "assets/js/search-data.json"
search_targets = set()
if search_path.is_file():
    try:
        search_data = json.loads(search_path.read_text(encoding="utf-8"))
        if not isinstance(search_data, (dict, list)) or not search_data:
            raise ValueError("invalid search index")
        records = search_data.values() if isinstance(search_data, dict) else search_data
        for record in records:
            if not isinstance(record, dict) or not isinstance(record.get("url"), str) or not record["url"].strip():
                raise ValueError("invalid search record")
            search_targets.add(urljoin(origin, record["url"]).split("#", 1)[0])
        search_verified = True
    except (ValueError, TypeError):
        issues.append("Structural search index unreadable")
elif structural:
    issues.append("Structural search index not located")
structural_failures = 0
for target, source in structural.items():
    failures = []
    if target not in rendered_by_url:
        failures.append("missing rendered page")
    elif target not in noindex_urls:
        failures.append("missing rendered noindex")
    for label, targets in (("sitemap", sitemap_urls), ("llms", llms_index), ("HTML map", map_targets), ("search", search_targets)):
        if target in targets:
            failures.append("exposed in " + label)
    if failures:
        structural_failures += 1
        issues.append(f"Structural exposure {source}: {', '.join(failures)}")
print(f"STRUCTURAL contract: {len(structural)} pages; rendered/exclusion failures: {structural_failures}; search index present: {search_path.is_file()}")

# El sitemap HTML no es todo el menú: validar también las ramas diferidas.
lazy_nav_targets = None
lazy_nav_path = root / "assets/js/atlas-nav.json"
if lazy_nav_path.is_file():
    try:
        lazy_nav = json.loads(lazy_nav_path.read_text(encoding="utf-8"))
        if not isinstance(lazy_nav, dict) or not lazy_nav or not all(
            isinstance(path, str) and isinstance(markup, str) for path, markup in lazy_nav.items()
        ):
            raise ValueError("invalid lazy navigation")
        lazy_nav_targets = {urljoin(origin, path) for path in lazy_nav}
        for markup in lazy_nav.values():
            nav = Page()
            nav.feed(markup)
            lazy_nav_targets.update(urljoin(origin, href) for href in nav.links)
    except (OSError, ValueError, TypeError):
        lazy_nav_targets = None
redirect_review, redirect_issues = audit_redirects(
    redirect_registry, redirect_observations, rendered_by_url, redirect_sources, incoming,
    {"sitemap": sitemap_urls if sitemap_verified else None,
     "llms": llms_index if llms_verified else None,
     "HTML map": map_targets if map_verified else None,
     "search": search_targets if search_verified else None,
     "lazy navigation": lazy_nav_targets}, origin
)
issues.extend(redirect_issues)
print(f"REDIRECT contract: {redirect_review['registered']} registered; {redirect_review['verified']} verified; {len(redirect_review['unregistered'])} unregistered")
for entry in redirect_review["aliases"]:
    print(f"REDIRECT {'PASS' if entry['verified'] else 'FAIL'} {entry['source']} -> {entry['target']}; incoming: {len(entry['incoming_pages'])}")

editorial_graph = summarize_editorial(main_outgoing, sitemap_urls)
print(f"EDITORIAL graph: {editorial_graph['scope_pages']} pages; {editorial_graph['edges']} links; {editorial_graph['cross_section_edges']} transversal")
print(f"EDITORIAL reachability: {len(editorial_graph['zero_incoming'])} zero incoming; {len(editorial_graph['single_incoming'])} single incoming; {len(editorial_graph['unreachable'])} unreachable; {len(editorial_graph['missing_main_in_scope'])} without main")
print(f"EDITORIAL click depth: {editorial_graph['depth_histogram']}")
metadata_review = summarize_metadata(inventory)
print(f"METADATA scope: {metadata_review['scope_pages']} pages; {len(metadata_review['missing_titles'])} missing titles; {len(metadata_review['missing_descriptions'])} missing descriptions")
print(f"METADATA exact duplicates: {len(metadata_review['duplicate_titles'])} title groups; {len(metadata_review['duplicate_descriptions'])} description groups")
print(f"METADATA review: {len(metadata_review['similar_description_pairs'])} similar description pairs; {len(metadata_review['similar_description_pages'])} pages; {len(metadata_review['short_descriptions'])} short; {len(metadata_review['long_descriptions'])} long")
if metadata_review["home"]:
    print(f"METADATA home: {metadata_review['home']['title_length']} title characters; {metadata_review['home']['description_length']} description characters")
print(f"SITEMAP unique URLs: {len(sitemap_urls)}")
print(f"HTML pages: {len(pages)}; findings: {len(set(issues))}")
for issue in sorted(set(issues)):
    print(issue)
Path("seo-audit.json").write_text(json.dumps({"pages": inventory, "resources": resources, "entity_coverage": {"registered": len(registry), "matched": matched}, "fragment_checks": {"checked": len(fragment_links), "missing": missing_fragments}, "editorial_graph": editorial_graph, "metadata_review": metadata_review, "redirect_review": redirect_review, "findings": sorted(set(issues))}, ensure_ascii=False, indent=2), encoding="utf-8")
sys.exit(bool(issues))

