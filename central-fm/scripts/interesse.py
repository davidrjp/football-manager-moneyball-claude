"""Estimativa de quem aceitaria jogar no clube treinado. NÃO é o interesse real: o save não traz isso, só a tela do jogo mostra.
Compara reputação, salário e clube atual do jogador com os do clube treinado, então acompanha o clube quando ele cresce ou cai.
Ideia do Felipe. Limites de reputação medidos em um save do FM 26: das 190 chegadas em 12 meses a 22 clubes brasileiros da primeira divisão,
90% tinham até 468 pontos de reputação acima do clube, e 97% até 830. Em outras ligas podem precisar de ajuste."""
IMPORTANTES = {"STAR_PLAYER", "IMPORTANT_PLAYER", "REGULAR_STARTER", "FIRST_CHOICE_GOALKEEPER"}
REPUTACAO = (450, 850)       # pontos acima do clube: difícil, inviável
SALARIO = (1.0, 1.5)         # vezes o maior salário do elenco
CLUBE = (400, 800)           # quanto o clube atual é maior, para quem é titular lá

def grau(x, limites): return 2 if x > limites[1] else 1 if x > limites[0] else 0

def avaliador(reputacao, elenco):
    """Devolve f(jogador) -> [1 difícil ou 2 inviável, [motivos]], ou None quando não há sinal contra."""
    if not reputacao: raise ValueError("sem a reputação do clube treinado")
    teto = max((p.contract.wage for p in elenco if p.contract and p.contract.wage), default=0)
    def f(p):
        ct = p.contract; m = [(grau((p.reputation.current if p.reputation else 0) - reputacao, REPUTACAO), "reputação acima da do clube")]
        if ct and ct.wage and teto: m.append((grau(ct.wage / teto, SALARIO), f"ganha {ct.wage / teto:.1f}".replace(".", ",") + " vezes o seu maior salário"))
        st = ct.squad_status.label.name if ct and ct.squad_status and ct.squad_status.label else None
        if st in IMPORTANTES and p.club_reputation: m.append((grau(p.club_reputation - reputacao, CLUBE), "é importante num clube bem maior"))
        m = sorted((x for x in m if x[0]), key=lambda x: -x[0])
        return [2 if len(m) > 1 else m[0][0], [t for _, t in m]] if m else None
    return f
