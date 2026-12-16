"""Activa la búsqueda de Just the Docs bajo demanda en el JS compilado.

Se conserva literalmente el motor Lunr y sus datos. Los anclajes del
tema se validan antes de escribir; si cambian, se detiene la publicación.
"""
import argparse
import gzip
import hashlib
import json
import re
from pathlib import Path


START = "function initSearch() {\n"
END = "\nfunction searchLoaded(index, docs) {"
ENGINE_START = "      var docs = JSON.parse(request.responseText);"
ENGINE_END = "\n      searchLoaded(index, docs);"
LAZY = """function initSearch() {
  // ATLAS: estado de carga de búsqueda; no hay red antes de interactuar.
  const input = document.getElementById('search-input');
  const results = document.getElementById('search-results');
  if (!input || !results) return;
  const container = input.closest('.search');
  if (!container) return;
  const root = document.documentElement;
  let state = 'idle';
  let dismissed = false;

  function hide() {
    root.classList.remove('search-active');
  }
  function status(message, retry) {
    results.textContent = '';
    const box = document.createElement('div');
    box.className = 'search-no-result';
    const live = document.createElement('div');
    live.setAttribute('role', 'status');
    live.textContent = message;
    box.appendChild(live);
    if (retry) {
      const button = document.createElement('button');
      button.type = 'button';
      button.className = 'btn mt-2';
      button.textContent = 'Reintentar búsqueda';
      button.addEventListener('click', function () {
        input.focus();
        interact();
      });
      box.appendChild(button);
    }
    results.appendChild(box);
    if (!dismissed && container.contains(document.activeElement)) {
      root.classList.add('search-active');
    } else {
      hide();
    }
  }
  function failed(error) {
    state = 'error';
    input.removeAttribute('aria-busy');
    status('No se pudo cargar el buscador. Puedes reintentarlo.', true);
    console.warn('Atlas: búsqueda bajo demanda', error);
  }
  function start() {
    if (state === 'loading' || state === 'ready') return;
    state = 'loading';
    input.setAttribute('aria-busy', 'true');
    status('Preparando el buscador…', false);
    const request = new XMLHttpRequest();
    /* ATLAS_REQUEST */
    request.timeout = 60000;
    request.onload = function () {
      if (!(request.status >= 200 && request.status < 400)) {
        failed('HTTP ' + request.status);
        return;
      }
      try {
/* ATLAS_ENGINE */
      } catch (error) {
        failed(error);
        return;
      }
      state = 'ready';
      input.removeAttribute('aria-busy');
      input.removeEventListener('focus', interact);
      input.removeEventListener('input', interact);
      input.removeEventListener('keydown', escapeWhileLoading);
      container.removeEventListener('focusout', focusOutside);
      document.removeEventListener('click', clickOutside, true);
      results.textContent = '';
      hide();
      searchLoaded(index, docs);
    };
    request.onerror = function () { failed('Error de conexión'); };
    request.ontimeout = function () { failed('Tiempo de espera agotado'); };
    request.onabort = function () { failed('Solicitud interrumpida'); };
    try {
      request.send();
    } catch (error) {
      failed(error);
    }
  }
  function interact() {
    dismissed = false;
    if (state === 'loading') {
      root.classList.add('search-active');
      return;
    }
    if (state !== 'ready') start();
  }
  function escapeWhileLoading(event) {
    if (event.key === 'Escape') {
      input.value = '';
      dismissed = true;
      hide();
    }
    if (event.key === 'Enter' && state === 'loading') event.preventDefault();
  }
  function focusOutside(event) {
    // Un clic en Reintentar permanece dentro del buscador.
    if (!container.contains(event.relatedTarget)) hide();
  }
  function clickOutside(event) {
    if (!container.contains(event.target)) hide();
  }
  input.addEventListener('focus', interact);
  input.addEventListener('input', interact);
  input.addEventListener('keydown', escapeWhileLoading);
  container.addEventListener('focusout', focusOutside);
  document.addEventListener('click', clickOutside, true);
  // No se solicita nada aquí. Si ya hay foco (p. ej. durante la
  // inicialización del tema), es una interacción que no debe perderse.
  if (document.activeElement === input) interact();
}
"""


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f"Anclaje de búsqueda inesperado: {old[:80]!r}")
    return text.replace(old, new, 1)


