# TV2000

O TV2000 é um site de televisão retrô inspirado na experiência de trocar canais, com programação das décadas de 1990 e 2000. O catálogo reúne programas, trechos, músicas e comerciais, usando vídeos incorporados do YouTube ou arquivos MP4 locais. É um projeto independente, sem transmissão oficial das emissoras.

## Começar

É necessário ter Python 3 e um navegador. No Windows, abra `iniciar-tv.bat` ou execute na pasta do projeto:

```powershell
py -3 iniciar-tv.py
```

Acesse [http://127.0.0.1:8765/](http://127.0.0.1:8765/) e clique em **Ligar televisão**. Se o navegador bloquear a reprodução automática, use o botão de reprodução da TV. Para encerrar o servidor, pressione `Ctrl+C` no terminal.

Use o iniciador do projeto: ele disponibiliza o catálogo e os vídeos locais. Abrir `site/index.html` diretamente não oferece o mesmo funcionamento. A internet é necessária para reproduzir fontes do YouTube.

## Funcionalidades

- Seleção de década e canais de emissoras ou temas, com guia e pesquisa de programação.
- Modo clássico com sequência embaralhada, ao vivo simulado baseado no horário de São Paulo, infantil e música. O modo ao vivo é uma simulação, não uma transmissão real; durações estimadas podem afetar a grade.
- Comerciais completos entre programas, com opção de desativar ou pular os intervalos.
- Chuvisco, filtro CRT e sons opcionais, além de favoritos, canal anterior, canal aleatório, volume e tela cheia.
- Preferências e alterações do catálogo salvas no navegador.
- Picture-in-Picture para vídeos locais: use o botão abaixo da TV. Em navegadores compatíveis com janela flutuante de documento, aparece uma moldura de TV; no modo nativo aparece somente o vídeo. Ao trocar de programa ou canal, abra a janela novamente.
- Reprodução híbrida: primeiro o MP4 local do registro; na ausência ou falha, o YouTube e, para determinados erros, fontes alternativas cadastradas. Há também um modo somente local.

O catálogo inicial possui 52 registros, incluindo 10 comerciais. Algumas emissoras têm pouco conteúdo ou estão vazias; a disponibilidade dos vídeos pode mudar.

### Atalhos

| Tecla | Ação |
| --- | --- |
| ↑ / ↓ | Trocar de canal |
| ← / → | Ajustar volume |
| 0–9 | Digitar número do canal |
| L / R | Canal anterior / canal aleatório |
| C / M | Filtro CRT / menu |
| Q / T | Silenciar / tela cheia |

Quando o foco estiver no player do YouTube, clique fora dele para usar os atalhos da TV.

## Gerenciar o catálogo

Acesse **Gerenciar acervo** no site para adicionar ou remover vídeos e associar fontes alternativas do mesmo programa. Informe a década, canal, categoria e duração em segundos; a duração é usada pela programação simulada. As alterações ficam no navegador e não modificam automaticamente `site/catalogo.json`.

Exporte o catálogo pelo editor para fazer backup ou usá-lo nos comandos de terminal. Para distribuir as alterações, substitua `site/catalogo.json` pelo JSON exportado. Restaurar o catálogo original remove as alterações locais do navegador.

## Vídeos locais e download

Coloque arquivos MP4 próprios ou autorizados em `midia/`, com o ID de 11 caracteres do vídeo principal como nome: `ID_DO_VIDEO.mp4`. O servidor reconhece novos arquivos automaticamente; a pasta fica fora de `site/` e não deve ser publicada. A reprodução local utiliza o player da TV, sem interface do YouTube.

O download é feito somente pelo terminal. Primeiro, consulte o plano e a estimativa, sem baixar:

```powershell
py -3 baixar-videos.py
```

Para baixar, instale o yt-dlp, FFmpeg (incluindo ffprobe) e Deno, ou um Node.js compatível. Por exemplo, no Windows:

```powershell
py -3 -m pip install -U "yt-dlp[default]"
winget install --id Gyan.FFmpeg -e
winget install --id DenoLand.Deno -e
```

Reabra o terminal após a instalação. Selecione apenas conteúdo cujo download seja autorizado pelos titulares e pelos termos aplicáveis:

```powershell
py -3 baixar-videos.py --id ID_DO_VIDEO --executar --confirmar-autorizacao
```

Pode repetir `--id` para selecionar vários vídeos, usar `--era 1990` ou `--era 2000`, `--comerciais`, e `--catalogo caminho.json` para um catálogo exportado. Sem filtros, o comando seleciona todo o catálogo. Arquivos concluídos são reaproveitados em execuções posteriores; evite executar dois downloads simultâneos na mesma pasta.

Para baixar os vídeos cadastrados de um canal, por exemplo o SBT:

```powershell
py -3 baixar-videos.py --canal sbt --executar --confirmar-autorizacao
```

Use `py -3 baixar-videos.py --listar-canais` para ver os IDs disponíveis no catálogo. Para consultar o plano sem baixar, retire `--executar --confirmar-autorizacao`. O filtro seleciona os registros associados ao canal no catálogo, incluindo comerciais cadastrados para ele; pode ser combinado com `--era` e `--comerciais`. Canais temáticos usam o ID cadastrado nos registros, não a programação agregada exibida na TV.

O script busca até 360p para anos 90 e comerciais, e até 480p para os demais programas dos anos 2000, preservando a proporção. Para os 52 registros originais, a estimativa intermediária é de 10,79 GB (aproximadamente 7,80 a 14,44 GB); reserve espaço adicional para arquivos temporários. Essa projeção usa durações e taxas estimadas, não tamanhos reais dos vídeos.

## Verificar fontes do YouTube

A reprodução não exige chave de API. Para verificar o catálogo ou pesquisar candidatos, ative a YouTube Data API v3 em um projeto Google Cloud e defina a chave no terminal:

```powershell
$env:YOUTUBE_API_KEY = 'SUA_CHAVE'
py -3 verificar-acervo.py
py -3 verificar-acervo.py --buscar 'nome do programa episodio dublado'
```

A verificação grava `site/disponibilidade.json` com os resultados para o Brasil. A TV seleciona apenas arquivos locais ou fontes marcadas como incorporáveis em relatório com até 24 horas; fontes sem verificação, bloqueadas ou ausentes ficam fora da programação. Sem relatório válido, somente vídeos locais aparecem. Execute a verificação novamente quando o relatório expirar e recarregue a página. A pesquisa apenas lista candidatos: revise o episódio, idioma e autorização antes de cadastrá-los. Uma indicação de incorporação permitida não garante reprodução em todas as situações. Mantenha a chave fora dos arquivos públicos.

Se um vídeo mostrar erro 101 ou 150, sua incorporação está bloqueada: use outra fonte autorizada ou um arquivo local autorizado. Para investigar falhas gerais, abra [o diagnóstico do player](http://127.0.0.1:8765/diagnostico.html) e teste o exemplo oficial. O YouTube pode exibir marca, avisos ou anúncios mesmo com seus controles desativados.

## Estrutura

```text
iniciar-tv.bat / iniciar-tv.py  Inicialização e servidor local
midia_local.py                  Biblioteca e suporte a leitura parcial de MP4
baixar-videos.py                Planejamento e download pelo terminal
verificar-acervo.py             Consulta à API do YouTube
midia/                          Arquivos locais privados
site/                           Interface, motor, catálogo e diagnóstico
tools/                          Testes automatizados
```

Para publicar somente a versão online, hospede `site/` em um servidor de arquivos estáticos. A biblioteca `midia/` depende do servidor local e não acompanha essa publicação. Confira os direitos e autorizações dos conteúdos antes de disponibilizá-los publicamente.

## Testes

Com Node.js e Python instalados, execute:

```powershell
node tools/test-engine.js
node tools/test-app.js
node tools/test-offline-app.js
py -3 tools/test-offline.py
```

Os testes simulados não garantem que vídeos externos estejam disponíveis ou que o player real funcione em todos os navegadores. O teste Python de mídia pode exigir FFmpeg e ffprobe.
