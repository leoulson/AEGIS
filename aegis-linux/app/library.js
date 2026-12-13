(() => {
  'use strict';
  const root = document.querySelector('#aegis-library');
  const list = root.querySelector('#aegis-books');
  const search = root.querySelector('#aegis-search');
  const filters = root.querySelector('.filters');
  const detail = root.querySelector('#aegis-detail');
  const title = root.querySelector('#aegis-list-title');
  const status = root.querySelector('#device-status');
  const nav = root.querySelector('nav');
  let view = 'all';
  let category = '';
  let revision = 0;
  let timer;

  function element(tag, text, css = '') {
    const node = document.createElement(tag);
    node.textContent = text;
    node.className = css;
    return node;
  }

  function button(label, action) {
    const node = element('button', label, 'cursor-interaction');
    node.type = 'button';
    node.onclick = action;
    return node;
  }

  // A standalone HTML preview keeps its sample catalog in memory only.
  const preview = location.protocol === 'file:';
  const examples = [
    ['Atlas de anatomia humana', 'Anatomia'],
    ['Princípios de fisiologia', 'Fisiologia'],
    ['Compêndio de clínica médica', 'Clínica']
  ].map(([title, category], index) => ({
    id: String(index), title, category, source: 'Exemplo ilustrativo',
    reviewed: 'pendente', saved: false, body: 'Inicie o AEGIS pelo lançador para ler os documentos do SQLite.'
  }));

  function previewRequest(url, changes) {
    const params = new URL(url, location.href).searchParams;
    if (changes) {
      examples.find(book => book.id === changes.id).saved = changes.saved;
      return;
    }
    if (url.startsWith('read?')) return examples.find(book => book.id === params.get('id'));
    const normalize = text => text.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
    const rows = examples.filter(book => (!category || book.category === category)
      && (view !== 'saved' || book.saved)
      && normalize(book.title + ' ' + book.category).includes(normalize(search.value)));
    return {categories: examples.map(book => book.category), rows: rows.map(book => ({...book}))};
  }

  async function request(url, changes) {
    if (preview) return previewRequest(url, changes);
    const options = changes ? {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify(changes)
    } : {};
    const response = await fetch(url, options);
    if (!response.ok) throw Error('Falha na consulta local.');
    return response.json();
  }

  async function openBook(book) {
    const current = ++revision;
    detail.hidden = false;
    detail.textContent = 'Abrindo…';
    try {
      const doc = await request('read?' + new URLSearchParams({id: book.id}));
      if (current !== revision) return;
      const label = () => book.saved ? 'Remover dos salvos' : 'Salvar referência';
      const message = element('p', '', 'meta');
      const save = button(label(), async () => {
        save.disabled = true;
        try {
          await request('favorite', {id: book.id, saved: !book.saved});
          book.saved = !book.saved;
          save.textContent = label();
          message.textContent = book.saved ? 'Referência salva.' : 'Referência removida.';
          if (view === 'saved' && !book.saved && current === revision) render();
        } catch {
          message.textContent = 'Falha ao salvar. Verifique o banco e o espaço livre.';
        } finally {
          save.disabled = false;
        }
      });
      const heading = element('h2', doc.title);
      heading.tabIndex = -1;
      detail.replaceChildren(heading, element('p', doc.body, 'document-body'),
        element('p', doc.source + ' · Revisão em ' + doc.reviewed, 'meta'), save, message,
        button('Fechar referência', () => { detail.hidden = true; search.focus(); }));
      heading.focus();
    } catch {
      if (current === revision) detail.textContent = 'Falha ao abrir a referência. Atualize a busca.';
    }
  }

  function showRow(book) {
    const article = element('article', '', 'book');
    const info = element('div', '');
    info.append(element('div', book.title, 'book-name'),
      element('p', view === 'sources' ? book.source + ' · ' + book.reviewed : book.category, 'meta'),
      button('Ler referência →', () => openBook(book)));
    article.append(element('div', book.title[0], 'cover'), info);
    list.append(article);
  }

  async function render(offset = 0) {
    clearTimeout(timer);
    const current = ++revision;
    detail.hidden = true;
    nav.querySelectorAll('[data-nav]').forEach(node =>
      node.setAttribute('aria-pressed', String(node.dataset.nav === view)));
    title.textContent = {all: 'Explore o acervo', saved: 'Suas referências salvas', sources: 'Fontes e revisões'}[view];
    const params = new URLSearchParams({q: search.value.trim(), category, view, offset});
    try {
      const data = await request('books?' + params);
      if (current !== revision) return;
      filters.replaceChildren();
      for (const name of ['', ...data.categories]) {
        const filter = button(name || 'Todos', () => { category = name; render(); });
        filter.setAttribute('aria-pressed', String(category === name));
        filters.append(filter);
      }
      list.replaceChildren();
      data.rows.forEach(showRow);
      if (!data.rows.length) list.append(element('p', 'Nenhuma referência encontrada.', 'empty'));
      if (offset) list.append(button('← Anteriores', () => render(offset - 30)));
      if (data.more) list.append(button('Próximas →', () => render(offset + 30)));
    } catch {
      if (current === revision) list.textContent = 'Acervo indisponível. Execute o diagnóstico com --check.';
    }
  }

  async function refresh() {
    status.textContent = 'Verificando…';
    try {
      const info = await request('status');
      const metric = (value, unit) => value == null ? 'Indisponível' : value + ' ' + unit;
      const values = [
        ['Versão', info.versao], ['Acervo', info.acervo], ['Documentos', info.documentos ?? '—'],
        ['Espaço livre', metric(info.disco_livre_mib, 'MiB')],
        ['RAM disponível', metric(info.memoria_livre_mib, 'MiB')],
        ['Temperatura', metric(info.temperatura_c, '°C')]
      ];
      status.replaceChildren();
      for (const [key, value] of values) {
        const line = element('div', '', 'metric');
        line.append(element('span', key), element('strong', value));
        status.append(line);
      }
      for (const error of info.erros) status.append(element('p', error));
    } catch {
      status.textContent = 'Diagnóstico indisponível.';
    }
  }

  nav.querySelectorAll('[data-nav]').forEach(node => {
    node.onclick = () => {
      view = node.dataset.nav;
      category = '';
      search.value = '';
      render();
    };
  });
  search.oninput = () => {
    revision++;
    clearTimeout(timer);
    timer = setTimeout(render, 180);
  };
  if (preview) {
    status.textContent = 'Prévia HTML · exemplos e favoritos temporários. Abra pelo lançador para consultar o SQLite.';
    root.querySelector('#refresh').hidden = true;
  } else {
    root.querySelector('#refresh').onclick = refresh;
    refresh();
  }
  render();
})();
