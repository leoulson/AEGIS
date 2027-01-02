# AEGIS OS 0.5.0-alpha · Raspberry Pi 1 Model B+

Edição experimental de 32 bits para estudo offline. O sistema identifica a arquitetura que o Linux informa. Em ARMv6, abre o catálogo nativo em GTK 3 sem carregar WebKitGTK, Chromium ou servidor HTTP. A opção **g** abre diretamente o cliente leve. A revisão clínica do acervo e os testes na placa física continuam pendentes.

## Testar sem a placa

No Windows 11 x64, siga o [guia do AEGIS Lab](windows/LEIA-ME.txt). Use o artefato do laboratório para executar a VM. Reserve o arquivo `.img.xz` para gravação no cartão físico.

Consulte o [laboratório ARMv6](emulation/README.md) e o [roteiro de validação](VALIDACAO-0.5.0-alpha.md). Na edição de desenvolvimento, a imagem fica nos artefatos do GitHub Actions. Extraia o ZIP do artefato antes de conferir a imagem. Releases contém apenas versões já publicadas.

Se houver apenas o framebuffer `/dev/fb0`, sem placa DRM, a sessão de vídeo compatível usa o driver fbdev. Com placa DRM, preserva o driver modesetting.

Use **F6** para simulados, **F7** para cálculos e **F8** para desempenho. No modo automático em ARMv6, o supervisor escolhe o modo leve se o Linux informar menos de 220 MiB disponíveis na abertura. O limite é uma escolha para teste. Use **D** no console para ver a capacidade do cartão e a indicação de somente leitura. **E** inclui a leitura feita ao iniciar. Esses dados não medem desgaste nem comprovam que o cartão grava corretamente.

A interface pode abrir enquanto a rede é configurada. O supervisor registra etapas por acréscimo e avisa quando a sessão anterior foi interrompida. Ao recuperar o console, verifique o diagnóstico antes de tentar de novo. O registro da interrupção não garante que o cartão permaneceu íntegro.

