"""Optimización conservadora del menú Just the Docs tras la compilación.

El árbol original sigue disponible: un archivo JSON contiene las listas
inmediatas de cada rama. Cada HTML contiene raíces y contexto actual, y
el mapa del sitio permanece estático. No se toca el contenido de main.
Si cambia el formato del tema, no se escribe ningún HTML.
"""
from __future__ import annotations

import argparse
import html
import json
import re
from dataclasses import dataclass, field
from html.parser import HTMLParser
from pathlib import Path
from statistics import median

NAV = re.compile(r'<nav\b[^>]*\bid="site-nav"[^>]*>.*?</nav>', re.S)
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input",
        "link", "meta", "param", "source", "track", "wbr"}


@dataclass
class Node:
    tag: str
    attrs: dict
    start: int
    open_end: int
    close_start: int = 0
    end: int = 0
    children: list = field(default_factory=list)

    def direct(self, tag):
        return [child for child in self.children if child.tag == tag]


class Tree(HTMLParser):
    def __init__(self, source):
        super().__init__(convert_charrefs=False)
        self.source = source
        self.lines = [0]
        self.lines.extend(m.end() for m in re.finditer("\n", source))
        self.top = []
        self.stack = []
        self.feed(source)
        self.close()
        if self.stack or len(self.top) != 1 or self.top[0].tag != "nav":
            raise ValueError("Estructura de navegación inesperada")

    def position(self):
        line, col = self.getpos()
        return self.lines[line - 1] + col

    def add(self, tag, attrs, closed):
        start = self.position()
        end = start + len(self.get_starttag_text())
        node = Node(tag, dict(attrs), start, end)
        (self.stack[-1].children if self.stack else self.top).append(node)
        if closed or tag in VOID:
            node.close_start = node.end = end
        else:
            self.stack.append(node)

    def handle_starttag(self, tag, attrs):
        self.add(tag, attrs, False)

    def handle_startendtag(self, tag, attrs):
        self.add(tag, attrs, True)

    def handle_endtag(self, tag):
        if not self.stack or self.stack[-1].tag != tag:
            raise ValueError("Etiquetas de navegación no equilibradas: " + tag)
        node = self.stack.pop()
        node.close_start = self.position()
        node.end = self.source.index(">", node.close_start) + 1


def one(nodes, tag):
    matching = nodes.direct(tag)
    if len(matching) != 1:
        raise ValueError(f"Se esperaba exactamente un elemento {tag}")
    return matching[0]


class Menu:
    def __init__(self, source):
        self.source = source
        self.root = Tree(source).top[0]
        self.list = one(self.root, "ul")
        self.items = {}
        self.parents = {}
        self.branches = {}
        self.base = ""
        self.walk(self.list, None)
        first = one(self.list.direct("li")[0], "a").attrs["href"]
        if not first.startswith("/") or not first.endswith("/"):
            raise ValueError("URL raíz de menú inesperada")
        self.base = first.rstrip("/")
        if len(self.items) < 2:
            raise ValueError("Menú sin jerarquía")
        self.sitemap = self.base + "/sitemap/"
        if self.sitemap in self.items:
            raise ValueError("El mapa ya está incluido en el menú")
        self.json = {href: self.render_list(node, set(), None)
                     for href, node in self.branches.items()}

    def walk(self, ul, parent):
        if any(c.tag != "li" for c in ul.children):
            raise ValueError("Lista de navegación inesperada")
        for li in ul.direct("li"):
            anchor = one(li, "a")
            href = anchor.attrs.get("href")
            if not href or not href.startswith("/") or href in self.items:
                raise ValueError("URL ausente, externa o duplicada en menú")
            self.items[href] = li
            self.parents[href] = parent
            child = li.direct("ul")
            if len(child) > 1:
                raise ValueError("Rama con varias listas")
            if child:
                one(li, "button")
                self.branches[href] = child[0]
                self.walk(child[0], href)
            elif li.direct("button"):
                raise ValueError("Botón sin rama")

    def render_list(self, ul, expanded, current, top=False):
        result = [self.source[ul.start:ul.open_end]]
        for li in ul.direct("li"):
            href = one(li, "a").attrs["href"]
            raw = self.source[li.start:li.end]
            changes = []
            children = li.direct("ul")
            if children:
                sub = children[0]
                btn = one(li, "button")
                if href in expanded:
                    changes.append((sub.start, sub.end, self.render_list(sub, expanded, current)))
                    opening = self.source[btn.start:btn.open_end]
                    if 'aria-expanded="false"' not in opening:
                        raise ValueError("Estado inicial de botón inesperado")
                    changes.append((btn.start, btn.open_end, opening.replace('aria-expanded="false"', 'aria-expanded="true"')))
                else:
                    changes.append((sub.start, sub.end, ""))
                    changes.append((btn.start + len("<button"), btn.start + len("<button"),
                                    ' data-atlas-branch="' + html.escape(href, quote=True) + '"'))
            if href in expanded:
                opening = self.source[li.start:li.open_end]
                if 'class="nav-list-item"' not in opening:
                    raise ValueError("Clase de elemento de menú inesperada")
                changes.append((li.start, li.open_end, opening.replace('class="nav-list-item"', 'class="nav-list-item active"')))
            if href == current:
                a = one(li, "a")
                opening = self.source[a.start:a.open_end]
                changes.append((a.start, a.open_end, opening.replace('class="nav-list-link"', 'class="nav-list-link active" aria-current="page"')))
            for start, end, value in sorted(changes, reverse=True):
                raw = raw[:start-li.start] + value + raw[end-li.start:]
            result.append(raw)
        if top:
            current_attr = ' aria-current="page"' if current == self.sitemap else ""
            result.append('<li class="nav-list-item"><a href="' + html.escape(self.sitemap, quote=True)
                          + '" class="nav-list-link"' + current_attr + '>Mapa del sitio</a></li>')
        result.append(self.source[ul.close_start:ul.end])
        return "".join(result)

    def render(self, path):
        current = path if path in self.items or path == self.sitemap else None
        context = path
        if context not in self.items:
            prefixes = [href for href in self.items if href.endswith("/") and path.startswith(href)]
            context = max(prefixes, key=len, default=None)
        expanded = set()
        while context is not None:
            expanded.add(context)
            context = self.parents[context]
        return (self.source[:self.list.start] +
                self.render_list(self.list, expanded, current, top=True) +
                '<p id="atlas-nav-status" role="status" class="fs-3 px-3" hidden></p>' +
                self.source[self.list.end:]) 


