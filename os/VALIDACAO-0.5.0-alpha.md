# AEGIS 0.5.0-alpha · roteiro de validação

A referência é o Raspberry Pi 1 Model B+ de 512 MB, com microSD. As medições em máquinas virtuais devem ser identificadas separadamente. Cada resultado deve indicar o commit, o ambiente e a versão. Atestações do GitHub vinculam os arquivos à construção. A chave Ed25519 de teste é temporária.

| Ambiente | O que conferir |
|---|---|
| [Linux](../.github/workflows/aegis-linux.yml) | Conferir os 153 documentos, 150 flashcards, 1.548 seções, 200 questões e 18 ferramentas. Testar teclado, navegação, histórico, agenda, exportação e recuperação. |
| [ARMv6](emulation/README.md) | Conferir o primeiro quadro, a confirmação, o simulado, a calculadora, as 30 partidas, as dez recuperações, os cinco ciclos de atualização e as quatro horas em sessão separada. |
| [Windows x64](windows/LEIA-ME.txt) | Conferir as somas, abrir duas vezes o perfil, verificar os dispositivos virtuais e conferir as capturas antes e depois de Enter, F6 e Esc. O teste automatizado usa Windows Server. Repetir a sessão no Windows 11 com teclado e mouse reais. |
| Raspberry Pi físico | Usar outro cartão e verificar separadamente alimentação, vídeo HDMI, teclado USB, memória, funcionamento offline e persistência após desligamento pelo menu. |

## Teste físico pendente

Preserve o cartão anterior. Confira o SHA-256 e siga o [guia de gravação](README.md). Registre monitor, fonte, teclado e cartão. Ligue sem rede, confira se a biblioteca está visível e só então pressione Enter. Se a tela ficar preta, aguarde o retorno ao console. Use D para consultar o registro e E para exportar o diagnóstico. Não force uma interrupção elétrica para reproduzir o teste de VM.

Após abrir a biblioteca, salve uma ficha, responda a um simulado, abra F7 e F8, exporte o desempenho e desligue pelo menu. Ligue de novo e confira o favorito e o resultado do simulado. Registre falhas, tempo até o primeiro quadro e tempo até a confirmação.

O conteúdo é educacional. A conferência automatizada de referências, vínculos, gabaritos e fórmulas não substitui revisão clínica independente.
