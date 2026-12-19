(() => {
  'use strict';
  window.setupWifi = ({root, request, element, button}) => {
    const dialog = root.querySelector('#wifi-dialog');
    const trigger = root.querySelector('#show-wifi');
    const content = dialog.querySelector('#wifi-body');
    const message = dialog.querySelector('#wifi-status');
    const heading = dialog.querySelector('h2');
    const names = {'wpa-psk':'WPA2 Pessoal', sae:'WPA3 Pessoal', open:'Aberta',
      enterprise:'Empresarial', unsupported:'Segurança não suportada'};
    let device = '';
    let revision = 0;
    const group = (...nodes) => {
      const row = element('div', '', 'wifi-row');
      row.append(...nodes);
      return row;
    };
    function checkbox(label, checked = false) {
      const control = element('input','');
      control.type = 'checkbox';
      control.checked = checked;
      const wrap = element('label', '', 'wifi-check');
      wrap.append(control,document.createTextNode(label));
      return [control,wrap];
    }
    function pick(label, options, value) {
      const select = element('select','');
      select.setAttribute('aria-label', label);
      options.forEach(([id, text]) => select.append(new Option(text,id)));
      select.value = value;
      return select;
    }
    function clear() {
      const field = content.querySelector('#wifi-password');
      if (field) field.value = '';
      content.replaceChildren();
    }
    const back = () => action('status');
    function screen(title, ...nodes) {
      clear();
      message.textContent = '';
      content.append(element('h3',title), ...nodes);
      dialog.scrollTop = 0;
    }
    function confirm(title, explanation, key, data) {
      const cancel = button('Cancelar', back);
      screen(title, element('p',explanation),
        group(cancel,button('Confirmar', () => action(key,{...data,confirm:true}))));
      cancel.focus();
    }
    function connect(network) {
      const hidden = !network;
      const name = element('input','');
      name.setAttribute('aria-label','Nome da rede');
      name.maxLength = 32;
      name.autocomplete = 'off';
      const security = pick('Segurança', ['wpa-psk','sae','open'].map(k=>[k,names[k]]), 'wpa-psk');
      const mode = () => hidden ? security.value : network.mode;
      const secret = element('input','');
      secret.id = 'wifi-password';
      secret.type = 'password';
      secret.autocomplete = 'new-password';
      secret.spellcheck = false;
      secret.maxLength = 64;
      secret.setAttribute('aria-label','Senha da rede');
      const [visible,show] = checkbox('Mostrar senha');
      visible.onchange = () => { secret.type = visible.checked ? 'text' : 'password'; };
      const [remember,save] = checkbox('Salvar no Linux e conectar automaticamente');
      const warning = element('p','Rede aberta, sem proteção por senha. Confirme apenas se reconhecer esta rede. A conexão será temporária.');
      const fields = element('div','', 'wifi-fields');
      fields.append(element('p','Senha da rede'),secret,show,save);
      const submit = button('Conectar', () => {
        const value = hidden ? name.value : network.name;
        if (!value.trim() || new TextEncoder().encode(value).length > 32) {
          message.textContent = 'Informe uma rede com até 32 bytes.';
          name.focus();
          return;
        }
        if (mode() !== 'open' && !secret.value) {
          message.textContent = 'Informe a senha da rede.';
          secret.focus();
          return;
        }
        action('connect',{name:value,hidden,mode:mode(),password:secret.value,remember:remember.checked});
      });
      secret.onkeydown = e => { if (e.key === 'Enter') {e.preventDefault(); submit.click();} };
      security.onchange = () => {
        const open = mode() === 'open';
        fields.hidden = open;
        warning.hidden = !open;
        secret.value = '';
        secret.type = 'password';
        visible.checked = remember.checked = false;
        submit.textContent = open ? 'Conectar sem senha' : 'Conectar';
      };
      security.onchange();
      screen(hidden ? 'Rede oculta' : network.name,
        ...(hidden ? [element('p','Nome da rede e segurança'),group(name,security)] : [element('p',names[mode()])]),
        warning,fields,group(button('Cancelar', back),submit));
      (hidden ? name : mode()==='open' ? submit : secret).focus();
    }
    function render(state) {
      device = state.device;
      const refresh = button('Atualizar lista',back);
      const controls = group(refresh);
      if (state.devices.length > 1) {
        const picker = pick('Adaptador',state.devices.map(d=>[d,d]),device);
        picker.onchange = () => { device = picker.value; back(); };
        controls.prepend(picker);
      }
      if (state.hardware) {
        controls.append(button(state.enabled ? 'Desativar Wi-Fi' : 'Ativar Wi-Fi', () => {
          if (state.enabled) confirm('Desativar Wi-Fi?','Todos os adaptadores Wi-Fi deste dispositivo serão desligados.','radio',{enabled:false});
          else action('radio',{enabled:true,confirm:true});
        }));
      }
      clear();
      const active = state.networks.find(n=>n.active);
      const ready = state.enabled && state.hardware && state.managed;
      const description = !state.hardware ? 'Bloqueado pelo dispositivo' : !state.enabled ? 'Wi-Fi desativado'
        : !state.managed ? 'Adaptador fora do controle do NetworkManager' : state.connected ?
          'Conectado · ' + (active?.name || 'Wi-Fi') : state.active !== '/' ? 'Conexão em andamento' : 'Desconectado';
      const info = element('div','','wifi-summary');
      info.append(element('strong',description),element('div',device + ' · O acervo funciona sem internet.'));
      if (state.active !== '/' && ready) info.append(button('Desconectar', () =>
        confirm('Desconectar deste Wi-Fi?', 'O perfil salvo será mantido.', 'disconnect',{active:state.active})));
      content.append(info,controls);
      if (ready) {
        content.append(group(element('h3','Redes disponíveis'), button('Buscar redes',()=>action('scan'))));
        if (!state.networks.length) content.append(element('p','Nenhuma rede visível. Faça uma busca ou confira o país da WLAN no Linux.'));
        for (const row of state.networks) {
          const item = element('div','','wifi-item');
          const details = element('div','');
          const signal = element('meter','');
          signal.min=0; signal.max=100; signal.value=row.signal;
          signal.setAttribute('aria-label','Sinal de ' + row.name);
          details.append(element('strong',row.name),group(signal,
            element('span',row.signal + '% · ' + names[row.mode])));
          item.append(details);
          if (row.active) item.append(element('span',state.connected ? 'Conectada' : 'Conectando…'));
          else if (['wpa-psk','sae','open'].includes(row.mode)) {
            const label = state.saved.some(s=>s.name===row.name) ? 'Novo perfil' : 'Conectar';
            const open = button(label,()=>connect(row));
            open.setAttribute('aria-label',label + ' · ' + row.name);
            item.append(open);
          } else item.append(element('small','Use um perfil salvo ou configure pelo Linux.'));
          content.append(item);
        }
        content.append(button('Adicionar rede oculta',()=>connect(null)));
      }
      if (state.saved.length) {
        content.append(element('h3','Redes salvas no Linux'));
        for (const saved of state.saved) {
          const item = element('div','','wifi-item');
          const actions = group();
          if (saved.available && !saved.active && ready)
            actions.append(button('Usar perfil',()=>action('saved',{uuid:saved.uuid})));
          actions.append(button('Esquecer',()=>confirm('Esquecer ' + saved.label + '?',
            'Isso exclui o perfil do Linux e pode interromper a conexão. Outros usuários de um perfil compartilhado também serão afetados.',
            'forget',{uuid:saved.uuid})));
          item.append(element('strong',saved.label + (saved.active?' · em uso':'')),
            element('small',saved.automatic ? 'Reconexão automática' : 'Conexão manual'),actions);
          content.append(item);
        }
      }
      dialog.scrollTop = 0;
      heading.focus();
    }
    async function action(key, fields = {}) {
      const token = ++revision;
      clear();
      message.textContent = key==='scan' ? 'Procurando redes…' : ['saved','connect'].includes(key)
        ? 'Conectando… O Linux pode pedir autorização.' : 'Consultando o Linux…';
      heading.focus();
      try {
        const pending = request('wifi',{action:key,device,...fields});
        delete fields.password;
        const result = await pending;
        if (result.connected) window.dispatchEvent(new Event('aegis-connected'));
        if (!dialog.open || token!==revision) return;
        if (key!=='status' && !result.error) {
          message.textContent = result.message;
          if (key==='radio' || key==='disconnect') await new Promise(resolve=>setTimeout(resolve,750));
        }
        const state = key==='status' ? result : await request('wifi',{action:'status',device});
        if (!dialog.open || token!==revision) return;
        message.textContent = result.error || state.error || result.message || '';
        if (!state.error) return render(state);
      } catch {
        if (!dialog.open || token!==revision) return;
        message.textContent='Serviço de rede indisponível. O acervo continua acessível.';
      }
      content.append(button('Tentar novamente',back));
    }
    dialog.onclose = () => { if (!dialog.open) { revision++; clear(); message.textContent=''; } };
    dialog.querySelector('#wifi-close').onclick = () => dialog.close();
    trigger.hidden=false;
    trigger.onclick = () => { dialog.showModal(); back(); };
    document.addEventListener('keydown',e => {
      if (e.altKey && !e.ctrlKey && !e.repeat && e.key.toLowerCase()==='w' && !root.querySelector('dialog[open]')) {
        e.preventDefault();
        trigger.click();
      }
    });
  };
})();
