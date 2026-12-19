(() => {
  'use strict';

  window.setupStudy = ({root, request, element, button, openBook}) => {
    const byId = id => root.querySelector('#' + id);
    const dialog = byId('study-dialog');
    const body = byId('study-content');
    const heading = byId('study-title');
    const quick = byId('home-tools');
    const note = byId('study-note');
    const names = {
      cards:'Flashcards', history:'Leituras', saved:'Salvos', search:'Busca',
      calculator:'Calculadora', updates:'Atualizações', wifi:'Wi-Fi', settings:'Preferências', backup:'Recuperação'
    };
    const read = page => request('study?page=' + page);
    const change = (action, fields = {}) => request('study', {action, ...fields});
    const select = (label, options, value) => {
      const node = element('select', '');
      node.setAttribute('aria-label', label);
      options.forEach(([id, text]) => node.append(new Option(text, id)));
      node.value = value;
      return node;
    };
    let prefs = {font:100, shortcuts:['cards','history','calculator'], remember:true};
    let lastOpen = Promise.resolve();
    let revision = 0;

    function launch(action) {
      if (action === 'wifi') return byId('show-wifi').click();
      if (action === 'calculator') return byId('open-medication').click();
      if (action === 'updates') return byId('show-updates').click();
      if (action === 'saved') return root.querySelector('[data-nav="saved"]').click();
      if (action === 'search') {
        root.querySelector('[data-nav="all"]').click();
        return byId('aegis-search').focus();
      }
      show(action);
    }

    function apply(settings) {
      prefs = settings;
      root.dataset.contrast = String(Boolean(prefs.contrast));
      root.dataset.font = String(prefs.font);
      quick.replaceChildren(...prefs.shortcuts.map((action, i) => {
        const shortcut = button(names[action], () => launch(action));
        shortcut.prepend(element('kbd', 'Alt+' + (i + 1)));
        shortcut.setAttribute('aria-keyshortcuts', 'Alt+' + (i + 1));
        return shortcut;
      }));
      quick.hidden = false;
    }

    function fullCard(row) {
      dialog.close();
      if (byId('medication') && !byId('medication').hidden) {
        root.querySelector('[data-nav="all"]').click();
      }
      openBook(row);
    }

    function settings() {
      const font = select('Tamanho do texto', [100,115,130,150].map(x => [x, x + '%']), prefs.font);
      const remember = element('input', '');
      remember.type = 'checkbox';
      remember.checked = prefs.remember;
      const contrast = element('input','');
      contrast.type = 'checkbox';
      contrast.checked = Boolean(prefs.contrast);
      contrast.onchange = () => { root.dataset.contrast = String(contrast.checked); };
      const high = element('label','','remember-reading');
      high.append(contrast, document.createTextNode('Alto contraste'));
      const history = element('label', '', 'remember-reading');
      history.append(remember, document.createTextNode('Guardar as últimas 20 leituras'));
      const examples = element('p', 'Prévia do tamanho de leitura', 'study-text');
      font.onchange = () => { root.dataset.font = font.value; };
      const picks = prefs.shortcuts.map((key, i) => {
        const label = element('label', 'Alt+' + (i + 1));
        label.append(select('Atalho ' + (i + 1), Object.entries(names).slice(0,7), key));
        return label;
      });
      const grid = element('div', '', 'study-grid');
      grid.append(...picks);
      const save = button('Salvar preferências', async () => {
        const shortcuts = picks.map(label => label.querySelector('select').value);
        if (new Set(shortcuts).size !== 3) {
          note.textContent = 'Escolha três atalhos diferentes.';
          return;
        }
        const value = {font:Number(font.value), shortcuts, remember:remember.checked};
        if (contrast.checked) value.contrast = true;
        save.disabled = true;
        try {
          await change('settings', {value});
          apply(value);
          note.textContent = 'Preferências salvas neste dispositivo.';
        } catch {
          note.textContent = 'Não foi possível salvar as preferências.';
        } finally { save.disabled = false; }
      });
      body.append(element('h3', 'Tamanho do texto'), font, examples, high,
        element('h3','Atalhos da tela inicial'), grid, history, save);
    }

    async function history() {
      await lastOpen;
      const rows = await read('history');
      if (!dialog.open || heading.textContent !== names.history) return;
      body.replaceChildren();
      if (!rows.length) return body.append(element('p','Nenhuma leitura registrada.'));
      for (const row of rows) {
        const item = button(row.title, () => fullCard(row));
        item.className = 'recent-read';
        item.append(element('small', row.category + ' · ' + new Date(row.opened).toLocaleString('pt-BR')));
        body.append(item);
      }
      const clear = button('Limpar histórico', () => {
        clear.disabled = true;
        const cancel = button('Cancelar', () => { controls.remove(); clear.disabled = false; clear.focus(); });
        const controls = element('div', '', 'study-actions');
        controls.append(cancel, button('Confirmar limpeza', async () => {
          try {
            await change('clear');
            body.replaceChildren(element('p', 'Histórico apagado. Os favoritos foram mantidos.'));
          } catch { note.textContent = 'Falha ao limpar o histórico.'; }
        }));
        body.append(controls);
        cancel.focus();
      });
      body.append(clear);
    }

    function cards(rows) {
      const categories = [...new Set(rows.map(row => row.category))];
      const area = select('Especialidade dos flashcards',
        [['','Todas as especialidades'], ...categories.map(x => [x,x])], '');
      const filter = select('Fila de estudo',
        [['all','Todos os cartões'],['new','Ainda não avaliados'],['again','Rever'],['known','Já sei']], 'all');
      const controls = element('div', '', 'study-actions');
      controls.append(area, filter);
      const card = element('article', '', 'study-case');
      card.setAttribute('aria-live', 'polite');
      const progress = element('div', '', 'study-progress');
      progress.setAttribute('aria-live','polite');
      function summarize() {
        const selected = rows.filter(r => !area.value || area.value === r.category);
        const known = selected.filter(r => r.grade === 'known').length;
        const again = selected.filter(r => r.grade === 'again').length;
        const meter = element('progress', '');
        meter.max = selected.length || 1;
        meter.value = known + again;
        meter.setAttribute('aria-label','Cartões avaliados na especialidade');
        progress.replaceChildren(
          element('strong', (known + again) + ' / ' + selected.length + ' avaliados'), meter,
          element('span', known + ' já sei · ' + again + ' para rever · ' +
            (selected.length - known - again) + ' sem avaliação'));
      }
      body.replaceChildren(controls, progress, card);
      let queue, index, round = 0;
      function start() {
        round++;
        index = 0;
        queue = rows.filter(r => (!area.value || area.value === r.category)
          && (filter.value === 'all' || (r.grade || 'new') === filter.value));
        draw();
      }
      function draw() {
        const row = queue[index];
        summarize();
        card.replaceChildren();
        if (!row) {
          card.append(element('h3', queue.length ? 'Rodada concluída' : 'Nenhum cartão nesta seleção'));
          if (queue.length) {
            const again = queue.filter(r => r.grade === 'again').length;
            card.append(element('p', (queue.length - again) + ' marcados como aprendidos · ' + again + ' para rever.'));
            const restart = button('Nova rodada', start);
            card.append(restart);
            restart.focus();
          }
          return;
        }
        const meta = element('p', row.category + ' · ' + (index + 1) + ' de ' + queue.length, 'study-kicker');
        const status = element('p', row.status === 'pending' ? 'Estudo · revisão clínica pendente' :
          'Estudo · revisão declarada pelo editor', 'meta');
        const reveal = button('Mostrar resposta', () => {
          const actions = element('div', '', 'study-actions');
          const current = round;
          async function grade(value) {
            for (const button of actions.children) button.disabled = true;
            try {
              await change('grade', {id:row.id, digest:row.digest, grade:value});
              row.grade = value;
              if (card.isConnected) summarize();
              if (round === current && card.isConnected) {
                index++;
                draw();
              }
            } catch {
              if (!card.isConnected || round !== current) return;
              note.textContent = 'Não foi possível registrar a resposta. Reabra os flashcards.';
              for (const button of actions.children) button.disabled = false;
            }
          }
          const retry = button('Rever', () => grade('again'));
          actions.append(retry, button('Já sei', () => grade('known')),
                         button('Abrir ficha e fontes', () => fullCard(row)));
          const answer = element('div', '', 'study-answer');
          answer.tabIndex = -1;
          answer.append(element('h3', row.title), element('p', row.answer, 'study-text'));
          reveal.replaceWith(answer, actions);
          answer.focus();
        });
        card.append(meta, element('p', row.question, 'study-text'), status, reveal);
        if (index > 0) reveal.focus();
      }
      area.onchange = filter.onchange = start;
      start();
    }

    function backup() {
      const save = button('Criar backup verificado', async () => {
        save.disabled = true;
        try {
          const result = await change('backup');
          note.textContent = 'Backup verificado em ' + result.file;
        } catch { note.textContent = 'Confira o espaço livre e a integridade do acervo.'; }
        finally { save.disabled = false; }
      });
      body.append(element('p', 'O backup inclui o acervo, favoritos, histórico, preferências e progresso dos flashcards.'),
        save, element('h3','Restaurar sem internet'),
        element('p', 'Feche o AEGIS. Na pasta extraída do pacote, execute no terminal como usuário comum.'),
        element('code','python3 aegis-linux/aegis.py --recovery'),
        element('p','Escolha um backup, uma versão anterior ou a opção 3 para reparar fichas da mesma edição. Confira os caminhos antes de confirmar. Se utiliza um banco personalizado, passe também --db com o caminho dele.'));
    }

    async function show(action) {
      const current = ++revision;
      heading.textContent = names[action];
      body.replaceChildren();
      note.textContent = '';
      dialog.showModal();
      heading.focus();
      try {
        if (action === 'history') await history();
        if (action === 'settings') settings();
        if (action === 'backup') backup();
        if (action === 'cards') {
          const rows = await read('cards');
          if (current === revision && dialog.open) cards(rows);
        }
      } catch { note.textContent = 'Seção indisponível. Confira o diagnóstico do acervo.'; }
    }

    dialog.onclose = () => {
      if (dialog.open) return;
      revision++;
      body.replaceChildren();
      root.dataset.contrast = String(Boolean(prefs.contrast));
      root.dataset.font = String(prefs.font);
    };
    byId('study-close').onclick = () => dialog.close();
    for (const node of root.querySelectorAll('[data-study]')) {
      node.hidden = false;
      node.onclick = () => show(node.dataset.study);
    }
    document.addEventListener('keydown', event => {
      if (!event.altKey || event.ctrlKey || event.repeat || root.querySelector('dialog[open]')) return;
      const n = ['Digit1','Digit2','Digit3'].indexOf(event.code);
      if (n >= 0) {
        event.preventDefault();
        launch(prefs.shortcuts[n]);
      }
    });
    read('settings').then(apply).catch(() => apply(prefs));
    return id => {
      if (prefs.remember) lastOpen = lastOpen.then(() => change('open', {id})).catch(() => {
        byId('study-error').textContent = 'Não foi possível registrar a leitura.';
      });
    };
  };
})();
