# AEGIS 0.4.8 · roteiro de validação

O alvo é o **Raspberry Pi 1 Model B+** com microSD. Registre ambiente, versão e resultado de cada ensaio. A validação clínica permanece pendente. Use dados fictícios.

## No aplicativo

| Ensaio | Critério de aprovação |
|---|---|
| Instalação e migração | 21 pacotes, 100 fichas em 20 áreas, 1.048 seções e 3 exemplos. Banco da 0.4.7 preservado em backup. |
| Simulados | 50 questões com três alternativas. Corrigir uma omitida, refazer só erros e confirmar a revisão do cartão. |
| Caderno | Alterar meta e destaque, anotar, reabrir e exportar TXT. Verificar conteúdo e permissões. |
| Cálculos | Oito ferramentas com fontes e critérios de entrada. Conferir a rejeição de campos em branco. Para IMC, testar 30 anos, 72 kg e 180 cm e conferir 22,22 kg/m². |
| Atualização | Conferir o ZIP e o manifesto, rejeitar pacote corrompido, reverter e reaplicar preservando o estudo. A assinatura de distribuição depende da chave oficial. |

## Ambientes distintos

- O [fluxo Linux](../.github/workflows/aegis-linux.yml) exercita a biblioteca, a interface de PC e o GTK em telas virtuais.
- A [construção da imagem](../.github/workflows/aegis-os.yml) testa processos ARM com vídeo virtual e produz a imagem e sua soma SHA-256.
- O [laboratório](emulation/README.md) testa o sistema completo em uma máquina virtual ARM com o kernel da própria imagem. Consulte o registro serial para distinguir o serviço de teste e o estado do painel.

## Na placa física · pendente

Use um segundo microSD e preserve o anterior. Registre modelo, fonte, cartão, tela e resolução. Faça dez partidas sem rede, desligando pelo menu entre elas. Confirme com Enter apenas se enxergar o painel. Verifique teclado, pesquisa, leitura, simulado, persistência, modo leve e resgate de texto. Exporte os registros com **E**. Teste rede e atualização por arquivo separadamente. As metas na placa são abrir em até 60 s, consumir até 250 MiB em repouso, buscar em até 1 s e exibir uma ficha em até 2 s. Não use a duração do QEMU como medida da placa.
