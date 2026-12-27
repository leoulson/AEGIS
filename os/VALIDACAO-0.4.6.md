# AEGIS 0.4.6 · roteiro de validação

[Guia do OS](README.md) · [Guia do Linux](../aegis-linux/LEIA-ME.md) · [Testes Linux](../.github/workflows/aegis-linux.yml) · [Montagem da imagem](../.github/workflows/aegis-os.yml)

## O que testar

| Fluxo | Resultado esperado |
| --- | --- |
| Abrir sem rede | O painel nativo mostra a marca e a contagem de pacotes conferidos. Se houver confirmação de vídeo, a primeira consulta automática só pode ocorrer depois dela. |
| Pesquisar | “Pressão alta” encontra hipertensão. “Derrame cerebral” encontra AVC. Os filtros e os resultados literais continuam disponíveis. Os atalhos de busca são locais e se aplicam ao catálogo. |
| Estudar | Abra uma ficha de Pediatria, avance até o meio, salve em uma pasta e marque para revisão. Volte pela pasta e confira a posição de leitura. A lista de revisão também funciona sem favoritar. |
| Revisar o banco | Crie uma cópia e verifique os totais sem restaurar. A restauração é manual e preserva a base anterior. Uma cópia automática modificada deve ser recusada. |
| Recuperar o vídeo | Se o console voltar após falha, aguarde oito segundos ou pressione uma tecla para cancelar. O resgate não se repete sozinho na mesma sessão. A opção 8 abre o leitor manualmente. |
| Diagnosticar | Consulte D, as opções 2 e E e o relatório `--device-report`. Um enlace local de rede ativo não comprova acesso à internet. A RAM do processo Python exclui outros processos, inclusive o navegador. |

## Ensaios e limites

No Linux x86-64, a migração de uma base 0.4.5 preservou as leituras e os favoritos. A troca de aplicativos foi ensaiada com transporte local e reversão para 0.4.5. Os testes nativos usam tela virtual, banco temporário e serviços simulados. O acervo mantém 63 documentos, dos quais 60 são fichas educacionais pendentes de revisão clínica. As doses cadastradas não mudaram.

Na abertura da ficha de bronquiolite, o leitor GTK passou a solicitar só o texto necessário. Em 200 leituras com cache aquecido no PC, a mediana da consulta caiu de 0,241 ms para 0,151 ms. O resultado retido no Python passou de 17.210 para 5.141 bytes em medição separada. O ensaio não mede a janela, o processo inteiro nem a placa. Para repetir com os dois códigos extraídos, use `python3 -B os/benchmark.py CAMINHO_045 CAMINHO_046`.

A atestação de origem do GitHub e a soma SHA-256 da imagem são independentes da assinatura Ed25519 do manifesto do aplicativo. O canal público continua sem chave oficial. Não configure uma chave de teste no dispositivo.

## Aceite físico pendente

O ensaio em QEMU executa processos ARM e usa vídeo virtual. Para avaliar o Raspberry Pi 1 Model B+, grave a imagem em outro microSD e registre dez partidas sem rede, tempo até a biblioteca, RAM em repouso, pesquisa, abertura de fichas, confirmação por teclado, retorno ao console e saída HDMI. Compare as opções 1, 7 e 8. Registre o modelo do monitor, a versão, os tempos e qualquer falha. Preserve o cartão anterior.
