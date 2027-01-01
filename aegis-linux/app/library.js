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

  async function request(url, changes, signal) {
    if (preview) return previewRequest(url, changes);
    const options = changes ? {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify(changes)
    } : {};
    if (signal) options.signal = signal;
    if (['position','reading-time'].includes(changes?.action)) options.keepalive = true;
    const response = await fetch(url, options);
    if (!response.ok) throw Error('Falha na consulta local.');
    return response.json();
  }

  function reviewLabel(status) {
    return status === 'reviewed' ? 'Revisão declarada pelo editor' : 'Revisão pendente';
  }

  function reader(doc) {
    const card = doc.card;
    const panel = element('div', '', 'reader');
    const review = reviewLabel(card.status) + (card.reviewer ? ' · ' + card.reviewer + ' · ' + doc.reviewed : '');
    panel.append(element('p', review, 'card-review'),
      element('p', doc.category + ' · Ficha v' + card.version + ' · ' + card.package
        + ' v' + card.package_version + ' · ' + card.license, 'meta'),
      element('p', card.summary, 'document-body'));

    const sections = new Map();
    const sources = new Map(card.sources.map(ref => [ref.id, ref]));
    function goToSection(id) {
      const target = sections.get(id);
      target.open = true;
      target.querySelector('summary').focus();
      target.scrollIntoView({block: 'start'});
    }

    if (card.sections.length > 5) {
      const label = element('label', 'Ir para a seção', 'section-picker');
      const picker = element('select', '');
      picker.append(new Option('Escolha um tópico', ''));
      for (const section of card.sections) {
        picker.append(new Option(section.title, section.id));
      }
      picker.onchange = () => {
        if (picker.value) goToSection(picker.value);
        picker.value = '';
      };
      label.append(picker);
      panel.append(label);
    }

    for (const section of card.sections) {
      const block = element('details', '');
      sections.set(section.id, block);
      block.open = sections.size === 1;
      block.append(element('summary', section.title), element('p', section.body, 'document-body'));
      const controls = element('div', '', 'choices');
      for (const choice of section.choices) {
        controls.append(button(choice.label, () => goToSection(choice.target)));
      }
      if (section.calculator) {
        controls.append(button('Abrir calculadora', () => {
          root.querySelector('#med-form').reset();
          root.querySelector('#open-medication').click();
        }));
      }
      block.append(controls);
      for (const key of section.sources) {
        const ref = sources.get(key);
        const source = element('p', ref.citation + ' · Consulta em ' + ref.accessed + ' · ', 'meta');
        if (ref.url.startsWith('https://')) {
          const link = element('a', 'Abrir fonte online ↗');
          link.href = ref.url;
          link.target = '_blank';
          link.rel = 'noopener noreferrer';
          if (root.dataset.embedded === 'true') {
            const address = element('span','');
            address.textContent = ref.url;
            source.append(address);
          } else source.append(link);
        }
        block.append(source);
      }
      if (card.sections.length > 5) {
        block.append(button('Voltar ao índice', () => {
          const index = panel.querySelector('select');
          index.focus();
          index.scrollIntoView({block: 'center'});
        }));
      }
      panel.append(block);
    }
    return panel;
  }

  function setupPower() {
    const dialog = root.querySelector('#power-dialog');
    const confirm = root.querySelector('#power-confirm');
    const cancel = root.querySelector('#power-cancel');
    const text = root.querySelector('#power-description');
    let attempt = 0;
    cancel.onclick = () => dialog.close();
    dialog.onclose = () => { attempt++; confirm.onclick = null; };
    root.querySelectorAll('[data-power]').forEach(control => {
      control.hidden = false;
      control.onclick = async () => {
        const current = ++attempt;
        const action = control.dataset.power;
        const label = control.textContent;
        root.querySelector('#power-title').textContent = label + ' o dispositivo?';
        text.textContent = 'Verificando a sessão…';
        confirm.hidden = true;
        cancel.textContent = 'Cancelar';
        dialog.showModal();
        cancel.focus();
        try {
          const state = await request('power', {action});
          if (!dialog.open || current !== attempt) return;
          if (state.error) {
            text.textContent = state.error;
            return;
          }
          text.textContent = 'Isso encerrará os programas abertos no Linux. Salve seu trabalho antes de confirmar.';
          confirm.textContent = 'Confirmar e ' + label.toLowerCase();
          confirm.hidden = false;
          confirm.onclick = async () => {
            confirm.hidden = true;
            cancel.textContent = 'Fechar';
            text.textContent = 'Enviando solicitação…';
            try {
              await study.savePending();
              if (!dialog.open || current !== attempt) return;
              const answer = await request('power', {action, token: state.token});
              if (current === attempt) text.textContent = answer.error || 'Solicitação enviada ao Linux.';
            } catch {
              if (current === attempt) text.textContent = 'Não foi possível confirmar a operação.';
            }
          };
        } catch {
          if (current === attempt) text.textContent = 'Controles de energia indisponíveis.';
        }
      };
    });
  }

  function setupUpdates() {
    const panel = root.querySelector('#updates');
    const info = root.querySelector('#update-info');
    const mode = root.querySelector('#update-mode');
    const now = root.querySelector('#update-now');
    const auto = root.querySelector('#update-auto');
    const network = root.querySelector('#network');
    const events = root.querySelector('#update-events');
    const shortcut = root.querySelector('#show-updates');
    const stop = root.querySelector('#update-stop');
    const install = root.querySelector('#update-install');
    const dialog = root.querySelector('#update-dialog');
    const confirm = root.querySelector('#update-confirm');
    const back = root.querySelector('#update-back');
    shortcut.hidden = false;
    shortcut.onclick = () => {
      if (root.querySelector('#medication')?.hidden === false) nav.querySelector('[data-nav="all"]').click();
      panel.scrollIntoView({block:'center'});
      (now.disabled ? panel.querySelector('h2') : now).focus();
    };
    let github = 'unknown';
    let lastHistory;
    let timer;
    let current;
    let disconnected = false;
    let syncing = false;
    let queued;
    function showConnection() {
      const captions = {unknown:'Rede detectada · GitHub não verificado',
        connected:'Última consulta ao GitHub concluída', unavailable:'GitHub indisponível na última consulta',
        offline:'Sem rede · acervo local'};
      const key = navigator.onLine ? github : 'offline';
      network.dataset.network = key;
      network.textContent = captions[key];
    }
    function connected() {
      github = 'unknown';
      showConnection();
      if (current?.auto || current?.retry) sync('online');
    }
    window.addEventListener('offline', () => { github = 'unknown'; showConnection(); });
    window.addEventListener('aegis-connected', connected);
    window.addEventListener('online', connected);
    showConnection();

    function render(state) {
      current = state;
      disconnected = false;
      github = state.github;
      showConnection();
      const key = JSON.stringify(state.history);
      if (key !== lastHistory) {
        lastHistory = key;
        root.querySelector('#history-empty').hidden = state.history.length > 0;
        const failures = state.history.filter(r=>/falha|rejeitad|indisponível|esgotado|recuperada|certificado|restaurada/i.test(r.event));
        const log = root.querySelector('#error-log');
        log.replaceChildren(...failures.map(r=>element('p',new Date(r.date).toLocaleString('pt-BR') +
          ' · v' + r.version + ' · ' + r.event)));
        if (!failures.length) log.textContent = 'Nenhuma falha nos últimos eventos.';
        events.replaceChildren(...state.history.map(row => {
          const date = new Date(row.date).toLocaleString('pt-BR');
          return element('li', date + ' · v' + row.version + ' · ' + row.event);
        }));
      }
      const transfer = state.transfer;
      root.querySelector('#transfer').hidden = !transfer;
      if (transfer) {
        const meter = root.querySelector('#download-progress');
        meter.max = transfer.total;
        meter.value = transfer.received;
        const kib = n => (n / 1024).toLocaleString('pt-BR',{maximumFractionDigits:1});
        root.querySelector('#download-size').textContent = Math.floor(100 * meter.position) + '% · ' +
          kib(transfer.received) + ' de ' + kib(transfer.total) + ' KiB · ' + kib(transfer.rate) + ' KiB/s em média';
      }
      const target = state.target ? ' · Instalada v' + state.target : '';
      let context = state.installed ? 'Instalada v' + state.version : 'Pasta extraída v' + state.version + target;
      if (state.blocked) context += ' · ' + state.blocked;
      else if (!state.installed && !state.local && !state.pending) {
        context += state.target ? ' · Abra pelo menu do Linux para ativar a atualização automática.'
          : ' · Esta instalação exige um pacote assinado.';
      }
      now.dataset.pending = String(state.pending);
      if (state.preview && !state.busy) {
        const data = state.preview;
        context += ' · v' + data.release + ' · ' + (data.size / 1024).toFixed(1) + ' KiB · ' +
          (data.signed ? 'Manifesto assinado' : 'Sem assinatura oficial');
      }
      if (state.pending && state.size) {
        const sign = state.signed ? 'Assinatura Ed25519 verificada' : 'Sem assinatura oficial';
        context += ' · v' + state.release + ' · ' + (state.size / 1024).toFixed(1) + ' KiB · ' + sign;
      }
      mode.textContent = context;
      auto.closest('label').hidden = !state.installed || Boolean(state.blocked);
      auto.checked = state.auto;
      auto.disabled = !state.enabled || state.busy;
      now.disabled = !state.enabled || state.busy;
      now.setAttribute('aria-busy', String(state.busy));
      now.textContent = state.reopen ? 'Feche a janela para concluir' : state.busy ? 'Verificando…'
        : state.pending ? 'Instalar e reabrir' : state.preview ? 'Baixar' : 'Atualizar AEGIS';
      install.hidden = !state.local || Boolean(state.preview) || state.pending || state.busy || !state.enabled;
      install.textContent = 'Instalar v' + state.version + ' no Linux';
      stop.hidden = !state.enabled || !(state.busy || state.pending || state.preview || (state.retry && !state.auto));
      stop.textContent = state.busy ? 'Cancelar consulta' : state.pending ? (state.installed ? 'Cancelar instalação' : 'Descartar pacote') : state.preview ? 'Cancelar consulta' : 'Cancelar nova tentativa';
      const message = state.message + (state.notes ? ' Novidades · ' + state.notes : '');
      if (info.textContent !== message) info.textContent = message;
      if (state.enabled && !state.pending && (state.busy || state.auto || state.retry)) {
        timer = setTimeout(() => sync('tick'), state.busy ? 750 : 30000);
      }
    }

    async function sync(action) {
      // A background poll must not swallow a click or clear the user's choice.
      if (syncing) {
        if (action === 'check' || action === 'consultar') info.textContent = 'Consulta solicitada…';
        if (action !== 'tick' && (action !== 'online' || !queued)) queued = action;
        return;
      }
      syncing = true;
      clearTimeout(timer);
      const manual = !['tick','status','online'].includes(action);
      if (manual) {
        now.disabled = auto.disabled = install.disabled = stop.disabled = true;
        if (action === 'check' || action === 'consultar') {
          info.textContent = 'Consultando o GitHub…';
          now.textContent = 'Verificando…';
        }
      }
      const controller = new AbortController();
      const deadline = setTimeout(() => controller.abort(), 8000);
      try {
        const state = await request('update', {action}, controller.signal);
        render(state);
        if (state.reopen && ['apply','install-local'].includes(action)) window.close();
      } catch {
        info.textContent = 'O serviço local não respondeu. Tente novamente ou reabra o AEGIS pelo lançador do Linux.';
        now.disabled = auto.disabled = false;
        now.textContent = 'Consultar estado';
        auto.checked = Boolean(current?.auto);
        current = null;
        disconnected = true;
        install.hidden = stop.hidden = true;
        timer = setTimeout(() => sync('status'), 5000);
      } finally {
        clearTimeout(deadline);
        syncing = false;
        install.disabled = stop.disabled = false;
        if (queued) {
          const next = queued;
          queued = null;
          if (!current?.reopen) sync(next);
        }
      }
    }
    function ask(local) {
      if (!current || current.busy || !current.enabled) return;
      const release = local ? current.version : current.release;
      const location = current.installed ? 'A versão anterior será preservada.' :
        'O AEGIS será instalado no seu usuário Linux. A pasta extraída será preservada.';
      dialog.querySelector('p').textContent = 'Instalar a v' + release + ' e reabrir o AEGIS? ' +
        location + ' O banco será copiado antes da troca. Dados não salvos da calculadora serão perdidos.' +
        (current.notes ? ' Novidades · ' + current.notes : '');
      confirm.onclick = () => {
        dialog.close();
        sync(local ? 'install-local' : 'apply');
      };
      dialog.showModal();
      back.focus();
    }
    back.onclick = () => dialog.close();
    stop.onclick = () => sync('cancel');
    install.onclick = () => ask(true);
    now.onclick = () => current?.pending ? ask(false) : sync(disconnected ? 'status' : current?.preview ? 'check' : 'consultar');
    auto.onchange = () => sync(auto.checked ? 'enable' : 'disable');
    panel.hidden = false;
    sync('tick');
  }

  function setupImport() {
    const input = root.querySelector('#card-file');
    const info = root.querySelector('#card-info');
    const submit = root.querySelector('#card-submit');
    root.querySelector('#card-import').hidden = false;
    let selected;
    input.onchange = async () => {
      const file = input.files[0];
      selected = null;
      submit.hidden = true;
      info.textContent = '';
      if (!file) return;
      if (file.size > 4 * 1024 * 1024) {
        info.textContent = 'O pacote excede 4 MiB.';
        return;
      }
      try {
        const raw = await file.arrayBuffer();
        if (file !== input.files[0]) return;
        const data = JSON.parse(new TextDecoder('utf-8', {fatal: true}).decode(raw));
        if (data.format !== 'aegis.cards.v1' || !Array.isArray(data.cards)) throw Error();
        info.textContent = data.package + ' · versão ' + data.version + ' · fichas ' + data.cards.length;
        selected = raw;
        submit.hidden = false;
      } catch {
        info.textContent = 'Selecione um pacote de fichas JSON válido.';
      }
    };
    submit.onclick = async () => {
      if (!selected) return;
      input.disabled = submit.disabled = true;
      try {
        const response = await fetch('import', {
          method: 'POST', headers: {'Content-Type': 'application/json'}, body: selected
        });
        const data = await response.json();
        if (!response.ok) {
          info.textContent = data.error || 'Importação indisponível. Confira o banco e tente novamente.';
          return;
        }
        info.textContent = data.changed ? 'Fichas adicionadas ou atualizadas: ' + data.changed : 'Pacote já atualizado.';
        selected = null;
        input.value = '';
        submit.hidden = true;
        nav.querySelector('[data-nav="all"]').click();
        refresh();
      } catch {
        info.textContent = 'Confira o acervo antes de repetir a importação.';
      } finally {
        input.disabled = submit.disabled = false;
      }
    };
  }

  let study;
  let previousBook;
  function closeBook() {
    revision++;
    study?.leave();
    detail.hidden = true;
    detail.replaceChildren();
    // Opening a suggestion can interrupt the lookup that restores the catalog.
    if (list.hasAttribute('aria-busy')) render();
    (previousBook?.isConnected ? previousBook : search).focus();
  }

  async function openBook(book) {
    study?.leave();
    previousBook = document.activeElement;
    const current = ++revision;
    detail.hidden = false;
    detail.textContent = 'Abrindo…';
    try {
      const doc = await request('read?' + new URLSearchParams({id: book.id, structured: '1'}));
      if (current !== revision) return;
      if (typeof doc.saved === 'boolean') book.saved = doc.saved;
      const label = () => book.saved ? 'Remover dos salvos' : 'Salvar referência';
      const message = element('p', '', 'meta');
      message.setAttribute('role', 'status');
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
      const contents = doc.card ? [reader(doc)] : [element('p', doc.body, 'document-body'),
        element('p', doc.source + ' · Revisão em ' + doc.reviewed, 'meta')];
      const pane = element('div', '', 'reading-pane');
      pane.tabIndex = 0;
      pane.setAttribute('role', 'region');
      pane.setAttribute('aria-label', 'Texto da referência');
      pane.append(...contents);
      const actions = element('div', '', 'reading-tools');
      actions.append(save);
      if (study) actions.append(button('Organizar', () => study.edit(book, updated => {
        if (updated.folder) book.saved = true;
        save.textContent = label();
        message.textContent = [updated.folder && 'Pasta: ' + updated.folder,
          updated.review && 'Para revisar'].filter(Boolean).join(' · ') || 'Organização atualizada.';
      })));
      actions.append(button('Fechar referência', closeBook));
      detail.replaceChildren(heading, actions, message, pane);
      heading.focus();
      study?.track(doc.id, pane);
    } catch {
      if (current === revision) detail.textContent = 'Falha ao abrir a referência. Atualize a busca.';
    }
  }

  function showRow(book) {
    const article = element('article', '', 'book');
    const info = element('div', '');
    info.append(element('div', book.title, 'book-name'),
      element('p', view === 'sources' ? book.source + ' · ' + book.reviewed : book.category, 'meta'),
      button('Ler referência →', () => {
        const term = search.value.trim();
        if (!preview && term.length >= 2 && term.length <= 96)
          request('study',{action:'search',term}).catch(() => {});
        openBook(book);
      }));
    if (book.status) {
      info.insertBefore(element('p', reviewLabel(book.status), 'card-review'), info.lastChild);
    }
    article.append(element('div', book.title[0], 'cover'), info);
    list.append(article);
  }

  // On a slow device a shortcut may run before the new SQLite results arrive.
  // Never move focus to (or open) a stale row that render is about to remove.
  let queuedArrow = false;
  let queuedOpen = false;
  function loadingResults() {
    queuedArrow = queuedOpen = false;
    list.setAttribute('aria-busy', 'true');
    list.replaceChildren();
  }

  async function render(offset = 0) {
    clearTimeout(timer);
    const current = ++revision;
    if (!list.hasAttribute('aria-busy')) loadingResults();
    study?.leave();
    detail.hidden = true;
    detail.replaceChildren();
    nav.querySelectorAll('[data-nav]').forEach(node =>
      node.setAttribute('aria-pressed', String(node.dataset.nav === view)));
    title.textContent = {all: 'Explore o acervo', saved: 'Suas referências salvas', sources: 'Fontes e revisões'}[view];
    if (search.value.trim().split(/\s+/).length > 32) {
      list.removeAttribute('aria-busy');
      list.textContent = 'Use no máximo 32 termos na busca.';
      return;
    }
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
    } finally {
      if (current === revision) {
        list.removeAttribute('aria-busy');
        const first = list.querySelector('.book button');
        if (first && queuedArrow && document.activeElement === search) {
          first.focus();
          if (queuedOpen) first.click();
        }
        queuedArrow = queuedOpen = false;
      }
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
      if (info.preparo_ms != null) values.push(['Preparo do acervo e diagnóstico', metric(info.preparo_ms,'ms')]);
      if (info.dispositivo) {
        const device = info.dispositivo;
        if (device.processo?.rss_mib != null) {
          values.push(['RAM do serviço Python', metric(device.processo.rss_mib, 'MiB')]);
        }
        values.push(['Modelo',device.modelo], ['Python',device.bits_python + ' bits'],
          ['Wi-Fi',device.interfaces_wifi + ' interface(s)'],
          ['Assinatura',device.assinatura_obrigatoria ? 'Obrigatória' : 'Sem chave configurada']);
      }
      status.replaceChildren();
      for (const [key, value] of values) {
        const line = element('div', '', 'metric');
        line.append(element('span', key), element('strong', value));
        status.append(line);
      }
      if (info.pacotes?.verified) {
        const packs = info.pacotes;
        const details = element('details', '', 'tools pack-report');
        details.append(element('summary', 'Pacotes verificados · ' + packs.verified.length));
        for (const [key, label] of [['verified','Verificado'], ['pending','Pendente'],
                                   ['external','Edição local mais recente'], ['conflicts','Conflito'],
                                   ['damaged','Ficha com falha']]) {
          for (const name of packs[key]) details.append(element('p', label + ' · ' + name));
        }
        status.append(details);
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
  document.addEventListener('keydown', event => {
    if (event.defaultPrevented || event.isComposing || root.querySelector('dialog[open]')) return;
    const key = event.key;
    const medication = root.querySelector('#medication');
    const libraryButton = nav.querySelector('[data-nav="all"]');
    const field = event.target.closest('input, textarea, select, [contenteditable]');
    if ((event.ctrlKey && key.toLowerCase() === 'k') ||
        (!field && !event.ctrlKey && !event.altKey && key === '/')) {
      event.preventDefault();
      if (medication && !medication.hidden) libraryButton.click();
      search.focus();
      search.select();
    } else if (event.target === search && !event.altKey && !event.ctrlKey &&
               list.hasAttribute('aria-busy') && ['ArrowDown','ArrowUp','Enter','Escape'].includes(key)) {
      event.preventDefault();
      if (key === 'Enter') queuedOpen = queuedArrow;
      else {
        queuedArrow = key === 'ArrowDown';
        queuedOpen = false;
      }
    } else if (event.altKey && !event.ctrlKey && key.toLowerCase() === 'r') {
      event.preventDefault();
      if (medication && !medication.hidden) libraryButton.click();
      const log = root.querySelector('#recent-errors');
      log.open = true;
      log.querySelector('summary').focus();
      log.scrollIntoView({block:'center'});
    } else if (event.altKey && !event.ctrlKey && ['m', 'u'].includes(key.toLowerCase())) {
      event.preventDefault();
      root.querySelector(key.toLowerCase() === 'm' ? '#open-medication' : '#show-updates')?.click();
    } else if (key === 'Escape' && !event.target.matches('select')) {
      if (medication && !medication.hidden) {
        libraryButton.click();
        search.focus();
      } else if (!detail.hidden) closeBook();
    } else if (!event.altKey && !event.ctrlKey && ['ArrowDown', 'ArrowUp'].includes(key)
               && (event.target === search || event.target.matches('.book button'))) {
      event.preventDefault();
      const buttons = Array.from(list.querySelectorAll('.book button'));
      const index = buttons.indexOf(event.target) + (key === 'ArrowDown' ? 1 : -1);
      if (index < 0) search.focus();
      else buttons[Math.min(index, buttons.length - 1)]?.focus();
    }
  });
  const hints = root.querySelector('#search-hints');
  const suggest = async () => {
    if (preview) return;
    const q = search.value.trim();
    try {
      const rows = await request('learning?q=' + encodeURIComponent(q));
      if (q === search.value.trim() && document.activeElement === search)
        hints.replaceChildren(...rows.map(title => new Option(title,title)));
    } catch { hints.replaceChildren(); }
  };
  search.addEventListener('focus',suggest);
  search.addEventListener('blur',() => hints.replaceChildren());
  search.oninput = () => {
    loadingResults();
    revision++;
    clearTimeout(timer);
    timer = setTimeout(() => { render(); suggest(); }, 180);
  };
  if (preview) {
    status.textContent = 'Prévia HTML · exemplos e favoritos temporários. Abra pelo lançador para consultar o SQLite.';
    root.querySelector('#refresh').hidden = true;
    const panel = root.querySelector('#updates');
    panel.hidden = false;
    const shortcut = root.querySelector('#show-updates');
    shortcut.hidden = false;
    shortcut.onclick = () => {
      if (root.querySelector('#medication')?.hidden === false) nav.querySelector('[data-nav="all"]').click();
      panel.scrollIntoView({block:'center'});
    };
    panel.replaceChildren(element('h2','Atualizações do AEGIS'),
      element('p','A prévia HTML não instala atualizações. Abra o terminal na pasta extraída e execute o lançador.'),
      element('code','python3 aegis-linux/aegis.py'));
  } else {
    window.setupWifi({root, request, element, button});
    study = window.setupStudy({root, request, element, button, openBook});
    setupImport();
    setupUpdates();
    setupPower();
    window.setupControls({root, request, element, button});
    root.querySelector('#refresh').onclick = refresh;
    refresh();
  }
  render();
})();
