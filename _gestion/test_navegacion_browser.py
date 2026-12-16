"""Prueba de integración del menú generado, antes de publicar."""
from pathlib import Path
import shutil
import sys
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from functools import partial
from threading import Thread
from playwright.sync_api import sync_playwright

def main():
    site = Path(sys.argv[1] if len(sys.argv) > 1 else "_site").resolve()
    server = ThreadingHTTPServer(('127.0.0.1',0), partial(SimpleHTTPRequestHandler,directory=str(site)))
    Thread(target=server.serve_forever,daemon=True).start()
    url = f"http://127.0.0.1:{server.server_port}"
    page_url = url + "/historia/edad-media/origen-del-nombre-francia/"
    with sync_playwright() as pw:
        executable = shutil.which("google-chrome") or shutil.which("google-chrome-stable") or shutil.which("chromium")
        options = {"executable_path": executable} if executable else {}
        browser = pw.chromium.launch(**options, args=["--no-sandbox"])
        ctx=browser.new_context(viewport={"width":1280,"height":900})
        # El buscador es independiente. Evita procesar 12 MB mientras se ensaya el menú.
        ctx.route("**/search-data.json", lambda route: route.abort())
        page=ctx.new_page()
        seen=[]; errors=[]
        page.on("request", lambda r: seen.append(r.url))
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(page_url,wait_until="networkidle")
        assert not any("atlas-nav.json" in u for u in seen), seen
        assert page.locator('#site-nav a[aria-current="page"]').inner_text() == "Origen del nombre Francia"
        assert page.locator('#site-nav a[href="/historia/edad-media/"]').is_visible()
        assert page.locator('#site-nav a[href="/sitemap/"]').is_visible()
        original_count=page.locator("#site-nav a").count()
        pueblos=page.locator('button[data-atlas-branch="/pueblos/"]')
        pueblos.focus(); pueblos.press("Enter")
        page.wait_for_selector('#site-nav a[href="/pueblos/conjuntos-historicos/"]',state="visible")
        assert page.locator('#site-nav a[href="/pueblos/"]').locator("xpath=../button").get_attribute("aria-expanded")=="true"
        page.locator('button[data-atlas-branch="/pueblos/conjuntos-historicos/"]').click()
        page.wait_for_selector('#site-nav a[href="/pueblos/conjuntos-historicos/la-alberca/"]',state="visible")
        assert sum("atlas-nav.json" in u for u in seen)==1
        assert page.locator("#site-nav a").count()>original_count
        # El tema original vuelve a gestionar colapso/expansión.
        page.locator('#site-nav a[href="/pueblos/"]').locator("xpath=../button").click()
        assert not page.locator('#site-nav a[href="/pueblos/conjuntos-historicos/"]').is_visible()
        page.locator('#site-nav a[href="/pueblos/"]').locator("xpath=../button").click()
        assert page.locator('#site-nav a[href="/pueblos/conjuntos-historicos/la-alberca/"]').is_visible()
        assert not errors, errors
        print("PASS escritorio: contexto, acceso estático, carga bajo demanda, teclado, expansión anidada, cache y colapso")
        # Fallo de red y reintento.
        retry=ctx.new_page(); attempts=[0]
        def fail_once(route):
            attempts[0]+=1
            if attempts[0]==1: route.abort()
            else: route.continue_()
        retry.route("**/atlas-nav.json", fail_once)
        retry.goto(page_url,wait_until="networkidle")
        b=retry.locator('button[data-atlas-branch="/pueblos/"]')
        b.click(); retry.wait_for_function("document.querySelector('#atlas-nav-status').textContent.includes('No se pudo')")
        assert b.get_attribute("aria-expanded")=="false"
        b.click(); retry.wait_for_selector('#site-nav a[href="/pueblos/conjuntos-historicos/"]',state="visible")
        assert attempts[0]==2
        print("PASS fallo de red: aviso, enlace de sección y reintento")
        mobile=browser.new_context(viewport={"width":390,"height":844},is_mobile=True,has_touch=True)
        mobile.route("**/search-data.json", lambda route: route.abort())
        m=mobile.new_page(); m.goto(page_url,wait_until="networkidle")
        m.locator("#menu-button").click()
        m.locator('button[data-atlas-branch="/pueblos/"]').click()
        m.wait_for_selector('#site-nav a[href="/pueblos/conjuntos-historicos/"]',state="visible")
        assert m.locator('#site-nav a[href="/sitemap/"]').is_visible()
        print("PASS móvil: apertura de menú, rama y mapa")
        nojs=browser.new_context(viewport={"width":390,"height":844},java_script_enabled=False)
        n=nojs.new_page(); n.goto(page_url)
        assert n.locator('#site-nav a[href="/historia/edad-media/"]').is_visible()
        assert n.locator('#site-nav a[href="/sitemap/"]').is_visible()
        assert not n.locator('button[data-atlas-branch="/pueblos/"]').is_visible()
        n.locator('#site-nav a[href="/sitemap/"]').click()
        n.wait_for_url("**/sitemap/")
        assert n.locator('main a[href="/pueblos/conjuntos-historicos/la-alberca/"]').count()==1
        print("PASS sin JavaScript móvil: contexto, menú raíz y mapa completo")
        browser.close()
    server.shutdown()


if __name__ == "__main__":
    main()
