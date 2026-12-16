"""Pruebas del contrato estático y reconstrucción del árbol."""
import unittest
from compactar_navegacion import Menu, Tree, one, page_url
from pathlib import Path


def item(href, title, child=""):
    button = ('<button class="nav-list-expander btn-reset" aria-expanded="false">'
              '<svg><use xlink:href="#svg-arrow-right"></use></svg></button>') if child else ""
    return ('<li class="nav-list-item">' + button + '<a href="' + href +
            '" class="nav-list-link">' + title + '</a>' + child + '</li>')


def listing(*items):
    return '<ul class="nav-list">' + ''.join(items) + '</ul>'


class NavigationTest(unittest.TestCase):
    def setUp(self):
        tree = listing(item("/", "Inicio"),
                       item("/a/", "A", listing(item("/a/1/", "Uno", listing(item("/a/1/i/", "I"))),
                                               item("/a/2/", "Dos"))),
                       item("/b/", "B", listing(item("/b/1/", "B1"))))
        self.menu = Menu('<nav id="site-nav">' + tree + '</nav>')

    def test_context_and_static_sitemap(self):
        result = self.menu.render("/a/1/i/")
        self.assertIn('href="/a/2/"', result)
        self.assertIn('href="/b/"', result)
        self.assertNotIn('href="/b/1/"', result)
        self.assertIn('data-atlas-branch="/b/"', result)
        self.assertIn('href="/sitemap/"', result)
        self.assertIn('href="/a/1/i/" class="nav-list-link active" aria-current="page"', result)
        self.assertEqual(result.count('aria-expanded="true"'), 2)

    def test_reconstruct_every_context(self):
        menu = self.menu
        def walk(ul, parent=None):
            rows = []
            for li in ul.direct("li"):
                href = one(li, "a").attrs["href"]
                rows.append((href, parent))
                buttons = li.direct("button")
                if buttons and "data-atlas-branch" in buttons[0].attrs:
                    key = buttons[0].attrs["data-atlas-branch"]
                    self.assertEqual(key, href)
                    children = one(Tree("<nav>" + menu.json[key] + "</nav>").top[0], "ul")
                    rows.extend(walk(children, href))
                elif li.direct("ul"):
                    rows.extend(walk(one(li, "ul"), href))
            return rows
        for path in [*menu.items, "/sitemap/", "/a/1/excluida/"]:
            ul = one(Tree(menu.render(path)).top[0], "ul")
            self.assertEqual(walk(ul), [*menu.parents.items(), ("/sitemap/", None)])

    def test_unexpected_tree_and_baseurl(self):
        with self.assertRaises(ValueError):
            Menu('<nav>' + listing(item("/", "Inicio"), item("/", "Duplicado")) + '</nav>')
        self.assertEqual(page_url(Path("a/index.html"), "/atlas"), "/atlas/a/")
        self.assertEqual(page_url(Path("index.html"), ""), "/")


if __name__ == "__main__":
    unittest.main()
