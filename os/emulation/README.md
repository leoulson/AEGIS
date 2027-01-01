# Laboratório ARMv6 do AEGIS OS 0.4.9

O laboratório inicia uma cópia da imagem do sistema em uma máquina virtual, sem cartão ou Raspberry conectado. Pelo Windows, abra o [fluxo do AEGIS OS](https://github.com/leoulson/AEGIS/actions/workflows/aegis-os.yml) no GitHub Actions. Consulte o resumo da execução e baixe o artefato `AEGIS-OS-0.4.9-serial`. Extraia o ZIP e abra `report.md`, `serial.log`, `panel.png` e `exam.png`. Em uma execução interrompida, parte dos arquivos pode faltar.

## Uma ou dez partidas

Na execução manual do [fluxo](../../.github/workflows/aegis-os.yml), escolha **1** para o ensaio completo ou **10** para o lote. O envio ao ramo `codex/aegis-os-0.4.9` também solicita o lote quando a mensagem do último commit contém `[lab-10]`.

| Partida | Modo | Verificação adicional |
|---|---|---|
| 1 | `full` | Atualização offline da 0.4.8 para a 0.4.9, rejeição de pacote truncado, backup automático e retorno à 0.4.8 preservando um favorito. |
| 2 a 9 | `standard` | Repetição dos testes comuns em uma cópia nova a cada partida. |
| 10 | `power` | Após sincronizar o cartão virtual, o laboratório encerra o QEMU à força. Uma partida adicional reutiliza essa cópia para conferir o catálogo, o histórico do simulado e o acionamento do resgate em texto. |

O lote usa a mesma imagem comprimida e compara o SHA-256 de cada cópia com o da primeira. As partidas seguintes geram artefatos com os sufixos `-2` a `-10`. O resumo apresenta a contagem confirmada e só calcula a mediana de tempo até `READY` quando há dez confirmações. A partida de recuperação fica fora da mediana.

## Testes comuns

1. O QEMU carrega o kernel e o sistema de arquivos da imagem em uma CPU ARM1176 com 512 MiB no perfil `raspi1ap` ou, se indisponível, `raspi0`. O convidado fica sem interface de rede. Uma árvore de dispositivos externa derivada da do B+ desativa o controlador de energia incompatível com a emulação. O arquivo no cartão permanece intacto.
2. Um serviço temporário executado como usuário comum confere Linux ARMv6, edição instalada, 123 documentos, 120 cartões de revisão, 100 questões em 24 áreas e 12 calculadoras. Verifica busca, leitura, favoritos, progresso, simulado, caderno e backup. Em um banco descartável, interrompe uma transação com SIGKILL e confere a integridade e a preservação do favorito após reabrir.
3. Na cópia de teste, um observador verifica o quadro GTK e envia teclas pelo XTEST do servidor X. Enter confirma o painel, F6 e Tab permitem iniciar um simulado, A e Enter respondem às cinco questões. O teste confere a correção e as explicações, usa Esc para voltar, abre as ferramentas com F7 e retorna à biblioteca. O monitor do QEMU captura o painel e o simulado em arquivos separados.
4. O modo `full` usa uma pasta pessoal descartável e uma chave de teste gerada para a execução. Só a parte pública entra na VM. Esse ensaio não comprova assinatura oficial de distribuição.

## Como ler os registros

| Registro | Interpretação |
|---|---|
| `AEGIS-LAB START` | O Linux iniciou o serviço no convidado. |
| `AEGIS-PROBE PASS` | Os testes independentes do catálogo e do banco passaram. O painel tem critérios próprios. |
| `PAINT` e `READY` | Primeiro quadro GTK e confirmação por Enter. O teste segura o quadro por dez segundos antes de confirmar para permitir a captura externa. |
| `EXAM GRADED 5` e `KEYBOARD PASS` | Correção e sequência de teclado concluídas. |
| `AEGIS-LAB UPGRADE PASS` | Atualização e reversão concluídas com chave de teste. |
| `AEGIS-LAB CUT` | Ponto de interrupção da VM no modo `power`. |
| `AEGIS-PROBE POWER-CYCLE PASS`, `RESCUE` e `AEGIS-LAB RECOVERED` | Em `recovery.log`, confirmação de persistência e acionamento do resgate após o corte. |
| `UNSEEN`, `STALL`, `FAIL` ou `TIMEOUT` | Consulte o evento anterior em `serial.log` para identificar a etapa interrompida. |
| `success` em `report.json` | Resultado conjunto das verificações exigidas para o modo escolhido. |

Os tempos são do convidado. A memória disponível é a do sistema inteiro e a medição do SQLite exclui a renderização. O modelo informado pelo Linux vem da árvore de dispositivos. O [QEMU](https://www.qemu.org/docs/master/system/arm/raspi.html) carrega o kernel diretamente e não exercita o firmware do [Pi 1 Model B+](https://www.raspberrypi.com/products/raspberry-pi-1-model-b-plus/). HDMI, alimentação, estabilidade do microSD, teclado USB e desempenho real exigem [teste físico](../VALIDACAO-0.4.9.md).

## Reprodução em VM Ubuntu 24.04 descartável

Use uma máquina com dispositivos loop, privilégios administrativos e espaço para descompactar a imagem. O fluxo monta a cópia como administrador. Use imagem e arquivos de origem confiável. Na raiz da mesma revisão usada para a construção, coloque a imagem e o respectivo arquivo `.img.xz.sha256` em `dist/`. O modo completo também usa o ZIP e o manifesto da 0.4.9 em `downloads/`. O computador anfitrião baixa o pacote anterior e verifica seu SHA-256. Para reutilizar uma cópia local da 0.4.8, defina `AEGIS_PREVIOUS` com o caminho absoluto do ZIP.

```bash
sudo apt-get update
sudo apt-get install -y qemu-system-arm device-tree-compiler python3-pil curl openssl xz-utils
python3 os/emulation/test_reports.py
bash os/emulation/run.sh dist/AEGIS-OS-0.4.9-Pi1Bplus-armhf.img.xz 0.4.9 123 full
```

O primeiro teste usa registros sintéticos e verifica somente a análise dos relatórios. O último comando inicia a VM. Troque `full` por `standard` ou `power` para os demais ensaios. Cada execução cria uma pasta `reports/`. Guarde-a com outro nome antes de repetir.

### Perfis anteriores

O [fluxo anterior](../../.github/workflows/aegis-system-lab.yml) usa a versão 0.4.7. Os perfis 0.4.7 e 0.4.8 conferem somas fixadas no script e observam o vídeo sem enviar teclas. Na 0.4.8, o teste exige o primeiro quadro e o retorno por falta de confirmação é esperado.

```bash
bash os/emulation/run.sh dist/AEGIS-OS-0.4.7-Pi1Bplus-armhf.img.xz 0.4.7 83
# Em outra pasta de trabalho limpa
bash os/emulation/run.sh dist/AEGIS-OS-0.4.8-Pi1Bplus-armhf.img.xz 0.4.8 103
```
