/* Carga las ramas no contextuales solo al abrirlas; no arranca una
 * solicitud de red al visitar una página. El mapa del sitio es estático. */
(function () {
  'use strict';
  const base = document.currentScript.src;
  const url = new URL('atlas-nav.json', base);
  const nav = document.getElementById('site-nav');
  if (!nav) return;
  const status = nav.querySelector('#atlas-nav-status');
  let treePromise;
  function tree() {
    if (!treePromise) {
      treePromise = fetch(url, { credentials: 'same-origin' })
        .then(response => {
          if (!response.ok) throw new Error('HTTP ' + response.status);
          return response.json();
        }).catch(error => {
          treePromise = undefined;
          throw error;
        });
    }
    return treePromise;
  }
  nav.addEventListener('click', async event => {
    const button = event.target.closest('button[data-atlas-branch]');
    if (!button || !nav.contains(button)) return;
    // Evita que el manejador delegado del tema altere una rama aún ausente.
    event.preventDefault();
    event.stopPropagation();
    if (button.getAttribute('aria-busy') === 'true') return;
    button.setAttribute('aria-busy', 'true');
    status.hidden = false;
    status.textContent = 'Cargando navegación…';
    try {
      const data = await tree();
      const key = button.getAttribute('data-atlas-branch');
      if (!Object.prototype.hasOwnProperty.call(data, key) || typeof data[key] !== 'string')
        throw new Error('Rama no disponible');
      const template = document.createElement('template');
      template.innerHTML = data[key];
      const list = template.content.firstElementChild;
      if (!list || !list.matches('ul.nav-list') || template.content.children.length !== 1)
        throw new Error('Rama inválida');
      button.parentElement.append(list);
      button.parentElement.classList.add('active');
      button.setAttribute('aria-expanded', 'true');
      button.removeAttribute('data-atlas-branch');
      status.textContent = '';
      status.hidden = true;
    } catch (error) {
      status.textContent = 'No se pudo desplegar el menú. Entra en la sección o vuelve a intentarlo.';
      console.warn('Atlas: navegación bajo demanda', error);
    } finally {
      button.removeAttribute('aria-busy');
    }
  }, true);
})();
