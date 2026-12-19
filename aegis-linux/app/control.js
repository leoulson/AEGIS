(() => {
  'use strict';
  window.setupControls = ({root, request, element, button}) => {
    const find = id => root.querySelector('#' + id);
    const dialog = find('control-dialog');
    const content = find('ctl-content');
    const status = find('ctl-status');
    const title = find('ctl-title');
    const clock = find('os-time');
    const trigger = find('show-control');
    const reload = find('ctl-refresh');
    const row = (...items) => {
      const wrap = element('div','','ctl-row');
      wrap.append(...items);
      return wrap;
    };
    const hint = text => element('p',text);
    const describe = (node,label) => {node.setAttribute('aria-label',label); return node;};
    const go = (label, query) => button(label, () => {
      dialog.close();
      root.querySelector(query).click();
    });
    const choice = (label,values,selected) => {
      const select = describe(element('select',''), label);
      for (const [value,name] of values) select.add(new Option(name,value,false,selected===value));
      return select;
    };
    const gib = n => (n / 1073741824).toLocaleString('pt-BR',{maximumFractionDigits:2}) + ' GiB';
    let sequence = 0;
    let busy = false;
    let zone;
    function tick() {
      clock.textContent = new Date().toLocaleTimeString('pt-BR',{hour:'2-digit',minute:'2-digit',timeZone:zone});
      clock.hidden = false;
    }
    tick();
    setInterval(tick,15000);
    function apply(state) {
      root.dataset.theme=state.theme;
      root.dataset.embedded=String(Boolean(state.embedded));
      if (state.zone) {
        zone = state.zone;
        try { tick(); } catch { zone=undefined; tick(); }
      }
    }
    function confirmAction(label,action,value,warning) {
      const node = button(label, () => {
        if (!warning) return sync(action,value);
        const cancel = button('Voltar', () => {ask.remove(); node.hidden=false; node.focus();});
        const yes = button('Confirmar', () => sync(action,value));
        const ask = row(hint(warning),cancel,yes);
        node.hidden=true;
        node.after(ask);
        cancel.focus();
      });
      node.dataset.control=action;
      return node;
    }
    function slider(card,label,action,value,min) {
      const input = describe(element('input',''),label);
      input.type='range';
      input.min=min;
      input.max=100;
      input.value=Math.max(min,value);
      const text=element('strong',label+' · '+value+'%');
      input.oninput=()=>{text.textContent=label+' · '+input.value+'%';};
      const save = button('Aplicar '+label.toLowerCase(),()=>sync(action,Number(input.value)));
      save.dataset.control=action;
      card.append(row(text,input,save));
    }
    function render(s) {
      apply(s);
      const first=Boolean(s.image && !s.setup);
      title.textContent=first?'Boas-vindas ao AEGIS OS':'Central de configurações';
      content.replaceChildren(element('div', (s.image?'AEGIS OS '+s.image:'Linux')+
        '  ·  Aplicativo '+s.version+'  ·  Português (Brasil)','ctl-key'));
      if (first) content.append(hint('Confira teclado, horário e rede. Você pode estudar offline e alterar tudo depois em Sistema.'));
      const grid=element('div','','ctl-grid');
      content.append(grid);
      function group(name) {
        const card=element('section','','ctl-card');
        card.append(element('h3',name));
        grid.append(card);
        return card;
      }
      const net=group('Conexões');
      net.append(hint('Ethernet · '+s.ethernet),hint('Wi-Fi · '+s.hardware.interfaces_wifi+' adaptador(es)'),
        row(go('Configurar Wi-Fi','#show-wifi')));
      if (s.bluetooth===null) net.append(hint('Bluetooth indisponível. Confira o adaptador USB e o BlueZ.'));
      else {
        net.append(row(confirmAction(s.bluetooth?'Desligar Bluetooth':'Ligar Bluetooth','bluetooth',!s.bluetooth,
          s.bluetooth?'O teclado ou outro dispositivo Bluetooth poderá ser desconectado.':null)));
        if (s.bluetooth) net.append(s.manager ? row(confirmAction('Parear dispositivos','pair',true)) :
          hint('Para parear dispositivos, instale o Blueman no Linux.'));
      }
      const screen=group('Tela e teclado');
      const theme=choice('Tema',[['system','Tema do sistema'],['light','Claro'],['dark','Escuro']],s.theme);
      screen.append(row(theme,button('Aplicar tema',()=>sync('theme',theme.value))));
      if (s.keyboard) {
        const keyboard=choice('Teclado',[['br','Brasil · ABNT2'],['us','Inglês · EUA'],['pt','Portugal'],['es','Espanhol']],s.layout);
        screen.append(row(keyboard,button('Aplicar teclado',()=>sync('layout',keyboard.value))));
      } else screen.append(hint('O layout do teclado é gerenciado pelo Linux nesta sessão.'));
      if (s.brightness!==null) slider(screen,'Brilho','brightness',s.brightness,5);
      else screen.append(hint('Brilho indisponível neste monitor. Use os controles físicos da tela.'));
      screen.append(row(go('Texto e contraste','[data-study="settings"]')));
      const time=group('Data e hora');
      time.append(hint(new Date().toLocaleString('pt-BR',{timeZone:zone})+' · '+(s.zone||'Fuso do Linux')));
      if (s.zone) {
        const choices=s.zones.includes(s.zone)?s.zones:[s.zone,...s.zones];
        const zones=choice('Fuso horário',choices.map(z=>[z,z.replaceAll('_',' ')]),s.zone);
        time.append(row(zones,button('Aplicar fuso',()=>sync('zone',zones.value))));
      }
      if (s.ntp) {
        time.append(row(confirmAction(s.ntp==='yes'?'Desativar hora automática':'Ativar hora automática','ntp',
          s.ntp!=='yes','A configuração afeta o relógio de todo o dispositivo.')));
        if (s.ntp==='no') {
          const manual=describe(element('input',''),'Data e hora locais');
          manual.type='datetime-local';
          time.append(row(manual,button('Ajustar relógio',()=>{
            if (!manual.value) {manual.focus();return;}
            const stamp=manual.value;
            const ok=button('Confirmar horário',()=>sync('time',stamp));
            const cancel=button('Voltar',()=>{ask.remove();manual.disabled=false;manual.focus();});
            if (manual.disabled) return;
            manual.disabled=true;
            const ask=row(hint('O horário '+stamp.replace('T',' ')+' afeta certificados e registros.'),cancel,ok);
            time.append(ask);
            cancel.focus();
          })));
        }
      } else time.append(hint('Controle de sincronização indisponível nesta sessão.'));
      const audio=group('Som');
      if (s.volume===null) audio.append(hint('Nenhuma saída com controle de volume ALSA foi encontrada.'));
      else {
        audio.append(hint('Saída padrão · '+s.audio));
        slider(audio,'Volume','volume',s.volume,0);
      }
      const disk=group('Armazenamento');
      const meter=describe(element('progress',''),'Espaço utilizado');
      meter.max=s.storage.total;
      meter.value=s.storage.total-s.storage.free;
      disk.append(hint(gib(s.storage.free)+' livres de '+gib(s.storage.total)),meter,
        hint('Banco de estudo · '+(s.storage.database/1048576).toFixed(1).replace('.',',')+' MiB'),
        row(go('Backup e recuperação','[data-study="backup"]')));
      const device=group('Sobre o dispositivo');
      device.append(hint(s.hardware.modelo),hint('Python · '+s.hardware.bits_python+' bits'),
        hint(s.hardware.assinatura_obrigatoria?'Assinatura de atualização exigida':'Canal sem chave oficial configurada'),
        row(go('Atualizar aplicativo','#show-updates'),button('Diagnóstico',()=>{
          dialog.close();
          if (!find('medication')?.hidden) root.querySelector('[data-nav="all"]').click();
          find('refresh').click();
          find('refresh').focus();
          find('device-status').scrollIntoView({block:'center'});
        })));
      if (first) {
        const finish=button('Concluir configuração',()=>sync('setup',true));
        finish.classList.add('ctl-primary');
        content.append(finish);
      }
    }
    async function sync(action='status',value) {
      if (busy) return;
      const id=++sequence;
      busy=reload.disabled=content.inert=true;
      status.textContent=action==='status'?'Consultando o dispositivo…':'Aplicando alteração…';
      const scroll=dialog.scrollTop;
      try {
        let result;
        if (action!=='status') {
          result=await request('control',{action,value,confirm:true});
          if (result.error) throw new Error(result.error);
          if (result.theme) apply(result);
          if (id!==sequence) return;
          if (action==='setup') {dialog.close();return;}
        }
        const snapshot=await request('control',{action:'status'});
        if (id!==sequence) return;
        if (snapshot.error) throw new Error(snapshot.error);
        render(snapshot);
        status.textContent=action==='status'?'':action==='pair'?'Conclua o pareamento no Blueman.':'Configuração atualizada.';
        dialog.scrollTop=scroll;
        content.inert=false;
        if (action!=='status') (content.querySelector('[data-control="'+action+'"]')||title).focus({preventScroll:true});
      } catch (error) {
        if (id===sequence) status.textContent=error.message || 'Falha ao consultar o Linux.';
      } finally {
        if (id===sequence) busy=reload.disabled=content.inert=false;
      }
    }
    dialog.onclose=()=>{sequence++;busy=reload.disabled=content.inert=false;};
    trigger.hidden=false;
    trigger.onclick=()=>{
      if (root.querySelector('dialog[open]')) return;
      content.replaceChildren();
      dialog.showModal();
      dialog.scrollTop=0;
      title.focus();
      sync();
    };
    find('ctl-close').onclick=()=>dialog.close();
    reload.onclick=()=>sync();
    document.addEventListener('keydown',e=>{
      if (e.altKey && !e.ctrlKey && !e.repeat && e.key.toLowerCase()==='s' && !root.querySelector('dialog[open]')) {
        e.preventDefault();
        trigger.click();
      }
    });
    request('control',{action:'settings'}).then(s=>{
      if (!s.theme) return;
      apply(s);
      if (s.image && !s.setup) trigger.click();
    }).catch(()=>{});
  };
})();
