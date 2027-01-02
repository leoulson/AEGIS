const fs = require('fs');
const path = require('path');
const localURL = process.env.AEGIS_TEST_URL;
if (!localURL) throw Error('Execute python3 aegis-linux/tests/browser.py');
const assert = require('assert/strict');
const {chromium} = require(process.env.AEGIS_PLAYWRIGHT || 'playwright');

(async () => {
  const browser = await chromium.launch({executablePath:process.env.AEGIS_CHROME, headless:true});
  try {
    const context = await browser.newContext({colorScheme:'dark', viewport:{width:1440,height:810}});
    const page = await context.newPage();
    const errors=[], external=[];
    if (process.env.AEGIS_QA) {
      fs.mkdirSync(process.env.AEGIS_QA, {recursive:true});
      await page.setViewportSize({width:1024,height:768});
    }
    page.on('pageerror',error=>errors.push(String(error)));
    await context.route('**/*', route => {
      if ([localURL,process.env.AEGIS_DIRECT_URL].some(url => new URL(route.request().url()).origin === new URL(url).origin)) {
        return route.continue();
      }
      external.push(route.request().url());
      return route.abort();
    });
    await page.goto(localURL);
    for (const [scheme,asset] of [["light","brand-light.png"],["dark","brand.png"]]) {
      await page.emulateMedia({colorScheme:scheme});
      const mark = page.locator('.brand img:visible');
      assert.equal(await mark.getAttribute('src'),asset);
      assert.equal(await mark.evaluate(el=>el.naturalWidth),280);
      const box = await mark.boundingBox();
      assert.ok(box.x <= 25 && box.y <= 15 && box.width >= 100);
    }
    await page.locator('.book').nth(29).waitFor();
    assert.equal(await page.locator('.book').count(),30);
    if (process.env.AEGIS_QA) {
      await page.screenshot({path:path.join(process.env.AEGIS_QA, 'inicio.png')});
      await page.setViewportSize({width:1440,height:810});
    }
    await page.getByRole('button',{name:'Próximas →'}).click();
    const previous = page.getByRole('button',{name:'← Anteriores'});
    const next = page.getByRole('button',{name:'Próximas →'});
    await previous.waitFor();
    assert.equal(await page.locator('.book').count(),30);
    await next.click();
    await next.waitFor();
    assert.equal(await page.locator('.book').count(),30);
    await next.click();
    await next.waitFor();
    await next.click();
    await next.waitFor();
    await next.click();
    await page.waitForFunction(() => document.querySelectorAll('.book').length === 3);
    assert.equal(await next.count(),0);
    await previous.click();
    await next.waitFor();
    assert.equal(await page.locator('.book').count(),30);
    await previous.click();
    await previous.waitFor();
    assert.equal(await page.locator('.book').count(),30);
    await previous.click();
    await previous.waitFor();
    await previous.click();
    await previous.waitFor();
    await previous.click();
    await previous.waitFor({state:'detached'});
    await page.locator('.book').nth(29).waitFor();
    const center = page.locator('#control-dialog');
    await page.keyboard.press('Alt+s');
    await center.getByText('Ethernet · Conectada').waitFor();
    await center.getByLabel('Tema',{exact:true}).selectOption('light');
    await center.getByRole('button',{name:'Aplicar tema'}).click();
    await center.getByText('Configuração atualizada.').waitFor();
    assert.equal(await page.locator('#aegis-library').getAttribute('data-theme'),'light');
    await center.getByLabel('Volume',{exact:true}).fill('35');
    await center.getByRole('button',{name:'Aplicar volume'}).click();
    await center.getByText('Volume · 35%').waitFor();
    await center.getByRole('button',{name:'Desligar Bluetooth'}).click();
    await center.getByRole('button',{name:'Confirmar',exact:true}).click();
    await center.getByRole('button',{name:'Ligar Bluetooth'}).waitFor();
    await page.setViewportSize({width:390,height:810});
    assert.ok(await center.evaluate(d=>d.scrollWidth<=d.clientWidth));
    await page.keyboard.press('Escape');
    await center.waitFor({state:'hidden'});
    await page.setViewportSize({width:1440,height:810});
    const wifi = page.locator('#wifi-dialog');
    const wifiButton = name => wifi.getByRole('button',{name,exact:true}).click();
    await page.keyboard.press('Alt+w');
    await wifiButton('Buscar redes');
    await wifi.getByText('Busca concluída.').waitFor();
    await wifiButton('Conectar · Clínica');
    await wifi.getByLabel('Senha da rede').fill('test-only');
    await wifi.getByLabel('Salvar no Linux e conectar automaticamente').check();
    await wifiButton('Conectar');
    await wifi.getByText('Conectado · Clínica',{exact:true}).waitFor();
    assert.equal(await wifi.locator('input[type=password]').count(),0);
    await wifi.getByText('Reconexão automática',{exact:true}).waitFor();
    await wifiButton('Desconectar');
    await wifiButton('Confirmar');
    await wifiButton('Usar perfil');
    await wifi.getByText('Conectado · Clínica',{exact:true}).waitFor();
    await wifiButton('Esquecer');
    await wifiButton('Cancelar');
    await wifiButton('Esquecer');
    await wifiButton('Confirmar');
    await wifi.getByText('Perfil removido do NetworkManager.').waitFor();
    await wifiButton('Desativar Wi-Fi');
    await wifiButton('Confirmar');
    await wifiButton('Ativar Wi-Fi');
    await wifiButton('Adicionar rede oculta');
    await page.setViewportSize({width:390,height:810});
    assert.ok(await wifi.evaluate(d => d.scrollWidth <= d.clientWidth));
    await wifi.getByLabel('Nome da rede').fill('Rede de testes');
    await wifi.getByLabel('Senha da rede').fill('test-only');
    await page.keyboard.press('Escape');
    await wifi.waitFor({state:'hidden'});
    await page.setViewportSize({width:1440,height:810});
    const study = page.locator('#study-dialog');
    const tools = action => page.locator('nav [data-study="' + action + '"]').click();
    const closeStudy = async () => {
      await page.locator('#study-close').click();
      await study.waitFor({state:'hidden'});
    };
    await page.getByText('Pacotes verificados · 31').click();
    await page.getByText('Verificado · aegis.neurologia', {exact:true}).waitFor();
    await tools('cards');
    await study.getByText(/1 de 150$/).waitFor();
    await study.getByLabel('Especialidade dos flashcards').selectOption('Neurologia');
    await study.getByRole('button',{name:'Mostrar resposta'}).click();
    await study.locator('.study-answer').waitFor();
    await study.getByRole('button',{name:'Errei',exact:true}).click();
    await study.getByText(/2 de 5$/).waitFor();
    await study.getByText('1 / 5 avaliados').waitFor();
    await study.getByText('0 acertos · 1 para rever · 4 sem avaliação').waitFor();
    await closeStudy();
    await tools('cards');
    await study.getByLabel('Fila de estudo').selectOption('again');
    await study.getByText(/Neurologia · 1 de 1$/).waitFor();
    await study.getByText('1 resposta hoje · 1 dia de estudo',{exact:false}).waitFor();
    await study.getByText('Desempenho por especialidade').click();
    await study.getByText(/Neurologia · 0\/1 acertos/).waitFor();
    await study.getByText('Temas com mais erros').waitFor();
    await study.getByText('Desempenho por especialidade').click();
    await study.getByLabel('Fila de estudo').selectOption('due');
    await study.getByText('Revisões em dia').waitFor();
    await page.setViewportSize({width:390,height:640});
    for (const count of [20,10,5]) {
      await study.getByRole('button',{name:'Até ' + count + ' cartões',exact:true}).click();
      await study.getByText(new RegExp('1 de ' + count + '$')).waitFor();
    }
    for (const [index, grade] of ['Difícil','Bom','Fácil','Bom','Fácil'].entries()) {
      const reveal = study.getByRole('button',{name:'Mostrar resposta'});
      await reveal.focus();
      await page.keyboard.press('Enter');
      const response = study.getByRole('button',{name:grade, exact:true});
      await response.waitFor();
      assert.ok(await study.evaluate(d=>d.scrollWidth<=d.clientWidth));
      await response.evaluate(b => { b.click(); b.click(); });
      await study.getByText((index + 2) + ' respostas hoje',{exact:false}).waitFor();
      await study.getByText(/Próxima revisão deste cartão/).waitFor();
    }
    await study.getByText('Rodada concluída').waitFor();
    await page.setViewportSize({width:1440,height:810});
    await closeStudy();
    // The same local session serves calculator metadata, calculations and mock exams.
    await page.setViewportSize({width:800,height:480});
    const notes = page.getByRole('dialog').filter({hasText:'Meu caderno'});
    await page.locator('#open-notebook').click();
    const noteText = notes.getByLabel(/Anotações/);
    await noteText.fill('Revisar novamente');
    await notes.getByLabel('Destaque').fill('Ponto importante');
    await notes.getByLabel('Meta diária de revisões').fill('7');
    await notes.getByRole('button',{name:'Salvar',exact:true}).click();
    await notes.getByText('Caderno salvo.').waitFor();
    assert.equal(await notes.locator('progress').count(),7);
    assert.ok(await notes.evaluate(d=>d.scrollWidth<=d.clientWidth));
    await notes.getByRole('button',{name:'Exportar salvos em TXT'}).click();
    await notes.getByText(/Salvo em .*caderno-.*\.txt/).waitFor();
    await notes.getByRole('button',{name:'Fechar'}).click();
    await page.locator('#open-notebook').click();
    await noteText.waitFor();
    assert.equal(await noteText.inputValue(),'Revisar novamente');
    assert.equal(await notes.getByLabel('Destaque').inputValue(),'Ponto importante');
    assert.equal(await notes.getByLabel('Meta diária de revisões').inputValue(),'7');
    await page.keyboard.press('Escape');
    await notes.waitFor({state:'hidden'});
    // Six reviews so far. The seventh is the unanswered exam item below.
    await tools('learning');
    await study.getByText('Falta 1 revisão para a meta de hoje.', {exact:true}).waitFor();
    assert.equal(await study.locator('.study-plan button').count(),1);
    await closeStudy();
    await tools('clinical');
    const picker = study.getByLabel('Ferramenta',{exact:true});
    await picker.waitFor();
    assert.equal(await picker.locator('option').count(),18);
    for (const tool of ['glasgow','mosteller','curb65','cha2ds2_vasc','cockcroft','ckd_epi','unidades','wells','has_bled','qsofa','anion_gap','imc']) {
      await picker.selectOption(tool);
      assert.ok(await study.locator('.clinical-grid :is(input,select)').evaluateAll(nodes =>
        nodes.length > 0 && nodes.every(node => node.value === '')));
      assert.ok(await study.evaluate(d=>d.scrollWidth<=d.clientWidth));
    }
    await study.getByLabel('Idade em anos completos').fill('30');
    await study.getByLabel('Peso (kg)').fill('72,0');
    await study.getByLabel('Altura (cm)').fill('180');
    await page.keyboard.press('Enter');
    await study.getByText('IMC estimado · 22,22 kg/m²').waitFor();
    await study.getByText(/CDC · Adult BMI Categories/).waitFor();
    await study.getByLabel('Peso (kg)').fill('0');
    assert.equal(await study.locator('.clinical-form .study-answer').innerText(), '');
    await study.getByRole('button',{name:'Calcular',exact:true}).click();
    await study.locator('.clinical-form .study-answer p').waitFor();
    assert.ok(!(await study.locator('.clinical-form .study-answer').innerText()).includes('IMC estimado'));
    await closeStudy();
    await tools('clinical');
    assert.equal(await study.getByLabel('Peso (kg)').inputValue(),'');
    await closeStudy();
    await tools('practice');
    const examButton = name => study.getByRole('button',{name,exact:true});
    await study.getByLabel('Especialidade do simulado').selectOption({index:1});
    await study.getByLabel('Limite de questões').selectOption('1');
    await examButton('Iniciar simulado').press('Enter');
    await study.getByText(/Questão 1 de 1/).waitFor();
    await study.locator('.exam-clock').waitFor();
    assert.equal(await study.getByRole('radio').count(),3);
    await study.locator('#study-close').press('Tab');
    await page.keyboard.press('Space');
    assert.equal(await study.locator('input[type=radio]:checked').count(),1);
    await examButton('Limpar resposta').click();
    await examButton('Revisar e concluir').click();
    await study.getByText(/1 em branco/).waitFor();
    await examButton('Concluir simulado').click();
    await study.getByText(/0\/1 acertos/).waitFor();
    assert.equal(await study.locator('.exam-feedback > div').count(),3);
    assert.ok(await study.evaluate(d=>d.scrollWidth<=d.clientWidth));
    await examButton('Novo simulado').click();
    await study.getByText('Caderno de erros').click();
    await study.getByLabel('Somente meus erros (1)').check();
    await study.getByText(/0\/1 · /).waitFor();
    await examButton('Iniciar simulado').click();
    await study.getByText(/Questão 1 de 1/).waitFor();
    await closeStudy();
    await page.setViewportSize({width:1440,height:810});
    await tools('learning');
    await study.getByText('Plano de hoje', {exact:true}).waitFor();
    await study.getByText('Meta de hoje atingida.', {exact:true}).waitFor();
    assert.equal(await study.locator('.study-plan button').count(),0);
    await examButton('30 dias').click();
    assert.equal(await study.locator('.study-progress progress').count(),30);
    assert.equal(await study.locator('.review-week > div').count(),7);
    await examButton('Exportar CSV').click();
    const exported = study.locator('#study-note');
    await exported.getByText(/^Exportado em .*desempenho-.*\.csv$/).waitFor();
    const csvPath = (await exported.innerText()).replace('Exportado em ', '');
    const rows = fs.readFileSync(csvPath, 'utf8').trim().split(/\r?\n/);
    assert.equal(rows.filter(line => line.startsWith('Dia;')).length,30);
    assert.ok(rows.some(line => line.startsWith('Área desde 0.4.9;')));
    assert.ok(rows.at(-1).startsWith('Desde 0.4.9;;1;0;1;'));
    await examButton('Treinar pontos fracos').click();
    await study.getByText(/questões de áreas com erros/).waitFor();
    assert.equal(await study.getByLabel('Especialidade do simulado').inputValue(),'@focus');
    await closeStudy();
    await tools('settings');
    await study.getByLabel('Tamanho do texto').selectOption('130');
    await study.getByLabel('Alto contraste').check();
    await study.getByLabel('Atalho 1').selectOption('search');
    await study.getByRole('button',{name:'Salvar preferências'}).click();
    await study.getByText('Preferências salvas neste dispositivo.').waitFor();
    await closeStudy();
    await page.keyboard.press('Alt+1');
    await page.waitForFunction(() => document.activeElement.id === 'aegis-search');
    await page.locator('#aegis-books:not([aria-busy]) .book').nth(29).waitFor();
    await page.keyboard.press('Control+k');
    await page.keyboard.press('ArrowDown');
    await page.keyboard.press('Enter');
    await page.locator('#aegis-detail h2').waitFor();
    await page.keyboard.press('Escape');
    await page.locator('#aegis-detail').waitFor({state:'hidden'});
    // The 180 ms debounce must not send early keystrokes to the old list.
    await page.getByLabel('Buscar na biblioteca',{exact:true}).fill('bronquiolite apneia');
    await page.keyboard.press('ArrowDown');
    await page.keyboard.press('Enter');
    await page.locator('#aegis-detail h2').getByText(/Bronquiolite/).waitFor();
    await page.locator('#aegis-detail .reading-pane').evaluate(pane => {
      pane.style.maxHeight = '160px';
      pane.scrollTop = (pane.scrollHeight - pane.clientHeight) / 2;
      pane.dispatchEvent(new Event('scroll'));
    });
    await page.keyboard.press('Escape');
    await tools('history');
    await study.getByText('Continuar estudando').waitFor();
    await study.locator('.recent-read').first().waitFor();
    assert.match(await study.locator('.recent-read').first().innerText(), /cerca de (49|50|51)% do texto/);
    await closeStudy();
    await tools('backup');
    await study.getByRole('button',{name:'Criar backup verificado'}).click();
    await page.locator('#study-note').getByText(/Backup verificado em/).waitFor();
    await study.getByRole('button',{name:'Verificar',exact:true}).first().click();
    await study.getByText(/Cópia verificada · 153 documentos/).waitFor();
    await closeStudy();
    await page.keyboard.press('Alt+m');
    await page.locator('#medication').waitFor();
    await page.keyboard.press('Escape');
    await page.getByRole('button',{name:'Reiniciar',exact:true}).click();
    await page.locator('#power-confirm').waitFor();
    assert.equal(await page.evaluate(() => document.activeElement.id), 'power-cancel');
    await page.keyboard.press('Escape');
    await page.locator('#power-dialog').waitFor({state:'hidden'});
    await page.keyboard.press('Alt+u');
    await page.getByText('Histórico de atualizações').click();
    await page.locator('#update-events').getByText(/Versão em uso/).waitFor();
    const update = page.getByRole('button', {name:'Atualizar AEGIS', exact:true});
    await update.click();
    await page.locator('#update-info').getByText(/GitHub indisponível/).waitFor();
    await page.locator('#network').getByText(/GitHub indisponível/).waitFor();
    await page.keyboard.press('Alt+r');
    await page.locator('#error-log').getByText(/GitHub indisponível/).waitFor();
    assert.equal(await page.evaluate(()=>document.activeElement.parentElement.id),'recent-errors');
    await page.locator('#update-stop').waitFor({state:'hidden'});
    const automatic = page.locator('#update-auto');
    assert.equal(await automatic.isChecked(), false);
    await automatic.check();
    await page.waitForFunction(() => !document.querySelector('#update-auto').disabled);
    assert.equal(await automatic.isChecked(), true);
    await automatic.uncheck();
    assert.ok(await page.locator('svg').count()>0);
    await page.getByLabel('Buscar na biblioteca',{exact:true}).fill('dengue hemoconcentracao');
    await page.waitForFunction(() => document.querySelectorAll('.book').length === 1 &&
      document.querySelector('.book').textContent.includes('Dengue'));
    await page.locator('.book button').click();
    const reader = page.locator('.reader');
    await reader.getByText('Revisão pendente', {exact:true}).waitFor();
    await reader.getByRole('button',{name:'Estudar os grupos A a D'}).click();
    await reader.getByRole('button',{name:'Alarme e grupo C'}).click();
    await reader.getByRole('button',{name:'Alarme sem gravidade · grupo C'}).click();
    await reader.getByText(/Urgência hospitalar/).waitFor();
    await reader.getByRole('combobox').selectOption('caso');
    const answer = reader.getByRole('button',{name:'Conferir resposta comentada'});
    await answer.focus();
    await page.keyboard.press('Enter');
    await reader.getByText(/Os sintomas abdominais/).waitFor();
    assert.equal(await reader.locator('a[href^="https://pubmed.ncbi.nlm.nih.gov/"]').count() >= 3, true);
    for (const width of [390,800,1440]) {
      await page.setViewportSize({width,height:810});
      assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth),
        'Ficha de dengue com rolagem horizontal em ' + width);
    }
    for (const [query, title, explanation] of [

      ["sinovite persistente punhos", "Artrite reumatoide", "Não. A distribuição e a persistência da sinovi"],
      ["urticaria rouquidao angioedema", "Urticária", "Não. Há possível comprometimento da via aérea."],
      ["bronquiolite apneia", "Bronquiolite", "Não. Apneia relatada exige encaminhamento emer"],
      ["rituais neutralizar", "Transtorno obsessivo-compulsivo", "Não. Atos mentais também podem funcionar como"],
      ["lesao hipoperfusao parenquima", "Lesão renal aguda", "A elevação de 0,4 mg/dL em menos de 48 h"],
      ["renal cga", "Doença renal crônica", "A albuminúria persistente é marcador de"],
      ["hipercalemia redistribuicao", "Hipercalemia", "A redistribuição reduz temporariamente a"],
      ["litiase hidronefrose", "Litíase urinária", "A febre com obstrução sugere infecção de"],
      ["nefrotica edema", "Síndrome nefrótica", "A creatinina pode permanecer normal apes"],
      ["ferropriva estoques", "Anemia ferropriva", "A resposta à reposição apoia a deficiênc"],
      ["cobalamina parestesias", "Deficiência de vitamina B12", "Macrocitose e anemia podem faltar na def"],
      ["trombocitopenia agregados", "Trombocitopenia imune", "Os agregados podem causar pseudotromboci"],
      ["falciforme toracica", "Doença falciforme", "A combinação sugere síndrome torácica ag"],
      ["hemolitica coombs", "Anemia hemolítica", "O conjunto laboratorial favorece hemólis"],
      ["avc penumbra", "AVC isquêmico", "A tomografia inicial pode ser normal no A"],
      ["epilepsia crise", "Epilepsia", "O EEG normal entre crises não exclui epil"],
      ["enxaqueca cgrp", "Enxaqueca", "O início explosivo muda a prioridade. A h"],
      ["parkinson bradicinesia", "Doença de Parkinson", "A ausência de tremor não afasta parkinson"],
      ["alzheimer autonomia", "Doença de Alzheimer", "A mudança aguda e flutuante sugere deliri"],
      ["refluxo pirose", "Refluxo gastroesofágico", "A disfagia progressiva, agravada pela per"],
      ["ulcera peptica", "Úlcera péptica", "Anticorpos podem permanecer detectáveis a"],
      ["celiaca gluten", "Doença celíaca", "A deficiência de IgA reduz a sensibilidad"],
      ["pancreatite lipase", "Pancreatite aguda", "A dor característica e a elevação enzimát"],
      ["cirrose portal", "Cirrose hepática", "Febre e alteração mental exigem avaliação"],
      ['asma broncoespasmo', 'Asma', 'Uma espirometria normal entre episódios'],
      ['dpoc hiperinsuflacao', 'DPOC', 'A relação pós-broncodilatador ficou acima'],
      ['pneumonia empiema', 'Pneumonia', 'A instabilidade e a confusão exigem'],
      ['embolia dimero', 'Embolia', 'O dímero D elevado após cirurgia'],
      ['pneumotorax pleural', 'Pneumotórax', 'A deterioração circulatória com esses achados'],
      ['diabetes cardiorrenal', 'Diabetes', 'A glicemia de jejum ultrapassou o limite'],
      ['hipoglicemia neuroglicopenia', 'Hipoglicemia', 'A deglutição insegura cria risco'],
      ['cetoacidose kussmaul', 'Cetoacidose', 'O diabetes conhecido satisfaz o primeiro'],
      ['hipotireoidismo hipofise', 'Hipotireoidismo', 'O TSH pode estar inadequadamente normal'],
      ['hipertireoidismo agranulocitose', 'Hipertireoidismo', 'A dor e a baixa captação favorecem'],
      ['hipertensao avental', 'Hipertensão', 'O padrão sugere hipertensão do avental branco'],
      ['ortopneia fracao', 'Insuficiência', 'A fração preservada não exclui insuficiência cardíaca'],
      ['sindrome troponina', 'Síndrome coronariana', 'A avaliação inicial não exclui SCA'],
      ['fibrilacao cardioversao', 'Fibrilação atrial', 'A pontuação é dois'],
      ['gasping compressoes', 'Parada cardiorrespiratória', 'Retomar imediatamente as compressões'],
      ['tuberculose granuloma', 'Tuberculose', 'A investigação de doença ativa deve começar agora'],
      ['hanseniase neurite', 'Hanseníase', 'A baciloscopia positiva define MB'],
      ['sifilis prozona', 'Sífilis', 'O título não data a aquisição'],
      ['hiv reservatorios', 'HIV/aids', 'A prioridade é avaliar a PEP imediatamente'],
    ]) {
      await page.getByLabel('Buscar na biblioteca',{exact:true}).fill(query);
      const matches = page.locator('#aegis-books:not([aria-busy]) .book').filter({
        has: page.locator('.book-name').filter({hasText:title})
      });
      await matches.first().waitFor();
      const titles = await matches.locator('.book-name').allTextContents();
      const exact = titles.findIndex(value => value.startsWith(title));
      assert.notEqual(exact,-1,query);
      await matches.nth(exact).locator('button').click();
      await reader.getByText('Revisão pendente', {exact:true}).waitFor();
      await reader.getByRole('combobox').selectOption('caso');
      await reader.getByRole('button', {name:'Conferir resposta comentada'}).click();
      await reader.getByText(explanation).waitFor();
      assert.ok(await reader.locator('a[href^="https://pubmed.ncbi.nlm.nih.gov/"]').count() > 0);
    }
    await page.getByLabel('Buscar na biblioteca',{exact:true}).fill('SQLite');
    await page.waitForFunction(() => document.querySelectorAll('.book').length === 1 &&
      document.querySelector('.book').textContent.includes('modo offline'));
    await page.locator('.book button').click();
    await page.getByRole('button',{name:'Salvar referência',exact:true}).click();
    await page.getByText('Referência salva.', {exact:true}).waitFor();
    await page.locator('#aegis-detail').getByRole('button',{name:'Organizar',exact:true}).click();
    await study.getByLabel('Pasta de favoritos').fill('Minha pasta');
    await study.getByLabel('Revisar depois').check();
    await study.getByRole('button',{name:'Salvar organização'}).click();
    await study.waitFor({state:'hidden'});
    await page.reload();
    await page.waitForFunction(() => document.querySelector('#aegis-library').dataset.font === '130');
    assert.equal(await page.locator('#aegis-library').getAttribute('data-contrast'),'true');
    await page.locator('.book').nth(29).waitFor();
    await tools('organizer');
    await study.getByText('Continuar estudando').waitFor();
    const queue = study.locator('.study-list .recent-read');
    await queue.filter({hasText:/modo offline/}).waitFor();
    await study.getByLabel('Lista ou pasta').selectOption('folder:Minha pasta');
    assert.equal(await queue.count(),1);
    assert.match(await queue.innerText(), /Minha pasta/);
    await closeStudy();
    await page.getByRole('button',{name:'Salvos',exact:true}).click();
    await page.waitForFunction(() => document.querySelectorAll('.book').length === 1);
    assert.match(await page.locator('.book').innerText(), /modo offline/);
    await page.getByRole('button',{name:'Fontes',exact:true}).click();
    await page.getByText(/Documentação interna demonstrativa/).waitFor();
    await page.getByRole('button',{name:'Biblioteca',exact:true}).click();
    await page.getByRole('button',{name:'Governança',exact:true}).click();
    await page.waitForFunction(() => document.querySelectorAll('.book').length === 1);
    assert.match(await page.locator('.book').innerText(), /curadoria/);
    await page.locator('#open-medication').click();
    assert.equal(await page.locator('#medication').isVisible(),true);
    await page.locator('#med-age').fill('5');
    await page.locator('#med-weight').fill('20');
    await page.locator('#med-dose').fill('15');
    await page.locator('#med-frequency').selectOption('4');
    await page.locator('#med-strength').fill('120');
    await page.locator('#med-volume').fill('5');
    await page.getByRole('button',{name:'Calcular e conferir →',exact:true}).click();
    assert.match(await page.locator('#med-result').innerText(),/300 mg por tomada/);
    assert.match(await page.locator('#med-result').innerText(),/12,5 mL por tomada/);
    await page.locator('#med-mode').selectOption('reference');
    await page.locator('#med-drug').selectOption('cetirizine');
    await page.locator('#med-reviewed').check();
    await page.getByRole('button',{name:'Calcular e conferir →',exact:true}).click();
    assert.match(await page.locator('#med-result').innerText(),/2,5 mg por tomada/);
    assert.match(await page.locator('#med-result').innerText(),/NHS/);
    for (const field of ['strength','volume','frequency','dose']) {
      assert.equal(await page.locator('#med-' + field).inputValue(), '');
    }
    await page.locator('#med-strength').fill('20');
    assert.equal(await page.locator('#med-reviewed').isChecked(), false);
    await page.locator('#med-volume').fill('5');
    await page.locator('#med-reviewed').check();
    await page.locator('#med-drug').selectOption('paracetamol');
    assert.equal(await page.locator('#med-strength').inputValue(), '');
    assert.equal(await page.locator('#med-volume').inputValue(), '');
    assert.equal(await page.locator('#med-reviewed').isChecked(), false);
    await page.getByRole('button',{name:'Calcular e conferir →',exact:true}).click();
    await page.locator('#med-result .med-error').getByText(/Confira o escopo/).waitFor();
    await page.locator('#med-drug').selectOption('cetirizine');
    await page.locator('#med-reviewed').check();
    await page.locator('#med-special').check();
    await page.getByRole('button',{name:'Calcular e conferir →',exact:true}).click();
    assert.match(await page.locator('#med-result').innerText(),/Condições especiais/);
    assert.equal(await page.locator('#med-result .med-big').count(),0);
    await page.getByRole('button',{name:'Limpar',exact:true}).click();
    await page.locator('#med-age').fill('5');
    await page.locator('#med-weight').fill('20');
    await page.locator('#med-dose').fill('15');
    await page.locator('#med-frequency').selectOption('4');
    await page.locator('#med-strength').fill('120');
    await page.getByRole('button',{name:'Calcular e conferir →',exact:true}).click();
    assert.equal(await page.locator('#med-result .med-error').count(),1);
    assert.equal(await page.locator('#med-result .med-big').count(),0);
    await page.getByRole('button',{name:'Biblioteca',exact:true}).click();
    await page.locator('#device-status .metric').first().waitFor();
    const sample = path.resolve(__dirname, '../../content/exemplo-fichas.json');
    await page.locator('#card-file').setInputFiles(sample);
    await page.locator('#card-submit').click();
    await page.getByText('Fichas adicionadas ou atualizadas: 1').waitFor();
    await page.getByLabel('Buscar na biblioteca',{exact:true}).fill('medica navegacao');
    await page.waitForFunction(() => document.querySelectorAll('.book').length === 1 &&
      document.querySelector('.book').textContent.includes('Como consultar'));
    await page.locator('.book button').click();
    await page.locator('.reader .card-review').waitFor();
    assert.equal(await page.locator('.reader .card-review').innerText(), 'Revisão pendente');
    const link = page.locator('.reader a').first();
    assert.match(await link.getAttribute('href'), /^https:\/\/github.com\/leoulson\/AEGIS/);
    await page.getByRole('button',{name:'Explorar ferramentas'}).click();
    await page.getByRole('button',{name:'Abrir calculadora'}).click();
    assert.equal(await page.locator('#med-dose').inputValue(), '');
    assert.equal(await page.locator('#medication').isVisible(), true);
    const shots = process.env.AEGIS_QA;
    if(shots){fs.mkdirSync(shots,{recursive:true});await page.screenshot({path:path.join(shots,'desktop.png'),fullPage:true});}
    for (const width of [1440,1024,390]) {
      await page.setViewportSize({width,height:810});
      assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true,`Horizontal overflow at ${width}`);
    }
    if(shots) await page.screenshot({path:path.join(shots,'mobile.png'),fullPage:true});
    const direct = await context.newPage();
    direct.on('pageerror',e=>errors.push(String(e)));
    await direct.setViewportSize({width:800,height:600});
    await direct.goto(process.env.AEGIS_DIRECT_URL);
    await direct.getByText(/Pasta extraída v/).waitFor();
    await direct.keyboard.press('Alt+u');
    const check = direct.locator('#update-now');
    assert.equal(await check.isEnabled(), true);
    assert.equal(await direct.locator('#update-auto').isVisible(), false);
    await direct.keyboard.press('Enter');
    await direct.getByText(/Nenhuma versão mais recente/).waitFor();
    assert.equal(await check.isEnabled(), true);
    await direct.locator('#update-install').click();
    await direct.locator('#update-back').click();
    await check.click();
    await direct.getByRole('button',{name:'Baixar',exact:true}).waitFor();
    assert.match(await direct.locator('#update-mode').innerText(),/v9.0.0.*KiB/);
    await check.click();
    await direct.getByText(/Versão 9.0.0 verificada/).waitFor();
    assert.equal(await check.innerText(),'Instalar e reabrir');
    assert.equal(await direct.locator('#download-progress').evaluate(p=>p.position),1);
    await direct.locator('#download-size').getByText(/100%.*KiB\/s/).waitFor();
    await direct.locator('#update-stop').click();
    await direct.getByText('Instalação cancelada.',{exact:true}).waitFor();
    await check.click();
    await direct.getByRole('button',{name:'Baixar',exact:true}).waitFor();
    assert.match(await direct.locator('#update-mode').innerText(),/v9.0.0.*KiB/);
    await check.click();
    await direct.getByText(/Versão 9.0.0 verificada/).waitFor();
    await check.click();
    await direct.locator('#update-confirm').click();
    await direct.waitForFunction(() => document.querySelector('#update-info').textContent.includes('Alt+F4'))
      .catch(error => { if (!direct.isClosed()) throw error; });
    assert.deepEqual(errors,[]);
    assert.deepEqual(external,[]);
    await page.getByRole('button',{name:'Biblioteca',exact:true}).click();
    assert.equal(await page.locator('#medication').isVisible(),false);
    console.log(JSON.stringify({browser:browser.version(),cards:true,practice:true,notebook:true,clinical:true,controlsSimulated:true,wifiSimulated:true,nefrologia:true,hematologia:true,packAudit:true,progress:true,referenceReset:true,neurologia:true,gastroenterologia:true,loopbackOnly:true,dengue:true,infectologia:true,cardiologia:true,pneumologia:true,endocrinologia:true,keyboard:true,powerCancel:true,history:true,updateOffline:true,directCheck:true,verifiedUpdate:true,search:true,filters:true,saved:true,sources:true,diagnostics:true,icons:true,medication_manual:true,medication_reference:true,medication_blocks:true,external_requests:external,js_errors:errors,responsive_widths:[1440,1024,800,390]}));
  } finally {await browser.close();}
})().catch(error=>{console.error(error);process.exitCode=1;});
