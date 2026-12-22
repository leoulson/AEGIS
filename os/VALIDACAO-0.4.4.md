# AEGIS OS e Linux 0.4.4

[Alterações no GitHub](https://github.com/leoulson/AEGIS/pull/20) · [Guia para o Raspberry Pi 1 Model B+](README.md) · [Guia do aplicativo Linux](../aegis-linux/LEIA-ME.md)

## O que muda na prática

Em **Configurações** ou **Alt+S**, o painel nativo consulta as informações de cada seção quando ela é aberta. A biblioteca mantém a página e o ponto de leitura ao voltar. As alterações de tela valem durante a sessão. Um processo separado tenta restaurar o modo anterior se perder a comunicação com o aplicativo ou se o prazo de 15 segundos se esgotar.

A tela inicial deixa de preencher uma tabela com todos os documentos antes de o leitor pedir o catálogo. O acervo médico, o banco existente e as regras de cálculo permanecem intactos.

Os ícones e os livros da tela inicial são preparados antes da distribuição e carregados sob demanda. Isso evita depender de um carregador de SVG no Raspberry. Os desenhos originais e o gerador estão em [render_icons.py](render_icons.py).

## Problemas tratados

- O supervisor podia interpretar a instalação de um pacote como um travamento do GTK. O lançador 0.4.4 sinaliza a verificação enquanto a janela está fechada e exige uma nova abertura após a troca. A atualização que parte da 0.4.3 ainda é executada pelo lançador antigo.
- As consultas ao Linux e as operações de rede rodam fora da thread gráfica. Energia exige confirmação e respeita o bloqueio do atualizador.
- A disponibilidade dos controles depende do equipamento. O Wi-Fi e o Bluetooth exigem adaptadores compatíveis no B+. A seleção da saída de áudio depende das rotas do Linux. A ausência desses recursos não impede a leitura local.

## Medição local

Medições em x86-64, Python 3.12.16, SQLite 3.55.0, 63 documentos e três leituras recentes. São 200 amostras por operação e versão com cache aquecido. O cálculo abrange a consulta e a preparação dos dados, sem pintar a interface ou medir o boot.

| Operação | Mediana 0.4.3 | Mediana 0.4.4 | Percentil 95 na 0.4.4 |
| --- | ---: | ---: | ---: |
| Dados da tela inicial | 1,124 ms | 0,458 ms | 0,912 ms |
| Busca por bronquiolite e apneia | 0,690 ms | 0,656 ms | 1,177 ms |
| Leitura de ficha | 0,410 ms | 0,387 ms | 0,726 ms |

O ganho observado concentra-se na tela inicial. As demais diferenças são pequenas. Os números dependem do processador, armazenamento e cache. Para reproduzir, extraia as duas versões em pastas separadas e execute `python3 os/benchmark.py CAMINHO_043 CAMINHO_044` na raiz da versão nova. O ensaio usa bases temporárias e confere a integridade delas depois das leituras.

## Como verificar

| Ambiente | Evidência e limites |
| --- | --- |
| Testes locais | Aplicação e retorno da 0.4.3 à 0.4.4 e de volta, com transporte simulado. O banco permaneceu idêntico depois da reversão. Testes de recuperação, prazo do instalador e falhas de vídeo usam processos e periféricos simulados. |
| Linux no GitHub Actions | O [fluxo de testes](../.github/workflows/aegis-linux.yml) executa Python, JavaScript, Chrome, GTK e WebKit. A central usa dispositivos simulados, inclusive na confirmação de energia. As capturas GTK usam Xvfb em 640 × 480, 800 × 480 e 1280 × 720. |
| Imagem ARM | A [construção](../.github/workflows/aegis-os.yml) confere os arquivos de boot, o aplicativo instalado, as partições e o arquivo XZ. QEMU em modo usuário testa o ARM1176 e o Cortex-A7 com tela virtual. |
| Placa física | Pendente. Testar opções 7, 1 e 8, dez partidas offline, HDMI, desempenho, teclado, periféricos, energia e exportação de diagnóstico. O comportamento no Pi 2 físico também não foi verificado. |

## Equipe e próxima etapa

O agente de conectividade cuidou das redes, do Bluetooth e da edição Linux. O de hardware implementou tela, som e reversão temporizada. O de qualidade investigou a supervisão de atualizações, criou testes independentes da central e comparou os tempos de consulta. A coordenação integrou o painel, a acessibilidade, o armazenamento, a energia, a imagem e a publicação.

A 0.4.5 está planejada para atualização, assinatura, backup e recuperação. A assinatura oficial depende de uma chave do projeto. A soma SHA-256 da imagem permite verificar a integridade do arquivo baixado.
