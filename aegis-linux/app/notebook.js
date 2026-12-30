(() => {
  'use strict';
  const trigger = document.getElementById('open-notebook');
  if (!trigger || location.protocol === 'file:') return;
  trigger.hidden = false;
  const node = (type, text = '') => {
    const result = document.createElement(type);
    result.textContent = text;
    return result;
  };
  const dialog = node('dialog');
  dialog.style.cssText = 'width:min(94vw,560px);max-height:90vh;padding:20px;color:var(--ink);background:var(--panel);border:1px solid var(--line);border-radius:12px';
  document.getElementById('aegis-library').append(dialog);
  const status = node('p');
  status.setAttribute('role', 'status');
  status.style.overflowWrap = 'anywhere';
  const close = node('button', 'Fechar');
  const request = async body => {
    const response = await fetch('notebook', body ? {method:'POST',
      headers:{'Content-Type':'application/json'},body:JSON.stringify(body)} : {});
    if (!response.ok) throw Error('Não foi possível acessar o caderno local.');
    const result = await response.json();
    if (result.error) throw Error(result.error);
    return result;
  };
  trigger.addEventListener('click', async () => {
    if (dialog.open) return;
    const heading = node('h2', 'Meu caderno');
    close.style.float = 'right';
    let dirty = false;
    const discard = () => !dirty || confirm('Descartar alterações não salvas?');
    dialog.oncancel = event => { if (!discard()) event.preventDefault(); };
    close.onclick = () => { if (discard()) dialog.close(); };
    status.textContent = 'Abrindo…';
    dialog.replaceChildren(close, heading, status);
    dialog.showModal();
    try {
      const data = await request();
      if (!data.items.length) throw Error('O acervo não tem fichas disponíveis.');
      const chart = node('div');
      chart.style.cssText = 'display:grid;grid-template-columns:repeat(7, 1fr);margin:8px 0;text-align:center;gap:4px';
      const bars = data.week.map(({day,count}) => {
        const bar = node('progress');
        bar.style.cssText = 'width:100%;display:block;accent-color:var(--accent)';
        const box = node('div',day);
        box.append(bar,node('strong',count));
        chart.append(box);
        return bar;
      });
      dialog.append(node('p','Revisões por dia · últimos 7 dias'),chart);
      const field = (title,tag) => {
        const label = node('label',title);
        const control = node(tag);
        control.style.cssText = 'display:block;width:100%;padding:8px;border:1px solid var(--line);background:var(--paper);color:inherit;border-radius:6px;margin:3px 0 9px';
        label.append(control);
        dialog.append(label);
        return control;
      };
      const goal = field('Meta diária de revisões','input');
      Object.assign(goal, {type:'number',min:'1',max:'100',value:data.goal});
      const draw = () => bars.forEach((bar,i) => {
        bar.max = Number(goal.value) || 1;
        bar.value = data.week[i].count;
      });
      draw();
      const menu = field('Ficha de estudo','select');
      data.items.forEach(item => menu.append(new Option(item.title,item.id)));
      const highlight = field('Destaque','input');
      highlight.maxLength = 240;
      const note = field('Anotações · não inclua dados de pacientes','textarea');
      note.maxLength = 1500;
      note.rows = 4;
      let current;
      function load() {
        current = data.items[menu.selectedIndex];
        note.value = current.note;
        highlight.value = current.highlight;
        goal.value = data.goal;
        draw();
        dirty = false;
        status.textContent = '';
      }
      load();
      menu.onchange = () => {
        if (discard()) load();
        else menu.value = current.id;
      };
      for (const input of [note,highlight,goal]) input.oninput = () => {
        dirty = true;
        status.textContent = 'Alterações não salvas';
        draw();
      };
      const save = node('button','Salvar');
      const exportButton = node('button','Exportar salvos em TXT');
      const actions = node('div');
      actions.className = 'study-actions';
      actions.append(save,exportButton);
      dialog.append(actions,status);
      async function run(exporting) {
        const controls = [save,exportButton,menu,highlight,note,goal];
        controls.forEach(c => c.disabled = true);
        try {
          if (exporting) {
            status.textContent = 'Salvo em ' + (await request({export:true})).file;
          } else {
            const values = {doc:current.id,note:note.value,highlight:highlight.value,goal:Number(goal.value)};
            await request(values);
            Object.assign(current,values);
            data.goal = values.goal;
            dirty = false;
            status.textContent = 'Caderno salvo.';
          }
        } catch (error) { status.textContent = error.message; }
        finally { controls.forEach(c => c.disabled = false); }
      }
      save.onclick = () => run(false);
      exportButton.onclick = () => run(true);
    } catch (error) { status.textContent = error.message; }
  });
})();
