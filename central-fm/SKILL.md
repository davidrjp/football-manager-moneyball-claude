---
name: central-fm
description: Instala e mantém a central de observação do Football Manager 27 (ou 26) no Windows. Lê o save com o fmsave, instala as views de moneyball e gera uma tela com os melhores jogadores por posição, livres, jovens baratos, negociações e observados. Também ajuda a criar o projeto Football Manager no Claude. Use quando a pessoa pedir para instalar, gerar, atualizar ou consertar a central do FM, importar as views de moneyball ou ler o save do Football Manager.
---

# Central de observação do FM

A central tem cinco abas:

- **Destaques:** os 10 melhores de cada posição, com filtros de idade, valor, liga e minutos.
- **Livres:** jogadores sem clube, com nota pela temporada mais recente em que jogaram.
- **Jovens:** até 20 anos com um jeito barato de contratar (contrato acabando, contrato de base, sem contrato profissional ou multa baixa) e as datas estimadas das próximas fornadas da base.
- **Negociações:** quem vem, quem sai e quem chegou. No FM 27, também tenta mostrar as propostas em andamento.
- **Observados:** a evolução a cada save.

Tudo é lido do save, no computador da pessoa. Os scripts copiam o save para uma pasta temporária e nunca escrevem nele.

Ela precisa rodar no computador onde está o jogo: use a aba Code do app do Claude no Windows. Se você estiver em um ambiente na nuvem, sem acesso à pasta Documentos da pessoa, pare e mostre a ela como abrir a conversa no computador (passo 0).

Fale em português simples. Peça autorização antes de instalar programas e antes de controlar a tela. Dentro do jogo, faça só a importação das views (passo 5).

## O que ainda não foi testado

Este pacote foi testado em um Mac com saves do FM 26. **Não foi testado no Windows nem com o FM 27.** Os pontos incertos, cada um com alternativa abaixo:

1. Quais dados o fmsave entrega na versão exata do FM 27 da pessoa (passo 3).
2. Se as views, feitas no FM 26, importam no FM 27 (passo 5).
3. Se a lista de observados do jogo sai do save do FM 27 (passo 4).
4. Se você consegue controlar o FM 27 pela tela no Windows (passo 5).
5. Se a central funciona instalada como app no Windows (passo 6).
6. Se as abas Livres, Jovens e Negociações saem completas do FM 27, se as propostas em andamento batem com o jogo e se a resposta de cada jogador é lida certo (passo 4).
7. Se a central reconhece a virada de temporada em ligas europeias (passo 3). Com saves reais, só foi conferida em ligas sul-americanas.
8. Se uma conversa de um projeto do Claude roda no computador com Windows (passo 0).

Confira cada um e diga o resultado real à pessoa. Não diga que algo funcionou sem ter visto.

## Passo 0: o projeto Football Manager

A pessoa deve ter um projeto do Claude só para o FM, e a instalação deve acontecer dentro dele. Assim as conversas sobre contratações, táticas e a central ficam juntas e com a mesma memória. Quem cria é a pessoa: você não consegue criar por ela. Confirme se já existe. Se não, passe estes passos e espere:

1. No app do Claude, aba **Code**, abra **Projects** na barra lateral (pode estar em "More") e clique em **New project**. Também dá por https://claude.ai/code/projects/browse.
2. Nome: `Football Manager`. Em "What do you want to work on?", algo como: `Minha carreira no Football Manager: contratações, elenco, táticas e a central de observação.`
3. Deixe **Project coordinator** ligado e clique em **Create project**.
4. No projeto, abra a engrenagem, **General**, **Project instructions**, e cole o texto abaixo.

```
Este projeto é sobre a minha carreira no Football Manager 27, no Windows. Fale em português.
O jogo, os saves e a central de observação ficam no meu computador, na pasta "Central FM" do meu usuário. Para ler o save, gerar a central ou mexer nela, trabalhe no meu computador, nessa pasta, e não na nuvem.
Antes de recomendar jogadores, leia os dados mais recentes da central. Mostre valores na moeda que uso no jogo.
Os saves são só para leitura. Peça minha autorização antes de instalar programas ou controlar a tela.
```

