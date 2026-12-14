# AEGIS

**A conexão cai. O conhecimento permanece.**

![Identidade visual AEGIS — escudo laranja e nome completo](docs/assets/aegis-intro-logo.webp)

Protótipo experimental de biblioteca de conhecimento em saúde **offline-first** para **Raspberry Pi 2**. **AEGIS 0.3.1 · uso educacional experimental, sem validação clínica.**

## Objetivo
Preservar localmente acesso a materiais educativos e referências em saúde em contextos de conectividade instável. O terminal e a interface Linux compartilham um banco SQLite local. O lançador abre o Chromium com um serviço Python restrito a 127.0.0.1 durante a sessão. A pesquisa, os favoritos e os cálculos funcionam sem internet.

Site de divulgação (independente do aplicativo): https://aegis-offline.leoulson.chatgpt.site

## Galeria visual

### Hardware de referência — Raspberry Pi 2 Model B
![Raspberry Pi 2 Model B — renderização ilustrativa](docs/assets/raspberry-pi-2.webp)

*Representação gráfica do Raspberry Pi 2 Model B, plataforma de referência do AEGIS. Esta imagem é ilustrativa, não uma fotografia do hardware real nem um modelo CAD.*

### Arquitetura técnica
![Fluxo de dados local](docs/assets/aegis-architecture.svg)

## AEGIS Linux 0.3.1

[Baixar pacote Linux](downloads/AEGIS-Linux-atualizado.zip) · [Instalação, atualização e recuperação](aegis-linux/LEIA-ME.md)

Extraia o pacote completo ou use a raiz do repositório. No Linux, use uma conta comum, Python 3.9+ com SQLite, desktop e Chromium/Chrome. O primeiro início cria o catálogo de demonstração se o banco estiver ausente.

```bash
python3 aegis-linux/aegis.py --check
python3 aegis-linux/aegis.py
```

Para instalar pela primeira vez, use `python3 aegis-linux/aegis.py --install`. Para substituir uma instalação anterior, feche o aplicativo e execute `python3 aegis-linux/aegis.py --upgrade` a partir da nova cópia. A atualização preserva a versão anterior e cria um backup do banco existente.

O início após login aceita XDG ou labwc. A tela mostra diagnóstico, busca por conteúdo, filtros de categoria, leitura, fontes e favoritos persistentes. Abrir diretamente o HTML ativa uma prévia com exemplos temporários.

## Biblioteca médica

### Infectologia · dengue

Ao abrir o AEGIS pelo lançador Linux, pesquise **dengue**. A [ficha educacional](content/infectologia/dengue.json) inclui 24 seções, referências vinculadas, um roteiro dos grupos A a D e um caso para revisão. Use o índice da ficha para saltar para um tópico pelo teclado. O conteúdo aguarda revisão clínica independente e serve para estudo.

A ficha acompanha a instalação e pode ser [importada separadamente](aegis-linux/LEIA-ME.md#dengue) em equipamentos com a versão 0.3.0. A consulta funciona sem rede. Abertura das publicações externas requer internet.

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

O acervo contém um módulo educacional de dengue e exemplos de navegação. Permanecem pendentes a validação física no Raspberry Pi 2 com Raspberry Pi OS 32 bits, a curadoria clínica, a distribuição assinada e a imagem do sistema. O [histórico anterior](aegis-linux/VALIDACAO.md) registra os ensaios do protótipo inicial.

## Testes

```bash
python3 -m unittest discover -s tests -v
python3 -m unittest discover -s aegis-linux/tests -v
node --test aegis-linux/tests/medication.test.cjs
python3 aegis-linux/tests/browser.py
```

O último comando usa Playwright com Chromium em um banco temporário e bloqueia requisições externas. Consulte o [fluxo de testes Linux](.github/workflows/aegis-linux.yml) para as dependências de desenvolvimento.

Código sob licença MIT. Elementos visuais são conceituais.
