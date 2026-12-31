# Central de observação para Football Manager (moneyball + Claude)

Skill para o Claude que lê o seu save do **Football Manager 26 ou 27** e monta uma tela em português com os melhores jogadores por posição, usando estatísticas no estilo **moneyball**. Funciona como um olheiro: os melhores do mercado, reforços para a sua tática, jogadores livres, jovens baratos, negociações, emprestados e observados.

*English: a Claude skill that reads your Football Manager 26/27 save file (read-only) and builds a moneyball scouting dashboard in Brazilian Portuguese.*

[![Downloads](https://img.shields.io/github/downloads/davidrjp/football-manager-moneyball-claude/total?label=downloads)](https://github.com/davidrjp/football-manager-moneyball-claude/releases)

Criada por **[davidrjp](https://github.com/davidrjp)**.

**[Baixar a versão mais recente](https://github.com/davidrjp/football-manager-moneyball-claude/releases/latest/download/central-fm.zip)**

## O que já foi testado

| Ambiente | Situação |
|---|---|
| Mac com saves do FM 26 | Testado |
| Windows | **Ainda não testado** |
| Football Manager 27 | **Ainda não testado** |

**Limite conhecido:** logo depois da virada de temporada, o jogo zera as estatísticas. Se a primeira leitura for nesse momento, as ligas que acabaram de zerar não aparecem. Elas devem entrar depois de algumas rodadas.

Se testar em um dos dois últimos, conte o resultado em Issues. Não anexe o seu save nem capturas que mostrem dados pessoais.

## Como instalar

1. Baixe o `central-fm.zip` pelo link acima.
2. Adicione o arquivo às skills do Claude.
3. Em uma conversa no seu computador, peça: "instale a central do Football Manager".

Precisa do app do Claude, do Python 3.12 ou mais novo e de internet na instalação.

## Como as notas funcionam

Cada estatística por 90 minutos é comparada com a média dos jogadores da mesma posição e entra na nota com um peso. A média da posição vale 50, e o resultado é ajustado pelo nível da liga. Os pesos ficam em [`pesos.json`](central-fm/scripts/pesos.json), e você pode mudar para o seu estilo de jogo.

## Estilo do jogador

Além da nota, a central mostra o que cada jogador mais faz em campo, como "Zagueiro construtor" ou "Atacante móvel". Ela compara os números dele por 90 minutos com os da posição. O estilo não diz se o jogador é bom e não é a função escolhida no jogo. Precisa de 450 minutos. Dá para filtrar por estilo em Jogadores, Livres e Jovens. As regras ficam em [`estilos.py`](central-fm/scripts/estilos.py).

## A tela

Tem três painéis: o menu com um campinho para escolher a posição, a lista no meio e a ficha do jogador ao lado. A busca procura em todas as posições, os filtros mostram quantos jogadores cada opção deixa, e dá para comparar até três jogadores com o seu titular. Funciona com o teclado e nos modos claro e escuro.

## Jovens

Mostra garotos com um jeito barato de contratar, separados em quem já é **firme no profissional**, quem está começando e quem só jogou na base. Cada um tem **estrelas** de nível atual e de potencial, em que 3 estrelas é a média do seu time principal.

**Aviso de spoiler:** as estrelas vêm dos valores exatos do save, que o jogo esconde. Seu olheiro só dá uma estimativa, então elas podem ser diferentes das que você vê no jogo. Elas não entram na nota.

A **cláusula de rescisão** aparece na ficha e como filtro em Jogadores e Jovens. As que dependem de uma condição, como o rebaixamento do clube, vêm com a condição escrita.

## Tática e Análise

A central lê no save a sua tática e os seus titulares, e mostra:

- **Vagas e reforços:** o encaixe de cada jogador em cada vaga, onde o seu time está mais fraco e quem encaixa melhor. O pé conta nas funções que dependem do lado.
- **Análise:** que jeito de jogar combina com o seu elenco, funções que não combinam com o jogador e o que testar. Usa atributos, só os visíveis no jogo, como a sugestão em Emprestados. As notas não usam. As instruções de equipe entram se você pedir ao Claude para lê-las na tela.

Os pesos de cada papel são uma escolha da central e ficam em [`tatica.py`](central-fm/scripts/tatica.py).

## Emprestados

Mostra os seus jogadores em outros clubes e os de outros clubes com você: jogos, últimas notas, datas e avisos. O papel combinado no empréstimo é lido no save e comparado com o tempo que o jogador jogou de verdade.

A central também sugere o que fazer com cada um, como chamar de volta, vender ou contratar. É uma **opinião por regras fixas**, que ficam em [`recomenda.py`](central-fm/scripts/recomenda.py). Ela usa idade, minutos, nota, contrato, multa e atributos visíveis, e não usa o potencial.

## Quem aceitaria vir

O save não diz quem quer jogar no seu clube. A central **estima**, comparando reputação, salário e clube atual com os seus, e esconde por padrão quem parece fora de alcance. Pode errar. Já "Recusou sua proposta" é lido no save.

## Segurança e privacidade

- O programa **não abre portas** nem cria acesso remoto ao seu computador.
- O save é copiado para uma pasta temporária e lido ali. O original não é alterado.
- Os dados do save ficam no seu computador. Se você pedir ao Claude para analisar os jogadores, o que ele ler entra na conversa, como em qualquer conversa com o Claude.
- A instalação baixa um complemento do PyPI, o repositório oficial de pacotes do Python.
- O app que atualiza sozinho pede **acesso total** aos arquivos e programas do computador, para ver a pasta de saves e rodar o leitor. É uma permissão ampla. Se preferir não dar, atualize pelo atalho, sem o app.
- Não publique o arquivo `Central.html` nem a pasta `Central FM`: eles contêm dados do seu save.

Baixe só pela página de Releases deste repositório.

## Créditos

- Central: **[davidrjp](https://github.com/davidrjp)**.
- Tática e interesse estimado: a ideia, os pesos e os nomes dos papéis partiram da versão que o Felipe fez para a central.
- Leitura do save: [fmsave](https://github.com/rhiever/fmsave), de Randal S. Olson e colaboradores, licença MIT.
- Inspiração: [FM26 Moneyball Spreadsheet and Views](https://www.fmscout.com/a-fm26-moneyball-spreadsheet-and-views.html), de Skidders1979. Este projeto não inclui as views nem os pesos dele. Se quiser as views dentro do jogo, baixe na página original.

## Licença

[MIT](LICENSE): pode usar, mudar e distribuir, mantendo o aviso de autoria.

Projeto de fã, sem ligação com a Sports Interactive, a SEGA ou a Anthropic.