**Rodar no computador:** as conversas de um projeto rodam na nuvem por padrão, e a nuvem não vê os arquivos do PC. Em **Settings > Code**, a opção de Remote Control precisa permitir iniciar sessões novas ("Continue and start new sessions"), e a pasta `Central FM` precisa estar em **Folders**. Na conversa, a pessoa escolhe trabalhar em uma pasta local pelo botão **+** ou pede isso por escrito. O app precisa estar aberto e o PC, acordado.

**Se Projects não aparecer:** o recurso está em beta e depende do plano e da liberação da conta. Não trave a instalação. Siga em uma sessão local comum da aba Code, na pasta `Central FM`, e diga à pessoa que o projeto pode ser criado depois.

Se você já está rodando no computador, dentro do projeto, siga para o passo 1.

## Se a central já estava instalada

Quem instalou a versão anterior (só Destaques e Observados) não precisa recomeçar:

1. Faça o passo 0, se ainda não houver o projeto.
2. Rode o passo 2. Ele troca os programas e atualiza o fmsave, e mantém ligas, estrelas e histórico.
3. Faça os passos 3 e 4, incluindo a moeda e os países dos jovens.
4. Pule o passo 5 se as views já estão no jogo.
5. No passo 6, publique o novo `central.html` como nova versão do mesmo artefato. Sem isso o app continua com a tela antiga.

## Passo 1: Python

Precisa do Python 3.12 ou mais novo. Confira com `py -0p` e `python --version`. O `python` do Windows pode ser só um atalho para a Microsoft Store: se ele não imprimir uma versão, não há Python.

Se faltar, peça autorização e rode `winget install -e --id Python.Python.3.13`. Sem winget, mande a pessoa baixar em https://www.python.org/downloads/. Depois use `py -3.13`.

## Passo 2: preparar

A pessoa precisa ter ao menos um save no computador. Rode, a partir da pasta desta skill:

```
py -3.13 -X utf8 scripts\preparar.py
```

O script acha a pasta do FM (27 primeiro, depois 26), cria `%USERPROFILE%\Central FM`, instala o fmsave que vem no pacote, copia as 14 views para a pasta `views` do jogo e cria o atalho `Atualizar central.bat` e um `CLAUDE.md`, que orienta as próximas conversas nessa pasta. O complemento `backports-zstd` é baixado do PyPI, então precisa de internet. Pode rodar de novo sem perder dados.

- **Não achou a pasta do FM:** pergunte onde ela está. No jogo, o caminho aparece nas Preferências (procure por "localização"). Passe `--fm "CAMINHO"`, com a pasta que contém `games`.
- **Mostrou a pasta do FM 26 e a pessoa joga o 27:** passe `--fm` com a do 27.
- **Zero saves:** o save pode estar só na nuvem. Peça para salvar o jogo no computador.
- Mantenha a pasta padrão: o app do passo 6 procura a central em `Central FM`.

## Passo 3: diagnóstico

```
cd "%USERPROFILE%\Central FM\sistema"
.venv\Scripts\python.exe -X utf8 central.py diagnostico
```

(No PowerShell, use `$env:USERPROFILE`.) Leva de um a três minutos e grava `diagnostico.json`. Leia assim:

