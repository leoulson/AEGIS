# AEGIS OS 0.4.1 · Raspberry Pi 1 Model B+

Edição experimental de 32 bits para estudo offline. O sistema identifica a arquitetura que o Linux informa. Em ARMv6, abre o catálogo nativo em GTK 3 sem carregar WebKitGTK, Chromium ou servidor HTTP. A opção **g** abre diretamente o cliente leve. A revisão clínica do acervo e os testes na placa física continuam pendentes.

## Gravar no Windows 11

1. Preserve o cartão anterior. Use um segundo microSD vazio, de preferência de 16 GB ou mais. **A gravação apaga o cartão escolhido.** O botão de atualização do aplicativo não instala as mudanças de inicialização da imagem.
2. Em [Releases](https://github.com/leoulson/AEGIS/releases/tag/v0.4.1), baixe a imagem `.img.xz` identificada por `Pi1Bplus` e o arquivo correspondente `.img.xz.sha256`. A versão publicada mantém o nome original da imagem compartilhada. Na pasta dos dois arquivos, abra o PowerShell e faça a verificação abaixo. Se falhar, descarte a imagem. A soma permite conferir a integridade e não substitui uma assinatura oficial.

   ```powershell
   $imagens = @(Get-ChildItem -File -Filter "AEGIS-OS-0.4.1-Pi1Bplus*.img.xz")
   if ($imagens.Count -ne 1) { throw "Mantenha apenas a imagem que deseja verificar nesta pasta" }
   $img = $imagens[0].Name
   $esperado = ((Get-Content "$img.sha256" -Raw) -split '\s+')[0]
   if ((Get-FileHash $img -Algorithm SHA256).Hash -ne $esperado) { throw "Imagem divergente" }
   Write-Output "Imagem conferida"
   ```

3. No Raspberry Pi Imager, selecione o Raspberry Pi 1 Model B+ e **Usar imagem personalizada**. Escolha o arquivo `.img.xz` diretamente. Confira a capacidade e o nome do cartão. Pule a personalização de usuário, Wi-Fi e SSH. Aguarde a gravação e a verificação. Ejete o cartão.
4. Conecte teclado USB e monitor HDMI antes de ligar. Deixe a preparação inicial do cartão terminar, incluindo eventual reinício. O teclado padrão é brasileiro e a região Wi-Fi é BR. Ethernet é opcional. Wi-Fi requer adaptador USB compatível.

## Primeiro teste no B+

Confira o modelo e a arquitetura no console. O Linux pode exibir `Raspberry Pi Model B Plus Rev 1.2` e `armv6l`. Aguarde a abertura automática ou pressione Espaço durante os seis segundos de recuperação e escolha **1**. O progresso indica o início do vídeo, a verificação do acervo e a abertura do catálogo. Com a janela aberta, pressione **Ctrl+K**, procure `bronquiolite apneia`, pressione Enter, depois Enter para ler e Esc para voltar. **F2** abre a calculadora. **F10** volta ao menu.

No cliente leve, a lista ao lado da pesquisa alterna entre acervo, favoritos, flashcards e histórico. O cálculo aceita dose prescrita ou referência cadastrada, com idade em meses. O painel **Alt+U** consulta atualizações do aplicativo. A central completa, os ajustes de Bluetooth, os atalhos personalizáveis e o assistente da edição WebKit não fazem parte da janela leve. Para redes, use a opção 9. As fichas são educacionais. Não use dados de pacientes.

## Recuperação por teclado

| Tecla | Função |
| --- | --- |
| 1 | Abre o modo automático |
| 2 | Confere o banco e a instalação. A sessão gráfica ausente é esperada nesse menu |
| 3 | Gerencia o backup, reparo e restauração do aplicativo |
| 4 | Repõe o aplicativo de fábrica com confirmação e preserva o banco |
| 5 / 6 | Reinicia ou desliga com confirmação |
| 7 | Abre a janela GTK sem Openbox, animações, tema próprio ou aceleração do driver modesetting |
| 8 | Pesquisa e lê o banco em modo texto, sem X11. Use /sair para voltar |
| 9 | Abre o NetworkManager em modo texto quando nmtui está disponível |
| g | Abre o GTK leve com o gerenciador de janelas |
| d | Mostra os últimos eventos e o fim do registro local da sessão X11 |

Se a abertura não for confirmada em 120 segundos, o supervisor tenta encerrar a sessão e devolver o controle ao menu. Isso depende de o Linux responder. A supervisão cobre a abertura, sem monitorar congelamentos posteriores. Uma atualização pendente pode reabrir o aplicativo.

**Se a tela ficar preta**, tente 7 e depois 8 pelo menu. Para iniciar diretamente em modo seguro, com o aparelho desligado, crie na raiz de `bootfs` pelo Windows um arquivo vazio chamado `AEGIS-SAFE.TXT`. Ative a exibição de extensões para evitar `.txt.txt`. Remova apenas esse arquivo para restaurar o início automático. Recuse qualquer pedido de formatação do Windows.

## Registro acessível pelo Windows

Após desligar com 6, leia `AEGIS.TXT` na raiz de `bootfs`. O registro anterior fica em `ANTERIOR.TXT`. Cada registro guarda até 32 eventos com arquitetura, tempo desde a inicialização, memória disponível e etapas predefinidas. Não inclui consultas, credenciais, endereços de rede ou prontuários. Eventos muito rápidos podem ser agrupados. A coleta depende da montagem da partição e do serviço de registro. Uma falha anterior ao serviço pode deixar somente um arquivo antigo.

- **AUTO / NATIVE / SAFE** registra a tentativa escolhida. Se parar antes de X11, investigue a abertura do servidor de vídeo.
- **X11 / APP / VERIFY** indica sessão gráfica, chamada do lançador e verificação local.
- **GTK / WEB** indica o mecanismo gráfico selecionado. **READY** indica que o aplicativo confirmou a abertura. Verifique visualmente se há conteúdo.
- **FAIL / TIMEOUT** registra uma saída inesperada ou o limite atingido. **EXIT** indica saída normal.

A conta local aegis entra automaticamente, tem senha bloqueada e não pertence ao grupo sudo. SSH permanece desativado. Mantenha o equipamento sob controle físico. As atualizações do aplicativo não atualizam a base Linux.

## Construção e validação

Na raiz do repositório em uma VM Ubuntu 24.04 descartável com acesso à internet, dispositivos loop e pelo menos 25 GB livres, execute `bash os/dependencies.sh`, depois `bash os/from-release.sh` e `bash os/build.sh`. A primeira imagem 0.4.0 é verificada por SHA-256 antes da extração e recebe uma instalação nova do AEGIS. A imagem base vem do [pi-gen](https://github.com/RPi-Distro/pi-gen/tree/ef670ac8d460d683c25cebdfededcdf782d7ae92). Para reconstruir a base com os repositórios Linux atuais, omita o segundo comando em uma árvore limpa. Os pacotes podem variar com o tempo. Execute apenas em ambiente de construção isolado com fontes confiáveis.

A automação verifica o kernel `kernel.img`, a descrição `bcm2708-rpi-b-plus.dtb` do B+, as partições e o XZ. Os testes GTK usam Xvfb e QEMU em modo usuário com ARM1176 para ARMv6 e Cortex-A7 como teste de regressão. Esse ensaio não emula o boot completo, a saída HDMI, a GPU nem a pressão de memória de um B+ físico.

| Aceitação física | Raspberry Pi 1 Model B+ |
| --- | --- |
| Primeiro boot com teclado e HDMI, sem rede | Pendente |
| Catálogo, busca, favoritos, cálculo e flashcards | Pendente |
| Tempo e memória até a primeira consulta | Pendente |
| Recuperação, modo seguro, leitura em texto e registro no Windows | Pendente |
| Rede, periféricos e reinício com dados preservados | Pendente |
