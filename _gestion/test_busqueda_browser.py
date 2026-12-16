"""Prueba del buscador sobre el artefacto con su índice Lunr completo."""
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
import shutil
import sys
from threading import Thread
from playwright.sync_api import sync_playwright


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass


def main():
    site = Path(sys.argv[1] if len(sys.argv) > 1 else "_site").resolve()
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=str(site)))
    Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_port}"
    with sync_playwright() as pw:
        executable = shutil.which("google-chrome") or shutil.which("google-chrome-stable") or shutil.which("chromium")
        options = {"executable_path": executable} if executable else {}
        browser = pw.chromium.launch(**options, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 1280, "height": 900})
        page.set_default_timeout(120000)
        requests = []
        errors = []
        pending = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.on("request", lambda r: requests.append(r.url) if "search-data.json" in r.url else None)
        page.route("**/search-data.json", lambda route: pending.append(route))
        page.goto(url + "/historia/edad-media/origen-del-nombre-francia/", wait_until="networkidle")
        assert requests == [], f"Descarga prematura: {requests}"
        # Interactuar con el menú y contenido no inicia búsqueda.
        page.locator('button[data-atlas-branch="/pueblos/"]').click()
        page.wait_for_selector('#site-nav a[href="/pueblos/conjuntos-historicos/"]', state="visible")
        assert requests == []
        search = page.locator("#search-input")
        with page.expect_request("**/search-data.json"):
            search.focus()
        page.wait_for_function("document.querySelector('#search-input').getAttribute('aria-busy') === 'true'")
        search.fill("Batuecas")
        assert page.locator("#search-results [role=status]").inner_text() == "Preparando el buscador…"
        search.press("Escape")
        assert search.input_value() == ""
        assert not page.locator("html").evaluate("e => e.classList.contains('search-active')")
        search.fill("Batuecas")
        assert len(requests) == 1 and len(pending) == 1
        pending.pop().continue_()
        page.wait_for_selector('#search-results a[href="/lugares/las-batuecas/"]', state="visible")
        page.wait_for_function("document.querySelectorAll('#search-results a.search-result').length > 10")
        # No se cancela el lote de resultados por keyup de valor inalterado.
        count = page.locator("#search-results a.search-result").count()
        search.press("Shift")
        page.wait_for_function(f"document.querySelectorAll('#search-results a.search-result').length > {count}")
        assert not search.get_attribute("aria-busy")
        assert len(requests) == 1
        print("PASS escritorio: 0 solicitudes iniciales, menú independiente, consulta temprana, Escape y lotes de resultados", flush=True)
        search.fill("Mogarraz")
        page.wait_for_selector('#search-results a[href="/pueblos/conjuntos-historicos/mogarraz/"]', state="visible")
        assert len(requests) == 1
        search.press("ArrowDown")
        active = page.locator("#search-results a.search-result.active")
        assert active.count() == 1
        target = active.get_attribute("href")
        assert target
        search.press("Enter")
        page.wait_for_url(url + target)
        assert not errors, errors
        print("PASS escritorio: entrada/pegado sin keyup, reutilización de índice y navegación por teclado", flush=True)

        # Fallo real de red seguido de reintento en móvil.
        mobile = browser.new_page(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
        mobile.set_default_timeout(120000)
        tries = []
        mobile_errors = []
        mobile.on("pageerror", lambda error: mobile_errors.append(str(error)))
        mobile.route("**/search-data.json", lambda route: tries.append(route))
        mobile.goto(url + "/", wait_until="networkidle")
        assert tries == []
        mobile.locator("#menu-button").click()
        box = mobile.locator("#search-input")
        with mobile.expect_request("**/search-data.json"):
            box.focus()
        box.fill("castaño")
        assert len(tries) == 1
        tries[0].abort()
        mobile.wait_for_selector('#search-results button:has-text("Reintentar búsqueda")', state="visible")
        assert box.input_value() == "castaño"
        with mobile.expect_request("**/search-data.json"):
            mobile.get_by_role("button", name="Reintentar búsqueda").click()
        assert len(tries) == 2
        tries[1].continue_()
        mobile.wait_for_selector('#search-results a[href*="/arboles/castano/"]', state="visible")
        assert box.input_value() == "castaño"
        assert not box.get_attribute("aria-busy")
        assert not mobile_errors, mobile_errors
        print("PASS móvil: 0 solicitudes iniciales, error visible, reintento y consulta con diacríticos", flush=True)
        browser.close()
    server.shutdown()


if __name__ == "__main__":
    main()
