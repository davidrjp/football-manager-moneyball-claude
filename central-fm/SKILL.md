---
name: central-fm
description: Instala e mantém a central de observação do Football Manager 27 (ou 26) no Windows. Lê o save com o fmsave e gera uma tela com os melhores jogadores por posição, livres, jovens baratos, negociações, emprestados e observados. Também ajuda a criar o projeto Football Manager no Claude. Use quando a pessoa pedir para instalar, gerar, atualizar ou consertar a central do FM, importar views de moneyball ou ler o save do Football Manager.
---

# Central de observação do FM

A central tem três painéis: o menu, com um campo pequeno para escolher a posição, a lista e a ficha do jogador. As seções do menu:

- **Jogadores:** os melhores de cada posição, com busca, ordenação, comparação e filtros de alcance, estilo, pé, idade, valor, cláusula, liga e minutos.
- **Tática:** o encaixe de cada jogador nas vagas da tática salva e onde reforçar.
- **Análise:** cruza tática, funções e elenco.
- **Livres:** jogadores sem clube, com nota pela temporada mais recente em que jogaram.
- **Jovens:** até 20 anos com um jeito barato de contratar (contrato acabando, contrato de base, sem contrato profissional ou multa baixa), estrelas de nível atual e potencial, onde cada um jogou e as datas estimadas das próximas fornadas da base.
- **Negociações:** quem vem, quem sai e quem chegou. No FM 27, também tenta mostrar as propostas em andamento.
- **Emprestados:** os seus que estão em outros clubes e os de outros clubes que estão com você: jogos, tempo de jogo combinado e real, nota comparada com os companheiros, avisos e uma sugestão do que fazer.
- **Observados:** a evolução a cada save.

Cada jogador com 450 minutos ou mais recebe um **estilo**, o que ele mais faz em campo pelas estatísticas (por exemplo, "Lateral que cruza"), que também é filtro em Jogadores, Livres e Jovens. Ao abrir um jogador, aparecem o nome completo e a data de nascimento, para não confundir dois de mesmo nome.

O **alcance** ("Sem sinal contra", "Difícil", "Inviável") é uma estimativa por reputação, salário e clube. O save não diz quem quer vir: nunca apresente isso como o interesse real. "Recusou sua proposta" é lido no save.

Tudo é lido do save, no computador da pessoa. Os scripts copiam o save para uma pasta temporária e nunca escrevem nele.

Ela precisa rodar no computador onde está o jogo: use a aba Code do app do Claude no Windows. Se você estiver em um ambiente na nuvem, sem acesso à pasta Documentos da pessoa, pare e mostre a ela como abrir a conversa no computador (passo 0).

Fale em português simples. Peça autorização antes de instalar programas e antes de controlar a tela. Dentro do jogo, faça só a importação das views, se a pessoa quiser (passo 5).

As **estrelas** dos Jovens usam os valores exatos do save, que o jogo esconde do jogador. Três estrelas é a capacidade média do time principal da pessoa. Avise na instalação que elas revelam o potencial real e podem ser diferentes das do jogo. Elas não entram na nota.

A **cláusula de rescisão** mostrada é a menor que vale hoje para o clube da pessoa. As que dependem de condição aparecem só na ficha, com a condição escrita.

## O que ainda não foi testado

Este pacote foi testado em um Mac com saves do FM 26. **Não foi testado no Windows nem com o FM 27.** Os pontos incertos, cada um com alternativa abaixo:

1. Quais dados o fmsave entrega na versão exata do FM 27 da pessoa (passo 3).
2. Se views feitas no FM 26 importam no FM 27 (passo 5, opcional).
3. Se a lista de observados do jogo sai do save do FM 27 (passo 4).
4. Se você consegue controlar o FM 27 pela tela no Windows (passo 5).
5. Se a central funciona instalada como app no Windows (passo 6).
6. Se as seções Tática, Livres, Jovens, Negociações e Emprestados saem completas do FM 27, se as propostas em andamento batem com o jogo e se a resposta de cada jogador é lida certo (passo 4).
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

Quem instalou uma versão anterior não precisa recomeçar. Se já tem Livres, Jovens e Negociações, bastam os itens 2 e 5; depois, a central relê o save uma vez. Quem só tinha Destaques (hoje Jogadores) e Observados faz tudo:

