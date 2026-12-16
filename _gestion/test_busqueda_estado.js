/* Ensayo de la máquina de estados sobre el JS generado, sin navegador.
 * El motor Lunr auténtico se prueba con el índice completo en Chromium. */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const source = fs.readFileSync(path.join(process.argv[2] || '_site', 'assets/js/just-the-docs.js'), 'utf8');
const start = source.indexOf('function initSearch() {\n');
const end = source.indexOf('\nfunction searchLoaded(index, docs) {', start);
assert(start >= 0 && end > start);
const lazy = source.slice(start, end);

class Element {
  constructor() {
    this.handlers = new Map();
    this.children = [];
    this.attrs = new Map();
    const classes = new Set();
    this.classList = { add: c => classes.add(c), remove: c => classes.delete(c), contains: c => classes.has(c) };
    this.value = '';
  }
  addEventListener(type, cb) {
    if (!this.handlers.has(type)) this.handlers.set(type, new Set());
    this.handlers.get(type).add(cb);
  }
  removeEventListener(type, cb) { this.handlers.get(type)?.delete(cb); }
  emit(type, e = {}) { for (const cb of [...(this.handlers.get(type) || [])]) cb(e); }
  appendChild(elem) { this.children.push(elem); }
  contains(elem) { return elem === this || this.children.some(c => c.contains(elem)); }
  set textContent(value) { this.text = value; this.children = []; }
  get textContent() { return (this.text || '') + this.children.map(c => c.textContent).join(''); }
  setAttribute(name, val) { this.attrs.set(name, val); }
  getAttribute(name) { return this.attrs.get(name); }
  removeAttribute(name) { this.attrs.delete(name); }
}

function setup() {
  const root = new Element(), input = new Element(), results = new Element(), container = new Element(), doc = new Element();
  container.appendChild(input);
  container.appendChild(results);
  input.closest = () => container;
  doc.documentElement = root;
  doc.activeElement = null;
  doc.getElementById = id => ({'search-input': input, 'search-results': results}[id]);
  doc.createElement = () => new Element();
  input.focus = () => { if (doc.activeElement !== input) { doc.activeElement = input; input.emit('focus'); } };
  const requests = [], calls = [];
  class Xhr {
    open(method, url) { this.url = url; }
    send() { requests.push(this); }
  }
  function lunr(build) {
    build.call({ref(){},field(){},add(){},metadataWhitelist:[]});
    return {};
  }
  lunr.tokenizer = {};
  vm.runInNewContext(lazy + '\ninitSearch();', {
    document: doc, XMLHttpRequest: Xhr, lunr,
    searchLoaded: (index, docs) => calls.push({docs, value: input.value}),
    console: {warn(){}}
  });
  return {input, results, root, doc, requests, calls};
}
function complete(request) {
  request.status = 200;
  request.responseText = JSON.stringify({0:{title:'Batuecas',content:'valle',relUrl:'/valle/',url:'/valle/'}});
  request.onload();
}

{
  const {input,results,root,requests,calls} = setup();
  assert.equal(requests.length,0);
  input.focus();
  assert.equal(requests.length,1);
  assert.match(results.textContent,/Preparando/);
  assert.equal(input.getAttribute('aria-busy'),'true');
  input.value='Batuecas'; input.emit('input');
  assert.equal(requests.length,1);
  input.emit('keydown',{key:'Escape'});
  assert.equal(input.value,'');
  assert(!root.classList.contains('search-active'));
  input.value='Mogarraz'; input.emit('input');
  complete(requests[0]);
  assert.equal(calls.length,1);
  assert.equal(calls[0].value,'Mogarraz');
  assert.equal(input.getAttribute('aria-busy'),undefined);
  input.emit('input');
  assert.equal(requests.length,1);
  console.log('PASS estado: inicio sin descarga, interacción única, Escape, consulta temprana y estado listo');
}
{
  const {input,results,requests,calls} = setup();
  input.focus();
  requests[0].status = 503;
  requests[0].onload();
  assert.match(results.textContent,/Reintentar búsqueda/);
  assert.equal(input.getAttribute('aria-busy'),undefined);
  const retry=results.children[0].children[1];
  retry.emit('click');
  assert.equal(requests.length,2);
  requests[1].status=200;
  requests[1].responseText='invalid JSON';
  requests[1].onload();
  assert.match(results.textContent,/Reintentar búsqueda/);
  results.children[0].children[1].emit('click');
  assert.equal(requests.length,3);
  complete(requests[2]);
  assert.equal(calls.length,1);
  console.log('PASS estado: error HTTP y JSON inválido, reintento correcto');
}