- `resultado: OK`: siga.
- `resultado: NÃO DÁ`: falta um dado essencial. Atualize o fmsave com `.venv\Scripts\python.exe -m pip install -U fmsave` e repita. As versões novas saem com frequência e ampliam o FM 27. Se continuar, explique que essa versão do jogo ainda não é lida, mostre o erro e pare. As views continuam úteis.
- `resultado: SEM LIGAS`: pode ser começo de temporada ou liga sem estatística detalhada. Peça um save de algumas rodadas depois.
- `tabelas_das_ligas` com erro: a central junta os jogadores por país em vez de por liga. Avise a pessoa.
- `preenchido_%` baixo em nome, idade ou posições: a leitura está ruim, trate como falha. Em `capacidade`, as ligas ficam todas com peso 1.
- `estatisticas_vazias`: contam como zero na nota. "Pênaltis defendidos" vazio é normal. Muitas vazias em uma posição tornam a nota dela pouco confiável: avise.
- `abas`: quantos jogadores entraram em Livres, Jovens e Negociações. `null` quer dizer que a aba não pôde ser lida, e o motivo está em `falhas`. As outras abas funcionam mesmo assim. `propostas: null` no FM 27 quer dizer que as propostas em andamento não foram lidas; no FM 26 é sempre assim.
- `respostas_dos_jogadores`: o save guarda uma proposta de contrato para cada clube que foi aceito, e a central só conta como fechada a que o jogador aceitou. Muitas em `nao_lida` tornam a aba Negociações pouco confiável: no FM 27 elas ficam de fora, então pode faltar gente em "Chegando"; no FM 26 contam como fechadas, então pode sobrar. Avise a pessoa.
- `virada_de_temporada`: cada país zera as estatísticas em um dia. Quando uma das ligas já está na temporada nova, os países em `fora` são os que ainda guardam os números da anterior, e a central não os usa até virarem. O começo e o fim vêm do calendário de jogos (`calendario`). Se ele falhar, a virada não é detectada e as notas podem misturar temporadas por algumas semanas: avise a pessoa.
- `temporadas_passadas` com erro: a aba Livres fica sem dados.

**Prove os números.** Escolha dois ou três jogadores do diagnóstico ou da central e peça para a pessoa comparar minutos, gols e nota média com a tela do jogo. Se não baterem, não entregue a central como certa.

### Ligas

O save não guarda nomes de ligas. O script as descobre pelas tabelas e dá nomes como "Inglaterra - liga 2". Olhe os clubes de cada uma no diagnóstico, descubra o nome certo e confirme com a pessoa quais ligas ela quer acompanhar. Escreva em `config.json`:

```json
{
 "ligas": {"12": {"nome": "Inglaterra - Championship", "usar": true}, "33": {"usar": false}},
 "liga_base": "Inglaterra - Championship",
 "max_ligas": 15
}
```

A chave é o número que aparece depois de "liga" no diagnóstico. Preserve os outros campos, principalmente `jogos`. `liga_base` é a que vale 1,00; vazia, usa a mais forte. O mínimo de minutos sai da média de todas as ligas escolhidas, então prefira ligas com o mesmo calendário (Brasil e Europa juntos distorcem).

Na aba **Jovens** entram clubes do país do clube treinado e dos países das ligas escolhidas. Para outros, liste em `"paises_jovens"`, com os nomes como aparecem no diagnóstico: `["Brasil", "Argentina", "Uruguai"]`. A lista substitui a automática.

Se `clube` vier vazio ou errado no diagnóstico, escreva o nome em `"clube"`.

### Moeda

O save guarda tudo em libras, e salários por semana. Até acertar a moeda, a central mostra libras. **Não suponha o câmbio:** ele é o de dentro do jogo e pode mudar de um save ou de uma versão para outra. Pergunte qual moeda a pessoa usa no jogo e peça o salário exato de alguém do elenco dela, como aparece na tela, e se é por semana, mês ou ano. Depois rode:

```
.venv\Scripts\python.exe -X utf8 central.py moeda "R$" "Nome do Jogador" 45000 mes
```

Escreva o salário só com números. No fim use `semana`, `mes` ou `ano`: a central passa a mostrar salários assim. O script calcula o câmbio e o refina pelas multas do elenco, que costumam ser valores redondos. Se ele disser "aproximado", os valores podem ter uma pequena diferença. Confira o valor ou a multa de outro jogador com a tela do jogo antes de dar por certo. Quem usa libras também roda, com `"£"`.

A "multa baixa" da aba Jovens fica perto de 270 mil libras, convertida. Para mudar, use `"multa_baixa"` em `config.json`, na moeda da pessoa.

## Passo 4: gerar

```
.venv\Scripts\python.exe -X utf8 central.py gerar
```

Cria `Central FM\Central.html`. Abra e confira com a pessoa. Isto prova que a leitura funciona. A atualização automática vem no passo 6; o `Atualizar central.bat` é o plano B.

