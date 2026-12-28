# AEGIS 0.4.7 · roteiro de validação

[Instalação e recuperação](README.md) · [Aplicativo Linux](../aegis-linux/LEIA-ME.md) · [Testes do aplicativo](../.github/workflows/aegis-linux.yml) · [Construção da imagem](../.github/workflows/aegis-os.yml)

## O que mudou

A nova edição contém 17 pacotes, 80 fichas, 80 flashcards, 848 seções e três exemplos de navegação. Cada uma das quatro novas especialidades tem cinco casos e fontes por seção. A revisão clínica das 80 fichas continua pendente. As novas fichas não alimentam a calculadora.

| Ensaio | Como conferir |
| --- | --- |
| Atualização da 0.4.6 | Salve um favorito em pasta, avance no texto e avalie um cartão. Confira a posição, a pasta e a revisão pendente após migrar. A avaliação antiga não recebe data inventada. |
| Sessão rápida | Sem internet, abra Flashcards e escolha até cinco cartões. Marque o primeiro com Errei. Confira a fila após dez minutos com o relógio correto. Os cartões ainda no prazo ficam fora das sessões rápidas. |
| Desempenho de estudo | Confira a contagem de respostas do dia, os erros e a porcentagem de acertos de cada especialidade. As respostas são autoavaliações. |
| Acessibilidade | Percorra as opções com Tab e Enter. Teste texto maior, menu recolhido e Esc. Confira o progresso ao retomar uma ficha. |
| Recuperação | Simule duas sessões interrompidas. O menu deve oferecer a opção 7 sem abrir o vídeo automaticamente. A opção 8 permite consultar o acervo em texto. |
| Atualização interrompida | Verifique o espaço antes da transferência, a recusa de uma troca sem suporte e a conservação do diretório anterior. Faça o ensaio em uma cópia descartável. |

## Resultados locais e limites

Os ensaios no Linux x86-64 usaram banco temporário e Xorg virtual em 640 × 480, 800 × 480 e 1280 × 720. A troca pelo pacote e pelo atualizador da 0.4.6, com transporte local, preservou os dados de estudo. A reversão do aplicativo manteve o banco ampliado. O cliente antigo usa o próprio método de instalação. A troca atômica exige suporte do Linux e do sistema de arquivos.

Na tela inicial com banco novo em 800 × 480, o modo leve apresentou 151 componentes GTK contra 204 no modo padrão. A contagem exclui o custo de outros processos e não mede RAM total. O modo leve conserva a marca, dispensa ilustrações e consulta os indicadores de rede e armazenamento a cada 60 segundos.

O relatório de vídeo usa o que o kernel expõe. O modo anunciado pelo HDMI, o tamanho do framebuffer e o primeiro quadro processado pelo GTK não comprovam que a tela acendeu. O ensaio de processos ARM em QEMU usa vídeo virtual. A assinatura oficial do canal de atualização do aplicativo ainda depende de uma chave Ed25519.

## Aceite no Raspberry Pi 1 Model B+ ainda pendente

Preserve o cartão anterior e use outro microSD. Depois da preparação inicial, faça dez partidas sem rede, desligando pelo menu entre elas. Registre o modelo da tela, a saída HDMI, o modo escolhido e o resultado de cada tentativa. Compare o painel padrão, o modo leve (L), a janela clássica (7) e o leitor de texto (8). Só pressione Enter quando a biblioteca estiver visível.

As metas são abrir a biblioteca em até 60 s, usar até 250 MiB em repouso, pesquisar em até 1 s e exibir a ficha em até 2 s. Cronometre na placa. O tempo de consulta ao SQLite exclui a renderização. Use D para diagnóstico e E para exportar os registros antes de desligar.