1. Faça o passo 0, se ainda não houver o projeto.
2. Rode o passo 2. Ele troca os programas e atualiza o fmsave, e mantém ligas, estrelas e histórico.
3. Faça os passos 3 e 4, incluindo a moeda e os países dos jovens.
4. O passo 5 é opcional: pule se a pessoa não quiser views ou já as tiver.
5. No passo 6, publique o novo `central.html` como nova versão do mesmo artefato. Sem isso o app continua com a tela antiga.

## Passo 1: Python

Precisa do Python 3.12 ou mais novo. Confira com `py -0p` e `python --version`. O `python` do Windows pode ser só um atalho para a Microsoft Store: se ele não imprimir uma versão, não há Python.

Se faltar, peça autorização e rode `winget install -e --id Python.Python.3.13`. Sem winget, mande a pessoa baixar em https://www.python.org/downloads/. Depois use `py -3.13`.

## Passo 2: preparar

A pessoa precisa ter ao menos um save no computador. Rode, a partir da pasta desta skill:

```
py -3.13 -X utf8 scripts\preparar.py
```

O script acha a pasta do FM (27 primeiro, depois 26), cria `%USERPROFILE%\Central FM`, instala o fmsave que vem no pacote e cria o atalho `Atualizar central.bat` e um `CLAUDE.md`, que orienta as próximas conversas nessa pasta. O complemento `backports-zstd` é baixado do PyPI, então precisa de internet. Pode rodar de novo sem perder dados.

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
- `resultado: NÃO DÁ`: falta um dado essencial. Atualize o fmsave com `.venv\Scripts\python.exe -m pip install -U fmsave` e repita. As versões novas saem com frequência e ampliam o FM 27. Se continuar, explique que essa versão do jogo ainda não é lida, mostre o erro e pare.
- `resultado: SEM LIGAS`: pode ser começo de temporada ou liga sem estatística detalhada. Peça um save de algumas rodadas depois.
- `tabelas_das_ligas` com erro: a central junta os jogadores por país em vez de por liga. Avise a pessoa.
- `preenchido_%` baixo em nome, idade ou posições: a leitura está ruim, trate como falha. Em `capacidade`, as ligas ficam todas com peso 1.
- `estatisticas_vazias`: contam como a média da posição na nota. Muitas vazias em uma posição tornam a nota dela pouco confiável: avise.
- `abas`: quantos jogadores entraram em Livres, Jovens, Negociações e Emprestados. `null` quer dizer que a aba não pôde ser lida, e o motivo está em `falhas`. As outras abas funcionam mesmo assim. `propostas: null` no FM 27 quer dizer que as propostas em andamento não foram lidas; no FM 26 é sempre assim.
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

### Pesos das notas

Cada estatística é comparada com a média da posição e entra na nota com os pontos de `pesos.json`, na pasta `sistema`. Se a pessoa quiser valorizar outra coisa (por exemplo, laterais que cruzam mais), mude os pontos ali e gere de novo. As estatísticas possíveis estão em `nucleo.py`. Rodar o passo 2 de novo restaura os pesos originais: guarde uma cópia antes.

### Tática

A seção lê até 4 táticas do time principal. Confira com a pessoa se as vagas e os papéis batem com o jogo.

- **Papéis sem nome:** a mensagem de `gerar` e o diagnóstico (`abas.tatica.papeis_sem_nome`) mostram códigos como `AML:com:0x800000`. A central usa os pesos comuns da posição nesses casos. Para nomear um, pergunte à pessoa que função aparece naquela vaga e acrescente a linha em `PAPEIS`, no topo de `tatica.py`, com um nome que exista em `COM` ou `SEM`.
- **Jeito de jogar:** a Análise aponta o que mais combina com o elenco. Se a pessoa quer jogar de um jeito específico, escreva em `config.json` `"estilo_de_jogo"` com o nome exato que aparece na Análise, por exemplo `"Passe curto e rápido"`.
- **Função individual:** uma função dada só a um jogador, e não à posição, não aparece no save.

