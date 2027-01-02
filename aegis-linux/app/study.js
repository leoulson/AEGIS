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
      calculator:'Calculadora', updates:'Atualizações', wifi:'Wi-Fi', settings:'Preferências', backup:'Recuperação',
      organizer:'Meu estudo', organize:'Organizar referência', learning:'Desempenho e avisos', practice:'Simulados', clinical:'Cálculos clínicos'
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
    let lastGrade = Promise.resolve();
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
      openBook(row.id.endsWith('#2') ? {...row,id:row.id.slice(0,-2)} : row);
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
      history.append(remember, document.createTextNode('Guardar as últimas 20 leituras e a posição no texto'));
      const examples = element('p', 'Prévia do tamanho de leitura', 'study-text');
      font.onchange = () => { root.dataset.font = font.value; };
      const picks = prefs.shortcuts.map((key, i) => {
        const label = element('label', 'Alt+' + (i + 1));
        label.append(select('Atalho ' + (i + 1), Object.entries(names).filter(([id]) =>
          ['cards','history','calculator','saved','search','updates','wifi','practice','clinical','learning'].includes(id)), key));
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
          flush();
          await lastOpen;
          await change('settings', {value});
          if (!value.remember) leave(false);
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
      flush();
      await lastOpen;
      const [rows, {items}] = await Promise.all([read('history'),read('organizer')]);
      const positions = new Map(items.map(row => [row.id, row.position]));
      if (!dialog.open || heading.textContent !== names.history) return;
      body.replaceChildren();
      if (!rows.length) return body.append(element('p','Nenhuma leitura registrada.'));
      body.append(element('h3','Continuar estudando'));
      for (const row of rows) {
        const item = button(row.title, () => fullCard(row));
        item.className = 'recent-read';
        item.append(element('small', row.category + ' · ' + new Date(row.opened).toLocaleString('pt-BR') +
          readingPercent(positions.get(row.id))));
        body.append(item);
      }
      const clear = button('Limpar histórico', () => {
        clear.disabled = true;
        const cancel = button('Cancelar', () => { controls.remove(); clear.disabled = false; clear.focus(); });
        const controls = element('div', '', 'study-actions');
        controls.append(cancel, button('Confirmar limpeza', async () => {
          try {
            leave(false);
            await lastOpen;
            await change('clear');
            body.replaceChildren(element('p', 'Histórico apagado. Os favoritos foram mantidos.'));
          } catch { note.textContent = 'Falha ao limpar o histórico.'; }
        }));
        body.append(controls);
        cancel.focus();
      });
      body.append(clear);
    }

    function readingPercent(fraction) {
      return fraction ? ' · cerca de ' + Math.round(fraction * 100) + '% do texto' : '';
    }

    function organizer({items, folders, suggestions}, recent) {
      const choices = [['review','Para revisar'], ['saved','Todos os favoritos'],
        ['unsorted','Favoritos sem pasta'], ...folders.map(name => ['folder:' + name, name])];
      const marked = items.filter(row => row.review);
      const picker = select('Lista ou pasta', choices, marked.length ? 'review' : 'saved');
      const list = element('div', '', 'study-list');
      const label = element('label', 'Lista ou pasta', 'folder-label');
      label.append(picker);
      if (recent.length && prefs.remember) {
        body.append(element('h3', 'Continuar estudando'),
          ...recent.slice(0, 3).map(entry => rowButton(items.find(row => row.id === entry.id) || entry)));
      }
      body.append(label, list);
      function rowButton(row) {
        const item = button(row.title, () => fullCard(row));
        item.className = 'recent-read';
        item.append(element('small', [row.category, row.folder, row.review && 'Para revisar']
          .filter(Boolean).join(' · ') + readingPercent(row.position)));
        return item;
      }
      function draw() {
        const rows = picker.value === 'review' ? marked : items.filter(row => row.saved &&
          (picker.value === 'saved' || (picker.value === 'unsorted' ? !row.folder : 'folder:' + row.folder === picker.value)));
        list.replaceChildren(...rows.map(rowButton));
        if (!rows.length) list.append(element('p', 'Lista vazia. Abra uma referência e escolha Organizar para criar uma pasta ou marcar uma revisão.'));
      }
      picker.onchange = draw;
      draw();
      if (suggestions.length && prefs.remember) {
        body.append(element('h3', 'Sugestões pelas suas leituras'), ...suggestions.map(rowButton));
      }
    }

    function editor({items, folders}, {book, updated}) {
      const entry = items.find(item => item.id === book.id);
      const label = element('label', 'Pasta de favoritos', 'folder-label');
      const folder = element('input', '');
      folder.type = 'text';
      folder.maxLength = 48;
      folder.placeholder = 'Escolher ou criar uma pasta';
      folder.value = entry?.folder || '';
      const options = element('datalist', '');
      options.id = 'study-folders';
      folders.forEach(name => options.append(new Option(name, name)));
      folder.setAttribute('list', options.id);
      label.append(folder);
      const review = element('input', '');
      review.type = 'checkbox';
      review.checked = Boolean(entry?.review);
      const later = element('label', '', 'remember-reading');
      later.append(review, document.createTextNode('Revisar depois'));
      const save = button('Salvar organização', async () => {
        const data = {id:book.id, folder:folder.value.trim(), review:review.checked};
        save.disabled = true;
        try {
          await change('organize', data);
          updated(data);
          if (save.isConnected) dialog.close();
        } catch {
          if (save.isConnected) note.textContent = 'Não foi possível salvar. Confira o nome da pasta e tente novamente.';
        } finally { save.disabled = false; }
      });
      body.append(element('h3', book.title), label, options,
        element('small', 'Uma pasta salva a referência nos favoritos. Apague o nome para retirá-la da pasta.'),
        later, save);
      folder.focus();
    }

    function cards(rows, reviews) {
      const byID = new Map(rows.map(row => [row.id,row]));
      const categories = [...new Set(rows.map(row => row.category))];
      const area = select('Especialidade dos flashcards',
        [['','Todas as especialidades'], ...categories.map(x => [x,x])], '');
      const grades = [['again','Errei'],['hard','Difícil'],['known','Bom'],['easy','Fácil']];
      const filter = select('Fila de estudo',
        [['all','Todos os cartões'],['smart','Pendentes e novos'],['due','Revisões pendentes'],['new','Ainda não avaliados'],
         ['again','Rever'],['hard','Difícil'],['known','Bom'],['easy','Fácil']], 'all');
      const controls = element('div', '', 'study-actions');
      const quick = element('div', '', 'study-actions quick-review');
      quick.append(element('strong','Sessão rápida'));
      const sizes = [5,10,20];
      const limits = sizes.map(n => {
        const pick = button(String(n), () => {
          filter.value = 'smart';
          start(n);
        });
        pick.setAttribute('aria-label','Até ' + n + ' cartões');
        return pick;
      });
      quick.append(...limits);
      controls.append(area, filter);
      const activity = element('div', '', 'study-activity');
      const details = element('details', '', 'study-insights');
      const card = element('article', '', 'study-case');
      card.setAttribute('aria-live', 'polite');
      const progress = element('div', '', 'study-progress');
      const result = element('div', '', 'study-result');
      result.setAttribute('role','status');
      function insights() {
        const {streak,today,due,difficult,categories} = reviews;
        activity.textContent = due + ' a revisar · ' + today + (today === 1 ? ' resposta hoje · ' : ' respostas hoje · ') +
          streak + (streak === 1 ? ' dia de estudo' : ' dias seguidos');
        details.replaceChildren(element('summary','Desempenho por especialidade'));
        const list = element('ul','');
        for (const group of categories.filter(item => item.attempts)) {
          list.append(element('li',group.category + ' · ' + group.correct + '/' +
            group.attempts + ' acertos (' + group.accuracy + '%) · ' + group.due + ' a revisar'));
        }
        details.append(list.childElementCount ? list : element('p','Avalie um cartão para acompanhar seus acertos.'));
        if (difficult.length) {
          details.append(element('h3','Temas com mais erros'));
          for (const row of difficult) {
            const item = button(row.title, () => fullCard(row));
            item.className = 'recent-read';
            item.append(element('small',row.category + ' · ' + row.errors + (row.errors === 1 ? ' erro' : ' erros')));
            details.append(item);
          }
        }
      }
      function summarize() {
        const selected = rows.filter(matches);
        const known = selected.filter(r => r.grade && r.grade !== 'again').length;
        const again = selected.filter(r => r.grade === 'again').length;
        const meter = element('progress', '');
        meter.max = selected.length || 1;
        meter.value = known + again;
        meter.setAttribute('aria-label','Cartões avaliados na especialidade');
        progress.replaceChildren(
          element('strong', (known + again) + ' / ' + selected.length + ' avaliados'), meter,
          element('span', known + ' acertos · ' + again + ' para rever · ' +
            (selected.length - known - again) + ' sem avaliação'));
      }
      body.replaceChildren(activity, details, controls, quick,
        element('small','As sessões rápidas priorizam revisões pendentes e completam a fila com cartões novos da área escolhida.'),
        progress, result, card);
      let queue, index, limit;
      const matches = row => !area.value || area.value === row.category;
      function start(max = 0) {
        limit = max;
        limits.forEach((node,i) => node.setAttribute('aria-pressed',String(limit === sizes[i])));
        index = 0;
        result.textContent = '';
        if (filter.value === 'smart' || filter.value === 'due') {
          queue = reviews.queue.filter(r => matches(r) && (filter.value === 'smart' || r.due))
            .map(r => byID.get(r.id)?.digest === r.digest ? byID.get(r.id) : null).filter(Boolean);
          if (limit) queue = queue.slice(0,limit);
        } else {
          queue = rows.filter(r => matches(r) && (filter.value === 'all' || (r.grade || 'new') === filter.value));
        }
        draw();
      }
      function draw() {
        const row = queue[index];
        summarize();
        card.replaceChildren();
        if (!row) {
          const empty = filter.value === 'smart' || filter.value === 'due' ? 'Revisões em dia' : 'Nenhum cartão nesta seleção';
          card.append(element('h3', queue.length ? 'Rodada concluída' : empty));
          if (queue.length) {
            const again = queue.filter(r => r.grade === 'again').length;
            card.append(element('p', (queue.length - again) + ' acertos · ' + again + ' para rever.'));
            const restart = button('Nova rodada', () => start(limit));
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
          const current = revision;
          async function grade(value) {
            if (area.disabled || !actions.isConnected) return;
            const inputs = [area, filter, ...limits, ...actions.children];
            for (const node of inputs) node.disabled = true;
            try {
              lastGrade = change('grade', {id:row.id, digest:row.digest, grade:value});
              const {due_at} = await lastGrade;
              if (current !== revision || !dialog.open) return;
              row.grade = value;
              result.textContent = 'Próxima revisão deste cartão em ' +
                new Date(due_at * 1000).toLocaleString('pt-BR',{dateStyle:'short', timeStyle:'short'});
              reviews = await read('reviews');
              if (current !== revision || !dialog.open) return;
              insights();
              index++;
              draw();
            } catch {
              if (current !== revision || !dialog.open) return;
              // A lost response may still mean the grade was committed. Do not resubmit.
              card.replaceChildren(element('p','Reabra os flashcards para conferir a última resposta.'));
            } finally {
              for (const node of inputs) node.disabled = false;
            }
          }
          for (const [value,label] of grades) actions.append(button(label, () => grade(value)));
          actions.append(button('Abrir ficha e fontes', () => fullCard(row)));
          const answer = element('div', '', 'study-answer');
          answer.tabIndex = -1;
          answer.append(element('h3', row.title), element('p', row.answer, 'study-text'));
          reveal.replaceWith(answer, actions);
          answer.focus();
        });
        card.append(meta, element('p', row.question, 'study-text'), status, reveal);
        if (index > 0) {
          reveal.focus({preventScroll:true});
          card.scrollIntoView({block:'start'});
        }
      }
      area.onchange = () => start(limit);
      filter.onchange = () => start();
      insights();
      start();
    }

    function field(title, control) {
      const label = element('label', title);
      label.append(control);
      return label;
    }

    function clinical(tools) {
      const picker = select('Ferramenta', tools.map(t => [t.id,t.title]), tools[0].id);
      const form = element('form', '', 'clinical-form');
      form.autocomplete = 'off';
      const info = element('section', '', 'study-case');
      body.append(element('small','Somente para estudo. Use dados fictícios. Os valores não são salvos.'),
        field('Ferramenta',picker), form, info);
      picker.parentElement.className = 'folder-label';
      function draw() {
        const tool = tools.find(t => t.id === picker.value);
        const grid = element('div', '', 'clinical-grid');
        const inputs = tool.fields.map(f => {
          const node = f.options ? select(f.label, [['','Selecione'], ...f.options], '') : element('input','');
          if (!f.options) {
            node.inputMode = 'decimal';
            node.maxLength = 24;
            node.spellcheck = false;
          }
          node.autocomplete = 'off';
          node.required = true;
          grid.append(field(f.label, node));
          return node;
        });
        const actions = element('div', '', 'study-actions');
        const run = element('button','Calcular');
        run.type = 'submit';
        actions.append(run, button('Limpar', () => { draw(); form.querySelector('input,select').focus(); }));
        const result = element('div', '', 'study-answer');
        result.tabIndex = -1;
        result.setAttribute('role','status');
        let requestId = 0;
        form.oninput = form.onchange = () => {
          requestId++;
          run.disabled = false;
          result.replaceChildren();
        };
        form.onsubmit = async event => {
          event.preventDefault();
          const id = ++requestId;
          run.disabled = true;
          const values = Object.fromEntries(tool.fields.map((f, i) => [f.id, inputs[i].value]));
          try {
            const data = await request('clinical', {id:tool.id, values});
            if (id !== requestId || !result.isConnected) return;
            result.append(element('p', data.error || data.result, 'study-text'));
          } catch {
            if (id !== requestId || !result.isConnected) return;
            result.append(element('p', 'Cálculo indisponível. Confira o serviço local.'));
          } finally { if (id === requestId) run.disabled = false; }
          result.focus();
        };
        form.replaceChildren(element('p', tool.population), grid, actions, result);
        info.replaceChildren(element('strong','Fórmula e limites'), element('p', tool.formula),
          element('p', tool.limits), element('small',tool.source + ' · Consulta em ' +
            tool.date.split('-').reverse().join('/')), element('small',tool.url));
      }
      picker.onchange = draw;
      draw();
    }

    const duration = seconds => Math.floor(seconds / 60) + ' min ' + String(seconds % 60).padStart(2,'0') + ' s';
    let examTimer;
    function performanceReport(data, current, period = 7) {
      const totals = data.totals;
      const date = day => day.slice(8) + '/' + day.slice(5,7);
      const latest = data.series.at(-1);
      const left = Math.max(0, data.goal - latest.reviews);
      const alerts = element('section','','study-case');
      alerts.append(element('strong','Avisos'),
        element('p', left ? (left === 1 ? 'Falta 1 revisão' : 'Faltam ' + left + ' revisões') + ' para a meta de hoje.' : 'Meta de hoje atingida.'),
        element('p', data.errors + (data.errors === 1 ? ' questão' : ' questões') + ' no caderno de erros.'));
      const updates = byId('updates');
      if (updates && !updates.hidden && updates.querySelector('[data-pending="true"]'))
        alerts.append(element('p', 'Atualização disponível. Confira com Alt+U.'));
      const agenda = element('section','','study-plan');
      agenda.append(element('h3','Plano de hoje'), element('p',data.plan.due +
        ' cartões para rever agora. A prioridade estima o risco de esquecimento pelo atraso e pelos erros.'));
      for (const row of data.plan.readings) {
        const go = button(row.title, () => fullCard(row));
        go.prepend(element('small',row.reason));
        agenda.append(go);
      }
      const calendar = element('div','','review-week');
      data.calendar.forEach(day => {
        const cell = element('div','');
        cell.append(element('span', date(day.day)), element('strong',day.cards));
        calendar.append(cell);
      });
      const actions = element('div','','study-actions');
      const train = button('Treinar pontos fracos', () => show('practice',{focus:true}));
      train.disabled = !data.areas.some(a => a.correct < a.attempts);
      const save = button('Exportar CSV', async () => {
        save.disabled = true;
        try {
          const result = await request('learning',{action:'export'});
          if (current === revision) note.textContent = 'Exportado em ' + result.file;
        } catch {
          if (current === revision) note.textContent = 'Falha ao exportar o desempenho.';
        } finally { save.disabled = false; }
      });
      actions.append(train,save);
      const tabs = element('div','','study-actions');
      for (const n of [7,30]) {
        const choice = button(n + ' dias',() => performanceReport(data,current,n));
        choice.setAttribute('aria-pressed',String(n === period));
        tabs.append(choice);
      }
      const bars = element('section','','study-progress');
      for (const day of data.series.slice(-period).reverse()) {
        const bar = element('progress','');
        bar.max = data.goal;
        bar.value = day.reviews;
        const caption = date(day.day) + ' · ' + day.reviews + '/' + data.goal + ' revisões · ' +
          day.correct + '/' + day.attempts + ' acertos';
        bar.setAttribute('aria-label',caption);
        bars.append(element('span',caption),bar);
      }
      body.replaceChildren(element('p',totals.sessions + ' simulados · ' + totals.correct + '/' + totals.attempts +
        ' acertos · ' + duration(totals.seconds) + ' em simulados desde a 0.4.9'),
        element('p','Leitura estimada · ' + duration(totals.reading) + ' · Total · ' +
          duration(totals.reading + totals.seconds)),actions,
        element('h3','Últimos 7 dias'),element('p',data.weekly.text),alerts,agenda,
        element('h3','Revisões agendadas · atrasadas incluídas hoje'),calendar,
        element('h3','Acertos por área · menor aproveitamento primeiro'));
      if (!data.areas.length) body.append(element('p','Conclua um simulado para iniciar a análise.'));
      for (const a of data.areas) body.append(element('p',a.area + ' · ' + a.correct + '/' + a.attempts +
        ' (' + a.accuracy + '%)'));
      body.append(tabs,bars);
    }

    function practice(data, current, focus = false) {
      const area = select('Especialidade do simulado', [['','Todas as áreas'],
        ...data.areas.map(a => [a.category, a.category + ' (' + a.total + ')'])], '');
      area.append(new Option('Treinar até três áreas de menor aproveitamento','@focus'));
      if (focus) area.value = '@focus';
      const limit = select('Limite de questões', [1,5,10,20,50,100,200].map(n => [n, 'Até ' + n]), 5);
      const onlyErrors = element('input','');
      onlyErrors.type = 'checkbox';
      onlyErrors.disabled = data.errors.length === 0;
      const label = element('label','','remember-reading');
      label.append(onlyErrors, document.createTextNode('Somente meus erros (' + data.errors.length + ')'));
      const grid = element('div','','study-grid');
      grid.append(field('Especialidade',area), field('Limite de questões',limit));
      const start = button('Iniciar simulado', async () => {
        const params = {action:'start',category:area.value === '@focus' ? '' : area.value,
          focus:area.value === '@focus',limit:Number(limit.value),errors:onlyErrors.checked};
        start.disabled = true;
        note.textContent = '';
        try {
          const exam = await request('practice',params);
          if (current !== revision || !dialog.open) return;
          if (exam.error) note.textContent = exam.error;
          else runExam(exam,current);
        } catch {
          if (current === revision) note.textContent = 'Não foi possível iniciar o simulado.';
        } finally { start.disabled = false; }
      });
      const count = element('span','', 'study-kicker');
      function updateCount() {
        if (area.value === '@focus') {
          count.textContent = 'Até ' + limit.value + ' questões de áreas com erros';
          start.disabled = false;
          return;
        }
        const available = onlyErrors.checked ? data.errors.filter(r => !area.value || r.category === area.value).length
          : area.value ? data.areas.find(a => a.category === area.value).total : data.total;
        const n = Math.min(available, Number(limit.value));
        count.textContent = n === 0 ? 'Sem questões neste filtro' : n === 1 ? '1 questão' : n + ' questões';
        start.disabled = !n;
      }
      const actions = element('div','','study-actions');
      actions.append(start,count);
      for (const control of [area,limit,onlyErrors]) control.onchange = updateCount;
      updateCount();
      body.append(element('small',data.total + ' questões para estudo · Revisão clínica pendente'), grid, label,
        actions, element('p','Erros e questões em branco entram na revisão dos flashcards. Fechar antes de concluir descarta suas respostas.'));
      if (data.errors.length) {
        const mistakes = element('details','','study-insights');
        mistakes.append(element('summary','Caderno de erros'),
          ...data.errors.map(row => button(row.title + ' · ' + row.category, () => fullCard(row))));
        body.append(mistakes);
      }
      body.append(element('h3','Últimos simulados'));
      if (!data.history.length) body.append(element('p','Nenhum simulado concluído.'));
      for (const row of data.history) {
        const record = element('div','','study-case');
        record.append(element('strong',row.score + '/' + row.total + ' · ' + row.category),
          element('small',new Date(row.finished).toLocaleString('pt-BR') + ' · ' + duration(row.seconds)));
        body.append(record);
      }
    }

    function examScreen(...nodes) {
      body.replaceChildren(...nodes);
      dialog.scrollTop = 0;
      heading.focus({preventScroll:true});
    }

    function runExam({questions,session}, current) {
      const answers = questions.map(() => null);
      const clock = element('span','','exam-clock');
      const started = performance.now();
      const elapsed = () => Math.floor((performance.now() - started) / 1000);
      const tick = () => { clock.textContent = duration(elapsed()); };
      tick();
      examTimer = setInterval(tick,1000);
      function draw(index) {
        const row = questions[index];
        const group = element('fieldset','','exam-options');
        group.append(element('legend',row.question,'study-text'));
        row.options.forEach((text,i) => {
          const radio = element('input','');
          radio.type = 'radio';
          radio.name = 'answer';
          radio.checked = answers[index] === i;
          radio.onchange = () => { answers[index] = i; };
          const label = element('label','');
          label.append(radio, document.createTextNode(text));
          group.append(label);
        });
        const actions = element('div','','study-actions');
        if (index) actions.append(button('Anterior', () => draw(index - 1)));
        actions.append(button('Limpar resposta', () => { answers[index] = null; draw(index); }));
        if (index < questions.length - 1) actions.append(button('Próxima', () => draw(index + 1)));
        else actions.append(button('Revisar e concluir', confirm));
        const top = element('div','Questão ' + (index + 1) + ' de ' + questions.length, 'study-kicker');
        top.append(clock);
        examScreen(top,group,actions);
      }
      function confirm() {
        const actions = element('div','','study-actions');
        const back = button('Voltar às questões', () => draw(0));
        const finish = button('Concluir simulado', async () => {
          finish.disabled = back.disabled = true;
          const seconds = elapsed();
          clearInterval(examTimer);
          try {
            const result = await request('practice',{action:'finish',session,answers,seconds});
            if (current !== revision || !dialog.open) return;
            if (result.error) note.textContent = result.error;
            else corrections(result,seconds);
          } catch {
            if (current === revision) note.textContent = 'Confira o histórico para verificar se o simulado foi registrado.';
          }
        });
        actions.append(back,finish);
        const skipped = answers.filter(x => x === null).length;
        const total = element('strong',(questions.length - skipped) + ' de ' + questions.length + ' respondidas');
        total.append(clock);
        examScreen(total,element('p',skipped ? skipped + ' em branco. Serão registradas como erro.' : 'Todas as questões foram respondidas.'),actions);
      }
      draw(0);
    }

    function corrections({items,total,score},seconds) {
      function draw(index) {
        const row = items[index];
        const status = row.selected === null ? 'Em branco' : row.selected === row.answer ? 'Acerto' : 'Erro';
        const card = element('section','','exam-feedback');
        card.append(element('h3',(index + 1) + ' de ' + total + ' · ' + status + ' · ' + row.title),
          element('p',row.question,'study-text'));
        row.options.forEach((text,i) => {
          const item = element('div','',i === row.answer ? 'study-answer' : 'study-case');
          const markers = [i === row.answer && 'Correta', i === row.selected && 'Sua resposta'].filter(Boolean);
          item.append(element('strong',[...markers,text].join(' · ')),element('p',row.reasons[i]));
          card.append(item);
        });
        card.append(element('p',row.explanation,'study-text'));
        const actions = element('div','','study-actions');
        if (index) actions.append(button('Anterior',() => draw(index - 1)));
        if (index < total - 1) actions.append(button('Próxima correção',() => draw(index + 1)));
        actions.append(button('Abrir ficha e fontes',() => fullCard(row)), button('Novo simulado',() => show('practice')));
        examScreen(element('strong',score + '/' + total + ' acertos · ' + duration(seconds),'study-kicker'),
          element('small','Material educacional · Revisão clínica pendente'),card,actions);
      }
      draw(0);
    }

    function backup() {
      const listing = element('section', '');
      const current = revision;
      let sequence = 0;
      async function refreshCopies() {
        const seq = ++sequence;
        try {
          const copies = await read('backups');
          if (seq !== sequence || current !== revision) return;
          listing.replaceChildren(element('h3', 'Cópias nesta pasta (' + copies.length + ')'));
          for (const file of copies.slice(0, 10)) {
            const row = element('div', '', 'study-case');
            const kind = file.automatic ? 'Automática' : 'Manual';
            const size = (file.size / 1048576).toLocaleString('pt-BR', {maximumFractionDigits: 1});
            const status = element('small', file.name);
            const verify = button('Verificar', async () => {
              verify.disabled = true;
              try {
                status.textContent = (await change('verify-backup', {name:file.name})).message;
              } catch { status.textContent = 'Cópia indisponível ou inválida. Verifique o arquivo antes de restaurar.'; }
              finally { verify.disabled = false; }
            });
            row.append(element('p', kind + ' · ' + file.date + ' · ' + size + ' MB'), verify, status);
            listing.append(row);
          }
          if (copies.length > 10) listing.append(element('p', 'Exibindo as 10 mais recentes. Confira as demais pela opção 4 no terminal.'));
        } catch { listing.textContent = 'Não foi possível listar as cópias locais.'; }
      }
      refreshCopies();
      const save = button('Criar backup verificado', async () => {
        save.disabled = true;
        try {
          flush();
          await lastOpen;
          await lastGrade.catch(() => {});
          const result = await change('backup');
          if (current !== revision) return;
          note.textContent = 'Backup verificado em ' + result.file;
          refreshCopies();
        } catch { note.textContent = 'Confira o espaço livre e a integridade do acervo.'; }
        finally { save.disabled = false; }
      });
      body.append(element('p', 'O backup inclui o acervo, favoritos, histórico, preferências, simulados e progresso dos flashcards.'),
        save, listing, element('h3','Restaurar sem internet'),
        element('p', 'Feche o AEGIS. Na pasta extraída do pacote, execute no terminal como usuário comum.'),
        element('code','python3 aegis-linux/aegis.py --recovery'),
        element('p','Escolha um backup, uma versão anterior ou a opção 3 para reparar fichas da mesma edição. Confira os caminhos antes de confirmar. Se utiliza um banco personalizado, passe também --db com o caminho dele.'));
    }

    async function show(action, context) {
      const current = ++revision;
      clearInterval(examTimer);
      dialog.scrollTop = 0;
      heading.textContent = names[action];
      body.replaceChildren();
      note.textContent = '';
      dialog.showModal();
      heading.focus();
      try {
        if (['practice','clinical','learning'].includes(action)) {
          const data = await request(action);
          if (current !== revision || !dialog.open) return;
          if (action === 'practice') practice(data, current, context?.focus);
          else if (action === 'learning') performanceReport(data, current);
          else clinical(data);
        }
        if (action === 'history') await history();
        if (action === 'organizer' || action === 'organize') {
          flush();
          await lastOpen;
          const [data, recent] = await Promise.all([read('organizer'),action === 'organizer' ? read('history') : []]);
          if (current !== revision || !dialog.open) return;
          if (action === 'organizer') organizer(data, recent);
          else editor(data, context);
        }
        if (action === 'settings') settings();
        if (action === 'backup') backup();
        if (action === 'cards') {
          await lastGrade.catch(() => {});
          const [rows, reviews] = await Promise.all([read('cards'),read('reviews')]);
          if (current === revision && dialog.open) cards(rows, reviews);
        }
      } catch {
        if (current === revision && dialog.open) note.textContent = 'Seção indisponível. Confira o diagnóstico do acervo.';
      }
    }

    dialog.onclose = () => {
      if (dialog.open) return;
      revision++;
      clearInterval(examTimer);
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
    // Serialize history and progress writes so a quick reopen sees the latest position.
    const configured = read('settings').then(apply).catch(() => apply(prefs));
    let active;
    function flush() {
      if (!active) return;
      clearTimeout(active.timer);
      const {id, position} = active;
      if (!prefs.remember || position == null) return;
      active.position = null;
      lastOpen = lastOpen.then(() => change('position', {id, position})).catch(() => {
        byId('study-error').textContent = 'Não foi possível salvar a posição no texto.';
      });
    }
    function elapsed() {
      if (!active || active.start == null) return;
      const seconds = Math.min(1800,Math.floor((performance.now() - active.start) / 1000));
      active.start = null;
      if (prefs.remember && seconds > 0)
        lastOpen = lastOpen.then(() => change('reading-time',{seconds})).catch(() => {});
    }
    function leave(save = true) {
      if (!active) return;
      if (save) { elapsed(); flush(); }
      clearTimeout(active.timer);
      active.pane.onscroll = null;
      active = null;
    }
    function track(id, pane) {
      const current = {id, pane, start:performance.now()};
      active = current;
      pane.onscroll = () => {
        const range = pane.scrollHeight - pane.clientHeight;
        if (!prefs.remember || range <= 0 || pane.scrollTop === current.restored) return;
        current.restored = null;
        current.moved = true;
        current.position = Math.max(0, Math.min(1, pane.scrollTop / range));
        clearTimeout(current.timer);
        current.timer = setTimeout(flush, 800);
      };
      lastOpen = lastOpen.then(async () => {
        await configured;
        if (!prefs.remember) return;
        const {position} = await change('open', {id});
        if (active === current && !current.moved && position > 0) {
          pane.scrollTop = (pane.scrollHeight - pane.clientHeight) * position;
          current.restored = pane.scrollTop;
        }
      }).catch(() => {
        byId('study-error').textContent = 'Não foi possível registrar a leitura.';
      });
    }
    window.addEventListener('pagehide', () => { elapsed(); flush(); });
    document.addEventListener('visibilitychange', () => {
      if (document.hidden) { elapsed(); flush(); }
      else if (active) active.start = performance.now();
    });
    return {track, leave, savePending: () => { flush(); return Promise.all([lastOpen, lastGrade.catch(() => {})]); }, edit: (book, updated) => show('organize', {book, updated})};
  };
})();
