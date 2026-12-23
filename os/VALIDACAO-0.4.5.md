# AEGIS 0.4.5 · verificação e limites

[Guia do B+](README.md) · [Guia do Linux](../aegis-linux/LEIA-ME.md) · [Arquivos e capturas](https://github.com/leoulson/AEGIS/releases/tag/v0.4.5)

## O que conferir

| Área | Comportamento e verificação |
| --- | --- |
| Marca | O [gerador](render_brand.sh) recorta o escudo e as letras da [imagem de introdução](../docs/assets/aegis-intro-logo.webp). A versão compacta dispensa o subtítulo e adapta a cor das letras ao fundo. Os dois PNGs são locais. Para reproduzir, execute `bash os/render_brand.sh` com ImageMagick. |
| Inicialização | [Simulações](test_startup.py) cobrem falta de confirmação, perda de pulso, falha ao iniciar o X, retorno ao menu e leitura em texto sem repetição. [Teste instalado](test_installed.py) verifica o primeiro desenho da janela, a marca, o sinal de atividade e a abertura dos 63 documentos no catálogo ARMv6 emulado. |
| Dados | [Testes de backup](../tests/test_backup045.py) cobrem rotação por banco, cópia alterada, erro de gravação e restauração. A simulação local de atualização 0.4.4 → 0.4.5 → 0.4.4 manteve o banco de estudos idêntico após a reversão. |
| Aplicativo | [Testes do atualizador](../aegis-linux/tests/test_update045.py) usam chaves descartáveis. Conferem troca da chave durante a operação, adulteração, divergência de versão, pouco espaço e compatibilidade com o canal anterior. |
| Interfaces | [Testes Linux](../.github/workflows/aegis-linux.yml) usam Chrome, WebKitGTK e GTK com Xvfb. Resoluções GTK de 640 × 480, 800 × 480 e 1280 × 720. Rede, energia, monitor e áudio são simulados. |
| Imagem | A [montagem](../.github/workflows/aegis-os.yml) usa uma base 0.4.0 conferida por hash, QEMU em modo usuário, X virtual e verificações das partições e do XZ. A validação clínica e a partida física continuam pendentes. |

## Custo da interface nativa

Em x86-64, Python 3.12.16, SQLite 3.55.0, 63 documentos, três leituras recentes e 60 flashcards. Os tempos abaixo medem consultas com cache aquecido e uma conexão por operação, em 200 amostras por versão. Para reproduzir, extraia os dois códigos em diretórios separados e rode `python3 -B os/benchmark.py CAMINHO_044 CAMINHO_045` na 0.4.5.

| Operação | Mediana 0.4.4 | Mediana 0.4.5 | P95 0.4.4 | P95 0.4.5 |
| --- | ---: | ---: | ---: | ---: |
| Dados da tela inicial | 0,278 ms | 0,180 ms | 0,437 ms | 0,415 ms |
| Lista de cartões | 0,420 ms | 0,301 ms | 0,588 ms | 0,859 ms |
| Busca | 0,409 ms | 0,384 ms | 0,616 ms | 0,633 ms |

A lista de cartões retinha 68.541 bytes no Python e passou a reter 24.473, medidos com `tracemalloc` em uma leitura separada. A lista agora guarda apenas os campos necessários para escolher um cartão. Pergunta e resposta são buscadas ao abrir o cartão. O P95 da lista e o da busca aumentaram nessa execução. Os tempos variam com a carga. O ensaio exclui a janela, o boot e o consumo total de RAM.

## Verificar a origem

Com a [CLI do GitHub](https://cli.github.com/manual/gh_attestation_verify), consulte a atestação do fluxo de montagem de cada arquivo baixado. Exemplo para o PowerShell com conexão à internet e acesso ao GitHub.

```powershell
gh attestation verify AEGIS-OS-0.4.5-Pi1Bplus-armhf.img.xz --repo leoulson/AEGIS
gh attestation verify AEGIS-Linux-atualizado.zip --repo leoulson/AEGIS
```

A atestação associa os arquivos ao fluxo de montagem. O verificador no dispositivo usa outro mecanismo, Ed25519 com uma chave pública local. O canal público ainda não distribui `update.sig` oficial. Sem a chave configurada, o aplicativo usa HTTPS e SHA-256. A atualização por mídia exige assinatura. Veja o [procedimento de assinatura](../aegis-linux/LEIA-ME.md#atualização).

## Aceite em hardware

No Raspberry Pi 1 Model B+, use outro microSD íntegro. Registre a versão, o modelo e o monitor. Compare as opções 7 e 1, confirme apenas se a janela estiver visível e repita dez partidas sem rede. Em uma tentativa controlada, deixe a primeira confirmação expirar e observe a volta ao console e a abertura do leitor. Confira busca, flashcards, desligamento, restauração em banco de teste e exportação manual. A ausência de sinal HDMI com GTK ativo e travamentos completos da placa podem escapar à supervisão.

A revisão foi dividida entre agentes de inicialização, backup e atualização. A integração incluiu a identidade visual, a redução de leituras, a imagem e a verificação dos pacotes. O acervo e as regras da calculadora permanecem educacionais e sem revisão clínica concluída.
