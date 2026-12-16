import unittest
from red_redirecciones import Evidence, audit, registry_from_rows, refresh_target

ORIGIN = "https://lasierradefrancia.es"
SRC, DST = ORIGIN + "/antigua/", ORIGIN + "/nueva/"
ROWS = [{"source": "/antigua/", "target": "/nueva/", "reason": "historial"}]
HTML = '<html lang="es"><head><meta name="robots" content="noindex,follow"><meta http-equiv="refresh" content="0; url=/nueva/"></head><body><a href="/nueva/">Destino</a></body></html>'


class RedirectContract(unittest.TestCase):
    def setUp(self):
        self.registry = registry_from_rows(ROWS, ORIGIN)
        self.pages = {SRC: {"title": "Alias", "lang": "es", "canonical": [DST]},
                      DST: {"canonical": [DST], "robots": "", "in_sitemap": True}}
        self.sources = {SRC: {"permalink": "/antigua/", "sitemap": False,
                             "nav_exclude": True, "search_exclude": True, "layout": None}}
        self.observations = {SRC: Evidence(HTML)}
        self.incoming = {}
        self.indexes = {label: {DST} for label in
                        ["sitemap", "llms", "HTML map", "search", "lazy navigation"]}

    def check(self, message=None):
        result, issues = audit(self.registry, self.observations, self.pages,
                               self.sources, self.incoming, self.indexes, ORIGIN)
        if message:
            self.assertTrue(any(message in issue for issue in issues), issues)
            self.assertEqual(result["verified"], 0)
        else:
            self.assertEqual(issues, [])
            self.assertEqual(result["verified"], 1)
        return result

    def test_valid(self):
        self.check()

    def test_source_flags(self):
        for key in ["sitemap", "nav_exclude", "search_exclude", "layout", "permalink"]:
            with self.subTest(key=key):
                original = self.sources[SRC].pop(key)
                self.check("source flag " + key)
                self.sources[SRC][key] = original

    def test_missing_html(self):
        self.observations.clear()
        self.check("alias HTML missing")

    def test_wrong_canonical(self):
        self.pages[SRC]["canonical"] = [SRC]
        self.check("alias canonical")

    def test_robots(self):
        self.observations[SRC] = Evidence(HTML.replace("noindex,follow", "noindex,nofollow"))
        self.check("noindex,follow")

    def test_refresh(self):
        for new in ["3; url=/nueva/", "0; url=/otra/", "0; url=https://other.example/nueva/"]:
            with self.subTest(value=new):
                self.observations[SRC] = Evidence(HTML.replace("0; url=/nueva/", new))
                self.check("immediate refresh")

    def test_duplicate_refresh(self):
        self.observations[SRC] = Evidence(HTML.replace("</head>", '<meta http-equiv="refresh" content="0; url=/nueva/"></head>'))
        self.check("immediate refresh")

    def test_link(self):
        for variant in ["", '<a href="/nueva/"></a>', '<a hidden href="/nueva/">Destino</a>']:
            with self.subTest(variant=variant):
                self.observations[SRC] = Evidence(HTML.replace('<a href="/nueva/">Destino</a>', variant))
                self.check("textual body link")

    def test_editorial_layout(self):
        self.observations[SRC] = Evidence(HTML.replace("<body>", "<body><main></main>"))
        self.check("editorial layout")

    def test_missing_target(self):
        self.pages.pop(DST)
        self.check("target HTML missing")

    def test_target_noindex(self):
        self.pages[DST]["robots"] = "noindex,follow"
        self.check("self-canonical/indexable")

    def test_target_not_in_sitemap(self):
        self.pages[DST]["in_sitemap"] = False
        self.check("target absent from sitemap")

    def test_target_chain(self):
        self.observations[DST] = Evidence(HTML)
        self.check("redirect chain")

    def test_unregistered(self):
        other = ORIGIN + "/otra/"
        self.observations[other] = Evidence(HTML)
        result, issues = audit(self.registry, self.observations, self.pages,
                               self.sources, self.incoming, self.indexes, ORIGIN)
        self.assertEqual(result["unregistered"], [other])
        self.assertTrue(any("Unregistered HTML redirect" in i for i in issues))

    def test_exclusion(self):
        for index in self.indexes:
            with self.subTest(index=index):
                self.indexes[index].add(SRC + "index.html?x=1#test")
                self.check("alias exposed in " + index)
                self.indexes[index].remove(SRC + "index.html?x=1#test")

    def test_missing_index(self):
        self.indexes["search"] = None
        self.check("cannot verify exclusion from search")

    def test_incoming_variant(self):
        self.incoming[SRC + "index.html?x=1"] = {ORIGIN + "/referencia/"}
        self.check("internal incoming links: 1")

    def test_invalid_registry(self):
        for rows in [[], ROWS + ROWS, [{"source": "/antigua/", "target": "/antigua/", "reason": "x"}],
                     ROWS + [{"source": "/nueva/", "target": "/otra/", "reason": "cadena"}],
                     [{"source": "/antigua/", "target": "https://other.example/", "reason": "externa"}],
                     [{"source": "/antigua/", "target": "/nueva/", "reason": ""}]]:
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                registry_from_rows(rows, ORIGIN)

    def test_refresh_syntax(self):
        self.assertEqual(refresh_target(' 0.0 ; URL="/nueva/" ', SRC), DST)
        self.assertIsNone(refresh_target("1;url=/nueva/", SRC))


if __name__ == "__main__":
    unittest.main()
