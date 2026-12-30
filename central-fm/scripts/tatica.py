"""Minha tática: lê as táticas do time principal no save e dá a cada jogador uma nota de encaixe por vaga.
Ideia, pesos e nomes dos papéis: versão do Felipe para esta central, adaptada.
A nota usa só estatísticas de jogo. Os pesos de cada papel são uma escolha da central (não vêm do jogo) e podem ser mudados aqui."""
import bisect
from collections import defaultdict
import nucleo as N
from estilos import ESTILOS

# Papéis que o fmsave ainda não sabe nomear: "posição:com ou sem a bola:código" -> nome em COM ou SEM, mais abaixo.
# O código de uma vaga sem nome aparece na mensagem de "central.py gerar".
PAPEIS = {"MC:com:0x820000": "Advanced Playmaker", "MC:com:0x400000": "Wide Central Midfielder", "AMR:com:0x400080": "Winger",
          "DM:sem:0x240000": "Screening Defensive Midfielder", "DL:sem:0x400400": "Pressing Full-Back",
          # conferidos na tela do FM 26
          "AML:com:0x800000": "Wide Forward", "MC:com:0x400020": "Central Midfielder", "STC:com:0x840000": "Target Forward", "STC:com:0x800400": "Deep-Lying Forward"}
# Vaga cujo papel a pessoa confirmou na tela, mas que ainda vem sem nome: "AMC:com" -> nome em COM. Quando o código aparecer, prefira PAPEIS.
SUPOSTOS = {}
MAX_TATICAS = 4

p90, pct = N.por90, N.pct
def erros(r): return (r.mistakes_leading_to_goal or 0) * 90 / r.minutes if r.minutes else None
# chave: (nome na tela, como calcular, é porcentagem, menor é melhor)
E = {
 "defpct": ("Defesas %", pct("save_percent"), 1, 0), "defesp": ("Gols evitados por chute no alvo", N.defesa_acima, 0, 0), "evit": ("Gols evitados", p90("expected_goals_prevented"), 0, 0),
 "erro": ("Erros que viram gol", erros, 0, 1), "passe": ("Passes certos %", pct("pass_completion_percent"), 1, 0), "passes": ("Passes certos", p90("passes_completed"), 0, 0),
 "prog": ("Passes progressivos", p90("progressive_passes"), 0, 0), "decis": ("Passes decisivos (bola rolando)", p90("open_play_key_passes"), 0, 0),
 "chance": ("Chances claras criadas", p90("clear_cut_chances_created"), 0, 0), "xa": ("Assistências esperadas (xA)", p90("expected_assists"), 0, 0),
 "cruz": ("Cruzamentos certos", p90("open_play_crosses_completed"), 0, 0), "cruzpct": ("Cruzamentos certos %", pct("cross_completion_percent"), 1, 0),
 "drib": ("Dribles", p90("dribbles"), 0, 0), "arr": ("Arrancadas", p90("high_intensity_sprints"), 0, 0), "perde": ("Bolas perdidas", p90("possession_lost"), 0, 1),
 "gol": ("Gols", p90("goals"), 0, 0), "xg": ("Gols esperados sem pênalti", p90("non_penalty_expected_goals"), 0, 0), "alvo": ("Chutes no alvo %", pct("shots_on_target_percent"), 1, 0),
 "conv": ("Conversão %", pct("conversion_percent"), 1, 0), "chute": ("Finalizações", p90("shots"), 0, 0),
 "des": ("Desarmes", p90("tackles_completed"), 0, 0), "despct": ("Desarmes certos %", pct("tackle_completion_percent"), 1, 0), "desdec": ("Desarmes decisivos", p90("key_tackles"), 0, 0),
 "int": ("Interceptações", p90("interceptions"), 0, 0), "bloq": ("Bloqueios", p90("blocks"), 0, 0), "rec": ("Bolas recuperadas", p90("possession_won"), 0, 0),
 "pres": ("Pressões certas", p90("pressures_completed"), 0, 0), "cabpct": ("Cabeceios ganhos %", pct("headers_won_percent"), 1, 0), "cab": ("Cabeceios ganhos", p90("headers_won"), 0, 0),
 "corte": ("Cortes", p90("clearances"), 0, 0)}