def patch(source):
    if source.count(START) != 1 or source.count(END) != 1:
        raise ValueError("Funciones del buscador no reconocidas")
    a = source.index(START)
    b = source.index(END)
    old = source[a:b]
    if "request.send();" not in old or "ATLAS: estado" in old:
        raise ValueError("Inicialización del tema no reconocida o ya transformada")
    request = re.findall(r"^  (request\.open\('GET', '[^'\n]*/assets/js/search-data\.json', true\);)$",
                         old, re.M)
    if len(request) != 1:
        raise ValueError("URL del índice de búsqueda no reconocida")
    if old.count(ENGINE_START) != 1 or old.count(ENGINE_END) != 1:
        raise ValueError("Motor Lunr no reconocido")
    eng_start = old.index(ENGINE_START)
    eng_end = old.index(ENGINE_END)
    engine = old[eng_start:eng_end]
    required = ("var index = lunr(function(){", "this.ref('id');", "this.field('title'",
                "this.field('content'", "this.field('relUrl');", "this.metadataWhitelist = ['position']",
                "for (var i in docs)", "this.add({")
    if not all(marker in engine for marker in required):
        raise ValueError("Contrato del motor Lunr inesperado")
    lazy = LAZY.replace("/* ATLAS_REQUEST */", request[0]).replace("/* ATLAS_ENGINE */", engine)
    transformed = source[:a] + lazy + source[b:]
    # Mantener una sola generación por consulta: input + keyup no deben
    # invalidar el lote paginado cuando el valor de búsqueda no cambió.
    transformed = once(transformed, "  function update() {\n    currentSearchIndex++;\n",
                       "  function update() {\n")
    transformed = once(transformed, "    currentInput = input;\n    searchResults.innerHTML = '';",
                       "    currentSearchIndex++;\n    currentInput = input;\n    searchResults.innerHTML = '';")
    transformed = once(transformed, "    const nextFocusedElement = evt.relatedTarget;\n",
                       "    const nextFocusedElement = evt.relatedTarget;\n    if (!nextFocusedElement) { hideSearch(); return; }\n")
    transformed = once(transformed, "  jtd.addEvent(searchInput, 'keyup', function(e){",
                       "  // Cubre pegado, dictado, entrada táctil y composición.\n"
                       "  jtd.addEvent(searchInput, 'input', function(e){ if (!e.isComposing) update(); });\n"
                       "  jtd.addEvent(searchInput, 'compositionend', update);\n"
                       "  jtd.addEvent(searchInput, 'keyup', function(e){")
    end = "  jtd.addEvent(document, 'click', function(e){\n    if (e.target != searchInput) {\n      hideSearch();\n    }\n  });\n}"
    transformed = once(transformed, end, end[:-1] +
                       "  // Ejecutar la consulta escrita durante la descarga, sin reabrir al perder foco.\n"
                       "  if (document.activeElement === searchInput && searchInput.value) update();\n}")
    if transformed.count(engine) != 1 or transformed.count(request[0]) != 1:
        raise ValueError("El motor original no se ha preservado una sola vez")
    return transformed, engine


def sha(data):
    return hashlib.sha256(data).hexdigest()


def optimize(site):
    script = site / "assets/js/just-the-docs.js"
    index = site / "assets/js/search-data.json"
    original_bytes = script.read_bytes()
    source = original_bytes.decode("utf-8")
    index_data = index.read_bytes()
    records = json.loads(index_data)
    if not isinstance(records, dict) or not records or not all(
        isinstance(value, dict) and all(key in value for key in ("url", "title", "content", "relUrl"))
        for value in records.values()
    ):
        raise ValueError("Formato del índice de búsqueda inesperado")
    new, engine = patch(source)
    result = {
        "search_index_bytes": len(index_data),
        "search_index_gzip6_bytes": len(gzip.compress(index_data, compresslevel=6)),
        "search_index_sha256": sha(index_data),
        "search_records": len(records),
        "search_distinct_page_urls": len({value["url"].split("#", 1)[0] for value in records.values()}),
        "engine_sha256": sha(engine.encode("utf-8")),
        "script_before_bytes": len(original_bytes),
        "script_after_bytes": len(new.encode("utf-8")),
        "script_before_sha256": sha(original_bytes),
        "script_after_sha256": sha(new.encode("utf-8")),
        "policy": "initial focus/input triggers loading; same index and Lunr builder; retry on failure"
    }
    script.write_bytes(new.encode("utf-8"))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("site", type=Path)
    parser.add_argument("--report", type=Path, default=Path("search-performance.json"))
    args = parser.parse_args()
    result = optimize(args.site)
    args.report.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print("SEARCH PERFORMANCE", json.dumps(result, ensure_ascii=False))
