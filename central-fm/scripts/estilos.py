"""Estilo do jogador: o que ele mais faz em campo, comparado com os outros da posição. Não diz se é bom, e não é a função escolhida no FM.
Usa só estatísticas do save, então o time e o esquema influenciam."""
import statistics

MINUTOS_ESTILO = 450             # menos que isto (5 jogos inteiros) o jogador fica sem estilo
ESTILO_CLARO = 0.5               # quanto o estilo precisa se destacar, em desvios da posição; abaixo disso é "Equilibrado"
MINIMO_JOGADORES = 30            # com menos gente na posição não dá para dizer o que é comum
# estilo: por posição, nome -> (estatísticas por 90 minutos que o definem, com "-" quando menos é mais; explicação)
ESTILOS = {
 "GK": {"Goleiro que joga com os pés": ("passes_completed progressive_passes", "Toca e avança a bola mais que os outros goleiros."),
        "Goleiro que sai do gol": ("interceptions clearances tackles_completed", "Corta, intercepta e desarma fora da linha mais que os outros goleiros."),
        "Goleiro que segura a bola": ("saves_held -saves_parried", "Nas defesas, segura mais e rebate menos.")},
 "CB": {"Zagueiro construtor": ("passes_completed progressive_passes", "Participa da saída de bola: muitos passes, e para a frente."),
        "Zagueiro de combate": ("tackles_attempted interceptions pressures_attempted", "Sai para o bote: desarma, intercepta e pressiona."),
        "Zagueiro de área": ("clearances headers_won blocks", "Protege a área: corta, ganha pelo alto e bloqueia.")},
 "FB": {"Lateral que cruza": ("open_play_crosses_attempted expected_assists", "Vai ao fundo e cruza muito."),
        "Lateral condutor": ("dribbles high_intensity_sprints", "Leva a bola: dribla e arranca."),
        "Lateral construtor": ("passes_completed progressive_passes", "Ajuda a armar por dentro, com muitos passes."),
        "Lateral marcador": ("tackles_attempted interceptions clearances blocks", "Fica mais atrás: desarma, intercepta e corta.")},
 "CDM": {"Volante marcador": ("tackles_attempted interceptions pressures_attempted", "Caça a bola: desarma, intercepta e pressiona."),
         "Volante construtor": ("passes_completed progressive_passes", "Dita a saída de bola, com muitos passes."),
         "Volante de proteção": ("clearances headers_won blocks", "Protege a zaga: corta, ganha pelo alto e bloqueia."),
         "Volante que ataca": ("shots open_play_key_passes dribbles", "Sobe para o ataque: chuta, dá passe decisivo e dribla.")},
 "CM": {"Meia armador": ("open_play_key_passes expected_assists", "Cria chances para os outros."),
        "Meia organizador": ("passes_completed progressive_passes", "Faz o time girar, com muitos passes."),
        "Meia condutor": ("dribbles high_intensity_sprints", "Leva a bola: dribla e arranca."),
        "Meia que chega na área": ("shots non_penalty_expected_goals", "Aparece para finalizar."),
        "Meia marcador": ("tackles_attempted interceptions pressures_attempted", "Trabalha sem a bola: desarma, intercepta e pressiona.")},
 "IF": {"Ponta que cruza": ("open_play_crosses_attempted", "Busca a linha de fundo e cruza muito."),
        "Ponta que finaliza": ("shots non_penalty_expected_goals", "Corta para dentro e procura o gol."),
        "Ponta driblador": ("dribbles high_intensity_sprints", "Parte para cima: dribla e arranca."),
        "Ponta armador": ("passes_completed progressive_passes open_play_key_passes", "Joga mais com o passe do que com o drible.")},
 "ST": {"Finalizador": ("shots non_penalty_expected_goals", "Vive de chutar e estar em boa posição."),
        "Pivô": ("aerial_challenges_attempted headers_won", "Referência pelo alto: disputa e ganha muitas bolas aéreas."),
        "Atacante móvel": ("dribbles high_intensity_sprints", "Sai da área: dribla e arranca."),
        "Atacante que arma": ("open_play_key_passes passes_completed progressive_passes", "Recua para tocar e servir os outros."),
        "Atacante que pressiona": ("pressures_attempted tackles_attempted interceptions", "Marca a saída de bola do rival.")}}

def tracos(r, g):
    """Quanto o jogador faz de cada coisa por 90 minutos. Estatística que o save não traz conta como zero para todos."""
    return {k: (getattr(r, k.lstrip("-"), None) or 0) * (-90 if k[0] == "-" else 90) / r.minutes for a, _ in ESTILOS[g].values() for k in a.split()}

def perfil(r, g, medias, quais):
    """Pontos de cada estilo, descontada a média do próprio jogador: mostra o que ele mais faz, e não se é bom."""
    t = tracos(r, g); z = {k: max(-3, min(3, (t[k] - m) / (d or 1))) for k, (m, d) in medias.items()}
    e = {n: statistics.mean(z[k] for k in ESTILOS[g][n][0].split()) for n in quais}; m = statistics.mean(e.values())
    return {n: v - m for n, v in e.items()}

def referencia(linhas, g):
    md = lambda v: [statistics.mean(v), statistics.pstdev(v)]; T = [tracos(r, g) for r in linhas]
    medias = {k: md([t[k] for t in T]) for k in T[0]}
    quais = [n for n, (a, _) in ESTILOS[g].items() if all(medias[k][1] > 1e-9 for k in a.split())]     # sem a estatística no save, o estilo fica de fora
    if len(quais) < 2: return None
    Q = [perfil(r, g, medias, quais) for r in linhas]
    return dict(medias=medias, estilos={n: md([q[n] for q in Q]) for n in quais})

def referencias(por_posicao, antes=None, cedo=False):
    """No começo da temporada vale a referência da passada."""
    antes = {g: x for g, x in (antes or {}).items() if g in ESTILOS and set(x["estilos"]) <= set(ESTILOS[g])}
    if cedo and antes: return antes
    novas = {g: referencia(l, g) for g, l in por_posicao.items() if len(l) >= MINIMO_JOGADORES}
    return antes | {g: x for g, x in novas.items() if x}

def estilos_de(r, funcoes, refs, tem_dist=True):
    """{posição: estilo} ou None quando não há minutos ou estatísticas para dizer."""
    if not r or (r.minutes or 0) < MINUTOS_ESTILO or not r.possession_won or (tem_dist and not r.distance_km): return None
    es = {}
    for g in funcoes:
        if g not in refs: continue
        e = refs[g]["estilos"]; q = perfil(r, g, refs[g]["medias"], e)
        n, v = max(((n, (q[n] - m) / (d or 1)) for n, (m, d) in e.items()), key=lambda x: x[1])
        es[g] = n if v >= ESTILO_CLARO else "Equilibrado"
    return es or None

def explicacoes(): return {g: {n: d for n, (_, d) in e.items()} for g, e in ESTILOS.items()}