GOLEIRO = dict(evit=4, defesp=3, defpct=2, erro=1)
LAT_DEF = dict(despct=2, des=1, int=2, rec=1.5, bloq=1, cabpct=.5)
ZAG_DEF = dict(int=2, des=1, despct=1.5, bloq=1, corte=1, cabpct=2, cab=1, rec=1)
VOL_DEF = dict(int=2, des=1.5, despct=1.5, rec=2, bloq=.5, cabpct=.5)
MEIO_DEF = dict(rec=2, int=1.5, des=1, despct=1)
PONTA_DEF = dict(rec=1.5, pres=1.5, des=1, arr=.5)
PONTA = dict(drib=2, xa=1.5, decis=1, cruz=1, xg=1, gol=1)
MEIO = dict(passe=2, prog=2, decis=1.5, xa=1, chance=1, arr=.5)
ARMADOR = dict(decis=2.5, prog=2, xa=2, chance=1.5, passe=1.5, passes=1)
ATAQUE = dict(xg=3, gol=2, conv=1.5, chute=1, alvo=1, cabpct=1, xa=.5, decis=.5, passe=.5)
# papel no save: (nome na tela, pesos). Com a bola:
COM = {
 "Goalkeeper": ("Goleiro", dict(passe=1, erro=1)), "Ball-Playing Goalkeeper": ("Goleiro construtor", dict(passe=2, prog=1.5, erro=1)),
 "Full-Back": ("Lateral", dict(passe=2, prog=1.5, cruz=1, xa=1, perde=1)), "Wing-Back": ("Ala", dict(arr=2, cruz=2, xa=2, drib=1.5, prog=1.5, decis=1, passe=1)),
 "Centre-Back": ("Zagueiro", dict(passe=2, prog=1, perde=1)), "Ball-Playing Centre-Back": ("Zagueiro construtor", dict(prog=3, passe=2, passes=1)),
 "Advanced Centre-Back": ("Zagueiro que avança", dict(prog=2, passe=1.5, drib=1)), "No-Nonsense Centre-Back": ("Zagueiro que afasta", dict(corte=2, perde=1)),
 "Deep-Lying Playmaker": ("Armador recuado", dict(prog=3, passe=2.5, passes=2, decis=1.5, perde=1)), "Box-to-Box Midfielder": ("Meio-campista de área a área", dict(arr=2, prog=1.5, passe=1, xg=1, decis=1)),
 "Defensive Midfielder": ("Volante", dict(passe=2, prog=1.5, perde=1)), "Advanced Playmaker": ("Armador avançado", ARMADOR),
 "Inverted Winger": ("Ponta invertido", dict(drib=2.5, decis=1.5, xa=1.5, xg=1, passe=1)), "Inside Forward": ("Atacante interior", dict(xg=3, drib=2, gol=1.5, conv=1, alvo=1, decis=1)),
 "Winger": ("Ponta aberto", dict(drib=2.5, cruz=2, xa=2, arr=1.5, decis=1)), "Central Midfielder": ("Meio-campista", MEIO), "Wide Midfielder": ("Meia aberto", PONTA),
 "Wide Forward": ("Atacante aberto", dict(xg=3, gol=2, arr=1.5, drib=1, conv=1, alvo=.5)), "Target Forward": ("Centroavante de referência", dict(cabpct=2.5, cab=2, xg=2, gol=2, xa=.5, passe=.5)),
 "Wide Central Midfielder": ("Meio-campista aberto", dict(passe=2, prog=2, arr=1.5, decis=1, xa=1, cruz=.5)),
 "Deep-Lying Forward": ("Centroavante recuado", dict(passe=2, decis=2, xa=1.5, xg=1.5, gol=1.5, passes=1)), "Second Striker": ("Segundo atacante", dict(xg=3, gol=2.5, conv=1, chute=1, arr=1, drib=1, decis=.5)),
 "Centre Forward": ("Centroavante", ATAQUE), "Poacher": ("Homem de área", dict(xg=3, gol=3, conv=2, alvo=1)), "Channel Forward": ("Atacante de espaço", dict(xg=2, arr=2, drib=1.5, gol=1.5, conv=1))}