**Observados:** se a mensagem final disser "não lidos", a lista do jogo não saiu do save. A central funciona igual, e a pessoa marca os jogadores com a estrela. Se vier um número, peça para comparar com a lista de observados do jogo: o formato foi descoberto no FM 26 e pode ter mudado. Se os nomes estiverem errados, diga para ignorar essa parte e, em `sistema\central.py`, faça `observados_do_jogo` retornar `None`.

**Confira as abas novas com a pessoa:**

- **Negociações:** quem já fechou com o clube dela deve aparecer em "Chegando", nunca em "acertaram com outro clube". Compare a quantidade e os nomes com as transferências acertadas que o jogo mostra: quem ainda não respondeu fica em "Contratos oferecidos, sem resposta", e quem recusou não aparece. No FM 27, compare as propostas em andamento com o jogo.
- **Livres:** abra dois no jogo e veja se estão mesmo sem clube.
- **Jovens:** confira a data do fim do contrato ou a multa de dois deles. As regras de pré-contrato e de menores de 18 mudam de país para país, então a aba aponta oportunidades, e não garante que o jogo deixe contratar.
- **Fornadas:** as datas são estimadas pelas assinaturas em grupo de garotos no último ano. Na primeira temporada podem faltar ou estar erradas. Diga isso.

**Entre temporadas** é normal a aba Destaques ficar vazia ou curta, porque o jogo zera as estatísticas. A central guarda os pesos e as médias da última temporada lida para continuar avaliando os livres. Por isso vale salvar o jogo e atualizar a central antes de a temporada acabar.

## Passo 5: importar as views no jogo

Os 14 arquivos já estão na pasta `views`, mas o jogo só mostra uma view depois de importada. **Você faz isso pela tela, com a autorização da pessoa.** Se não der, a pessoa faz à mão (no fim deste passo).

### Autorização

1. Veja se você tem as ferramentas de controle de tela (computer use). Se não tiver, diga que dá para ligar em Configurações do app do Claude, na opção "Computer use" (fica em Capabilities, System ou General, conforme a versão), e que depende do plano. A pessoa decide se liga.
2. Peça o sim da pessoa antes de tocar no jogo: "Posso controlar a tela para importar as 14 views no FM? Vou abrir a base de dados de jogadores e a equipa principal, importar as views e mais nada. Leva alguns minutos, e nesse tempo não dá para usar o mouse." Peça também para ela salvar o jogo e parar em uma tela comum, fora de partida.
3. Peça acesso só ao Football Manager. No Mac, o jogo ignorava cliques em segundo plano e foi preciso o controle de tela cheia: no Windows pode ser igual.

### Limites

- Clique só em: navegação até as duas telas, cabeçalho da coluna, importação e menu de vistas. Não avance o tempo, não salve, não responda mensagens, não mexa em filtros, tática, jogadores ou preferências.
- Se surgir uma janela inesperada, se o jogo estiver em outra tela ou se o mouse sair do lugar (a pessoa mexeu), pare, tire outra captura e só siga se estiver claro. Na dúvida, pergunte.
- Não use "Renomear Vista Actual": no FM 26 isso fez uma view sumir.
- Se a pessoa pedir para parar ou recusar o acesso, pare e ofereça o caminho manual.

### Uma view de teste

Os nomes abaixo são do FM 26 em português de Portugal. No FM 27 podem mudar, então guie-se pela captura de tela, não por posições decoradas.

1. Abra **Recrutamento > Base de dados de Jogadores**.
2. Clique com o botão direito no **cabeçalho de uma coluna** (por exemplo, Idade) e escolha **Importar Vista...** (em inglês, Import View). Essa opção não fica no menu de vistas.
3. O jogo lista os arquivos da pasta. Selecione `Moneyball Recrutamento - Centroavante`, confira a seleção na captura e clique no botão de carregar. Se a lista estiver vazia, confira se os arquivos estão na pasta `views` da versão certa do FM.
4. Confira de dois jeitos: as colunas da tela mudaram e a view aparece no menu de vistas, em **Vistas personalizadas**. Depois rode `.venv\Scripts\python.exe -X utf8 views.py` na pasta `sistema`, que mostra o que o jogo gravou.

