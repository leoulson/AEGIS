# AEGIS

**A conexão cai. O conhecimento permanece.**

![Identidade visual AEGIS — escudo laranja e nome completo](docs/assets/aegis-intro-logo.webp)

O **AEGIS** é uma biblioteca médica para estudar sem depender de uma conexão com a internet. Você pode pesquisar por tema, consultar fichas e suas fontes, salvar referências e revisar casos com flashcards. O acervo e o progresso de estudo ficam no dispositivo.

**0.5.0-alpha em desenvolvimento · Protótipo educacional sem validação clínica.**

A edição experimental publicada continua sendo a [0.4.9](https://github.com/leoulson/AEGIS/releases/tag/v0.4.9). Esta branch contém a alpha para testes isolados. O cliente 0.4.9 aceita versões numéricas. A alpha não é oferecida pelo canal automático.

## AEGIS Linux e AEGIS OS

[Novidades e testes da 0.5.0-alpha](os/VALIDACAO-0.5.0-alpha.md) · [Versões publicadas](https://github.com/leoulson/AEGIS/releases)

Em **Flashcards**, escolha uma especialidade e inicie uma sessão de até 5, 10 ou 20 cartões. O AEGIS mostra primeiro as revisões pendentes. O progresso fica no aparelho e a sessão funciona sem internet.

**Comparativo histórico da 0.4.6**

[![AEGIS 0.4.6. À esquerda, o AEGIS Linux em tema escuro com a seção Meu estudo. À direita, o AEGIS OS em tema claro com a opção Revisar depois e atalhos de teclado.](docs/assets/aegis-comparativo-0.4.6.png)](docs/assets/aegis-comparativo-0.4.6.png?raw=true)

[Abrir o comparativo em alta resolução (PNG, 2944 × 1488)](docs/assets/aegis-comparativo-0.4.6.png?raw=true)

- **[AEGIS Linux](aegis-linux/LEIA-ME.md)** é o aplicativo para quem já tem o Linux instalado. Em um PC compatível, a interface completa reúne filtros por especialidade, lista de referências e diagnóstico do dispositivo.
- **[AEGIS OS](os/README.md)** é a imagem de sistema para gravar no microSD do **Raspberry Pi 1 Model B+**. A interface GTK 3 reúne especialidades, favoritos, flashcards, histórico e calculadora na tela inicial. A opção **7** do menu de recuperação abre a interface clássica.

No B+ (ARMv6), o aplicativo seleciona a interface leve automaticamente, mesmo quando instalado pelo pacote Linux. As capturas da comparação foram feitas em ambiente Linux virtual x86-64. O teste na placa física ainda está pendente.

## Funcionamento offline

O terminal e as duas interfaces usam o mesmo banco SQLite local. A pesquisa, os favoritos e a calculadora funcionam sem internet. A interface GTK 3 acessa o banco diretamente. A interface completa usa Chromium, Chrome ou WebKitGTK e se comunica com um serviço Python restrito a `127.0.0.1` durante a sessão.

[Conheça o projeto no site do AEGIS](https://aegis-offline.leoulson.chatgpt.site)

## Galeria visual

### Hardware de referência — Raspberry Pi 1 Model B+

[![Raspberry Pi 1 Model B+ · foto oficial da placa](https://assets.raspberrypi.com/static/ebce8b277e4c0f6b440173994df96e1f/3f4ea/3dc09a41-c237-4d2c-a9b8-c92eb3dc98e8_B%2B%2BANGLE%2B1%2BREFRESH.jpg)](https://www.raspberrypi.com/products/raspberry-pi-1-model-b-plus/)

O [modelo B+](https://www.raspberrypi.com/products/raspberry-pi-1-model-b-plus/) usa cartão **microSD**, tem quatro portas USB e Ethernet. Para o primeiro teste, conecte um teclado USB e uma tela HDMI. A leitura do acervo funciona sem rede.

### Arquitetura técnica
![Fluxo de dados local](docs/assets/aegis-architecture.svg)

## Testar no Windows 11 sem gravar um cartão

O [AEGIS Lab para Windows x64](os/windows/LEIA-ME.txt) usa o QEMU instalado no PC. Na [execução da branch](https://github.com/leoulson/AEGIS/actions/workflows/aegis-os.yml), baixe o artefato **AEGIS-Lab-Windows-0.5.0-alpha** quando disponível. Extraia a pasta inteira antes de abrir `AEGIS-Lab.exe`. O progresso fica no arquivo `perfil.qcow2`. Esse arquivo depende do disco base na mesma pasta.

## AEGIS OS 0.5.0-alpha · edição experimental

[Imagens publicadas para o Raspberry Pi 1 Model B+](https://github.com/leoulson/AEGIS/releases) · [Guia de instalação e recuperação](os/README.md)

Em ARMv6, o AEGIS abre a interface nativa GTK 3 com 153 documentos no banco local. Use **Ctrl+K** para buscar, **F2** para abrir a calculadora e **F10** para voltar ao menu. A opção **9** do menu configura a rede. O primeiro boot no hardware real ainda precisa ser validado.

Na primeira abertura, o B+ usa vídeo sem aceleração. **Pressione Enter somente se enxergar a biblioteca**. Sem confirmação em 45 segundos após o primeiro quadro, o sistema tenta recuperar o console e oferece a leitura em modo texto. O supervisor continua verificando a resposta do GTK durante a leitura.

Pressione Espaço no aviso inicial para entrar na recuperação. **L** abre o painel em modo leve. **7** abre a interface clássica com nova confirmação e **8** pesquisa e lê o acervo sem X11. **D** mostra o diagnóstico local. Para ler no Windows, use **E**, aguarde a confirmação de exportação e desligue com **6**. A gravação de `AEGIS.TXT` e `ANTERIOR.TXT` em `bootfs` passou a ser opcional.

Use um segundo microSD para testar. A gravação apaga o cartão escolhido. O pacote de atualização do aplicativo preserva o Linux e não inclui os novos recursos de inicialização.

## AEGIS Linux 0.5.0-alpha

[Baixar pacote Linux](downloads/AEGIS-Linux-atualizado.zip) · [Instalação, atualização e recuperação](aegis-linux/LEIA-ME.md)

Extraia o pacote completo ou use a raiz do repositório. Use uma conta comum, uma sessão gráfica e Python 3.9+ com SQLite. No B+, use o Python do sistema com `python3-gi` e `gir1.2-gtk-3.0`. A interface web para outros computadores requer Chromium/Chrome ou WebKitGTK. O primeiro início cria o catálogo de demonstração se o banco estiver ausente.

```bash
python3 aegis-linux/aegis.py --check
python3 aegis-linux/aegis.py
```

Para instalar pela primeira vez, use `python3 aegis-linux/aegis.py --install`. Para substituir uma instalação anterior, feche o aplicativo e execute `python3 aegis-linux/aegis.py --upgrade` a partir da nova cópia. A atualização preserva a versão anterior e cria um backup do banco existente.

O início após login aceita XDG ou labwc. A tela mostra diagnóstico, busca por conteúdo, filtros de categoria, leitura, fontes e favoritos persistentes. Abrir diretamente o HTML ativa uma prévia com exemplos temporários.

### Atualizar pelo aplicativo

No B+, use **Alt+U** na janela GTK. As instruções abaixo sobre instalação pela pasta extraída e atalhos da interface completa se aplicam à edição web.

Na v0.5.0-alpha, **Alt+U → Atualizar AEGIS** consulta o GitHub tanto na instalação Linux quanto na pasta extraída. O painel identifica o modo e a versão em uso. O cancelamento ganhou um botão separado. Uma consulta que exceda o limite de espera libera o botão para outra tentativa.

**Se o botão antigo estiver desativado**, feche o AEGIS, extraia o ZIP completo da v0.5.0-alpha e execute `python3 aegis-linux/aegis.py` na raiz extraída. Pressione **Alt+U**, escolha **Instalar v0.5.0-alpha no Linux** e confirme. Se a janela continuar aberta, feche com **Alt+F4**. A cópia instalada reabre com o mesmo banco. Depois, use o menu do Linux para abrir o aplicativo e, se desejar, habilitar as atualizações automáticas.

Veja [instalação e atualização](aegis-linux/LEIA-ME.md#atualização) para os detalhes de verificação, assinatura e recuperação.

### Uso sem mouse na interface completa

Pressione **Ctrl+K** para buscar, use as setas para percorrer os resultados e Enter para abrir. **Esc** volta à lista. **Alt+M** abre a calculadora e **Alt+U** leva às atualizações. O indicador de rede distingue a conexão local do resultado da última consulta ao GitHub. O painel mostra os 20 eventos mais recentes de instalação e atualização. O AEGIS solicita confirmação antes de reiniciar ou desligar o dispositivo.

### Novidades da 0.5.0-alpha

- O acervo passa a 150 fichas e 150 flashcards em 30 especialidades, com 1.548 seções. As novas áreas são Neurocirurgia, Cirurgia Vascular, Anestesiologia, Radiologia, Medicina Legal e Medicina do Trabalho.
- **Simulados (F6)** reúne 200 questões comentadas. Cinquenta fichas receberam um segundo caso. Cada questão guarda seu próprio erro, enquanto a revisão permanece vinculada à ficha.
- **Cálculos clínicos (F7)** traz 18 ferramentas de estudo. Foram acrescentados pressão arterial média, pressão de pulso, índice de choque, débito cardíaco, índice cardíaco e relação cintura-estatura.
- **Desempenho (F8)** compara a última semana à anterior e sugere até três leituras. O treino prioriza erros pendentes e revisões vencidas. Inclua os simulados, os cálculos ou o desempenho entre os três atalhos de início.
- A tela de abertura identifica a alpha. O supervisor pede nova confirmação do vídeo. O [laboratório ARMv6](os/emulation/README.md) permite medir 30 partidas e quatro horas de funcionamento em uma VM.

### Novidades da 0.4.9

- **Desempenho e avisos** reúne a meta diária, a agenda de revisões, a atividade de 7 ou 30 dias, os acertos por área e a exportação em CSV. No painel nativo, use **F8**. O treino seleciona até três especialidades com erros e menor aproveitamento.
- O acervo tem 120 fichas, 120 flashcards e 1.248 seções em 24 especialidades. Entraram Oncologia, Cirurgia Geral, Medicina Intensiva e Alergia e Imunologia. Há 100 questões com comentários sobre as alternativas e 12 ferramentas de cálculo para estudo. A revisão clínica continua pendente.
- **Alt+U** mostra a versão e o tamanho antes do download manual. As notas aparecem quando disponíveis. No GTK, a central também permite importar fichas JSON e usar mídia assinada com chave previamente configurada. O canal público ainda não tem assinatura oficial.
- O OS inicia sem aguardar a rede. O laboratório testa a interface por teclado e mede o tempo de abertura em cópias da imagem. Consulte os [critérios de validação](os/VALIDACAO-0.4.9.md).

### Novidades da 0.4.8

- **Simulados** traz 50 questões de múltipla escolha, cronômetro, histórico e justificativa de cada alternativa. No painel nativo, abra com **F6**. Respostas em branco e erros entram na revisão.
- **Cálculos clínicos** reúne oito ferramentas educacionais com fórmulas, limites e fontes. Use **F7** no painel nativo. A calculadora de medicamentos permanece separada.
- **Meu caderno** reúne destaques e anotações por ficha, meta diária, atividade semanal e exportação local em texto. Não registre dados de pacientes.
- Urologia, Otorrinolaringologia, Geriatria e Medicina de Família e Comunidade elevam o acervo a 100 fichas e 100 flashcards em 20 especialidades. A revisão clínica está pendente.
- O [laboratório de emulação](os/emulation/README.md) inicia uma cópia do sistema em ARMv6 virtual e registra os resultados. O teste da placa física continua pendente.

### Novidades da 0.4.7

- O catálogo reúne 80 fichas em 16 especialidades, 80 flashcards e 848 seções. Ginecologia e Obstetrícia, Ortopedia e Traumatologia, Medicina de Emergência e Oftalmologia receberam cinco fichas cada. Todas aguardam revisão clínica. As doses da calculadora permanecem inalteradas.
- O painel de desempenho mostra as respostas do dia, a sequência de dias de estudo, os acertos autodeclarados por especialidade e os temas com mais erros.
- O menu do OS permite abrir o modo leve sem ilustrações decorativas. Depois de duas tentativas gráficas interrompidas, o console oferece a interface clássica antes do leitor de texto. A opção **D** inclui as informações de vídeo expostas pelo kernel.
- O atualizador verifica o espaço necessário e exibe as novidades incluídas no pacote. A troca de uma instalação existente preserva a pasta anterior em uma única operação quando o Linux e o sistema de arquivos oferecem suporte.

### Novidades da 0.4.6

- Abra uma referência e selecione **Organizar**. Escolha uma pasta ou marque a leitura para revisar depois. No Linux para PC, abra **Meu estudo**. No painel do OS, use **Favoritos → Pastas** ou **Revisar depois**.
- Edite os três atalhos na tela inicial do OS. O histórico local permite retomar a posição aproximada no texto e receber sugestões da mesma especialidade.
- Confira os backups antes de restaurar. No OS, use **Configurações → Armazenamento**. No Linux para PC, use **Recuperação**.
- A abertura do OS mostra os pacotes conferidos. A consulta automática de atualizações aguarda a confirmação de vídeo quando ela é exigida. O diagnóstico **D** separa a abertura da espera pela confirmação.

### Novidades da 0.4.5

- A marca da introdução identifica as duas interfaces no canto superior esquerdo. A lista de flashcards carrega os textos ao abrir cada cartão.
- A imagem do OS oferece o leitor de texto após uma falha gráfica detectada. Pressione qualquer tecla nos oito segundos de espera para permanecer no menu. **D** resume a tentativa de abertura.
- O novo instalador mantém três cópias automáticas verificadas do banco. A restauração preserva o banco anterior. A troca iniciada na 0.4.4 ainda usa o instalador antigo.
- A publicação inclui atestação de origem no GitHub. O verificador Ed25519 do aplicativo foi reforçado para instalações administradas. O canal público permanece compatível e ainda depende de uma chave oficial para exigir assinaturas.

### Novidades da 0.4.4

- A central nativa abre com **Alt+S**. Inclui rede, Bluetooth, tela, som, teclado, data e hora, armazenamento, sistema, energia e aparência. Para abrir diretamente a rede, use **Alt+W**. Os controles dependem dos dispositivos e permissões do Linux.
- A biblioteca prioriza a leitura. Em vez de montar a lista inteira ao iniciar, o painel consulta somente os três títulos exibidos e os totais. O AEGIS Linux para PC também recebeu ajustes de tipografia, navegação e busca.
- Testes de vídeo têm reversão temporizada. A instalação de atualizações pelo novo lançador recebe um prazo próprio após fechar o GTK. As opções **7** e **8** continuam disponíveis para recuperação.
- A imagem é experimental. As alterações de vídeo, rede, áudio e energia requerem validação no aparelho. [Guia da central](os/README.md#configurações-nativas).

### Novidades da 0.4.3

- A opção **1** abre o novo painel nativo no B+. Use **F9** para o menu de especialidades, **Ctrl+K** para pesquisa geral e **Esc** para voltar.
- O painel tem tema claro e escuro (**Ctrl+T**), fonte de leitura ajustável (**A− / A+**), hora, espaço livre e estado da rede local.
- **7** preserva a janela clássica. **8** continua dando acesso ao acervo sem X11. As confirmações visuais são independentes.
- A imagem do sistema contém o novo menu. Atualizar somente o aplicativo em uma imagem 0.4.2 mantém o perfil seguro clássico e permite testar o novo painel com **G**.

### Novidades da 0.4.2

- O sistema evita repetir automaticamente uma sessão interrompida e oferece leitura offline direta com `AEGIS-TEXT.TXT`.
- A pesquisa aproveita o texto normalizado do índice SQLite também para termos curtos. A opção **2** mede uma consulta e uma leitura locais.
- O ZIP atualiza o aplicativo. Para usar a recuperação e a exportação da 0.4.2, grave a nova imagem em outro microSD.

### Novidades da 0.4.0

- **Alt+S** abre a central de configurações. Ela reúne Wi-Fi, estado da Ethernet, Bluetooth, tema, teclado, brilho, som, data, fuso, armazenamento, diagnóstico e acesso a backups.
- A 0.3.9 instalada poderá receber a 0.4.0 após a integração em `main`. A atualização do aplicativo preserva o modo de inicialização existente. A imagem do OS tem um fluxo próprio de inicialização.
- Na imagem, use uma tecla durante o aviso de abertura ou Alt+F4 para entrar na recuperação. A cópia de fábrica permanece separada da instalação atualizável.
- O acervo permanece com 60 fichas educacionais e revisão clínica pendente. A distribuição experimental ainda não possui assinatura oficial.

### Novidades da 0.3.9

Quem usa a 0.3.8 instalada poderá obter a nova versão em **Alt+U → Atualizar AEGIS → Instalar e reabrir** depois da publicação em `main`. O novo indicador de progresso aparece nos downloads iniciados pela 0.3.9.

- Acompanhe tamanho, percentual e velocidade média. Cancele durante a consulta ou descarte o pacote antes de confirmar a instalação.
- **Alt+R** abre falhas e recuperações recentes. O diagnóstico mostra o tempo de preparo antes de iniciar a interface. A conferência em SQLite reutiliza espaço entre os pacotes e a inicialização evita reler fichas já verificadas.
- O painel Wi-Fi indica a política de reconexão dos perfis salvos no NetworkManager. A conexão efetiva depende do Linux, do adaptador e da rede disponível.
- O lançador tenta recuperar uma cópia anterior verificada em caso de falha detectada no primeiro início após atualização. O banco pessoal permanece no lugar. Veja [ensaio histórico da interface completa](aegis-linux/LEIA-ME.md#ensaio-da-039-na-interface-completa).
- A calculadora aceita **mg/dia** para dividir um total diário já prescrito em tomadas iguais. As três referências de medicamentos foram mantidas.

| Especialidade | Novas fichas com casos fictícios |
| --- | --- |
| [Reumatologia](content/reumatologia/reumatologia.json) | Artrite reumatoide, lúpus, gota, osteoartrite e fibromialgia |
| [Dermatologia](content/dermatologia/dermatologia.json) | Dermatite atópica, psoríase, acne, escabiose e urticária |
| [Pediatria](content/pediatria/pediatria.json) | Febre, bronquiolite, gastroenterite, infecção urinária e icterícia neonatal |
| [Psiquiatria](content/psiquiatria/psiquiatria.json) | Depressão, ansiedade generalizada, transtorno bipolar, esquizofrenia e transtorno obsessivo-compulsivo |

São 60 fichas, 60 flashcards e 648 seções. As novas fichas incluem referências do PubMed e fontes institucionais. Todo o material segue em revisão clínica pendente, para estudo. As fichas não transferem doses para a calculadora.

### Novidades da 0.3.7

- **Wi-Fi no aplicativo**. Abra **Dispositivo → Wi-Fi** ou pressione **Alt+W**. Busque redes, consulte o sinal e a segurança, conecte, desconecte e gerencie os perfis salvos pelo Linux. O Raspberry Pi 1 Model B+ requer um adaptador Wi-Fi USB compatível. A configuração é opcional e depende do NetworkManager e de `python3-gi`.
- **Acessibilidade**. Ative o alto contraste em **Preferências** e, se desejar, atribua um dos três atalhos ao Wi-Fi.
- **Preparação do dispositivo**. O [guia do Raspberry Pi](aegis-linux/LEIA-ME.md#wi-fi-e-diagnóstico-do-raspberry-pi) inclui diagnóstico de hardware, ensaio de implantação, verificação opcional de assinaturas e instalação de atualizações assinadas por mídia local.
- **Biblioteca**. As dez novas fichas de Nefrologia e Hematologia trazem cem seções e dez casos comentados. O comando `--export-review` cria uma planilha CSV de revisão por seção.

### Novidades da 0.3.6

- **Integridade do acervo**. O diagnóstico compara as fichas instaladas com os 13 pacotes de referência. Em um terminal, `python3 aegis-linux/aegis.py --verify-library` também funciona sem sessão gráfica. A opção 3 de `--recovery` repara fichas danificadas da mesma edição, após confirmação e cópia do banco.
- **Calculadora**. Mudar o modo ou o medicamento limpa os valores da apresentação anterior. Ao editar dados, confira novamente o escopo da referência. As doses cadastradas permanecem as mesmas.
- **Estudo**. O painel de flashcards mostra o progresso na especialidade escolhida. Ao abrir uma leitura, o botão de favorito reflete o estado atual do banco.
- **Correções**. A versão trata falhas na atualização do índice de busca, rejeita instalações anteriores com manifesto incompleto e volta a consultar o estado da atualização após interrupção da interface local.

### Estudos e recuperação

Abra **Flashcards** para estudar os 60 casos por especialidade. Use **Mostrar resposta**, leia a explicação e marque **Rever** ou **Já sei**. A opção **Abrir ficha e fontes** leva ao texto completo. **Leituras** guarda até 20 referências recentes no dispositivo. Em **Preferências**, ajuste o texto, desative o histórico ou escolha o que abrir com **Alt+1**, **Alt+2** e **Alt+3**.

Em **Recuperação**, crie um backup verificado. Se o aplicativo falhar, feche-o e execute `python3 aegis-linux/aegis.py --recovery` na raiz de uma cópia íntegra do pacote. Consulte o [guia de recuperação](aegis-linux/LEIA-ME.md#backup-e-recuperação-do-sqlite) antes de confirmar a restauração.

## Biblioteca médica

### Nefrologia e Hematologia

| Pacote para importar | Fichas |
| --- | --- |
| [Nefrologia](content/nefrologia/nefrologia.json) | Lesão renal aguda, doença renal crônica, hipercalemia, litíase urinária e síndrome nefrótica |
| [Hematologia](content/hematologia/hematologia.json) | Anemia ferropriva, deficiência de vitamina B12, trombocitopenia imune, síndrome torácica aguda na doença falciforme e anemia hemolítica |

O acervo da 0.3.7 tem 468 seções e 40 casos. As sínteses para estudo de adultos têm fontes por seção e aguardam revisão clínica. Nenhuma delas preenche doses na calculadora.

### Neurologia e Gastroenterologia

A v0.3.5 acrescenta dez fichas com 100 seções e casos fictícios para estudo de adultos. Nessa edição o acervo continha 368 seções. As fichas indicam fontes por tópico e data de consulta. A revisão clínica independente está pendente. As fichas não alimentam a calculadora.

| Pacote para importar | Fichas |
| --- | --- |
| [Neurologia](content/neurologia/neurologia.json) | AVC isquêmico, epilepsia, enxaqueca, doença de Parkinson e doença de Alzheimer |
| [Gastroenterologia](content/gastroenterologia/gastroenterologia.json) | Refluxo gastroesofágico, úlcera péptica, doença celíaca, pancreatite aguda e cirrose hepática |


### Pneumologia e Endocrinologia

A v0.3.4 acrescenta 109 seções e dez casos fictícios para estudo de adultos. Cada ficha vincula as fontes e a data de consulta aos tópicos. A revisão clínica independente permanece pendente.

| Pacote para importar | Fichas |
| --- | --- |
| [Pneumologia](content/pneumologia/pneumologia.json) | Asma, DPOC, pneumonia adquirida na comunidade, embolia pulmonar e pneumotórax |
| [Endocrinologia](content/endocrinologia/endocrinologia.json) | Diabetes tipo 2, hipoglicemia, cetoacidose diabética, hipotireoidismo e hipertireoidismo |

Os dois pacotes acompanham a instalação. Para atualizar só o conteúdo, use **Importar fichas** com cada JSON. As referências originais externas exigem internet. O leitor, os casos e a busca funcionam localmente.

### Cardiologia

As cinco fichas para estudo em adultos incluem hipertensão arterial, insuficiência cardíaca, síndrome coronariana aguda, fibrilação atrial e parada cardiorrespiratória. Cada uma oferece um roteiro, caso fictício, resposta comentada e fontes por seção. Para acrescentar apenas o conteúdo nas versões 0.3.0 a 0.3.2, use **Importar fichas** com [cardiologia.json](content/cardiologia/cardiologia.json). O botão de atualização exige a instalação da versão 0.3.3 ou posterior.

**Revisão clínica pendente.** O acervo não substitui atendimento, prescrição ou treinamento em suporte de vida.

### Infectologia

No lançador Linux, filtre por **Infectologia**. As cinco fichas têm índice navegável por teclado, referências por seção e casos fictícios com respostas comentadas. A leitura e a busca funcionam offline. Abrir a publicação original requer internet.

| Ficha | Questão para estudo |
| --- | --- |
| Dengue | Como diferenciar sinais de alarme de gravidade nos grupos A a D? |
| Tuberculose | O que distingue infecção latente de doença ativa? |
| Hanseníase | Como reconhecer perda de função neural sem dor? |
| Sífilis | Como interpretar o VDRL e acompanhar a gestação? |
| HIV/aids | O que um teste negativo logo após a exposição permite concluir? |

A versão 0.3.3 inclui [dengue](content/infectologia/dengue.json) e o [pacote com as quatro novas fichas](content/infectologia/infectologia.json). Quem já usa a 0.3.1 pode [importar só o segundo arquivo](aegis-linux/LEIA-ME.md#infectologia). **Revisão clínica pendente.** O material é educacional e não preenche a calculadora.

### Teste do formato

O [pacote de exemplo](content/exemplo-fichas.json) demonstra seções expansíveis, referências por seção, navegação por escolhas e acesso à calculadora. É um tutorial sem condutas médicas. A importação é opcional e mantém o acervo anterior.

Na tela principal, escolha **Importar fichas** e selecione o JSON extraído do pacote. No terminal, execute a partir da raiz:

```bash
python3 -m aegis import-cards content/exemplo-fichas.json
python3 -m aegis search "medica navegacao"
python3 -m aegis read aegis.tutorial.leitura
```

O [guia de operação](aegis-linux/LEIA-ME.md#biblioteca-médica) explica como preparar e atualizar fichas versionadas, importar via HTTPS e interpretar os estados de revisão.

## Terminal

```bash
python3 -m aegis init
python3 -m aegis search offline
python3 -m aegis read welcome
```

O banco padrão fica em `~/.local/share/aegis/library.sqlite3`. Use `--db CAMINHO` nas duas interfaces para selecionar outro arquivo. A importação com `init --source catalogo.json` atualiza documentos com o mesmo ID. Veja o [formato de exemplo](content/demo.json).

## Calculadora e validação

A calculadora aceita dose prescrita e referências experimentais de paracetamol, ibuprofeno e cetirizina. O [cadastro](aegis-linux/app/medication-sources.js) identifica fontes e datas. O [motor aritmético](aegis-linux/app/medication-core.js) bloqueia resultados abaixo da precisão de exibição na apresentação. Referências internacionais exigem revisão profissional antes do uso clínico.

O acervo contém 150 fichas educacionais em 30 especialidades e três exemplos de navegação. Permanecem pendentes a validação física no Raspberry Pi 1 Model B+ com Raspberry Pi OS de 32 bits, a curadoria clínica e a configuração de uma chave oficial de distribuição. O [histórico anterior](aegis-linux/VALIDACAO.md) registra os ensaios do protótipo inicial.

## Testes

```bash
python3 -m unittest discover -s tests -v
python3 -m unittest discover -s aegis-linux/tests -v
node --test aegis-linux/tests/medication.test.cjs
python3 aegis-linux/tests/browser.py
```

O teste de rede real do atualizador roda apenas em pull requests no GitHub Actions do projeto. Ele verifica o pacote público da branch principal sem executá-lo. O último comando usa Playwright com Chromium em um banco temporário e bloqueia requisições externas. Consulte o [fluxo de testes Linux](.github/workflows/aegis-linux.yml) para as dependências de desenvolvimento.

Código sob licença MIT. Elementos visuais são conceituais.