# sem a bola:
SEM = {
 "Goalkeeper": ("Goleiro", GOLEIRO), "Sweeper Keeper": ("Goleiro líbero", GOLEIRO), "Full-Back": ("Lateral", LAT_DEF), "Pressing Full-Back": ("Lateral que pressiona", LAT_DEF | dict(pres=2)),
 "Centre-Back": ("Zagueiro", ZAG_DEF), "Stopping Centre-Back": ("Zagueiro que dá o bote", dict(cabpct=2.5, des=2, desdec=1.5, despct=1.5, cab=1.5, rec=1.5)),
 "Covering Centre-Back": ("Zagueiro de cobertura", dict(int=3, bloq=1.5, corte=1.5, despct=1.5, cabpct=1)),
 "Defensive Midfielder": ("Volante", VOL_DEF), "Screening Defensive Midfielder": ("Volante de proteção", dict(int=3, rec=1.5, bloq=1.5, des=1, despct=1)), "Pressing Defensive Midfielder": ("Volante que pressiona", VOL_DEF | dict(pres=3)), "Central Midfielder": ("Meio-campista", MEIO_DEF),
 "Pressing Central Midfielder": ("Meio-campista que pressiona", dict(pres=3, rec=2, des=1, arr=1)), "Wide Midfielder": ("Meia aberto", PONTA_DEF), "Winger": ("Ponta", dict(pres=1, rec=1)),
 "Tracking Winger": ("Ponta que volta", PONTA_DEF), "Attacking Midfielder": ("Meia ofensivo", dict(pres=1, rec=1)), "Tracking Attacking Midfielder": ("Meia ofensivo que volta", dict(pres=2, rec=1.5)),
 "Centre Forward": ("Centroavante", dict(pres=1))}
# por posição do jogo: (código, grupo, posições aceitas, x, y, nome, pesos quando o papel não tem nome, com e sem a bola)
P = {
 0: ("GK", "GK", {"GK"}, 50, 92, "Goleiro", COM["Goalkeeper"][1], GOLEIRO), 2: ("DR", "FB", {"DR", "WBR"}, 85, 74, "Lateral direito", COM["Full-Back"][1], LAT_DEF),
 3: ("DL", "FB", {"DL", "WBL"}, 15, 74, "Lateral esquerdo", COM["Full-Back"][1], LAT_DEF), 4: ("DC", "CB", {"DC"}, 50, 79, "Zagueiro", COM["Centre-Back"][1], ZAG_DEF),
 7: ("DM", "CDM", {"DM"}, 50, 60, "Volante", COM["Defensive Midfielder"][1], VOL_DEF), 8: ("MR", "IF", {"MR", "AMR"}, 85, 44, "Meia direita", PONTA, PONTA_DEF),
 9: ("ML", "IF", {"ML", "AML"}, 15, 44, "Meia esquerda", PONTA, PONTA_DEF), 10: ("MC", "CM", {"MC"}, 50, 43, "Meio-campista", MEIO, MEIO_DEF),
 11: ("AMR", "IF", {"AMR", "MR"}, 83, 25, "Ponta direita", PONTA, PONTA_DEF), 12: ("AML", "IF", {"AML", "ML"}, 17, 25, "Ponta esquerda", PONTA, PONTA_DEF),
 13: ("AMC", "CM", {"AMC"}, 50, 28, "Meia ofensivo", ARMADOR, SEM["Attacking Midfielder"][1]), 14: ("STC", "ST", {"STC"}, 50, 11, "Centroavante", ATAQUE, SEM["Centre Forward"][1])}
