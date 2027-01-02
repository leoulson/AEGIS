# AEGIS Linux · guia de operação

Execute os comandos na raiz do repositório ou do ZIP extraído, mantendo juntas as pastas `aegis`, `aegis-linux` e `content`. Use Raspberry Pi OS de 32 bits com sessão gráfica, Python 3.9+ com SQLite e GTK 3. Use seu usuário comum. A operação diária dispensa internet. Os links para as fontes externas da calculadora exigem conexão.

## Testar a 0.5.0-alpha

O atualizador da 0.4.9 aceita somente identificadores numéricos. A alpha está separada do canal de distribuição. Para testar sem trocar a instalação, use outra conta Linux e execute `python3 aegis-linux/aegis.py` na pasta extraída. A pasta extraída pode compartilhar o banco com a instalação da mesma conta. Faça backup antes de migrar.

Em uma cópia descartável da instalação anterior, com o aplicativo fechado, execute `python3 aegis-linux/aegis.py --upgrade` a partir da nova pasta. Essa operação troca o aplicativo instalado e mantém a cópia anterior. Em instalações que exigem mídia assinada, mantenha a política vigente e aguarde uma versão numérica assinada.

## GTK leve para ARMv6

No Raspberry Pi 1 Model B+, o AEGIS OS 0.5.0-alpha usa o GTK 3 nativo. O lançador atual do pacote Linux também seleciona essa interface automaticamente em ARMv6. Para testar em uma sessão gráfica Linux com python3-gi e gir1.2-gtk-3.0, execute `AEGIS_VIEW=native /usr/bin/python3 aegis-linux/aegis.py`. O campo de pesquisa usa Ctrl+K, F2 abre a calculadora e F10 fecha a janela. A idade na calculadora leve é sempre informada em meses. A opção 9 da imagem permite gerenciar redes. Abra a central nativa com **Alt+S** e a rede com **Alt+W**. A versão para PC mantém sua própria central na interface completa. Formas de inicialização, recuperação e acesso aos registros constam no [guia da imagem](https://github.com/leoulson/AEGIS/blob/main/os/README.md).

No painel nativo, **F9** mostra o menu de especialidades. Use **Ctrl+K** para buscar no acervo inteiro, **Ctrl+T** para alternar entre tema claro e escuro e **Ctrl++ / Ctrl+−** para ajustar o texto da leitura. O histórico já existente é compartilhado com a edição completa. A preferência visual é local. O estado da rede indica somente o enlace local.

Para abrir a lista clássica em uma sessão gráfica, execute `AEGIS_CLASSIC=1 AEGIS_VIEW=native /usr/bin/python3 aegis-linux/aegis.py`. Ao atualizar apenas o aplicativo na imagem 0.4.2, o modo seguro continua clássico. A opção **G** usa o painel novo com Openbox. A separação entre os modos **1** e **7** no B+ está disponível desde a imagem 0.4.3.

### Simulados e caderno

Abra **Simulados** (**F6** no painel nativo), escolha a área, o número máximo de questões e, se desejar, **Só o caderno de erros**. O relógio mede a duração sem impor um prazo. O banco inclui 200 questões. As duas questões de uma mesma ficha têm correções independentes. Se ambas forem erradas no mesmo simulado, um único flashcard entra na revisão. Uma área pode ter menos questões do que o limite escolhido. Ao concluir, confira a opção esperada e o comentário de cada alternativa. A lista guarda os últimos 20 resultados no banco local.

Questões erradas ou em branco entram no caderno de erros e recebem a avaliação **Errei** nos flashcards. Acertar a questão em outra tentativa a retira do caderno de erros. O acerto no simulado não altera o intervalo do flashcard. Se o conteúdo de uma ficha mudar, o AEGIS oculta a questão antiga até receber uma edição compatível.

Em **Meu caderno**, escolha a ficha, digite um trecho em destaque e escreva a anotação. Salve antes de exportar. A meta diária vale para as revisões registradas. A atividade dos últimos sete dias usa o relógio local. A exportação TXT fica ao lado do banco, fora dos backups automáticos. Evite dados pessoais e informações de pacientes.

### Desempenho e avisos

Use **F8** no painel GTK ou **Desempenho e avisos** na interface completa. Alterne entre **7 dias** e **30 dias**. A agenda inclui os cartões vencidos na contagem de hoje. A meta vem de **Meu caderno**. Para praticar, escolha **Treinar pontos fracos**. O treino usa até três áreas com erros, em ordem de menor percentual de acertos.

O **Plano de hoje** sugere até três fichas. Para cartões vencidos, o programa ordena o atraso em relação ao intervalo da revisão, somado à proporção de erros anteriores. Em seguida sugere novas leituras em áreas de dificuldade. Essa ordem é uma estimativa de prioridade, sem probabilidade individual calibrada. O resumo compara as revisões dos últimos sete dias com as dos sete anteriores. Em **Preferências**, os atalhos também podem abrir os simulados, os cálculos e o painel.

O tempo de leitura é estimado, limitado a 30 minutos por sessão de leitura. A preferência de histórico também controla a gravação desse tempo e das últimas 12 buscas. Desativá-la apaga os termos guardados. A busca ainda pode sugerir títulos do catálogo. Os totais de leitura e de simulados começam na 0.4.9, sem reconstruir tentativas antigas. Os resultados detalhados recentes continuam limitados a 20. **Exportar CSV** cria um arquivo ao lado do banco, com os últimos 30 dias e os totais acumulados, sem termos de pesquisa ou anotações.

### Ferramentas de cálculo

Abra **Cálculos clínicos** (**F7** no painel nativo) e selecione IMC, superfície corporal, CKD-EPI, Cockcroft-Gault, Glasgow, CURB-65, CHA₂DS₂-VASc, Wells para TEP, HAS-BLED, qSOFA, ânion gap sem potássio, pressão arterial média, pressão de pulso, índice de choque, débito cardíaco, índice cardíaco, relação cintura-estatura ou conversão de unidades. Leia a população de referência e as restrições de cada exercício. Preencha todos os campos com dados fictícios. Não use os resultados para orientar cuidados. Os valores destes exercícios não são gravados no caderno.

### Revisão espaçada

Em **Flashcards**, escolha uma área e uma sessão de até 5, 10 ou 20 cartões. A fila prioriza revisões vencidas e inclui cartões novos até atingir o limite. Para estudar apenas as revisões vencidas, escolha a opção de pendentes. O baralho completo continua disponível.

Leia o caso e revele a resposta antes de avaliar. **Errei** agenda outra tentativa em 10 minutos. Na primeira avaliação, **Difícil** agenda 1 dia, **Bom** 3 dias e **Fácil** 7 dias. Os próximos intervalos aumentam com as avaliações, até 365 dias. Uma nova resposta **Errei** reinicia o intervalo. Confirme a data e a hora do dispositivo após desligá-lo. O agendamento depende do relógio local.

O desempenho é uma autoavaliação. Cada resposta diferente de **Errei** conta como acerto. A migração da 0.4.6 inclui a última avaliação conhecida como uma tentativa pendente, sem atribuir uma data fictícia. O histórico de leituras é independente da sequência de revisões. A porcentagem de leitura representa a posição aproximada no texto.

Para testar o painel leve no Linux com GTK 3, execute `AEGIS_LEAN=1 AEGIS_VIEW=native /usr/bin/python3 aegis-linux/aegis.py`.

## Central de configurações da interface completa

Use **Alt+S** ou **Sistema** e navegue com Tab e Enter. A central indica recursos ausentes. A versão do aplicativo é independente da versão da imagem. **Alt+U** atualiza somente o aplicativo após a publicação em `main`. Este ZIP é para uma instalação Linux existente. O [guia da imagem](https://github.com/leoulson/AEGIS/tree/main/os) descreve a gravação em um segundo cartão.

A instalação tradicional usa Chromium ou Chrome. Para testar a janela GTK 3 com WebKitGTK 4.1 em Linux compatível, instale os pacotes `python3-gi gir1.2-gtk-3.0 gir1.2-webkit2-4.1` e execute `AEGIS_VIEW=webkit /usr/bin/python3 aegis-linux/aegis.py`. A janela restringe navegação à sessão local. Em ARMv6, o lançador mantém o GTK nativo.

Os controles opcionais usam NetworkManager, BlueZ, Blueman, amixer, brightnessctl, setxkbmap no X11 e timedatectl. As permissões da sessão continuam valendo. O aplicativo não solicita senhas de administrador. Se não houver saída ALSA ou controle de brilho, use as opções do equipamento. O fuso e o relógio afetam todo o Linux. A escolha de tema é salva em `~/.config/aegis/display.json`. A imagem reaplica o teclado na abertura.

## Conferência e primeira abertura

```bash
python3 aegis-linux/aegis.py --version
python3 aegis-linux/aegis.py --check
python3 aegis-linux/aegis.py
```

O diagnóstico retorna 0 quando os pré-requisitos inspecionados estão presentes e 1 em falha. No B+, o diagnóstico verifica a disponibilidade de GTK 3. Apenas a edição para navegador externo executa `--version` no navegador. A sessão é detectada pelas variáveis gráficas do Linux. O primeiro início cria o banco demonstrativo se ausente. Um banco inválido interrompe a abertura e pode ser recuperado pelo terminal.

No modo web, o lançador inicia um serviço temporário em 127.0.0.1, porta aleatória e URL de sessão exclusiva. A tela consulta o mesmo banco do terminal. Os cálculos ficam no navegador. Feche a janela com Alt+F4 para encerrar.

## Instalação e início automático

```bash
python3 aegis-linux/aegis.py --install
```

O diretório padrão é `~/.local/share/aegis-prototipo`. O perfil do Chromium fica ao lado. Os atalhos respeitam XDG_DATA_HOME e XDG_CONFIG_HOME. Escolha apenas um mecanismo de início após login.

| Ambiente | Ativar | Desativar |
|---|---|---|
| Desktop XDG | `python3 aegis-linux/aegis.py --enable-autostart` | `python3 aegis-linux/aegis.py --disable-autostart` |
| labwc | `python3 aegis-linux/aegis.py --enable-labwc` | `python3 aegis-linux/aegis.py --disable-labwc` |

O modo labwc gerencia uma linha marcada em `~/.config/labwc/autostart`. Remova qualquer entrada manual antiga antes de optar pelo gerenciamento automático. O login automático no desktop depende da configuração do Raspberry Pi OS. Em modo `--kiosk`, o lançador tenta abrir o navegador até três vezes se ele encerrar com erro. Uma saída normal encerra a sessão.

## Teclado e energia na interface completa

| Tecla | Ação |
| --- | --- |
| Ctrl+K ou / fora de campos | Ir à busca |
| ↓ e ↑ | Percorrer os resultados a partir da busca |
| Enter | Abrir o resultado ou ativar o controle em foco |
| Esc | Fechar o leitor, voltar da calculadora ou cancelar o diálogo |
| Alt+M e Alt+U | Abrir calculadora e atualizações, respectivamente |
| Tab e Shift+Tab | Percorrer filtros, controles e índice da ficha |

No menu do AEGIS, **Reiniciar** e **Desligar** afetam o computador inteiro. Salve o trabalho de todos os programas. A confirmação expira em 30 segundos e o foco inicial fica em **Cancelar**. O aplicativo recusa o pedido durante a verificação ou com pacote aguardando instalação. Nesse caso, termine ou cancele a atualização antes. O pedido usa systemctl com os privilégios da sessão, sem sudo. A política do Linux pode recusar a operação.

## Wi-Fi e diagnóstico do Raspberry Pi

O AEGIS continua sendo um aplicativo Linux. O [Raspberry Pi 1 Model B+](https://www.raspberrypi.com/products/raspberry-pi-1-model-b-plus/) precisa de adaptador Wi-Fi USB com driver e firmware compatíveis. Verifique se o país da WLAN está correto nas configurações do Raspberry Pi OS. Uma ligação Ethernet também pode ser usada para atualizar o aplicativo.

### Requisitos opcionais para Wi-Fi

Use uma sessão gráfica local de usuário comum com D-Bus, NetworkManager ativo e PyGObject do Python do sistema. Em Raspberry Pi OS com NetworkManager, confira

```bash
systemctl is-active NetworkManager
/usr/bin/python3 -c "from gi.repository import Gio, GLib"
nmcli device status
/usr/bin/python3 aegis-linux/aegis.py --device-report
```

Se faltar apenas o vínculo Python, instale `python3-gi` pelo gerenciador do Linux e use `/usr/bin/python3` para iniciar ou instalar o AEGIS. Em sistemas com outro gerenciador, planeje a migração localmente antes de ativar o NetworkManager, pois trocar serviços pode derrubar o acesso remoto. O AEGIS não altera serviços, regras do Polkit ou o país da WLAN. Não execute o aplicativo com sudo. Se o desktop solicitar autorização, use a janela nativa. Falta de autorização, adaptador ou bibliotecas não impede estudar offline.

### Conectar pelo teclado

Na imagem do B+, pressione **Espaço** durante a abertura e escolha **9**. Use o menu de texto do NetworkManager. Os passos a seguir descrevem a interface web.

1. Pressione **Alt+W** ou selecione **Wi-Fi** em **Dispositivo**. Use Tab, Shift+Tab, Enter e Esc. Em **Preferências**, Wi-Fi também pode ocupar um atalho Alt+1 a Alt+3. O modo **Alto contraste** fica no mesmo painel.
2. Selecione o adaptador quando houver mais de um. **Buscar redes** solicita uma nova varredura. **Atualizar lista** consulta o estado atual. A lista mostra intensidade do sinal e segurança.
3. Selecione uma rede WPA2 ou WPA3 Pessoal ou use **Adicionar rede oculta**. Digite a senha. Marque **Salvar no Linux e conectar automaticamente** se quiser guardar um perfil para seu usuário. A configuração IP é automática. Para perfis corporativos, certificados e IP fixo, configure primeiro o perfil no Linux. Use **Usar perfil** quando estiver disponível.
4. **Conectar sem senha** cria uma conexão temporária em rede aberta. A conexão temporária pode permanecer ativa após fechar o AEGIS, até ser desconectada. As credenciais seguem pela interface local de sessão e por D-Bus ao NetworkManager. O AEGIS não as grava em arquivos, histórico, argumentos de processo ou backups do acervo.
5. Confirme antes de desconectar, desativar o rádio ou esquecer um perfil. O rádio afeta todos os adaptadores Wi-Fi. Esquecer remove o perfil do Linux, inclusive se compartilhado. Fechar a janela do painel durante a tentativa não cancela a solicitação já enviada.
6. Uma conexão local não comprova acesso à internet. O retorno da rede antecipa uma tentativa de atualização pendente. Sem autorização anterior ou busca manual, o AEGIS não inicia downloads.

### Ensaio no Raspberry Pi 1 Model B+

Na opção **2** da recuperação, confira o modelo informado pelo firmware e a arquitetura `armv6l`. O relatório atualizado inclui `dispositivo.pi1_b_plus`. O valor `true` identifica o B+ mesmo quando o firmware escreve `Model B Plus`. A imagem já publicada pode exibir o formato anterior do relatório.

`--device-report` gera JSON local com modelo, arquitetura, largura do Python, interfaces sem fio, estado do NetworkManager, gatilhos de LED que o kernel expõe, recursos, sessão e diagnóstico do acervo. Não lista nomes de redes ou credenciais. O comando retorna zero ao emitir o relatório. Verifique `erros` e `dispositivo` separadamente. A presença de um gatilho não comprova que o LED piscou.

- [ ] Registrar modelo, sistema, adaptador USB, versão e resultado de `--check` na sessão gráfica.
- [ ] Reiniciar com o início automático habilitado e testar busca, leitura, flashcards e calculadora com a rede desligada.
- [ ] Conectar a uma rede de teste, confirmar falha de senha incorreta e reconexão do perfil salvo. Testar a remoção do perfil de teste e a ausência do adaptador.
- [ ] Verificar o canal de atualização, backup e recuperação em cópia de teste do banco. Observar o LED e conferir temperatura, RAM e espaço após uso continuado.

## Organizar e retomar leituras

Abra uma ficha e use **Organizar**. Digite um nome de até 48 caracteres para criar uma pasta ou escolha uma existente. Indicar uma pasta adiciona a ficha aos favoritos. Limpar o campo só remove a classificação. A marca **Revisar depois** independe do favorito e da avaliação nos flashcards.

No PC, consulte **Meu estudo** e escolha a lista de revisão ou uma pasta. No painel nativo, abra **Favoritos → Pastas** ou **Revisar depois**. Ative o histórico nas preferências para obter até três sugestões com base nas leituras recentes. A posição é proporcional ao texto disponível e pode variar com a fonte e o tamanho da janela. No PC, a retomada não reabre automaticamente as seções expansíveis. Desativar o histórico pausa o registro. Limpar o histórico também apaga as posições salvas.

Em **Recuperação**, o cliente para PC lista as dez cópias locais mais recentes. No GTK, abra **Configurações → Armazenamento**. **Verificar** mostra os totais de documentos, favoritos e cartões avaliados sem alterar o banco. Para conferir todas as cópias, execute `python3 aegis-linux/aegis.py --recovery` e escolha **4**. A opção **1** exige confirmação para restaurar. Use o caminho real de um banco personalizado em `--db`.

## Atualização

A partir do lançador 0.4.5, as três cópias automáticas verificadas mais recentes de cada banco ficam na sua pasta, com prefixo `backup-auto-`. O número sequencial independe do relógio. Cópias manuais, antigas ou com conteúdo divergente são preservadas. Se a criação da nova cópia falhar, a instalação é interrompida. A restauração verifica a origem antes da troca e preserva a base anterior. Copie seus dados para outro dispositivo para se proteger de defeitos no cartão.

O aplicativo continua aceitando o canal público por HTTPS na ausência de chave local. Em instalações administradas, use uma chave pública Ed25519 confiável, em arquivo regular sem escrita por grupo ou outros (por exemplo 0644). Qualquer alteração da chave durante uma atualização exige nova consulta. A atestação de origem dos arquivos no GitHub é independente da assinatura do manifesto verificada no dispositivo.

### Pelo aplicativo instalado

### Corrigir o botão desativado em versões anteriores

Até a 0.3.7, iniciar pela pasta extraída desativava a atualização. Para instalar a correção pela primeira vez, feche o AEGIS, extraia o ZIP completo da 0.4.9 e execute na nova pasta, como usuário comum

```bash
python3 aegis-linux/aegis.py
```

Pressione **Alt+U** e confirme que o painel mostra **Pasta extraída v0.5.0-alpha**. Use **Instalar v0.5.0-alpha no Linux → Confirmar e reabrir**. A instalação da cópia local funciona sem internet e preserva a pasta de origem. Caso a janela não feche sozinha, use **Alt+F4**. Na reabertura, confira **Instalada v0.5.0-alpha**. Se o painel já identificar uma instalação igual ou mais recente, abra-a pelo menu do Linux. Em sistemas com chave pública provisionada, use uma atualização assinada.

### Ensaio da 0.3.9 na interface completa

A validação física está pendente. Use Raspberry Pi OS 32 bits, um usuário comum, teclado e um adaptador Wi-Fi USB reconhecido pelo NetworkManager. Registre versão do sistema, adaptador e resultados. Faça o ensaio com dados fictícios e um backup verificado.

1. Inicie a instalação 0.3.8 pelo menu. Salve uma ficha, avalie um flashcard e ajuste o tamanho do texto. Quando o manifesto em `main` anunciar 0.3.9, pressione **Alt+U**, **Atualizar AEGIS**, **Instalar e reabrir** e confirme. Se necessário use **Alt+F4**. Confira a versão, o favorito, o texto e a avaliação.
2. Desligue a rede e reinicie o aparelho com uma única forma de início automático habilitada. Após login, confira abertura em tela cheia, 13 pacotes verificados e busca por `bronquiolite apneia`. Abra o caso sem mouse. Registre em três partidas o tempo até a primeira busca, o preparo interno em ms, a RAM disponível e a temperatura. O tempo interno exclui o boot e a abertura do Chromium.
3. Com **Alt+W**, conecte a uma rede protegida própria com a opção de salvar habilitada. Confira a indicação de reconexão automática. Desligue e religue o ponto de acesso. Atualize a lista e confira se a rede voltou sem redigitar a senha. Uma desconexão manual pode inibir a reconexão no Linux.
4. Teste uma consulta sem rede e confira **Alt+R**. Ao restabelecer a rede, espere a nova tentativa ou consulte manualmente. Com o canal já em 0.3.9, a resposta esperada é que não existe versão mais recente. Progresso em KiB/s e cancelamento durante o download entram em uso a partir do cliente 0.3.9.
5. Em uma cópia de teste, confira o backup local, a restauração manual e o estado dos dados. O aceite físico exige registrar o resultado de cada etapa.

O lançador registra a cópia anterior ao trocar instalações. Se detectar uma exceção antes do primeiro pedido de diagnóstico da interface, com sessão gráfica e navegador disponíveis, tenta restaurar os arquivos conferidos, pausa a automação e reabre a versão anterior. O banco pessoal é mantido. Na migração da 0.3.8 sem marcador, o recurso exige o evento de instalação e uma das duas cópias 0.3.8 reconhecidas, sem política de assinatura ativa. Não há garantia de recuperação automática em falta de energia, falha antes de carregar o lançador, travamento sem erro, banco incompatível ou cópia anterior inválida. Nesses casos use `--recovery` a partir de uma cópia íntegra.

### Atualizações a partir da 0.4.9

O cliente 0.4.9 exibe o texto opcional de novidades contido no ZIP após conferir o pacote. O manifesto público mantém o formato anterior. A verificação de espaço considera os volumes de instalação e de backup. A troca de pastas de uma instalação existente requer suporte a `renameat2` com `RENAME_EXCHANGE`. Sem suporte a instalação ativa fica preservada. Para usar essa proteção já na migração, execute `--upgrade` a partir da pasta extraída da 0.4.9. O atualizador de uma instalação antiga ainda usa o procedimento da própria versão.

### Uso do atualizador

1. Pressione **Alt+U** ou escolha **Atualizações**. O botão **Atualizar AEGIS** consulta a branch pública `main` de `leoulson/AEGIS`. Se houver versão mais recente, confira a versão e o tamanho. As notas opcionais vêm de `preview.json` correspondente ao manifesto, com `preview.sig` quando a assinatura é exigida. Selecione **Baixar**. O AEGIS volta a conferir o manifesto antes do download e verifica tamanho, SHA-256, estrutura e, quando configurada, assinatura do manifesto.
2. **Na instalação Linux**, uma atualização verificada é aplicada ao fechar normalmente. Para reabrir a nova versão em seguida, use **Instalar e reabrir → Confirmar e reabrir**. **Voltar** fecha a confirmação sem descartar o pacote. Para impedir a instalação ao sair, selecione **Cancelar instalação**. Salve o que precisar da calculadora antes de fechar.
3. **Na pasta extraída**, a verificação é manual. Se o pacote for mais recente que a cópia em execução e a instalada, use **Instalar e reabrir** para aplicá-lo. Sair sem confirmar descarta o download. O AEGIS não substitui um destino não reconhecido nem uma versão igual ou superior. A prévia HTML aberta sem Python apenas orienta como iniciar o lançador.
4. **Atualização automática** fica disponível na cópia instalada. Ao habilitar, o AEGIS verifica a cada abertura e a cada seis horas de uso. Se uma tentativa falhar por falta de rede, o aplicativo tenta de novo após cinco minutos ou ao reconectar. **Cancelar nova tentativa** interrompe a repetição manual. Desativar a automação interrompe futuras consultas automáticas.
5. **Se houver falha**, confira internet, relógio, certificados do Linux e acesso a `raw.githubusercontent.com`. Uma consulta remota sem resposta é encerrada logicamente após 75 segundos. Se o serviço local não responder em oito segundos, use **Consultar estado** ou reabra pelo lançador. Verifique espaço livre, permissões, histórico e versão instalada antes de repetir uma instalação. Fechar durante um download incompleto não aplica o pacote.

O processo Python consulta `downloads/update.json` e `downloads/AEGIS-Linux-atualizado.zip` em `raw.githubusercontent.com/leoulson/AEGIS/main`. Quando existe chave pública configurada, consulta também `downloads/update.sig`. Termos de busca, credenciais e dados clínicos não fazem parte dessas requisições. A troca de versão preserva o banco e mantém uma cópia da instalação anterior. Não desligue o dispositivo durante a instalação.

### Assinatura opcional e instalação por mídia

A 0.3.7 introduz suporte à assinatura destacada do manifesto com Ed25519 via OpenSSL 3. O canal atual não contém uma assinatura oficial. Sem chave local, o atualizador mantém a política de HTTPS, SHA-256 e validação do ZIP. O hash sozinho não autentica a origem.

Em distribuição administrada, o responsável guarda a chave privada fora do projeto, executa `python3 aegis-linux/package.py --sign-key /caminho/externo/chave-privada.pem --public-key /caminho/externo/chave-publica.pem` e publica juntos ZIP, manifesto, assinatura e os arquivos de prévia gerados. A chave pública correspondente deve ser conferida por canal independente e provisionada pelo administrador em `/etc/aegis/update.pem`, protegida contra escrita por usuários comuns. Só configure a chave quando houver um canal assinado disponível. Com a chave configurada, a falta de assinatura, chave inválida ou falha do OpenSSL bloqueia a atualização. Não há retorno automático ao modo sem assinatura.

No painel GTK da instalação 0.4.9, use **Alt+U → Atualizar pelo pendrive**, escolha a pasta e confirme a versão conferida. Para instalar pelo terminal com a política assinada ativa, use o lançador **já instalado** a partir da 0.3.7 e a pasta contendo `update.json`, `update.sig` e `AEGIS-Linux-atualizado.zip` de uma versão posterior. Feche o aplicativo antes de executar

```bash
python3 "${XDG_DATA_HOME:-$HOME/.local/share}/aegis-prototipo/aegis.py" --update-from /caminho/da/pasta
```

O instalador verifica a assinatura dos bytes do manifesto, a versão, o tamanho, o hash e a estrutura antes de preparar a troca. A primeira instalação e a recuperação de instalações antigas ainda dependem de uma cópia confiável. Clientes anteriores à 0.3.7 não verificam a assinatura.

A opção `--public-key` verifica a assinatura com a chave indicada antes de substituir os arquivos de distribuição. Teste a cadeia com chaves descartáveis fora do repositório. Para o canal oficial, mantenha a chave privada em ambiente controlado e distribua a pública por meio independente. Não instale uma chave de teste nos aparelhos. Nesta versão, o canal continua sem assinatura oficial e compatível com a 0.3.8.

### Conectividade e histórico

O indicador no cabeçalho mostra a disponibilidade de rede percebida pelo navegador e o resultado da última verificação do GitHub. Uma rede local pode estar ativa sem acesso à internet. O indicador não envia sondagens extras. Se uma consulta falhar e a rede voltar, o aplicativo antecipa a tentativa pendente. Sem automação ou solicitação prévia, reconectar não inicia download.

**Histórico de atualizações** exibe até 20 eventos em ordem decrescente, com data do relógio do sistema, versão e resultado. O arquivo local fica em `aegis-prototipo-updates/history.json`, ao lado da instalação. Na migração da 0.3.3, o primeiro registro pode ser apenas a versão em uso. O histórico não recupera eventos anteriores nem inclui buscas ou dados de pacientes.

### Atualização manual por arquivo ou Git

Obtenha a nova versão do repositório com `git pull --ff-only` na branch desejada ou extraia o novo pacote de uma fonte confiável, inclusive via USB. Feche o AEGIS. Execute na nova cópia:

```bash
python3 aegis-linux/aegis.py --upgrade
```

O instalador prepara os arquivos, testa a importação do lançador, cria uma cópia verificada do banco padrão existente e move a instalação anterior para um diretório com sufixo único. O atalho continua apontando para a pasta habitual. Se a troca da pasta falhar, o instalador tenta repor a anterior. Para reverter manualmente, feche o AEGIS, renomeie a pasta instalada e devolva à anterior o nome `aegis-prototipo`. Confira os caminhos impressos durante a atualização. O manifesto local detecta alterações acidentais nos arquivos instalados. A distribuição ainda depende de conferência manual da origem do pacote.

### Publicar a próxima versão

Na cópia limpa do repositório, incremente a versão em `aegis/__init__.py` e as versões editoriais dos pacotes e fichas alterados. Execute os testes e `python3 aegis-linux/package.py`. Envie o ZIP e `downloads/update.json` no mesmo commit. O aplicativo instalado só encontra versões disponíveis na `main` pública. Um PR aberto não habilita a distribuição.

## Calculadora na 0.3.6

Ao trocar o medicamento ou o modo de cálculo, informe novamente a dose quando aplicável, a frequência e a concentração. A mudança de unidade de idade ou de dose apaga o respectivo valor. Ao alterar dados no modo de referência, confira o escopo novamente. Não houve mudança das referências de dose nesta versão.

## Estudo offline e preferências

O painel de progresso contabiliza todos os cartões da especialidade selecionada, inclusive os que estão fora da fila exibida. A barra mostra a fração já avaliada. As marcações são autoavaliações.

- Em **Flashcards**, filtre por especialidade e fila de estudo. Os cartões vêm das seções `caso` e `resposta` de cada ficha. A classificação **Rever** ou **Já sei** fica no SQLite e deixa de valer quando a ficha muda. A fila **Ainda não avaliados** inclui as novas revisões.
- **Leituras** mostra os últimos 20 documentos distintos abertos, com horário do sistema. **Limpar histórico** pede confirmação e mantém os favoritos e as avaliações. Desmarcar o registro em **Preferências** interrompe novas gravações e mantém as anteriores. Os backups antigos ainda contêm o histórico salvo na ocasião.
- Em **Preferências**, selecione 100%, 115%, 130% ou 150% para o texto de leitura e os flashcards. Escolha três atalhos diferentes para a tela inicial e salve. O padrão de **Alt+1**, **Alt+2** e **Alt+3** é abrir flashcards, leituras e calculadora, respectivamente. Também é possível escolher busca, salvos ou atualizações. Os botões continuam disponíveis se o desktop interceptar as teclas.

## Verificação do acervo

O painel **Diagnóstico do dispositivo → Pacotes verificados** detalha as edições incluídas. Use **Verificar novamente** para repetir a conferência. Para testar o banco pelo terminal, sem Chromium ou sessão gráfica, use

```bash
python3 aegis-linux/aegis.py --verify-library
```

Em instalação nova, abra o aplicativo uma vez para criar o banco. Para um acervo personalizado, acrescente `--db CAMINHO`. O comando retorna 0 quando todos os nove pacotes incluídos puderam ser confrontados com a mesma edição. O código 1 indica falha ou verificação parcial. Confira os campos do relatório.

- `verified` lista os pacotes conferidos, incluindo textos, seções, referências, vínculos e ações. A comparação usa a cópia local do pacote. O manifesto da instalação verifica hashes e não tem assinatura digital.
- `pending` indica pacote ausente ou antigo. O lançador tenta importá-lo na próxima abertura. Um identificador já ocupado por outra origem pode impedir a importação.
- `external` identifica edição mais recente do mesmo pacote, preservada sem substituição. A verificação por comparação não cobre essas edições nem pacotes extras de terceiros.
- `damaged` identifica fichas divergentes da mesma edição. Use a opção 3 abaixo. Em caso de `conflicts`, confira a origem e preserve as alterações locais antes de restaurar uma cópia confiável.

A verificação de conteúdo ocorre na inicialização, nos diagnósticos e na validação dos backups. A integridade dos arquivos não comprova a validade clínica do conteúdo.

## Backup e recuperação do SQLite

Use **Recuperação → Criar backup verificado**. O arquivo `backup-*.sqlite3` fica ao lado do banco e inclui acervo, favoritos, leituras, preferências e avaliações. Guarde uma cópia em outro dispositivo para se proteger de falha no cartão SD. Os arquivos contêm dados locais de estudo e devem ser protegidos.

Se a interface não abrir, feche as instâncias do AEGIS. Em um terminal, como o mesmo usuário Linux, abra a raiz de um pacote 0.4.9 íntegro e execute

```bash
python3 aegis-linux/aegis.py --recovery
```

Para um banco personalizado, acrescente `--db /caminho/do/banco`. Selecione a ação, confira a data, a origem e o destino e digite `RESTAURAR` para confirmar. Enter sem confirmação cancela.

1. **Restaurar o banco** lista backups locais e preserva uma cópia do banco substituído. Alterações posteriores ao backup não são mescladas. Para cópia externa, use `--restore`.
2. **Voltar à instalação anterior** verifica os arquivos da pasta `aegis-prototipo-anterior-…` contra o manifesto SHA-256 local. Preserva a instalação substituída em `aegis-prototipo-preservado-…`, mantém o banco atual e pausa a atualização automática. Use apenas cópias confiáveis. O manifesto não tem assinatura digital.

3. **Verificar e reparar fichas** lista os identificadores divergentes. Confira a lista e digite `REPARAR`. A operação preserva primeiro o banco em `.antes-do-reparo-…`. Essa cópia pode conter o defeito original. O AEGIS regrava apenas as fichas afetadas dos pacotes compatíveis, atualiza o índice de busca e verifica o resultado antes de confirmar a transação. Em caso de falha, as alterações são revertidas. Para arquivos de referência ausentes ou alterados, use um pacote íntegro do AEGIS. Para danos estruturais do SQLite, restaure um backup.

Após restaurar, abra pelo menu do Linux. Confira a versão, uma ficha e os favoritos. Se necessário, recupere separadamente o backup do banco compatível. Só reative a atualização automática após resolver a causa da falha.


Feche o aplicativo e os demais clientes do banco. Use um nome de arquivo novo para cada exportação.

```bash
python3 aegis-linux/aegis.py --backup ~/aegis-copia.sqlite3
python3 aegis-linux/aegis.py --restore ~/aegis-copia.sqlite3
```

A restauração verifica o esquema e a integridade do backup e preserva o banco substituído com o sufixo `.anterior-…`. Se houver arquivos de diário SQLite, aguarde o encerramento dos clientes e verifique o estado do banco antes de prosseguir. Preserve o conjunto completo para recuperação. Em caso de falha do lançador instalado, use a cópia extraída do pacote. Para um banco alternativo, passe `--db CAMINHO` também nas operações de manutenção.

## Verificação no Raspberry Pi 1 Model B+

Na janela GTK 3, use **Ctrl+K** para pesquisar e **F2** para abrir a calculadora. Para testar a recuperação, use **F10** na imagem do AEGIS OS e escolha **7** para vídeo seguro ou **8** para leitura em texto. Meça o tempo até a primeira busca, RAM disponível e temperatura no aparelho para comparar versões.


1. Confira o diagnóstico com a sessão gráfica aberta e a rede desligada.
2. Abra um documento, salve-o e reinicie o dispositivo. Confirme o início em tela cheia e o favorito.
3. Confira o uso de memória, o espaço livre, a temperatura quando disponível e o tempo até a primeira busca.
4. Teste a calculadora com dados fictícios. O conteúdo é educacional e aguarda validação clínica.
5. Exporte um backup e restaure em outro caminho com `--db`. Confirme a leitura dos documentos restaurados.

O histórico de testes da versão inicial está em [VALIDACAO.md](VALIDACAO.md). A execução física da versão atual ainda requer validação.

## Biblioteca médica

### Revisão clínica e novos pacotes

Na versão 0.3.9 há 60 fichas de estudo em 12 especialidades, 13 pacotes e três exemplos de navegação. Os pacotes `content/nefrologia/nefrologia.json` e `content/hematologia/hematologia.json` podem ser importados separadamente. Em uma instalação nova, confira 63 documentos, 60 flashcards e os termos `renal cga` e `hemolitica coombs`.

Na raiz do pacote, execute `python3 aegis-linux/aegis.py --export-review revisao.csv`. O arquivo novo, em UTF-8 e separado por ponto e vírgula, contém uma linha por seção dos pacotes distribuídos, com texto, fontes, versão e campos para revisor, data, parecer e correção. Um arquivo existente é preservado. O CSV exclui o banco pessoal e edições locais. Nenhuma marcação na planilha libera uma ficha automaticamente. O responsável deve conferir as fontes originais, revisar o material, registrar o parecer e publicar uma nova revisão do pacote validado.


### Neurologia e Gastroenterologia

O lançador 0.3.5 inclui 33 documentos em uma instalação limpa. São cinco fichas por especialidade e três exemplos de navegação. A primeira página mostra até 30 resultados. Use **Próximas** para avançar. A busca percorre o acervo inteiro.

Para acrescentar apenas estas dez fichas à 0.3.4, selecione um JSON por vez em **Importar fichas** ou execute na raiz do pacote com o mesmo banco do lançador

```bash
python3 -m aegis import-cards content/neurologia/neurologia.json
python3 -m aegis import-cards content/gastroenterologia/gastroenterologia.json
python3 -m aegis search "avc penumbra"
python3 -m aegis search "pancreatite lipase"
```

A importação isolada adiciona conteúdo. As ferramentas de estudo e recuperação exigem a atualização do aplicativo. As sínteses estão pendentes de revisão clínica e destinam-se ao estudo de adultos. Leitura, casos e referências bibliográficas funcionam offline. Abrir sites externos exige conexão.

### Pneumologia e Endocrinologia

Na versão 0.3.4, uma instalação nova pelo lançador contém 23 documentos, sendo cinco fichas em cada uma das quatro especialidades e três exemplos. Catálogos personalizados podem ter outros totais. Para importar apenas os novos conteúdos, selecione cada JSON em **Importar fichas** ou execute na raiz do pacote

```bash
python3 -m aegis import-cards content/pneumologia/pneumologia.json
python3 -m aegis import-cards content/endocrinologia/endocrinologia.json
python3 -m aegis search "asma broncoespasmo"
python3 -m aegis search "cetoacidose kussmaul"
```

Abra **Caso fictício** e confira a resposta comentada com a rede desligada. O material é educacional, com revisão clínica pendente. Os controles de energia e o histórico requerem a atualização do aplicativo completo.

### Cardiologia

O lançador 0.3.4 inclui cinco fichas de Cardiologia e as cinco de Infectologia. Para transferir apenas Cardiologia, copie `content/cardiologia/cardiologia.json` e importe `aegis.cardiologia` v1 pela interface ou com `python3 -m aegis import-cards content/cardiologia/cardiologia.json`. Para conferir a busca offline, experimente `hipertensao avental` ou `gasping compressoes`.

As fichas de adultos abrangem hipertensão arterial, insuficiência cardíaca, síndrome coronariana aguda, fibrilação atrial e parada cardiorrespiratória. O conteúdo é educacional, aguarda revisão clínica independente e não preenche a calculadora. Em emergência no Brasil, ligue 192.

### Infectologia

Para atualizar uma instalação anterior, feche o AEGIS e execute `python3 aegis-linux/aegis.py --upgrade` na pasta extraída da versão 0.3.4. Abra o aplicativo pelo lançador. As cinco fichas de Infectologia aparecem no filtro **Infectologia**. Versões iguais ou superiores dos pacotes locais são preservadas. Se um documento de outra origem ocupar o mesmo identificador, o pacote em conflito é ignorado por inteiro e o lançador emite um aviso no terminal.

Para atualizar apenas o acervo, transfira os arquivos JSON por pendrive. Em **Importar fichas**, confira os dados e confirme **Importar pacote** para cada arquivo necessário.

- Na 0.3.1 com dengue, importe somente `content/infectologia/infectologia.json`. O pacote `aegis.infectologia.complementar` v1 inclui quatro fichas.
- Na 0.3.0 sem dengue, importe também `content/infectologia/dengue.json`. O pacote `aegis.infectologia.dengue` v1 contém uma ficha.

Para usar o terminal na raiz do projeto com o banco padrão, os comandos equivalentes são

```bash
python3 -m aegis import-cards content/infectologia/dengue.json
python3 -m aegis import-cards content/infectologia/infectologia.json
python3 -m aegis search "hanseniase neurite"
python3 -m aegis read infectologia.hanseniase
```

A partir da 0.3.1, use Tab para chegar ao índice da ficha e selecione **Caso fictício** na lista de tópicos. Pressione Enter em **Conferir resposta comentada** para comparar seu raciocínio. As referências e datas de consulta aparecem na ficha sem acesso à internet. A abertura dos links externos requer conexão. As fichas não registram dados de pacientes nem preenchem a calculadora.

**Revisão clínica pendente.** Os grupos de manejo e as janelas diagnósticas seguem as referências brasileiras indicadas em cada seção. Os textos resumem o raciocínio para estudo. O atendimento individual requer avaliação profissional e consulta aos protocolos vigentes. As datas de acesso identificam a consulta bibliográfica.

A síntese adapta material dos manuais do Ministério da Saúde, com reorganização, paráfrase e roteiro de estudo original. As fichas são disponibilizadas sob [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/), separadamente do código MIT. As publicações independentes referenciadas mantêm as próprias licenças.

### Consulta e importação

A tela inicial apresenta **Importar fichas** quando aberta pelo lançador. Selecione um arquivo JSON local ou no pendrive. Confira o identificador, a versão e a quantidade de fichas antes de confirmar. Use somente arquivos de procedência conhecida. A revisão é informada pelo editor do pacote e o aplicativo não autentica a identidade do revisor.

Para experimentar, extraia o ZIP e escolha `content/exemplo-fichas.json`. Pesquise `medica navegacao`, abra a ficha e selecione **Explorar ferramentas**. O atalho da calculadora reinicia o formulário, sem transferir dose ou dados pessoais. Os links de fontes usam internet somente quando abertos. A descrição bibliográfica permanece disponível offline.

Também é possível importar pela linha de comando, na raiz do projeto. Para testar em um banco separado:

```bash
python3 -m aegis --db ~/teste-aegis.sqlite3 import-cards content/exemplo-fichas.json
python3 aegis-linux/aegis.py --db ~/teste-aegis.sqlite3
```

Para download explícito, use `python3 -m aegis import-cards "$URL_HTTPS" --sha256 "$HASH_ESPERADO"`. Defina as variáveis com o endereço HTTPS do JSON e o SHA-256 hexadecimal obtido por um canal confiável. Esse hash verifica os bytes do arquivo. A assinatura digital do editor ainda está pendente. O mesmo parâmetro é opcional para arquivos locais.

### Formato aegis.cards.v1

Use o [exemplo completo](../content/exemplo-fichas.json) como modelo. O limite por arquivo é 4 MiB em UTF-8. As versões são números inteiros positivos. Cada identificador usa até 96 caracteres entre letras minúsculas sem acentos, algarismos, ponto, hífen e sublinhado, começando com letra ou algarismo.

| Registro | Campos e regras |
|---|---|
| Pacote | `format` igual a `aegis.cards.v1`, identificador `package`, `version` e lista `cards` |
| Ficha | `id` global estável, `version`, título `title`, especialidade `category`, resumo `summary`, licença `license`, `status`, `sources` e `sections` |
| Revisão | Use `pending` até concluir a revisão. Para `reviewed`, inclua `reviewer` e data `reviewed` em AAAA-MM-DD. Reavalie o estado após cada edição. |
| Fonte | `id`, referência `citation` com autoria, edição e página ou seção, `url` HTTPS e data `accessed` em AAAA-MM-DD |
| Seção | `id`, `title`, texto simples `body` e lista `sources` com pelo menos um ID de fonte da mesma ficha |
| Navegação opcional | `choices` contém objetos com rótulo `label` e destino `target` apontando para uma seção da ficha. `calculator: true` exibe o atalho. |

Aumente a versão da ficha alterada e a do pacote. Reimportar o mesmo pacote não duplica registros. Se um ID conflitar, uma versão regredir ou uma fonte estiver ausente, a operação inteira é cancelada. Fichas omitidas em atualizações permanecem instaladas. Os favoritos usam o ID da ficha.

A busca combina até 32 termos em 512 caracteres e ignora maiúsculas e acentos. O índice FTS5 usa trigramas quando disponíveis. Termos curtos ou instalações sem esse recurso usam varredura local. A primeira abertura após atualizar prepara as novas tabelas. O formato anterior continua disponível em `init --source` para documentos simples.
