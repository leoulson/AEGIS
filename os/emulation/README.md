# Laboratório ARMv6 do AEGIS OS

O laboratório serve para testar o sistema quando o Raspberry Pi 1 Model B+ não está disponível. Pelo Windows 11, acompanhe o [GitHub Actions](https://github.com/leoulson/AEGIS/actions). Abra a execução do OS, baixe o artefato terminado em **serial** e abra `serial.log` no Bloco de Notas. Não precisa de cartão nem de um Raspberry conectado.

## O que o teste faz

1. O fluxo [da versão publicada](../../.github/workflows/aegis-system-lab.yml) verifica o SHA-256 fixado para a imagem 0.4.7. O fluxo [da candidata](../../.github/workflows/aegis-os.yml) usa a imagem 0.4.8 recém-gerada e sua soma.
2. Uma cópia temporária recebe o serviço de teste. O kernel, o dispositivo virtual de cartão e o sistema de arquivos vêm da imagem. O QEMU usa um núcleo ARM1176 e 512 MiB no perfil `raspi1ap` ou, se indisponível, `raspi0`. Não há interface de rede fornecida à máquina virtual.
3. O emulador recebe uma árvore de dispositivos externa derivada da do B+. A cópia desativa o controlador de energia que causou uma exceção de acesso na sondagem do kernel. O arquivo no cartão permanece intacto.
4. O serviço executa como usuário comum. Confere o kernel, a arquitetura, a edição instalada, a pesquisa local, o progresso e a reabertura de um banco descartável. A 0.4.8 também confere o banco de questões, um cálculo, um simulado e o backup do caderno. O monitor registra em separado o resultado da sessão de vídeo. A 0.4.8 exige também um primeiro quadro em arquivo. O monitor captura a tela do QEMU em `panel.png` e não envia Enter. O retorno ao console por falta de confirmação é esperado.

## Interpretar os resultados

| Registro | O que comprova |
|---|---|
| `AEGIS-LAB START` | O Linux iniciou o serviço no sistema convidado. |
| `AEGIS-PROBE PASS` | Os testes funcionais do serviço passaram. Não inclui o vídeo. |
| `PAINT` | O programa registrou o primeiro quadro. |
| `UNSEEN` | A confirmação visual não ocorreu no prazo. |
| `FAIL`, `TIMEOUT` ou `RESCUE` | Consulte os eventos de vídeo anteriores e registre a falha ou o resgate. |
| `AEGIS-LAB FINISHED` | O monitor de eventos chegou ao fim. |

O modelo informado pelo Linux vem da árvore de dispositivos. O [QEMU](https://www.qemu.org/docs/master/system/arm/raspi.html) não oferece equivalência exata com o [B+](https://www.raspberrypi.com/products/raspberry-pi-1-model-b-plus/). A carga direta do kernel não passa pelo firmware de inicialização da placa. HDMI, alimentação, estabilidade do microSD, teclado USB e desempenho real exigem [teste físico](../VALIDACAO-0.4.8.md).

## Reprodução em VM Ubuntu 24.04 descartável

Use uma VM com dispositivos loop, privilégios administrativos, espaço livre e uma cópia limpa do repositório. Execute na raiz. O fluxo monta uma cópia da imagem como administrador. Use somente os arquivos de origem confiável indicados no fluxo. Cada execução cria uma pasta nova chamada `reports`.

```bash
sudo apt-get update
sudo apt-get install -y qemu-system-arm device-tree-compiler python3-pil
curl --fail -L -o source.xz https://github.com/leoulson/AEGIS/releases/download/v0.4.7/AEGIS-OS-0.4.7-Pi1Bplus-armhf.img.xz
bash os/emulation/run.sh source.xz 0.4.7 83
```

Para a 0.4.8, após construir a imagem na própria VM, use outra pasta de trabalho limpa com a imagem e o arquivo de soma em `dist/` e execute `bash os/emulation/run.sh dist/AEGIS-OS-0.4.8-Pi1Bplus-armhf.img.xz 0.4.8 103`.
