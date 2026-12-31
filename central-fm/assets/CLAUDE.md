# Central de observação do Football Manager

Esta pasta é a central de observação do FM desta pessoa. Fale em português simples.

- `Central.html`: a tela, gerada a cada leitura. Contém dados do save: não publique.
- `sistema/`: programas e dados. `config.json` guarda ligas, países dos jovens e moeda. `central/dados.json` tem os jogadores da última leitura.
- Para atualizar, na pasta `sistema`: `.venv\Scripts\python.exe -X utf8 central.py gerar`. Para conferir problemas, troque `gerar` por `diagnostico`.
- Os saves são só para leitura. Nunca escreva neles.
- Valores em `dados.json` estão em libras, e salários em libras por semana. Mostre sempre na moeda de `config.json`.
- Para responder sobre contratações, leia `central/dados.json`: `jogadores`, `livres`, `jovens`, `negocios` e `emprestados` (`fora` e `aqui`; `tj` é o tempo de jogo, e `faz` a sugestão da central, por regras fixas). As notas de jovens só se comparam entre jovens. `t` é o encaixe nas vagas da tática (`tatica.lista`), `pes` a força dos pés (esquerdo, direito, até 20), `q` a estimativa de alcance (1 difícil, 2 inviável, com motivos; não é o interesse real) e `rec` a data em que recusou uma proposta. `es` é o estilo por posição (o que ele mais faz, não se é bom), `mu` a cláusula de rescisão que vale hoje para o clube da pessoa, em libras, e `mo` as que têm condição. Nos jovens, `ca` e `pa` são o nível atual e o potencial exatos, que o jogo esconde (só cite se a pessoa quiser), `gp` a experiência (2 firme no profissional, 1 começando, 0 base) e `pt` onde jogou. `nc` o nome completo e `nas` o nascimento: use os dois últimos para não confundir jogadores de mesmo nome.
- Instalar, consertar ou mudar a central: use a skill `central-fm`, em `%USERPROFILE%\.claude\skills\central-fm\SKILL.md`.