PARTE_COM = {"GK": .15, "FB": .55, "CB": .35, "CDM": .5, "CM": .6, "IF": .8, "ST": .9}     # quanto pesa o papel com a bola
MENTAL = {1: "muito defensiva", 2: "defensiva", 3: "cautelosa", 4: "equilibrada", 5: "positiva", 6: "ofensiva", 7: "muito ofensiva"}
DIREITA, ESQUERDA = 0x200000, 0x100000
IMPROVISO = .95      # posição que não é a natural
# papel com a bola -> (o pé que ele pede é o do lado em que joga?, desconto máximo no encaixe). Quem não está aqui não depende do lado.
PES = {"Lateral": (1, .15), "Ala": (1, .15), "Ponta aberto": (1, .20), "Atacante interior": (0, .20), "Ponta invertido": (0, .20), "Atacante aberto": (0, .10), "Zagueiro": (1, .10), "Zagueiro construtor": (1, .10), "Zagueiro que avança": (1, .10)}
PE_BOM, PE_RUIM = 15, 5   # de 15 para cima não desconta nada; de 5 para baixo desconta tudo; no meio, proporcional
def pe_pedido(papel, x):
    """(pé que a função pede neste lado, "D" ou "E", e o desconto máximo). No centro do campo não importa."""
    if papel not in PES or x == 50: return None, 0
    mesmo, peso = PES[papel]; return ("D" if (x > 50) == bool(mesmo) else "E"), peso
def desconto_pe(p, pe, peso):
    """1 sem desconto; cai até 1 - peso quando o pé pedido é ruim."""
    return 1 - peso * min(1, max(0, (PE_BOM - ((p.right_foot if pe == "D" else p.left_foot) or PE_BOM)) / (PE_BOM - PE_RUIM))) if pe else 1

# estilos da central que servem a cada papel. Papel sem nome ou fora daqui: a central não opina
ESTILO_COM = {"Goleiro construtor": ["Goleiro que joga com os pés"], "Lateral": ["Lateral construtor", "Lateral que cruza"], "Ala": ["Lateral que cruza", "Lateral condutor"], "Zagueiro construtor": ["Zagueiro construtor"], "Zagueiro que avança": ["Zagueiro construtor"],
 "Zagueiro que afasta": ["Zagueiro de área"], "Armador recuado": ["Volante construtor"], "Volante": ["Volante construtor"], "Meio-campista de área a área": ["Volante que ataca", "Meia que chega na área", "Meia condutor"],
 "Armador avançado": ["Meia armador", "Meia organizador", "Ponta armador"], "Ponta invertido": ["Ponta que finaliza", "Ponta driblador", "Ponta armador"], "Atacante interior": ["Ponta que finaliza", "Ponta driblador"], "Ponta aberto": ["Ponta que cruza", "Ponta driblador"],
 "Meio-campista": ["Meia organizador", "Meia armador"], "Meio-campista aberto": ["Meia organizador", "Meia armador", "Meia condutor"], "Meia aberto": ["Ponta que cruza", "Ponta armador"], "Atacante aberto": ["Ponta que finaliza"], "Centroavante recuado": ["Atacante que arma"], "Segundo atacante": ["Meia que chega na área"], "Centroavante de referência": ["Pivô"], "Centroavante": ["Finalizador", "Atacante que arma"], "Homem de área": ["Finalizador"], "Atacante de espaço": ["Atacante móvel", "Finalizador"]}
