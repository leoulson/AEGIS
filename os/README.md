# AEGIS OS 0.4.0 · Raspberry Pi 2

Imagem experimental de 32 bits baseada na etapa Lite do Raspberry Pi OS, construída com [pi-gen](https://github.com/RPi-Distro/pi-gen/tree/ef670ac8d460d683c25cebdfededcdf782d7ae92). A interface usa uma janela GTK 3 com WebKitGTK e o acervo SQLite no aparelho. A validação no Raspberry Pi 2 físico continua pendente. Use apenas dados de estudo.

## Escolha a instalação

- Para manter o Linux atual, atualize apenas o aplicativo com **Alt+U** depois da integração em `main`. O ZIP da pasta `downloads` contém o aplicativo. Ele não altera partições ou o sistema operacional.
- Para iniciar diretamente no AEGIS OS, use um **segundo microSD vazio**, preferencialmente de 16 GB ou mais. A gravação apaga o cartão de destino. Preserve o cartão anterior e copie para outro dispositivo um backup verificado do banco criado em **Recuperação**.

## Gravar a imagem

1. Em [Actions](https://github.com/leoulson/AEGIS/actions/workflows/aegis-os.yml), abra uma execução concluída com sucesso que tenha o artefato `AEGIS-OS-0.4.0-RPi2-armhf`. O GitHub pode exigir login. Extraia o ZIP do artefato. A imagem é o arquivo `.img.xz`. A base intermediária do pi-gen não contém o aplicativo.
2. No Linux, execute `sha256sum -c AEGIS-OS-0.4.0-RPi2-armhf.img.xz.sha256` na pasta extraída. Se a verificação falhar, descarte o download. A soma detecta divergências e não equivale a uma assinatura oficial.
3. Em Raspberry Pi Imager, selecione o Raspberry Pi 2, a imagem personalizada e confira o cartão de destino. Mantenha as configurações da imagem, sem personalização de usuário, Wi-Fi ou SSH pelo Imager. Grave, verifique e ejete.
4. Ligue com monitor HDMI, teclado USB e alimentação adequada. O sistema prepara o cartão na primeira abertura e pode reiniciar. Não interrompa a energia. A sessão abre sem exigir internet. O padrão é português do Brasil, teclado brasileiro e horário de São Paulo. Se desejar, use Ethernet ou um adaptador Wi-Fi USB compatível. A configuração regional de rádio é BR.
5. No assistente, confira layout de teclado, fuso e tema. Use Tab, setas e Enter. **Concluir configuração** registra a preferência local. **Alt+S** reabre a central. **Alt+W** abre as redes e **Alt+R** mostra ocorrências recentes. Depois de configurar o Wi-Fi, reabra a central para concluir o assistente.

## Limites da edição experimental

A conta local `aegis` inicia automaticamente no primeiro terminal. Ela tem senha bloqueada e não participa do grupo sudo. SSH fica desativado. Quem tem acesso físico pode acessar o conteúdo de estudo. Mantenha o equipamento sob controle físico. Não armazene dados de pacientes. A imagem é destinada a testes, sem suporte a manutenção remota ou atualização automática do Linux. Para atualizar a base, faça backup e gere uma nova imagem com pacotes atualizados.

A janela GTK restringe a navegação à sessão local. As fontes são listadas em cada ficha. A abertura de páginas externas fica disponível na versão Linux com navegador. Bluetooth exige um controlador compatível. O pareamento abre o Blueman. Alt+Tab alterna janelas. Som depende de um controle ALSA reconhecido e o brilho exige um dispositivo de retroiluminação. Em muitos monitores HDMI o ajuste é físico. Data, hora e sincronização afetam todo o dispositivo. A imagem autoriza apenas a sessão local ativa do usuário AEGIS a solicitar esses ajustes via polkit.

## Recuperação por teclado

Na abertura da sessão, pressione uma tecla durante o aviso de três segundos. Outra opção é fechar a janela com Alt+F4. Uma atualização pendente já confirmada pode reabrir a janela antes do menu. A recuperação funciona em modo texto, sem depender do WebKit.

- A opção 1 inicia a interface. A opção 2 imprime o diagnóstico. A ausência de sessão gráfica no console é esperada.
- A opção 3 abre a recuperação do banco e do aplicativo, com confirmação antes de restaurar ou reparar fichas.
- A opção 4 usa a cópia de fábrica de `/opt/aegis` para reinstalar o aplicativo. Se o banco estiver corrompido, restaure primeiro um backup íntegro. Se faltar parte da instalação, use a cópia anterior ou o cartão de reserva.
- As opções 5 e 6 reiniciam e desligam mediante confirmação. Use desligamento normal antes de remover o cartão.

O menu depende do boot do Linux. Para um cartão que deixou de iniciar, use o cartão anterior ou grave uma nova imagem e restaure o backup externo. A versão 0.4.0 não implementa partições redundantes.

## Construção

Use uma máquina virtual de construção Ubuntu 24.04 descartável com acesso à internet, pelo menos 25 GB livres, dispositivos loop, sudo e suporte a binfmt. Na raiz do repositório, execute os comandos abaixo. A construção executa pi-gen e os scripts da imagem com privilégio administrativo na máquina de construção.

```bash
bash os/dependencies.sh
bash os/build.sh
```

A versão do pi-gen está fixada em `os/base.sh`. Os pacotes dos repositórios Linux variam com o tempo. A primeira etapa gera a base Lite em `.base/pi2.img`. Remova a base de trabalho antes de compilar uma base nova. A segunda etapa monta uma cópia, inclui o aplicativo, verifica o acervo com Python armhf e gera a imagem comprimida e o SHA-256 em `dist/`. O cache da automação serve para iterações desta versão experimental. Os artefatos do GitHub Actions expiram após 14 dias.

## Registro de aceitação física

| Ensaio | Critério | Resultado no Pi 2 |
| --- | --- | --- |
| Primeiro boot e reinício sem rede | Assistente apenas até conclusão, acervo com 63 documentos e 60 flashcards | Pendente |
| Recursos | Medir três partidas até a busca, RAM disponível, uso de armazenamento e temperatura | Pendente |
| Teclado | Abrir uma ficha com Ctrl+K, digitação, seta e Enter, voltar com Esc | Pendente |
| Adaptadores | Conectar Wi-Fi, reconectar após perda de sinal e testar pareamento Bluetooth | Pendente |
| Controles | Conferir fuso, sincronização, tema, brilho e áudio quando compatíveis | Pendente |
| Recuperação | Iniciar console sem rede, restaurar um backup fictício, reabrir e desligar | Pendente |
