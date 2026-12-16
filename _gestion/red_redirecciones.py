"""Contrato explícito de aliases HTML; ninguna excepción implícita."""
import re
from html.parser import HTMLParser
from urllib.parse import unquote, urljoin, urlsplit


def registry_from_rows(rows, origin):
    if not isinstance(rows, list) or not rows:
        raise ValueError("Registro de redirecciones vacío o no válido")
    registry = {}
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("Registro de redirección no válido")
        source, target = row.get("source"), row.get("target")
        for path in (source, target):
            if (not isinstance(path, str) or not re.fullmatch(r"/(?:[a-z0-9][a-z0-9-]*/)+", path)):
                raise ValueError(f"Ruta de alias/destino inesperada: {path!r}")
        if source == target or origin + source in registry:
            raise ValueError(f"Alias duplicado o circular: {source}")
        if not isinstance(row.get("reason"), str) or not row["reason"].strip():
            raise ValueError(f"Alias sin motivo: {source}")
        registry[origin + source] = {"target": origin + target, "reason": row["reason"]}
    if any(entry["target"] in registry for entry in registry.values()):
        raise ValueError("Las redirecciones registradas no permiten cadenas")
    return registry


class Evidence(HTMLParser):
    """Evidencia independiente en un HTML de redirección."""
    def __init__(self, source):
        super().__init__(convert_charrefs=True)
        self.refreshes = []
        self.robots = []
        self.body = False
        self.main = False
        self.links = []
        self.anchor = None
        self.anchor_text = []
        self.feed(source)
        self.close()

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "body":
            self.body = True
        if tag == "main":
            self.main = True
        if tag == "meta":
            if (a.get("http-equiv") or "").strip().lower() == "refresh":
                self.refreshes.append(a.get("content") or "")
            if (a.get("name") or "").strip().lower() == "robots":
                self.robots.append(a.get("content") or "")
        if tag == "a" and self.body and a.get("href") and "hidden" not in a:
            self.anchor = a["href"]
            self.anchor_text = []

    def handle_data(self, data):
        if self.anchor is not None:
            self.anchor_text.append(data)

    def handle_endtag(self, tag):
        if tag == "a" and self.anchor is not None:
            if "".join(self.anchor_text).strip():
                self.links.append(self.anchor)
            self.anchor = None
            self.anchor_text = []
        if tag == "body":
            self.body = False


def refresh_target(value, source):
    match = re.fullmatch(r"\s*0(?:\.0+)?\s*;\s*url\s*=\s*(.*?)\s*", value, re.I)
    if not match:
        return None
    target = match.group(1)
    if len(target) >= 2 and target[0] == target[-1] and target[0] in ("'", '"'):
        target = target[1:-1]
    return urljoin(source, target) if target else None


def route_key(value, origin):
    """Normaliza variantes de acceso local sólo para comprobar exposición."""
    parts = urlsplit(urljoin(origin + "/", value))
    if parts.scheme not in ("http", "https") or parts.netloc != urlsplit(origin).netloc:
        return None
    path = unquote(parts.path)
    if path.endswith("/index.html"):
        path = path[:-10]
    return path.rstrip("/") or "/"


def robots_tokens(value):
    return {token.lower() for token in re.split(r"[,\s]+", value.strip()) if token}


def audit(registry, observations, pages, sources, incoming, indexes, origin):
    """Devuelve comprobaciones y problemas; no oculta aliases inválidos."""
    issues = []
    results = []
    # Un refresh no registrado jamás adquiere una excepción.
    for source in sorted(set(observations) - set(registry)):
        issues.append(f"Unregistered HTML redirect: {source}")
    index_keys = {name: None if urls is None else {route_key(url, origin) for url in urls}
                  for name, urls in indexes.items()}
    for source, entry in sorted(registry.items()):
        target = entry["target"]
        key = route_key(source, origin)
        failures = []
        p = pages.get(source)
        dst = pages.get(target)
        evidence = observations.get(source)
        meta = sources.get(source)
        if not isinstance(meta, dict):
            failures.append("source declaration missing/unreadable")
        else:
            required = {"permalink": urlsplit(source).path, "sitemap": False,
                        "nav_exclude": True, "search_exclude": True, "layout": None}
            for field, expected in required.items():
                if field not in meta or type(meta[field]) is not type(expected) or meta[field] != expected:
                    failures.append(f"source flag {field} does not match")
        if not p or not evidence:
            failures.append("alias HTML missing")
        else:
            if not p.get("title") or not p.get("lang", "").lower().startswith("es"):
                failures.append("alias needs title and Spanish language")
            if p.get("canonical") != [target]:
                failures.append("alias canonical does not match target")
            if len(evidence.robots) != 1 or robots_tokens(evidence.robots[0]) != {"noindex", "follow"}:
                failures.append("alias must declare exactly noindex,follow")
            if len(evidence.refreshes) != 1 or refresh_target(evidence.refreshes[0], source) != target:
                failures.append("alias requires one immediate refresh to target")
            if evidence.main or p.get("breadcrumb"):
                failures.append("alias contains editorial layout")
            if target not in {urljoin(source, href) for href in evidence.links}:
                failures.append("alias missing visible textual body link to target")
        if not dst:
            failures.append("target HTML missing")
        else:
            if dst.get("canonical") != [target] or "noindex" in robots_tokens(dst.get("robots", "")):
                failures.append("target not self-canonical/indexable")
            if not dst.get("in_sitemap"):
                failures.append("target absent from sitemap")
            if target in observations or target in registry:
                failures.append("redirect chain or cycle")
        for name, values in index_keys.items():
            if values is None:
                failures.append(f"cannot verify exclusion from {name}")
            elif key in values:
                failures.append(f"alias exposed in {name}")
        # Detecta referencias internas a variantes de acceso a un alias.
        refs = sorted({ref for url, refs in incoming.items()
                       if route_key(url, origin) == key for ref in refs})
        if refs:
            failures.append(f"internal incoming links: {len(refs)}")
        for failure in failures:
            issues.append(f"Redirect contract {source}: {failure}")
        results.append({"source": source, "target": target, "reason": entry["reason"],
                        "verified": not failures, "incoming_pages": refs, "failures": failures})
    return {"registered": len(registry), "verified": sum(r["verified"] for r in results),
            "unregistered": sorted(set(observations) - set(registry)),
            "aliases": results}, issues