ESTILO_SEM = {"Goleiro": ["Goleiro que segura a bola"], "Goleiro líbero": ["Goleiro que sai do gol"], "Lateral": ["Lateral marcador"], "Lateral que pressiona": ["Lateral marcador"], "Zagueiro": ["Zagueiro de área", "Zagueiro de combate"], "Zagueiro que dá o bote": ["Zagueiro de combate"],
 "Zagueiro de cobertura": ["Zagueiro de área"], "Volante": ["Volante marcador", "Volante de proteção"], "Volante de proteção": ["Volante de proteção"], "Volante que pressiona": ["Volante marcador"], "Meio-campista": ["Meia marcador"], "Meio-campista que pressiona": ["Meia marcador"],
 "Meia ofensivo que volta": ["Meia marcador"], "Centroavante": ["Atacante que pressiona"]}

def pos_de(lista): return lista[0].raw if len(lista) == 1 and lista[0].raw in P else None
def codigo(us): return hex(us[-1].second_bits_high) if us else "0x0"

def juntar(com, sem, parte, posse):
    """Média ponderada dos dois papéis; o estilo de posse soma um pouco de passe certo e bola não perdida."""
    w = defaultdict(float)
    for d, k in ((com, parte), (sem, 1 - parte)):
        t = sum(d.values())
        for m, v in d.items(): w[m] += k * v / t
    if posse: w["passe"] += .08; w["perde"] += .06
    return sorted(w.items(), key=lambda x: -x[1])

def ler(taticas, selecao):
    """As táticas do time principal. O save não diz qual está em uso: a tela começa pela primeira e deixa trocar."""
    titular = {s.slot: (s.player_uid, s.player_name) for s in selecao if s.team_slot == 0 and not s.substitute}; out = []
    for t in [t for t in taticas if t.team_slot == 0][:MAX_TATICAS]:
        posse = "posse" in f"{t.style_name} {t.name}".lower() or "possession" in t.style_name.lower(); vagas = []; por = {s.number: s for s in t.slots}
        for s in t.slots:
            # sem a bola, o jogador desta vaga pode defender em outra: o índice diz em qual
            d = por.get(s.unknown.get("out_of_possession_position_index"), s)
            k, f = pos_de(s.in_possession_positions), pos_de(d.out_of_possession_positions)
            k = f if k is None else k; f = k if f is None else f
            if k is None: continue
            cod, g, aceitas, x, y, nome, pc, _ = P[k]; m = s.in_possession_mask; flag = DIREITA if m & DIREITA else ESQUERDA if m & ESQUERDA else 0
            if x == 50 and flag: x = 67 if flag == DIREITA else 33; nome += " pela direita" if flag == DIREITA else " pela esquerda"
            kc, kf = f"{cod}:com:{codigo(s.in_possession_settings)}", f"{P[f][0]}:sem:{codigo(d.out_of_possession_settings)}"
            sup = None if s.in_possession_role or kc in PAPEIS or not s.in_possession_settings else SUPOSTOS.get(f"{cod}:com"); rc, rs = s.in_possession_role or PAPEIS.get(kc) or sup, d.out_of_possession_role or PAPEIS.get(kf); com, sem = COM.get(rc), SEM.get(rs)
            pe, dpe = pe_pedido(com[0] if com else {"FB": "Lateral", "CB": "Zagueiro"}.get(g), x)
            tit = titular.get(s.number, (None, None)); est = [[n for n in d.get(r and r[0], ()) if n in ESTILOS[g]] for d, r in ((ESTILO_COM, com), (ESTILO_SEM, sem))] if g in ESTILOS else [[], []]
            vagas.append(dict(n=s.number, g=g, cod=cod, aceitas=aceitas, x=x, y=y, nome=nome, com=com and com[0], sem=sem and sem[0], defende=P[f][5] if f != k else None, dcod=P[f][0], falta=[c for c, v in ((kc, com), (kf, sem)) if not v],
                              pe=pe, dpe=dpe, suposto=kc if sup else None, tit=tit[0], titn=tit[1], est=est, w=juntar(com[1] if com else pc, sem[1] if sem else P[f][7], PARTE_COM[g], posse)))
        if vagas: out.append(dict(nome=t.name, mental=MENTAL.get(t.mentality.raw), vagas=vagas, bruto=[t.unknown.get(f"team_instruction_{i:02d}") for i in range(19)]))
    if not out: raise ValueError("nenhuma tática do time principal no save")
    return out