**Instruções de equipe (opcional).** O save guarda as instruções como números sem nome. Sem elas a Análise funciona, mas olha só formação, funções e jogadores. Para incluí-las, peça à pessoa que mostre a tela de instruções à equipe (ou capturas dela) logo depois de salvar o jogo, gere a central e crie `sistema\central\instrucoes.json`:

```json
[{"nome": "NOME DA TÁTICA", "data": "AAAA-MM-DD",
  "bruto": [0, 0, 0],
  "valores": {"passes": "Mais curtos", "ritmo": "Normal", "linha": "Normal"}}]
```

- `nome` e `bruto`: copie de `central\dados.json`, em `tatica.lista` (`bruto` tem 19 números). `data` é a data do jogo. Quando a pessoa muda uma instrução, os números mudam e a tela avisa que a leitura ficou velha.
- `valores`: só o que você viu na tela. Não preencha por suposição. As chaves são `passes`, `ritmo`, `largura`, `transicao_of`, `liberdade`, `recepcao`, `construir`, `tiro_de_meta`, `gr`, `finta_meio`, `finta_final`, `paciencia`, `corridas`, `bloco`, `linha`, `pressao`, `transicao_def`, `por_fora`, `cruzamentos_def`.
- A Análise só tira conclusões destes textos, escritos assim: `passes` "Mais curtos"; `ritmo` "Normal"; `largura` "Largura"; `transicao_of` "Contra-ataque"; `recepcao` "Passar para o espaço" ou "Equilibrado"; `construir` "Sair da pressão"; `tiro_de_meta` "Curta"; `gr` com a palavra "centrais"; `finta_meio` e `finta_final` "Desencorajar" ou "Equilibrado"; `paciencia` "Levar a bola até à área"; `bloco` "Pressão alta" ou "Bloco médio"; `linha` "Mais avançada" ou "Normal"; `pressao` "Com muito mais frequência"; `transicao_def` "Contra-pressão"; `por_fora` "Obrigar a jogar por fora"; `cruzamentos_def` "Impedir cruzamentos". Se o jogo da pessoa usa outras palavras para a mesma opção, escreva a forma desta lista. Outros valores só aparecem na tela.

### Estilos

Os estilos de cada posição, com as estatísticas que os definem e a explicação que aparece na tela, estão em `estilos.py`, na pasta `sistema`. São uma leitura dos números, então o time e o esquema influenciam. Não apresente o estilo como a função do jogador no FM. "Equilibrado" quer dizer que nenhum se destaca. Uma posição com menos de 30 jogadores para comparar fica sem estilo. Rodar o passo 2 de novo restaura o arquivo original.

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

**Números reaproveitados:** o jogo dá a jogadores novos o número interno de quem se aposentou. A central guarda o nascimento de cada um em `identidades.json`. Quando o número muda de dono, o gráfico recomeça e a estrela do antigo sai. É esperado.

**Confira as abas novas com a pessoa:**

- **Negociações:** quem já fechou com o clube dela deve aparecer em "Chegando", nunca em "acertaram com outro clube". Compare a quantidade e os nomes com as transferências acertadas que o jogo mostra: quem ainda não respondeu fica em "Contratos oferecidos, sem resposta", e quem recusou não aparece. No FM 27, compare as propostas em andamento com o jogo.
- **Tática:** compare as vagas, os titulares e a verba com o jogo.
- **Emprestados:** confira com o jogo a quantidade, a data de volta e o tempo de jogo combinado de dois deles. O papel combinado foi conferido só no FM 26. Se os códigos lidos não fizerem sentido, a central não mostra papel nenhum. O que é pouco ou muito tempo para cada papel é estimativa, e "O que a central faria" é opinião por regras fixas de `recomenda.py`: não apresente como informação do jogo. A sugestão precisa da tática salva.
- **Livres:** abra dois no jogo e veja se estão mesmo sem clube.
- **Jovens:** confira a data do fim do contrato, a cláusula e os minutos no profissional de dois deles. "Firme no profissional" quer dizer minutos suficientes em jogos oficiais do time principal, com média 6,7 ou mais. O corte de minutos sai das ligas usadas do país do clube e aparece em "Como a nota é calculada". As regras de pré-contrato e de menores de 18 mudam de país para país, então a aba aponta oportunidades, e não garante que o jogo deixe contratar.
- **Fornadas:** as datas são estimadas pelas assinaturas em grupo de garotos no último ano. Na primeira temporada podem faltar ou estar erradas. Diga isso.

