# Laboratório ARMv6 do AEGIS OS 0.5.0-alpha

O laboratório inicia uma cópia da imagem do sistema em uma máquina virtual, sem cartão ou Raspberry conectado. Pelo Windows, abra o [fluxo do AEGIS OS](https://github.com/leoulson/AEGIS/actions/workflows/aegis-os.yml) no GitHub Actions. Consulte o resumo da execução e baixe o artefato `AEGIS-OS-0.5.0-alpha-serial`. Extraia o ZIP e abra `report.md`, `serial.log`, `panel.png` e `exam.png`. Em uma execução interrompida, parte dos arquivos pode faltar.

## Uma ou 30 partidas

O envio à branch `codex/aegis-os-0.5.0-alpha` inicia uma partida completa. A mensagem do commit com `[lab-30]` habilita o lote e o ensaio de longa duração. Compare o SHA-256 de cada relatório com o da imagem e consulte o resumo da execução. A imagem e os artefatos de teste podem aparecer antes do resultado final.

| Partidas | Modo | Critério adicional |
|---|---|---|
| 1 a 5 | `full` | Conferir assinatura de teste, rejeitar arquivo truncado, migrar da 0.4.9, verificar backup e voltar preservando favorito. |
| 6 a 20 | `standard` | Repetir o teste comum em cópias independentes. |
| 21 a 30 | `power` | Sincronizar o disco virtual, interromper o QEMU e iniciar novamente a mesma cópia. Conferir o catálogo, o resultado do simulado e o resgate em texto. |

O QEMU usa 512 MiB. Nas partidas pares, o parâmetro do kernel `mem=256M` limita a memória do Linux. Os relatórios verificam a memória observada no convidado. A mediana de tempo até READY exclui as dez partidas adicionais de recuperação. As cópias podem rodar em paralelo. A interrupção ocorre após sincronizar o disco, portanto não reproduz uma falha elétrica durante uma gravação no cartão.

Uma outra VM, em modo `soak`, acompanha o pulso do GTK, a memória residente do processo, a busca SQLite e o histórico a cada minuto por pelo menos quatro horas no relógio do convidado. A navegação pelo teclado acontece no início. O restante mede a disponibilidade da interface e acessa o banco por um segundo processo.

## Testes comuns

1. O QEMU carrega o kernel e o sistema de arquivos da imagem em uma CPU ARM1176 com 512 MiB no perfil `raspi1ap` ou, se indisponível, `raspi0`. O convidado fica sem interface de rede. Uma árvore de dispositivos externa derivada da do B+ desativa o controlador de energia incompatível com a emulação. O arquivo no cartão permanece intacto.
2. Um serviço temporário executado como usuário comum confere Linux ARMv6, edição instalada, 153 documentos, 150 cartões de revisão, 200 questões em 30 áreas e 18 calculadoras. Verifica busca, leitura, favoritos, progresso, simulado, caderno e backup. Em um banco descartável, interrompe uma transação com SIGKILL e confere a integridade e a preservação do favorito após reabrir.
3. Na cópia de teste, um observador verifica o quadro GTK e envia teclas pelo XTEST do servidor X. Enter confirma o painel, F6 e Tab permitem iniciar um simulado, A e Enter respondem às cinco questões. O teste confere a correção e as explicações, usa Esc para voltar, abre as ferramentas com F7 e retorna à biblioteca. O monitor do QEMU captura o painel e o simulado em arquivos separados.
4. O modo `full` usa uma pasta pessoal descartável e uma chave de teste gerada para a execução. Só a parte pública entra na VM. A assinatura é conferida antes de executar o instalador da alpha com `--upgrade`. A 0.4.9 aceita apenas versões numéricas em seu atualizador. O ensaio não comprova atualização automática ou assinatura oficial de distribuição.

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

Os tempos são do convidado. A memória disponível é a do sistema inteiro e a medição do SQLite exclui a renderização. O modelo informado pelo Linux vem da árvore de dispositivos. O [QEMU](https://www.qemu.org/docs/master/system/arm/raspi.html) carrega o kernel diretamente e não exercita o firmware do [Pi 1 Model B+](https://www.raspberrypi.com/products/raspberry-pi-1-model-b-plus/). HDMI, alimentação, estabilidade do microSD, teclado USB e desempenho real exigem [teste físico](../VALIDACAO-0.5.0-alpha.md).

## Reprodução em VM Ubuntu 24.04 descartável

Use uma máquina com dispositivos loop, privilégios administrativos e espaço para descompactar a imagem. O fluxo monta a cópia como administrador. Use imagem e arquivos de origem confiável. Na raiz da mesma revisão usada para a construção, coloque a imagem e o respectivo arquivo `.img.xz.sha256` em `dist/`. O modo completo também usa o ZIP e o manifesto da 0.5.0-alpha em `downloads/`. O computador anfitrião baixa o pacote anterior e verifica seu SHA-256. Para reutilizar uma cópia local da 0.4.9, defina `AEGIS_PREVIOUS` com o caminho absoluto do ZIP.

```bash
sudo apt-get update
sudo apt-get install -y qemu-system-arm device-tree-compiler python3-pil curl openssl xz-utils
python3 os/emulation/test_reports.py
bash os/emulation/run.sh dist/AEGIS-OS-0.5.0-alpha-Pi1Bplus-armhf.img.xz 0.5.0-alpha 153 full
```

O primeiro teste usa registros sintéticos e verifica somente a análise dos relatórios. O último comando inicia a VM. Troque `full` por `standard` ou `power` para os demais ensaios. Cada execução cria uma pasta `reports/`. Guarde-a com outro nome antes de repetir.

### Perfis anteriores

O [fluxo anterior](../../.github/workflows/aegis-system-lab.yml) usa a versão 0.4.7. Os perfis 0.4.7 e 0.4.8 conferem somas fixadas no script e observam o vídeo sem enviar teclas. Na 0.4.8, o teste exige o primeiro quadro e o retorno por falta de confirmação é esperado.

```bash
bash os/emulation/run.sh dist/AEGIS-OS-0.4.7-Pi1Bplus-armhf.img.xz 0.4.7 83
# Em outra pasta de trabalho limpa
bash os/emulation/run.sh dist/AEGIS-OS-0.4.8-Pi1Bplus-armhf.img.xz 0.4.8 103
```