def avaliador(taticas, amostra):
    """amostra: {posição: linhas que servem de comparação}. Devolve (estatísticas por posição, f(linha, jogador, peso da liga) -> campos do jogador)."""
    usa = defaultdict(dict)
    for t in taticas:
        for v in t["vagas"]: usa[v["g"]].update({m: 0 for m, _ in v["w"]})
    col = {g: {m: sorted(x for r in amostra.get(g, ()) if (x := E[m][1](r)) is not None) for m in ms} for g, ms in usa.items()}
    def perc(c, m, x):
        if x is None: return None if E[m][2] else 0 if not E[m][3] else 50   # sem tentativas não há porcentagem; contagem vazia vale zero
        if not c: return None
        q = round(100 * (bisect.bisect_left(c, x) + bisect.bisect_right(c, x)) / 2 / len(c)); return 100 - q if E[m][3] else q
    def f(r, p, peso):
        nat, sabe = set(p.natural_positions or ()), set(p.accomplished_positions or ()); notas, tm = {}, {}
        for i, t in enumerate(taticas):
            for v in t["vagas"]:
                g = v["g"]
                if not v["aceitas"] & (nat | sabe): continue
                if g not in tm: vals = [E[m][1](r) for m in usa[g]]; tm[g] = [[None if x is None else round(x, 3) for x in vals], [perc(col[g][m], m, x) for m, x in zip(usa[g], vals)]]
                pc = dict(zip(usa[g], tm[g][1])); total = sum(w for m, w in v["w"] if pc[m] is not None)
                if not total or not any(col[g].values()): continue
                k = peso * (1 if v["aceitas"] & nat else IMPROVISO)
                k *= desconto_pe(p, v["pe"], v["dpe"])
                notas.setdefault(i, {})[v["n"]] = round(min(100, k * sum(w * pc[m] for m, w in v["w"] if pc[m] is not None) / total), 1)
        return dict(t=notas, tm=tm) if notas else {}
    return {g: list(ms) for g, ms in usa.items()}, f

def resumo(taticas, usa, jogadores, base, minimo):
    """Compara o elenco com a liga base em cada vaga e ordena onde reforçar primeiro."""
    for i, t in enumerate(taticas):
        onze = {v["tit"] for v in t["vagas"]}; nota = lambda x, n: x.get("t", {}).get(i, {}).get(n)
        for v in t["vagas"]:
            n = v["n"]; ref = sorted(nota(x, n) for x in jogadores if not x.get("meu") and x["liga"] == base and x["min"] >= minimo and nota(x, n) is not None)
            meus = sorted((x for x in jogadores if x.get("meu") and nota(x, n) is not None), key=lambda x: -nota(x, n))
            v["rank"] = {x["u"]: round(100 * bisect.bisect_left(ref, nota(x, n)) / len(ref)) for x in meus} if len(ref) >= 5 else {}
            v["forca"] = v["rank"].get(v["tit"])
            banco = next((x for x in meus if x["u"] not in onze and x["min"] >= minimo), None); rb = v["rank"].get(banco["u"]) if banco else None
            v["banco"] = [banco["n"], rb] if rb is not None and (v["forca"] is None or rb > v["forca"]) else None   # reserva que encaixa melhor que o titular
            v["mets"] = [[usa[v["g"]].index(m), round(w, 3)] for m, w in v.pop("w")]; del v["aceitas"]
        t["ordem"] = [v["n"] for v in sorted(t["vagas"], key=lambda v: v["forca"] if v["forca"] is not None else 101)]
    return dict(lista=taticas, base=base, mets={g: [[E[m][0], E[m][2]] for m in ms] for g, ms in usa.items()})