No GTK, **Alt+U → Importar fichas JSON** permite atualizar o conteúdo separadamente. Para atualizar o aplicativo com mídia assinada, use **Atualizar pelo pendrive** e selecione a pasta montada. A operação requer instalação compatível e chave provisionada. Veja a [política de atualização](../aegis-linux/LEIA-ME.md#assinatura-opcional-e-instalação-por-mídia).

## Gravar no Windows 11

1. Preserve o cartão anterior. Use um segundo microSD vazio, de preferência de 16 GB ou mais. **A gravação apaga o cartão escolhido.** O botão de atualização do aplicativo não instala as mudanças de inicialização da imagem.
2. Para uma versão publicada, em [Releases](https://github.com/leoulson/AEGIS/releases), baixe a imagem `.img.xz` identificada por `Pi1Bplus` e o arquivo correspondente `.img.xz.sha256`. Na pasta dos dois arquivos, abra o PowerShell e faça a verificação abaixo. Se falhar, descarte a imagem. A soma permite conferir a integridade e não substitui uma assinatura oficial.

   ```powershell
   $imagens = @(Get-ChildItem -File -Filter "AEGIS-OS-0.5.0-alpha-Pi1Bplus*.img.xz")
   if ($imagens.Count -ne 1) { throw "Mantenha apenas a imagem que deseja verificar nesta pasta" }
   $img = $imagens[0].Name
   $esperado = ((Get-Content "$img.sha256" -Raw) -split '\s+')[0]
   if ((Get-FileHash $img -Algorithm SHA256).Hash -ne $esperado) { throw "Imagem divergente" }
   Write-Output "Imagem conferida"
   ```

3. No Raspberry Pi Imager, selecione o Raspberry Pi 1 Model B+ e **Usar imagem personalizada**. Escolha o arquivo `.img.xz` diretamente. Confira a capacidade e o nome do cartão. Pule a personalização de usuário, Wi-Fi e SSH. Aguarde a gravação e a verificação. Ejete o cartão.
4. Conecte teclado USB e monitor HDMI antes de ligar. Deixe a preparação inicial do cartão terminar, incluindo eventual reinício. O teclado padrão é brasileiro e a região Wi-Fi é BR. Ethernet é opcional. Wi-Fi requer adaptador USB compatível.

## Primeiro teste no B+

Confira o modelo e a arquitetura no console. O Linux pode exibir `Raspberry Pi Model B Plus Rev 1.2` e `armv6l`. Aguarde a abertura automática ou pressione Espaço durante os seis segundos de recuperação e escolha **1**. O progresso indica o início do vídeo, a verificação do acervo e a abertura do catálogo. Na primeira abertura, **confirme com Enter apenas quando enxergar a biblioteca**. Saia com F10 para guardar o resultado de uma sessão bem-sucedida. Para pesquisar, pressione **Ctrl+K**, procure `bronquiolite apneia`, pressione Enter, depois Enter para ler e Esc para voltar. **F2** abre a calculadora. **F10** volta ao menu.

A tela inicial da 0.5.0-alpha mostra o acervo, as especialidades e as últimas leituras. Sem histórico, mostra sugestões de leitura. Use **F9** para abrir ou recolher o menu, **Tab** e **Shift+Tab** para percorrer os controles, **Enter** para abrir e **Esc** para voltar. A barra superior permanece acessível durante a leitura. A busca na especialidade respeita o filtro atual. **Ctrl+K** inicia uma busca geral.

Os botões **A− / A+** ajustam a fonte da leitura, de 14 a 22 px. **Ctrl+T** alterna o tema. A aparência fica em `$XDG_CONFIG_HOME/aegis/panel.json` ou `~/.config/aegis/panel.json`. O rodapé mostra a hora do sistema, o espaço no volume do acervo e o enlace de rede local. Um enlace ativo não garante acesso à internet. Em telas pequenas, abra o menu com **F9** ou use o botão ao lado da busca. Os botões e as linhas respondem a um clique ou toque. A compatibilidade física com telas táteis depende do Linux e do periférico.

O cálculo aceita dose prescrita ou referência cadastrada, com idade em meses. O painel **Alt+U** consulta atualizações do aplicativo. As fichas são educacionais e ainda aguardam revisão clínica. Não use dados de pacientes.

## Estudo offline

Na tela inicial, use **Editar** para escolher as funções de **Alt+1**, **Alt+2** e **Alt+3** e ajustar o histórico. A opção **Sugestões** usa as especialidades das leituras recentes. Abra uma ficha e escolha **Organizar** para indicar uma pasta de favoritos ou marcar **Revisar depois**. O painel retoma a posição aproximada no texto quando o histórico está ativo.

A pesquisa do acervo reconhece termos como “derrame cerebral”, “pressão alta” e “DRC”. Para verificar um backup sem trocar o banco, abra **Configurações → Armazenamento** ou selecione **3** no menu do OS e depois **4** no menu do aplicativo.

### Revisão espaçada

Em **Flashcards**, escolha uma área e uma sessão de até 5, 10 ou 20 cartões. A fila prioriza revisões vencidas e inclui cartões novos até atingir o limite. Para estudar apenas as revisões vencidas, escolha a opção de pendentes. O baralho completo continua disponível.

Leia o caso e revele a resposta antes de avaliar. **Errei** agenda outra tentativa em 10 minutos. Na primeira avaliação, **Difícil** agenda 1 dia, **Bom** 3 dias e **Fácil** 7 dias. Os próximos intervalos aumentam com as avaliações, até 365 dias. Uma nova resposta **Errei** reinicia o intervalo. Confirme a data e a hora do dispositivo após desligá-lo. O agendamento depende do relógio local.

O desempenho é uma autoavaliação. Cada resposta diferente de **Errei** conta como acerto. A migração da 0.4.6 inclui a última avaliação conhecida como uma tentativa pendente, sem atribuir uma data fictícia. O histórico de leituras é independente da sequência de revisões. A porcentagem de leitura representa a posição aproximada no texto.

## Configurações nativas

Na opção **1**, pressione **Alt+S** ou abra **Configurações** no rodapé do menu lateral. Com o menu recolhido, use a engrenagem. **Esc** volta à página em que você estava. Os controles consultam apenas os dispositivos da seção aberta. Aguarde a resposta de uma operação antes de mudar de seção.

| Seção | Como usar e o que conferir |
| --- | --- |
| Aparência | Escolha tema, alto contraste, menus de 100 a 120% e texto de 14 a 22 px. Confira a amostra e selecione **Aplicar**. |
| Rede | **Alt+W** abre a seção diretamente. Conecte ou desconecte Ethernet. Com adaptador Wi-Fi USB, selecione a rede, digite a senha e escolha se deseja salvar no NetworkManager. A opção **9** do menu de recuperação continua disponível. |
| Bluetooth | Ligue o adaptador USB compatível e abra **Parear**. O Blueman gerencia o pareamento. |
| Tela | Em X11 com um único monitor compatível, teste a resolução ou orientação sem editar o cartão. A imagem anterior deve voltar se você não confirmar em 15 s. A mudança vale para a sessão. O brilho requer controle de iluminação exposto pelo Linux. |
| Som | Ajuste o volume com ALSA. A seleção de saída depende de rotas disponíveis no servidor de áudio ou no mixer compatível do Raspberry. |
| Teclado | Selecione o idioma, aplique e teste a digitação. O ajuste é da sessão gráfica. |
| Data e hora | Selecione o fuso. O ajuste manual requer sincronização automática desativada. |
| Armazenamento | Confira espaço livre e tamanho do banco. **Criar cópia** salva o banco no próprio dispositivo. Guarde também uma cópia externa. |
| Sistema | Consulte a versão instalada e a versão da imagem, modelo, arquitetura, memória e temperatura disponíveis. **Atualizações** abre o atualizador do aplicativo. |
| Energia | Saia, reinicie ou desligue. Reinício e desligamento pedem confirmação e ficam bloqueados se houver atualização em andamento ou pendente. |

A falta de um adaptador, de permissões ou de um serviço pode limitar as opções. A sessão clássica **7** permanece independente do painel novo. A reversão de vídeo depende de o X11 e o Linux responderem. Teste primeiro sem alterar a resolução.

### Teste comparativo com um único cartão novo

Para testar a 0.5.0-alpha, pressione **Espaço** no início, selecione **7**, confirme apenas se a lista aparecer e pesquise um documento. Volte com **F10** e repita com **1**. As duas opções usam o mesmo Linux e o mesmo caminho gráfico no B+. Isso ajuda a separar falhas da interface de problemas comuns às duas janelas. A opção **7** não reproduz o sistema 0.4.2 inteiro.

## Recuperação por teclado

| Tecla | Função |
| --- | --- |
| 1 | Abre a tela inicial 0.5.0-alpha sem aceleração e sem Openbox no B+ |
| 2 | Confere o banco e a instalação. A sessão gráfica ausente é esperada nesse menu |
| 3 | Gerencia o backup, reparo e restauração do aplicativo |
| 4 | Repõe o aplicativo de fábrica com confirmação e preserva o banco |
| 5 / 6 | Reinicia ou desliga com confirmação |
| 7 | Abre a interface clássica da 0.4.2 e repete a confirmação visual |
| 8 | Pesquisa e lê o banco em modo texto, sem X11. Use /sair para voltar |
| 9 | Abre o NetworkManager em modo texto quando nmtui está disponível |
| L | Abre o painel leve, sem ilustração de capa, com atualização menos frequente dos indicadores |
| g | Abre o GTK leve com o gerenciador de janelas |
| D | Resume os dois registros. Enter exibe o anterior, o atual e os detalhes do X11 em etapas |
| E | Exporta os dois registros para leitura no Windows |

Para iniciar no modo leve sem usar o menu, crie um arquivo vazio chamado `AEGIS-LEAN.TXT` em `bootfs` com o Raspberry desligado. Remova o arquivo para retornar ao padrão. A seleção de texto, a recuperação após falha e a seleção clássica têm prioridade sobre o modo leve.

Após duas sessões gráficas interrompidas em sequência, o console oferece **7** por oito segundos para testar a janela clássica. Sem escolha, segue a contagem de oito segundos para o leitor de texto. O sistema não repete a tentativa gráfica por conta própria. Uma sessão encerrada com sucesso limpa a sequência de falhas.

O supervisor espera até 120 segundos pela abertura e renova esse prazo ao entrar na verificação do acervo. No GTK, a primeira sessão exige **Enter** ou clique na faixa de confirmação até 45 segundos após o primeiro quadro. A opção **7** sempre repete a confirmação. O sucesso na janela clássica não dispensa o primeiro teste da nova interface. Depois de uma saída normal, a opção **1** pode abrir direto. Com a biblioteca pronta, o GTK envia um sinal em memória a cada três segundos. Após 30 segundos sem sinal, o supervisor tenta encerrar a sessão. Ler sem tocar no teclado não causa expiração.

**Se a tela ficar preta**, evite confirmar às cegas. O retorno ao menu depende de o Linux e o vídeo responderem. O monitor não detecta perda de HDMI com o GTK ativo. Se conseguir voltar, use **D** e **E** antes de tentar **7**. Se os dois modos gráficos falharem, use **8**. Após uma falha gráfica detectada ou interrupção da sessão, o console aguarda oito segundos. Qualquer tecla mantém o menu. Sem intervenção, o leitor de texto abre uma vez. Digite `/sair` para voltar. A falha pendente bloqueia nova abertura gráfica automática, inclusive a seleção por `AEGIS-SAFE.TXT`, até uma tentativa bem-sucedida. Para entrar direto no leitor sem X11, com o equipamento desligado, crie um arquivo vazio `AEGIS-TEXT.TXT` na raiz de `bootfs` de um cartão íntegro. A opção de texto tem precedência sobre `AEGIS-SAFE.TXT`, que abre a interface clássica. No Windows, exiba as extensões e recuse pedidos de formatação. Remova o arquivo de seleção para retornar ao comportamento padrão.

## Diagnóstico no aparelho e no Windows

O resumo distingue os tempos até o primeiro quadro e até a sessão pronta quando há amostras. O intervalo inclui o tempo de confirmação. **CANCEL** indica o cancelamento do resgate e **TEXTERR** registra falha no leitor. O resgate automático ocorre no máximo uma vez por sessão do console. A opção **8** continua disponível.

Em **D**, veja também a situação do HDMI e o primeiro modo anunciado pelo monitor, quando o Linux tiver esses dados. A resolução virtual do framebuffer pode diferir do modo exibido. Em **D**, confira a última tentativa, a etapa, os segundos desde o início da tentativa gráfica e a menor memória disponível entre as amostras. **STARTERR** registra falha ao lançar ou supervisionar o vídeo. **NOACK** identifica uma sessão encerrada sem o sinal de confirmação esperado. **RESCUE** indica a tentativa de abrir o leitor automaticamente. Em caso de travamento do kernel ou perda total da imagem, o console também pode ficar inacessível.


O histórico da sessão fica em memória e o serviço salva etapas importantes em `/var/lib/aegis-log` na partição Linux. Os sinais periódicos do GTK ficam em RAM. O serviço não grava automaticamente na partição FAT de inicialização. Se ela estiver ausente ou protegida, fotografe a opção **D**. O registro anterior pode terminar no último ponto salvo antes de uma interrupção de energia.

Para consultar no Windows, selecione **E**, aguarde a mensagem de sucesso e desligue com **6** e **s**. Só retire o microSD após o desligamento. Veja `AEGIS.TXT` e `ANTERIOR.TXT` na raiz de `bootfs`. Sem nova exportação, os arquivos podem ser antigos. A exportação inclui até 32 etapas por registro, arquitetura, segundos desde o boot e memória disponível, sem consultas, credenciais ou dados clínicos. Algumas etapas rápidas podem ser agrupadas.

- **SAFE** identifica o painel novo no B+ e **CLASSIC** a janela clássica. **NATIVE / AUTO** indicam as demais tentativas de abertura. **X11 / APP / VERIFY** indica servidor de vídeo, lançador e verificação.
- **GTK / WEB** identifica o mecanismo. **PAINT** indica que o GTK processou um quadro e aguarda confirmação. **READY** indica que o aplicativo chegou ao estado pronto. Esses sinais não medem a saída HDMI.
- **UNSEEN** indica falta de confirmação, **STALL** indica perda do sinal do GTK e **TIMEOUT** indica demora na abertura. **FAIL** registra a sessão interrompida. **EXIT** indica saída normal. **TEXT** indica abertura do leitor de terminal.

A conta local aegis entra automaticamente, tem senha bloqueada e não pertence ao grupo sudo. SSH permanece desativado. Mantenha o equipamento sob controle físico. As atualizações do aplicativo não atualizam a base Linux.

## Construção e validação

Na raiz do repositório em uma VM Ubuntu 24.04 descartável com acesso à internet, dispositivos loop e pelo menos 25 GB livres, execute `bash os/dependencies.sh`, depois `bash os/from-release.sh` e `bash os/build.sh`. A primeira imagem 0.4.0 é verificada por SHA-256 antes da extração e recebe uma instalação nova do AEGIS. A imagem base vem do [pi-gen](https://github.com/RPi-Distro/pi-gen/tree/ef670ac8d460d683c25cebdfededcdf782d7ae92). Para reconstruir a base com os repositórios Linux atuais, omita o segundo comando em uma árvore limpa. Os pacotes podem variar com o tempo. Execute apenas em ambiente de construção isolado com fontes confiáveis.

A automação verifica o kernel `kernel.img`, a descrição `bcm2708-rpi-b-plus.dtb` do B+, as partições e o XZ. Os testes GTK usam Xvfb e QEMU em modo usuário com ARM1176 para ARMv6 e Cortex-A7 como teste de regressão. Esse ensaio não emula o boot completo, a saída HDMI, a GPU nem a pressão de memória de um B+ físico.

Na opção **2**, consulte memória disponível, swap e zram ativos e os tempos de busca e leitura SQLite para `bronquiolite apneia`. O ensaio não altera o histórico e exclui a renderização. A configuração de swap e os serviços da base foram preservados até haver medições físicas. Cronometre separadamente dez partidas offline com desligamento normal após a preparação inicial. Metas experimentais ainda sem validação no B+ incluem abertura em até 60 s, uso de até 250 MiB em repouso, busca em até 1 s e exibição do documento em até 2 s.

| Aceitação física | Raspberry Pi 1 Model B+ |
| --- | --- |
| Primeiro boot com teclado e HDMI, sem rede | Pendente |
| Catálogo, busca, favoritos, cálculo e flashcards | Pendente |
| Tempo e memória até a primeira consulta | Pendente |
| Recuperação, modo seguro, leitura em texto e registro no Windows | Pendente |
| Rede, periféricos e reinício com dados preservados | Pendente |
