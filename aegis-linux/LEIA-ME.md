# AEGIS Linux · guia de operação

Execute os comandos na raiz do repositório ou do ZIP extraído, mantendo juntas as pastas `aegis`, `aegis-linux` e `content`. Use Raspberry Pi OS de 32 bits com sessão gráfica, Python 3.9+ com SQLite e Chromium ou Chrome instalado. Use seu usuário comum. A operação diária dispensa internet. Os links para as fontes externas da calculadora exigem conexão.

## Conferência e primeira abertura

```bash
python3 aegis-linux/aegis.py --version
python3 aegis-linux/aegis.py --check
python3 aegis-linux/aegis.py
```

O diagnóstico retorna 0 quando os pré-requisitos inspecionados estão presentes e 1 em falha. O teste do navegador executa `--version`. A sessão é detectada pelas variáveis gráficas do Linux. O primeiro início cria o banco demonstrativo se ausente. Um banco inválido interrompe a abertura e pode ser recuperado pelo terminal.

O lançador inicia um serviço temporário em 127.0.0.1, porta aleatória e URL de sessão exclusiva. A tela consulta o mesmo banco do terminal. Os cálculos ficam no navegador. Feche a janela com Alt+F4 para encerrar.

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

## Teclado e energia

| Tecla | Ação |
| --- | --- |
| Ctrl+K ou / fora de campos | Ir à busca |
| ↓ e ↑ | Percorrer os resultados a partir da busca |
| Enter | Abrir o resultado ou ativar o controle em foco |
| Esc | Fechar o leitor, voltar da calculadora ou cancelar o diálogo |
| Alt+M e Alt+U | Abrir calculadora e atualizações, respectivamente |
| Tab e Shift+Tab | Percorrer filtros, controles e índice da ficha |

No menu do AEGIS, **Reiniciar** e **Desligar** afetam o computador inteiro. Salve o trabalho de todos os programas. A confirmação expira em 30 segundos e o foco inicial fica em **Cancelar**. O aplicativo recusa o pedido durante a verificação ou com pacote aguardando instalação. Nesse caso, termine ou cancele a atualização antes. O pedido usa systemctl com os privilégios da sessão, sem sudo. A política do Linux pode recusar a operação.

## Atualização

### Pelo aplicativo instalado

1. Quem usa a versão 0.3.2 ou anterior deve fazer a atualização manual abaixo uma vez. Depois, abra o AEGIS pelo menu do Linux ou pelo início automático. A execução direta na pasta extraída exibe o botão desativado para preservar o código-fonte.
2. Em **Atualizações**, selecione **Atualizar AEGIS**. O aplicativo procura uma versão superior na branch pública `main` de `leoulson/AEGIS`, baixa o ZIP e confere tamanho, SHA-256 e estrutura. A tela continua disponível durante a consulta.
3. Para automatizar, marque **Atualizar automaticamente quando houver internet**. A preferência fica no diretório `aegis-prototipo-updates` ao lado da instalação. O aplicativo consulta ao ativar, em cada abertura e a cada seis horas de uso. Se o GitHub estiver indisponível, tenta novamente a cada cinco minutos enquanto estiver aberto. Uma busca manual também permite repetir até reconectar ou cancelar a nova tentativa. A preferência vem desativada.
4. Aguarde a confirmação da versão verificada. Feche a janela normalmente com Alt+F4 e aguarde a instalação antes de reabrir. Se desistir, selecione **Cancelar instalação** antes de fechar. Desmarcar a automação interrompe buscas futuras. Para cancelar também um pacote pronto, use o botão de cancelamento. Fechar durante o download descarta a transferência incompleta.
5. Na próxima abertura, verifique a versão no diagnóstico. Se a instalação falhar, confira o espaço livre, a data e a hora do dispositivo e as permissões de escrita. Para falhas de conexão, verifique também os certificados do sistema e o acesso a `raw.githubusercontent.com`.

Somente o processo Python acessa pela rede os caminhos fixos `downloads/update.json` e `downloads/AEGIS-Linux-atualizado.zip`. Não são enviados termos de busca, dados da calculadora ou informações do acervo. A versão instalada permanece ativa durante a leitura. O instalador testa o pacote em diretório temporário antes de trocar a pasta e conserva a instalação anterior e um backup do banco. Não desligue o aparelho durante a instalação.

**Limite de confiança.** O manifesto e o ZIP vêm do mesmo repositório via HTTPS. O hash verifica a integridade da transferência. Não há assinatura independente contra alteração da origem. Quem precisa operar sem essa confiança deve manter a automação desativada e conferir a procedência da cópia usada manualmente.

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

## Backup e recuperação do SQLite

Feche o aplicativo e os demais clientes do banco. Use um nome de arquivo novo para cada exportação.

```bash
python3 aegis-linux/aegis.py --backup ~/aegis-copia.sqlite3
python3 aegis-linux/aegis.py --restore ~/aegis-copia.sqlite3
```

A restauração verifica o esquema e a integridade do backup e preserva o banco substituído com o sufixo `.anterior-…`. Se houver arquivos de diário SQLite, aguarde o encerramento dos clientes e verifique o estado do banco antes de prosseguir. Preserve o conjunto completo para recuperação. Em caso de falha do lançador instalado, use a cópia extraída do pacote. Para um banco alternativo, passe `--db CAMINHO` também nas operações de manutenção.

## Verificação no Raspberry Pi 2

O lançador reaproveita a verificação de pacotes, banco e navegador durante a abertura. **Verificar novamente** executa um novo diagnóstico. O leitor pede apenas a representação estruturada das fichas, e o catálogo permite ao Chromium adiar a renderização de itens fora da tela. Meça o tempo até a primeira busca, RAM disponível e temperatura no aparelho para comparar versões.


1. Confira o diagnóstico com a sessão gráfica aberta e a rede desligada.
2. Abra um documento, salve-o e reinicie o dispositivo. Confirme o início em tela cheia e o favorito.
3. Confira o uso de memória, o espaço livre, a temperatura quando disponível e o tempo até a primeira busca.
4. Teste a calculadora com dados fictícios. O conteúdo é educacional e aguarda validação clínica.
5. Exporte um backup e restaure em outro caminho com `--db`. Confirme a leitura dos documentos restaurados.

O histórico de testes da versão inicial está em [VALIDACAO.md](VALIDACAO.md). A execução física da versão atual ainda requer validação.

## Biblioteca médica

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
