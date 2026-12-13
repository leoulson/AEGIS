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

## Atualização

Obtenha a nova versão do repositório com `git pull --ff-only` na branch desejada ou extraia o novo pacote de uma fonte confiável, inclusive via USB. Feche o AEGIS. Execute na nova cópia:

```bash
python3 aegis-linux/aegis.py --upgrade
```

O instalador prepara os arquivos, testa a importação do lançador, cria uma cópia verificada do banco padrão existente e move a instalação anterior para um diretório com sufixo único. O atalho continua apontando para a pasta habitual. Se a troca da pasta falhar, o instalador tenta repor a anterior. Para reverter manualmente, feche o AEGIS, renomeie a pasta instalada e devolva à anterior o nome `aegis-prototipo`. Confira os caminhos impressos durante a atualização. O manifesto local detecta alterações acidentais nos arquivos instalados. A distribuição ainda depende de conferência manual da origem do pacote.

## Backup e recuperação do SQLite

Feche o aplicativo e os demais clientes do banco. Use um nome de arquivo novo para cada exportação.

```bash
python3 aegis-linux/aegis.py --backup ~/aegis-copia.sqlite3
python3 aegis-linux/aegis.py --restore ~/aegis-copia.sqlite3
```

A restauração verifica o esquema e a integridade do backup e preserva o banco substituído com o sufixo `.anterior-…`. Se houver arquivos de diário SQLite, aguarde o encerramento dos clientes e verifique o estado do banco antes de prosseguir. Preserve o conjunto completo para recuperação. Em caso de falha do lançador instalado, use a cópia extraída do pacote. Para um banco alternativo, passe `--db CAMINHO` também nas operações de manutenção.

## Verificação no Raspberry Pi 2

1. Confira o diagnóstico com a sessão gráfica aberta e a rede desligada.
2. Abra um documento, salve-o e reinicie o dispositivo. Confirme o início em tela cheia e o favorito.
3. Confira o uso de memória, o espaço livre, a temperatura quando disponível e o tempo até a primeira busca.
4. Teste a calculadora com dados fictícios. O conteúdo é educacional e aguarda validação clínica.
5. Exporte um backup e restaure em outro caminho com `--db`. Confirme a leitura dos documentos restaurados.

O histórico de testes da versão inicial está em [VALIDACAO.md](VALIDACAO.md). A execução física da versão atual ainda requer validação.
