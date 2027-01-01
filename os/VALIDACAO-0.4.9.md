# AEGIS 0.4.9 em avaliação

Esta versão é candidata. A referência física é o Raspberry Pi 1 Model B+ com microSD e 512 MB. A revisão clínica das fichas, das questões e dos exercícios de cálculo permanece pendente.

## Como conferir a candidata

| Ambiente | Critérios de aceite | Evidência |
| --- | --- | --- |
| Python e Node | Carregar 123 documentos, conferir 120 fichas, 120 flashcards, 100 questões e 12 ferramentas. Recusar mídia com assinatura incorreta e pacotes alterados. | [Testes Linux](../.github/workflows/aegis-linux.yml) |
| GTK e navegador em PC | Usar o teclado, consultar o desempenho, mudar o período, exportar CSV e iniciar treino dirigido. Conferir a prévia antes do download manual. | [Roteiros de interface](../aegis-linux/tests) |
| Imagem ARMv6 | Verificar partições, kernel, DTB, arquivos instalados e hash da imagem comprimida. | [Construção e laboratório](../.github/workflows/aegis-os.yml) |
| QEMU | Na mesma imagem, testar dez partidas em cópias isoladas. Exigir confirmação de tela e interação com o aplicativo. Conferir a retomada após interrupção e a volta da atualização assinada com chave efêmera. | [Procedimento e limitações](emulation/README.md) |

Consulte os resultados da execução do commit em análise. O artefato da imagem pode existir antes da conclusão do laboratório. O canal de atualização público continua sem chave oficial. Os testes com chave temporária não assinam a distribuição.

## Placa física pendente

1. Anotar commit, SHA-256 da imagem, cartão, fonte, monitor e teclado. Seguir o [guia de gravação](README.md) com um segundo cartão.
2. Sem rede, cronometrar do início até aparecer o acervo. Pressionar Enter somente ao ver a biblioteca. Se a tela ficar preta, aguardar a tentativa de retorno ao console e exportar o diagnóstico com **E**, quando possível.
3. Buscar uma ficha, salvar um favorito, responder ao simulado em **F6**, abrir **F7** e **F8** e conferir a agenda. Reiniciar pelo menu, verificar o favorito e o histórico. Registrar os tempos e falhas em cada partida.
4. Em uma cópia de teste, importar conteúdo de fonte conhecida, verificar o backup automático e ensaiar a restauração. Uma atualização por pendrive exige mídia assinada e chave pública de confiança já instalada.
5. Registrar separadamente vídeo HDMI, teclado USB, energia, armazenamento e recuperação. O emulador não certifica esses componentes. Evitar interromper a alimentação do cartão físico para reproduzir o ensaio da máquina virtual.
