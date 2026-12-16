"""Run with python -m unittest discover -s _gestion -p test_red_metadatos.py."""
import unittest
from red_metadatos import summarize, terms


def page(url, description, title="Example", in_sitemap=True):
    return {"url": url, "description": description, "title": title, "in_sitemap": in_sitemap}


class MetadataTest(unittest.TestCase):
    def test_scope_and_lengths(self):
        rows = [page("https://lasierradefrancia.es/", "a" * 161),
                page("/a/", "brief", title=""),
                page("/b/", "", title="B"),
                page("/redirect/", "ignored", in_sitemap=False)]
        result = summarize(rows)
        self.assertEqual(result["scope_pages"], 3)
        self.assertEqual(result["missing_titles"], ["/a/"])
        self.assertEqual(result["missing_descriptions"], ["/b/"])
        self.assertEqual(result["short_descriptions"], [{"url": "/a/", "length": 5}])
        self.assertEqual(len(result["long_descriptions"]), 1)
        self.assertEqual(result["home"]["title_length"], 7)

    def test_similarity_requires_shared_terms_and_threshold(self):
        common = "paisaje rural historia patrimonio bosques fuentes rutas"
        rows = [page("/a/", common + " villa"),
                page("/b/", common + " comarca"),
                page("/c/", "paisaje rural historia patrimonio bosques fuentes"),
                page("/redirect/", common, in_sitemap=False)]
        result = summarize(rows)
        self.assertEqual(result["similar_description_pages"], ["/a/", "/b/"])
        self.assertEqual(len(result["similar_description_pairs"]), 1)
        self.assertEqual(result["similar_description_pairs"][0]["shared_terms"], 7)
        self.assertAlmostEqual(result["similar_description_pairs"][0]["jaccard"], 7 / 9, places=4)

    def test_duplicate_groups_and_normalization(self):
        self.assertEqual(terms("Árbol, ÁRBOL; río 2026"), {"arbol", "rio", "2026"})
        result = summarize([page("/a/", "same"), page("/b/", "same")])
        self.assertEqual(result["duplicate_descriptions"], [{"value": "same", "urls": ["/a/", "/b/"]}])
        self.assertEqual(result["duplicate_titles"], [{"value": "Example", "urls": ["/a/", "/b/"]}])
        self.assertEqual(result["similar_description_pairs"], [])


if __name__ == "__main__":
    unittest.main()