Só continue se a view apareceu na tela. Se não apareceu, vá para os planos B e C.

### As outras 13

1. Importe as outras 6 de **Recrutamento** na mesma tela, uma por vez. As colunas mudam a cada importação, então o cabeçalho muda de lugar: tire uma captura antes de clicar.
2. Abra **Plantel > Equipa Principal** e importe as 7 de **Plantel**. As de Recrutamento só servem para a base de dados, e as de Plantel, para o elenco.
3. Rode `views.py`: o esperado é 7 de 7 em cada tipo. Importe só as que faltarem, para não criar cópias.
4. O jogo mostra o nome original em inglês. Para traduzir, rode `views.py --traduzir`, saia da tela e volte. Confira no menu. Se as pastas do FM 27 forem outras, `views.py` vai dizer 0 de 7 mesmo com as views no jogo: vale o que está na tela, e os nomes ficam em inglês.
5. Volte cada tela à vista que a pessoa usava, devolva o controle da tela e conte quantas entraram.

### Se a view de teste não importar

- **Plano B:** peça para a pessoa salvar e fechar o jogo, e rode o passo 2 de novo com `--views-json`. Ele copia as views já convertidas para as pastas que o jogo usa, sem sobrescrever nada. Ao reabrir, procure em Vistas personalizadas. Se der problema, feche o jogo e apague dessas pastas só os arquivos que começam com "Moneyball".
- **Plano C:** a pessoa monta a view à mão com as colunas de `references/colunas.md`.

### Caminho manual

Sem controle de tela, passe à pessoa: na base de dados de jogadores (ou no elenco, para as de Plantel), botão direito no cabeçalho de uma coluna, **Importar Vista...**, escolher o arquivo e carregar. Uma de teste primeiro, depois as outras. Confira com `views.py`.

A central não depende das views. Se nenhuma funcionar, diga isso e siga para o passo 6.

## Passo 6: instalar o app que atualiza sozinho

Faz parte da instalação: é o que faz a central mudar a cada save. Faça depois que o passo 4 funcionou. Precisa das ferramentas de artefatos do Claude.

1. Se a pessoa já tem esse artefato, publique uma nova versão dele. Se não, publique `%USERPROFILE%\Central FM\sistema\central.html` como `index.html` de um artefato novo e privado, com o título "Central de observação FM". Esse arquivo não contém dados. Nunca publique o `Central.html` da pasta de cima, que contém os dados do save.
2. Depois de publicar, declare a capacidade `{"desktop": {}}` no artefato.
3. Peça para a pessoa abrir o artefato no app do Claude, clicar em **Instalar como app**, abrir o app e clicar em **Conectar ao jogo**. O Claude vai pedir permissão de acesso aos arquivos e programas do computador: explique que o app usa isso para ver a pasta de saves e rodar o leitor. Quem dá essa permissão é a pessoa, nunca você.
4. Teste: peça para a pessoa salvar o jogo com o app aberto e espere um ou dois minutos. O app deve avisar que achou um save novo e depois mostrar os dados dele. Só diga que funciona depois de ver isso.
5. Explique que o app precisa ficar aberto enquanto ela joga. Se estiver fechado, ele lê o save mais recente quando for aberto.

**Plano B:** se a opção de instalar não aparecer, a permissão for recusada ou o app não ler os arquivos, use o `Atualizar central.bat`, com dois cliques depois de cada save. O conteúdo é o mesmo, mas não atualiza sozinho. Diga claramente qual dos dois ficou funcionando.

## No fim

Conte à pessoa, em poucas linhas: o que funcionou, o que não funcionou, quantas views entraram, se o app atualiza sozinho ou se ficou o atalho, e onde está a pasta. Diga também que, para as próximas conversas, ela pode abrir o projeto Football Manager e perguntar, por exemplo, "quais laterais livres valem a pena?". Créditos em `CREDITOS.md`.