**Entre temporadas** é normal a seção Jogadores ficar vazia ou curta, porque o jogo zera as estatísticas. A central guarda os pesos e as médias da última temporada lida para continuar avaliando os livres. Por isso vale salvar o jogo e atualizar a central antes de a temporada acabar. Se a primeira leitura for logo depois da virada, as ligas que acabaram de zerar não são reconhecidas e devem entrar após algumas rodadas: avise a pessoa.

## Passo 5 (opcional): views de moneyball no jogo

A central não depende disto. Views são telas de estatísticas dentro do próprio jogo. Este pacote não traz nenhuma. Se a pessoa quiser, ela baixa as de Skidders1979 na página original: https://www.fmscout.com/a-fm26-moneyball-spreadsheet-and-views.html. Baixe por ela só se ela pedir, e só dessa página.

1. Copie os arquivos `.fmf` para a pasta `views` do Football Manager (o passo 2 já a criou, na mesma pasta que contém `games`).
2. No jogo, abra a base de dados de jogadores, clique com o botão direito no **cabeçalho de uma coluna** e escolha **Importar Vista...** (Import View). Escolha o arquivo e carregue. As de recrutamento servem para a base de dados, e as de plantel (squad), para o elenco.
3. Importe uma primeiro e confira se as colunas mudaram. Só depois importe as outras.
4. Para conferir, rode `.venv\Scripts\python.exe -X utf8 views.py` na pasta `sistema`. Com `--traduzir`, ele passa os nomes para o português. Se as pastas do FM 27 forem outras, ele pode dizer 0 de 7 mesmo com as views no jogo: vale o que está na tela.

Não use "Renomear Vista Actual": no FM 26 isso fez uma view sumir.

A própria pessoa pode importar. Se ela quiser que você faça pela tela, peça autorização antes, peça que salve o jogo e pare fora de partida, e limite o acesso ao Football Manager. Clique só em navegação, cabeçalho de coluna, importação e menu de vistas. Não avance o tempo, não salve e não responda mensagens. Se algo inesperado aparecer ou se ela mexer no mouse, pare e pergunte.

## Passo 6: instalar o app que atualiza sozinho

Faz parte da instalação: é o que faz a central mudar a cada save. Faça depois que o passo 4 funcionou. Precisa das ferramentas de artefatos do Claude.

1. Se a pessoa já tem esse artefato, publique uma nova versão dele. Se não, publique `%USERPROFILE%\Central FM\sistema\central.html` como `index.html` de um artefato novo e privado, com o título "Central de observação FM". Esse arquivo não contém dados. Nunca publique o `Central.html` da pasta de cima, que contém os dados do save.
2. Depois de publicar, declare a capacidade `{"desktop": {}}` no artefato.
3. Peça para a pessoa abrir o artefato no app do Claude, clicar em **Instalar como app**, abrir o app e clicar em **Conectar ao jogo**. O Claude vai pedir permissão de acesso aos arquivos e programas do computador: explique que o app usa isso para ver a pasta de saves e rodar o leitor. Quem dá essa permissão é a pessoa, nunca você.
4. Teste: peça para a pessoa salvar o jogo com o app aberto e espere um ou dois minutos. O app deve avisar que achou um save novo e depois mostrar os dados dele. Só diga que funciona depois de ver isso.
5. Explique que o app precisa ficar aberto enquanto ela joga. Se estiver fechado, ele lê o save mais recente quando for aberto.

**Plano B:** se a opção de instalar não aparecer, a permissão for recusada ou o app não ler os arquivos, use o `Atualizar central.bat`, com dois cliques depois de cada save. O conteúdo é o mesmo, mas não atualiza sozinho. Diga claramente qual dos dois ficou funcionando.

## No fim

Conte à pessoa, em poucas linhas: o que funcionou, o que não funcionou, se o app atualiza sozinho ou se ficou o atalho, e onde está a pasta. Diga também que, para as próximas conversas, ela pode abrir o projeto Football Manager e perguntar, por exemplo, "quais laterais livres valem a pena?". Créditos em `CREDITOS.md`.