def page_url(path, base):
    rel = path.as_posix()
    if rel == "index.html":
        return base + "/"
    if rel.endswith("/index.html"):
        return base + "/" + rel[:-len("index.html")]
    return base + "/" + rel


def optimize(site, script):
    # Preflight: el tema actual genera exactamente el mismo árbol en todas
    # las páginas. No se asume que esta propiedad siga siendo cierta.
    pages = []
    first = None
    for path in sorted(site.rglob("*.html")):
        source = path.read_text(encoding="utf-8")
        matches = list(NAV.finditer(source))
        if not matches:
            continue  # redirecciones HTML mínimas
        if len(matches) != 1 or source.count("</head>") != 1:
            raise ValueError(f"Formato inesperado: {path}")
        original = matches[0].group()
        if first is None:
            first = original
        elif first != original:
            raise ValueError(f"El árbol de navegación no es común: {path}")
        pages.append(path)
    if first is None:
        raise ValueError("No hay menús para optimizar")
    menu = Menu(first)
    sitemap_path = site / "sitemap/index.html"
    if not sitemap_path.is_file():
        raise ValueError("Falta mapa estático")
    # Protege todos los destinos del menú, incluido el acceso sin JavaScript.
    sitemap_source = sitemap_path.read_text(encoding="utf-8")
    main = re.search(r"<main\b[^>]*>.*?</main>", sitemap_source, re.S)
    if not main:
        raise ValueError("Mapa estático sin contenido principal")
    missing = [href for href in menu.items if href != menu.base + "/" and
               ('href="' + html.escape(href, quote=True) + '"') not in main.group()]
    if missing:
        raise ValueError("Destinos del menú ausentes del mapa: " + ", ".join(missing[:10]))
    # Las representaciones de contexto se preparan antes de escribir.
    plans = []
    before = []
    after = []
    counts = []
    loader = menu.base + "/assets/js/atlas-nav.js"
    head_add = ('<script src="' + html.escape(loader, quote=True) + '" defer></script>\n'
                '<noscript><style>#site-nav{display:block!important}#site-nav .nav-list-expander{display:none!important}</style></noscript>\n')
    for path in pages:
        source = path.read_text(encoding="utf-8")
        nav = menu.render(page_url(path.relative_to(site), menu.base))
        new = NAV.sub(lambda _: nav, source, count=1).replace("</head>", head_add + "</head>", 1)
        if source == new or len(new.encode()) >= len(source.encode()):
            raise ValueError(f"No hay reducción segura: {path}")
        before.append(len(source.encode()))
        after.append(len(new.encode()))
        counts.append(len(re.findall(r"<a\b", nav)))
        plans.append((path, nav))
    asset_dir = site / "assets/js"
    asset_dir.mkdir(parents=True, exist_ok=True)
    (asset_dir / "atlas-nav.json").write_text(json.dumps(menu.json, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    (asset_dir / "atlas-nav.js").write_text(script, encoding="utf-8")
    for path, nav in plans:
        source = path.read_text(encoding="utf-8")
        path.write_text(NAV.sub(lambda _: nav, source, count=1).replace("</head>", head_add + "</head>", 1), encoding="utf-8")
    result = {"pages": len(pages), "full_menu_bytes": len(first.encode()),
              "full_menu_links": len(menu.items), "lazy_branches": len(menu.branches),
              "median_html_before": median(before), "median_html_after": median(after),
              "total_html_before": sum(before), "total_html_after": sum(after),
              "median_static_nav_links": median(counts), "max_static_nav_links": max(counts),
              "shared_nav_json_bytes": (asset_dir / "atlas-nav.json").stat().st_size,
              "loader_bytes": (asset_dir / "atlas-nav.js").stat().st_size}
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("site", type=Path)
    parser.add_argument("--report", type=Path, default=Path("navigation-performance.json"))
    args = parser.parse_args()
    script = Path(__file__).with_name("atlas-nav.js").read_text(encoding="utf-8")
    result = optimize(args.site, script)
    args.report.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print("NAVIGATION PERFORMANCE", json.dumps(result, ensure_ascii=False))
