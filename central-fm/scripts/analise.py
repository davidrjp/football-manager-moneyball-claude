"""Painel de análise da tática: cruza instruções, formação, funções e características do elenco.
Única parte da central que usa atributos do jogo (só os visíveis, só para comparar com a liga). Nenhuma nota da central depende daqui.
As instruções de equipe não têm nome no save: alguém precisa lê-las na tela do jogo e anotar em central/instrucoes.json,
com os bytes do save daquele dia (o formato está no SKILL.md). Sem esse arquivo, a análise olha só formação, funções e jogadores. Se os bytes mudarem, a tela avisa que a leitura ficou velha. Os pesos e limites são uma escolha da central, não vêm do jogo."""
import bisect
from tatica import pe_pedido, desconto_pe

ATR = dict(crossing="cruzamento", dribbling="finta", finishing="finalização", first_touch="primeiro toque", heading="cabeceio", long_shots="chute de longe", marking="marcação", passing="passe",
 tackling="desarme", technique="técnica", aggression="agressividade", anticipation="antecipação", bravery="bravura", composure="compostura", concentration="concentração", decisions="decisões",
 off_the_ball="movimento sem bola", positioning="posicionamento", teamwork="trabalho de equipe", vision="visão de jogo", work_rate="índice de trabalho", acceleration="aceleração", agility="agilidade",
 jumping_reach="impulsão", pace="velocidade", stamina="resistência", strength="força", command_of_area="comando da área", handling="agarrar", kicking="pontapé", one_on_ones="um contra um", reflexes="reflexos", rushing_out="saída da baliza", throwing="lançamento com a mão", aerial_reach="alcance aéreo")
def w(s): return {k: float(v) for k, v in (x.split(":") if ":" in x else (x, 1) for x in s.split())}
# papel da central -> (nome no jogo, atributos que pedem mais). Com a bola:
COM = {
 "Goleiro": ("Guarda-Redes", w("passing first_touch composure kicking")), "Goleiro construtor": ("Guarda-Redes Construtor", w("passing:2 first_touch:2 composure:2 vision kicking throwing decisions")),
 "Lateral": ("Defesa Lateral", w("passing:2 first_touch technique crossing decisions teamwork")), "Ala": ("Ala", w("crossing:2 acceleration:2 pace:1.5 stamina:2 dribbling technique work_rate off_the_ball")),
 "Zagueiro": ("Defesa Central", w("passing:2 first_touch:1.5 composure:2 decisions")), "Zagueiro construtor": ("Central Construtor", w("passing:3 first_touch:1.5 composure:2 vision:1.5 technique decisions")),
 "Meio-campista": ("Médio Centro", w("passing:2 first_touch:2 decisions:1.5 technique teamwork composure vision")), "Armador avançado": ("Construtor de Jogo Avançado", w("passing:3 vision:2.5 first_touch:2 technique:2 decisions:1.5 composure teamwork")),
 "Volante": ("Médio Defensivo", w("passing:2 first_touch:1.5 decisions:1.5 composure teamwork")), "Armador recuado": ("Construtor de Jogo Recuado", w("passing:3 vision:2 first_touch:2 technique decisions composure:1.5")),
 "Atacante interior": ("Avançado Interior", w("dribbling:2 finishing:2 off_the_ball:2 technique first_touch acceleration:1.5 composure")), "Ponta invertido": ("Extremo Invertido", w("dribbling:2 passing vision technique:1.5 acceleration:1.5 first_touch off_the_ball")),
 "Ponta aberto": ("Extremo", w("crossing:2 dribbling:2 technique acceleration:2 pace:1.5")), "Atacante aberto": ("Avançado Aberto", w("finishing:2.5 off_the_ball:2.5 acceleration:1.5 pace:1.5 first_touch composure heading")),
 "Centroavante": ("Avançado", w("finishing:2.5 off_the_ball:2 first_touch:1.5 composure:1.5 technique acceleration heading")), "Centroavante de referência": ("Avançado de Referência", w("heading:2.5 strength:2.5 jumping_reach:2 first_touch teamwork finishing bravery")),
 "Homem de área": ("Avançado de Área", w("finishing:3 off_the_ball:2.5 anticipation:2 composure:1.5 first_touch acceleration")), "Atacante de espaço": ("Avançado Ataca-Espaços", w("off_the_ball:2.5 acceleration:2 pace:2 finishing:1.5 work_rate stamina dribbling")),
 "Centroavante recuado": ("Avançado Recuado", w("first_touch:2.5 passing:2 technique:1.5 teamwork:1.5 composure:1.5 decisions off_the_ball strength")),
 "Meia ofensivo": ("Médio Ofensivo", w("off_the_ball:2 first_touch:2 technique:1.5 finishing dribbling anticipation decisions long_shots passing")), "Segundo atacante": ("Segundo Avançado", w("off_the_ball:2.5 finishing:2.5 acceleration:1.5 anticipation:1.5 dribbling first_touch composure"))}
SEM = {
 "Goleiro": ("Guarda-Redes", w("reflexes:2 handling one_on_ones command_of_area aerial_reach positioning concentration")), "Goleiro líbero": ("Guarda-Redes Líbero", w("rushing_out:2.5 one_on_ones:2 anticipation:1.5 acceleration decisions reflexes composure")),
 "Lateral": ("Defesa Lateral", w("marking:1.5 tackling:2 positioning:1.5 concentration anticipation acceleration pace stamina")), "Zagueiro": ("Defesa Central", w("marking:2 tackling:1.5 heading:1.5 positioning:2 jumping_reach:1.5 strength anticipation concentration pace")),
 "Volante": ("Médio Defensivo", w("positioning:2 tackling:2 anticipation:1.5 concentration:1.5 marking work_rate decisions stamina strength")), "Volante de proteção": ("Médio de Protecção", w("positioning:2.5 anticipation:2 concentration:2 marking tackling decisions")),
 "Meio-campista": ("Médio Centro", w("work_rate:1.5 stamina:1.5 positioning tackling teamwork:1.5 anticipation")), "Meio-campista que pressiona": ("Médio Trabalhador", w("work_rate:2.5 stamina:2.5 aggression:1.5 tackling teamwork acceleration anticipation bravery")),
 "Meia aberto": ("Médio Ala", w("work_rate:2 stamina:2 teamwork:1.5 positioning tackling pace")), "Ponta que volta": ("Médio Ala", w("work_rate:2 stamina:2 teamwork:1.5 positioning tackling pace")),
 "Centroavante": ("Avançado", w("work_rate:1.5 stamina teamwork anticipation aggression"))}
OPCOES = {"AMC": ["Meia ofensivo", "Armador avançado", "Segundo atacante"], "AMR": ["Ponta aberto", "Atacante interior", "Atacante aberto"], "AML": ["Ponta aberto", "Atacante interior", "Atacante aberto"],
 "STC": ["Centroavante", "Centroavante de referência", "Homem de área", "Atacante de espaço", "Centroavante recuado"], "DC": ["Zagueiro", "Zagueiro construtor"], "DR": ["Lateral", "Ala"], "DL": ["Lateral", "Ala"], "MC": ["Meio-campista", "Armador avançado"]}
GRUPO = {"GK": "GK", "DC": "DC", "DR": "FB", "DL": "FB", "DM": "MC", "MC": "MC", "MR": "IF", "ML": "IF", "AMR": "IF", "AML": "IF", "AMC": "AMC", "STC": "ST"}
NATURAIS = dict(GK={"GK"}, DC={"DC"}, FB={"DR", "DL", "WBR", "WBL"}, MC={"DM", "MC"}, IF={"MR", "ML", "AMR", "AML"}, AMC={"AMC"}, ST={"STC"})
ACEITA = dict(DR={"DR", "WBR"}, DL={"DL", "WBL"}, AMR={"AMR", "MR"}, MR={"AMR", "MR"}, AML={"AML", "ML"}, ML={"AML", "ML"})
PARTE_COM = dict(GK=.4, DC=.4, FB=.5, MC=.55, IF=.75, AMC=.7, ST=.85)
NOMEG = dict(GK="goleiros", DC="zagueiros", FB="laterais", MC="volantes e meio-campistas", IF="pontas", AMC="meias ofensivos", ST="centroavantes")

T_, M_ = "passing:3 first_touch:2 technique:1.5 composure:1.5 decisions:1.5", "passing:3 first_touch:2 technique:1.5 vision:1.5 decisions:1.5 composure teamwork"
JOGO = {   # jeito de jogar -> (explicação, o que pede de cada grupo)
 "Passe curto e controle": ("Segurar a bola com calma: passe, primeiro toque, técnica, decisões e compostura.", dict(GK=w("passing:2 first_touch:2 composure:2"), DC=w(T_), FB=w(T_), MC=w(M_), IF=w(M_), AMC=w(M_), ST=w("first_touch:2.5 passing:2 technique:1.5 teamwork composure decisions"))),
 "Passe curto e rápido": ("Toque curto em velocidade: o mesmo passe, mais aceleração, antecipação e movimento.", dict(GK=w("passing:2 first_touch:2 composure:2 decisions"), DC=w("passing:2.5 first_touch:2 composure decisions:1.5 anticipation acceleration"), FB=w("passing:2 first_touch:1.5 technique decisions acceleration:1.5 off_the_ball anticipation"),
    MC=w("passing:2.5 first_touch:2 technique:1.5 decisions:1.5 anticipation off_the_ball acceleration teamwork"), IF=w("passing:1.5 first_touch:1.5 technique:1.5 decisions off_the_ball:1.5 acceleration:2 anticipation"), AMC=w("passing:2 first_touch:2 technique:1.5 decisions off_the_ball:1.5 acceleration:1.5 anticipation"), ST=w("first_touch:2 passing:1.5 technique off_the_ball:1.5 acceleration:1.5 anticipation decisions"))),
 "Pressão alta": ("Roubar a bola no campo de ataque: resistência, índice de trabalho, agressividade e velocidade atrás.", dict(GK=w("rushing_out:2 one_on_ones acceleration anticipation"), DC=w("pace:2 acceleration:2 anticipation:1.5 positioning tackling concentration"), **{g: w("work_rate:2.5 stamina:2.5 aggression teamwork:1.5 acceleration anticipation bravery") for g in ("FB", "MC", "IF", "AMC", "ST")})),
 "Contra-ataque veloz": ("Atacar o espaço logo depois de roubar: velocidade, aceleração, finta e movimento.", dict(GK=w("throwing kicking passing decisions"), DC=w("passing vision composure"), FB=w("pace:2 acceleration:2 stamina passing crossing"), MC=w("passing:2 vision:2 decisions acceleration stamina"), **{g: w("pace:2 acceleration:2 off_the_ball:2 dribbling:1.5 finishing first_touch") for g in ("IF", "AMC", "ST")})),
 "Jogo pelos lados": ("Drible na ponta, cruzamento e gente na área.", dict(GK=w("throwing kicking passing"), DC=w("heading jumping_reach positioning passing"), FB=w("crossing:2.5 pace acceleration stamina:1.5 dribbling off_the_ball technique"), MC=w("passing:2 vision decisions off_the_ball stamina"), IF=w("crossing:2 dribbling:2.5 acceleration:1.5 pace technique flair"), AMC=w("off_the_ball:2 finishing:1.5 long_shots anticipation passing"), ST=w("heading:2 jumping_reach:2 off_the_ball:1.5 finishing:1.5 strength anticipation"))),
 "Defesa fechada": ("Esperar atrás e proteger a área: posicionamento, concentração, marcação e desarme.", dict(GK=w("reflexes:2 handling command_of_area aerial_reach positioning concentration"), ST=w("work_rate teamwork strength heading"), **{g: w("positioning:2 concentration:1.5 marking:1.5 tackling:1.5 work_rate teamwork strength bravery anticipation") for g in ("DC", "FB", "MC", "IF", "AMC")}))}
FRACO, MUITO_FRACO, TROCA = 40, 25, 12   # percentil que conta como fraco; ganho mínimo para sugerir outro jogador

def lista(l): return l[0] if len(l) == 1 else ", ".join(l[:-1]) + " e " + l[-1]
def leitura(guardadas, t):
    """Instruções lidas na tela para esta tática: (valores, data, ainda valem?). Primeiro pelos bytes do save, para aguentar uma troca de nome."""
    igual = next((g for g in guardadas if g["bruto"] == t["bruto"]), None)
    g = igual or next((g for g in guardadas if g["nome"] == t["nome"]), None)
    return (g["valores"], g["data"], bool(igual), g.get("numeros"), g.get("antes")) if g else ({}, None, False, None, None)

def analisar(t, meus, rivais, guardadas, fichas, jogou, querido=""):
    """meus: jogadores do time principal; rivais: os da mesma liga com jogo na temporada (só atributos); fichas: número -> linha dele na central; querido: o jeito de jogar que a pessoa escolheu em config.json, ou vazio. Devolve o painel de uma tática."""
    P = {p.uid: p for p in meus}; a = lambda p, k: getattr(p.attributes, k); ficha = lambda p: fichas.get(p.uid, {}); nome = lambda p: ficha(p).get("n") or p.name; mins = lambda p: jogou.get(p.uid, 0)
    ref = {g: [p for p in rivais if NATURAIS[g] & set(p.natural_positions)] for g in NATURAIS}; memo = {}
    def pct(p, pesos, g):
        """Em cada 100 jogadores da mesma posição na liga, quantos ele supera nestes atributos."""
        k = (g, tuple(pesos.items())); s = lambda q: sum(v * a(q, m) for m, v in pesos.items())
        if k not in memo: memo[k] = sorted(s(q) for q in ref[g])
        c = memo[k]; return round(100 * (bisect.bisect_left(c, s(p)) + bisect.bisect_right(c, s(p))) / 2 / len(c)) if c else 50
    media = lambda g, m: sum(a(q, m) for q in ref[g]) / max(1, len(ref[g]))
    def falta(p, pesos, g, n=2):   # atributos importantes em que mais fica abaixo da média da liga
        l = sorted(((v * (media(g, m) - a(p, m)), m) for m, v in pesos.items() if media(g, m) - a(p, m) >= 1.5), reverse=True)[:n]
        return [f"{ATR[m]} {a(p, m)} (média {media(g, m):.0f})" for _, m in l]
    V = t["vagas"]; X = {v["n"]: P.get(v["tit"]) for v in V}; tem = [v for v in V if X[v["n"]]]; onze = {v["tit"] for v in V}
    gc = {v["n"]: GRUPO[v["cod"]] for v in V}; gs = {v["n"]: GRUPO[v["dcod"]] for v in V}; com = lambda v: COM.get(v["com"]); sem = lambda v: SEM.get(v["sem"])
    serve = lambda p, v: bool(ACEITA.get(v["cod"], {v["cod"]}) & set((p.natural_positions or ()) + (p.accomplished_positions or ())))
    fator = lambda p, v, papel: desconto_pe(p, *pe_pedido(papel, v["x"])); forca_pe = lambda p, v, papel: {"D": p.right_foot, "E": p.left_foot}.get(pe_pedido(papel, v["x"])[0], 20)
    destro = lambda p: "canhoto" if p.left_foot > p.right_foot else "destro"
    def encaixe(p, v):
        g, d = gc[v["n"]], gs[v["n"]]; c, s = com(v) and pct(p, com(v)[1], g), sem(v) and pct(p, sem(v)[1], d)
        m = 0 if c is None else c * fator(p, v, v["com"])   # a barra mostra só os atributos; o conjunto também conta o pé
        return c, s, round(m) if s is None else s if c is None else round(PARTE_COM[g] * m + (1 - PARTE_COM[g]) * s)
    def melhor_onze(valor):   # cada jogador numa vaga só, somando o máximo
        est = {0: (0, ())}
        for p in meus:
            novo = dict(est)
            for m, (s, l) in est.items():
                for i, v in enumerate(V):
                    if not m >> i & 1 and serve(p, v) and (v["cod"] != "DC" or "DC" in p.natural_positions):
                        k, q = m | 1 << i, s + valor(p, v)
                        if q > novo.get(k, (-1,))[0]: novo[k] = (q, l + ((v["n"], p.uid),))
            est = novo
        return est.get((1 << len(V)) - 1)
    # 1. que jeito de jogar combina com o elenco
    estilos, onzes = [], {}
    for e, (expl, ped) in JOGO.items():
        val = lambda p, v: pct(p, ped[gc[v["n"]]], gc[v["n"]])
        b = melhor_onze(lambda p, v: val(p, v) * fator(p, v, v["com"]))   # escolhe contando o pé; o número mostrado é só dos atributos
        melhor = round(sum(val(P[u], next(v for v in V if v["n"] == n)) for n, u in b[1]) / len(V)) if b else None
        if b: onzes[e] = [dict(vaga=v["nome"], n=nome(P[u]), novo=u not in onze, muda=next((x["cod"] for x in V if x["tit"] == u), v["cod"]) != v["cod"]) for v in V for n, u in b[1] if n == v["n"]]
        estilos.append(dict(nome=e, expl=expl, atual=round(sum(val(X[v["n"]], v) for v in tem) / max(1, len(tem))), melhor=melhor, quer=e == querido))
    estilos.sort(key=lambda e: -e["atual"]); est = {e["nome"]: e for e in estilos}; foco = querido if querido in est else estilos[0]["nome"]
    # 2. cada jogador na função
    linhas, usados = [], set()
    for v in V:
        p = X[v["n"]]; l = dict(n=v["n"], forca=v.get("forca"), vaga=v["nome"], com=com(v)[0] if com(v) else None, sem=sem(v)[0] if sem(v) else None, tit=nome(p) if p else None)
        if p:
            c, s, tt = encaixe(p, v); l.update(c=c, s=s, t=tt, u=p.uid, natural=serve(p, v), fc=falta(p, com(v)[1], gc[v["n"]]) if com(v) else [], fs=falta(p, sem(v)[1], gs[v["n"]]) if sem(v) else [])
            op = sorted(((pct(p, COM[o][1], gc[v["n"]]) * fator(p, v, o), o) for o in OPCOES.get(v["cod"], []) if o != v["com"] and forca_pe(p, v, o) >= 12), reverse=True)
            if op and c is not None and op[0][0] >= c * fator(p, v, v["com"]) + 10: l["funcao"] = [COM[op[0][1]][0], pct(p, COM[op[0][1]][1], gc[v["n"]])]
            l["pe"] = [p.left_foot, p.right_foot]; l["trocado"] = forca_pe(p, v, v["com"]) < 12
        linhas.append(l)
    for l in sorted((l for l in linhas if l.get("t") is not None), key=lambda l: l["t"]):
        v = next(v for v in V if v["n"] == l["n"]); c = sorted(((encaixe(p, v)[2], p) for p in meus if p.uid not in onze | usados and serve(p, v)), key=lambda x: -x[0] - 8 * (v["dcod"] in x[1].natural_positions))   # empate: quem é da posição em que vai marcar
        if c and c[0][0] >= l["t"] + TROCA: l["troca"] = dict(nome=nome(c[0][1]), t=c[0][0], min=mins(c[0][1]), mais=mins(c[0][1]) > mins(X[v["n"]])); usados.add(c[0][1].uid)
    L = {l["n"]: l for l in linhas}
    # 3. o que se contradiz e o que combina
    I, quando, vale, numeros, antes = leitura(guardadas, t); A, B = [], []; g_ = lambda k: I.get(k)
    bem = lambda p: ficha(p).get("nm") or 0; supera = lambda n: "está entre os últimos" if n <= 3 else f"supera {n}%"
    FORCA = {v["tit"]: v.get("forca") for v in V}
    def rende(p):   # o campo vale mais que o atributo
        if mins(p) < 450: return ""
        if (FORCA.get(p.uid) or 0) >= 70: return f" Mesmo assim, {nome(p)} está rendendo: pelas estatísticas da temporada, supera {FORCA[p.uid]}% da liga nesta vaga. É ajuste, não caso de tirar do time."
        return f" Mesmo assim, {nome(p)} está rendendo, com nota média {bem(p):.2f}".replace(".", ",") + " no jogo: é ajuste, não caso de tirar do time." if bem(p) >= 7.2 else ""
    def achado(ordem, grupo, peso, titulo, porque, teste): A.append(dict(o=ordem, g=grupo, p=peso, t=titulo, d=porque, f=teste))
    tracos = lambda p: {x.label.name for x in p.traits}
    conduz = lambda p: any(x.startswith("RUNS_WITH_BALL") and x != "RUNS_WITH_BALL_RARELY" for x in tracos(p))
    curto = g_("passes") == "Mais curtos"
    if g_("finta_meio") == "Desencorajar" or g_("finta_final") == "Desencorajar":
        dr = [v for v in tem if gc[v["n"]] in ("IF", "AMC") and (conduz(X[v["n"]]) or a(X[v["n"]], "dribbling") >= 13)]
        if dr:
            onde = [n for k, n in (("finta_meio", "no meio"), ("finta_final", "no último terço")) if g_(k) == "Desencorajar"]
            achado(1, "Instruções", 3, "Você freia o drible de quem vive dele", f"A finta está em Desencorajar {lista(onde)}, mas {lista([nome(X[v['n']]) for v in dr])} {'têm' if len(dr) > 1 else 'tem'} finta boa ou a característica de conduzir a bola, e as funções deles pedem o um contra um.",
                   "Volte a finta do último terço para Equilibrado e deixe só a do meio em Desencorajar. O toque curto continua onde a jogada nasce, e o drible aparece perto da área.")
    if curto and g_("recepcao") == "Passar para o espaço":
        achado(2, "Instruções", 3, "Passe curto pede bola no pé, e o seu time joga no espaço", "Passar para o espaço faz o companheiro correr atrás da bola. É ótimo para acelerar, mas aumenta o erro e tira o controle que o passe curto procura.",
               "Volte a recepção do passe para a opção equilibrada. Guarde o espaço para quando o adversário vier pressionar alto.")
    if curto and g_("transicao_of") == "Contra-ataque":
        achado(5, "Instruções", 2, "Contra-ataque em toda roubada briga com o controle", "Com Contra-ataque ligado, o time acelera sempre que recupera a bola, mesmo sem vantagem. É a marca do Gegenpress, mas devolve posse em jogos que você já controla.",
               "Mantenha para buscar o resultado. Quando estiver vencendo, passe para a opção equilibrada e deixe o time respirar com a bola.")
    if g_("ritmo") == "Normal" and curto and foco == "Passe curto e rápido" == querido:
        bom = est[foco]["atual"] >= 50
        achado(6 if bom else 9, "Instruções", 2 if bom else 1, "Você quer toque rápido, mas o ritmo está Normal", ("Hoje quem dá velocidade ao time " + ("são o contra-ataque e o passe no espaço" if g_("transicao_of") == "Contra-ataque" and g_("recepcao") == "Passar para o espaço" else "é o contra-ataque" if g_("transicao_of") == "Contra-ataque" else "é o movimento dos jogadores") + ", não a troca de passes.") + ("" if bom else f" Só que, para tocar rápido, os seus titulares superam em média {est[foco]['atual']}% da liga: subir o ritmo agora tende a virar passe errado."),
               "Suba um ponto no ritmo e veja se o passe certo se mantém." if bom else "Deixe o ritmo como está até o meio-campo passar melhor. Se quiser testar, suba um ponto só em casa e contra time fechado.")
    saida = w("passing:2 first_touch composure:1.5")
    risco, centrais = g_("construir") == "Sair da pressão", "centrais" in (g_("gr") or "").lower()
    if risco or centrais or g_("tiro_de_meta") == "Curta":
        ruim = [v for v in tem if gc[v["n"]] in ("GK", "DC") and pct(X[v["n"]], saida, gc[v["n"]]) < 35]; bom = [v for v in tem if gc[v["n"]] == "DC" and pct(X[v["n"]], saida, "DC") >= 65]; zr = [v for v in ruim if gc[v["n"]] == "DC"]
        if ruim and (risco or zr):
            alt = max((p for p in meus if p.uid not in onze and "DC" in p.natural_positions), key=lambda p: pct(p, saida, "DC"), default=None) if zr else None
            num = " ".join(f"{nome(X[v['n']])} tem " + lista([f"{ATR[m]} {a(X[v['n']], m)} (média {media(gc[v['n']], m):.0f})" for m in ("passing", "first_touch", "composure") if a(X[v["n"]], m) < media(gc[v["n"]], m) - .5]) + "." for v in (ruim if risco else zr))
            laterais = [nome(X[v["n"]]) for v in tem if gc[v["n"]] == "FB" and a(X[v["n"]], "passing") >= media("DC", "passing") - .5]
            inicio = "Você sai tocando sob pressão e cobra o tiro de meta curto. " if risco else f"Construir jogo está no Equilibrado, o que já ajuda. Mas o goleiro distribui para os centrais{' e o tiro de meta é curto' if g_('tiro_de_meta') == 'Curta' else ''}, então a bola começa no pé de {lista([nome(X[v['n']]) for v in zr])}. " if centrais else "O tiro de meta é curto. "
            achado(3 if risco or centrais else 8.5, "Jogadores", 3 if risco else 2, f"{'Sair jogando curto passa por quem erra mais' if risco else 'A saída de bola ainda passa por quem erra mais'}: {lista([nome(X[v['n']]) for v in (ruim if risco else zr)])}", inicio + num,
                   (f"Mude a distribuição do goleiro para os laterais: {lista(laterais)} {'passam' if len(laterais) > 1 else 'passa'} melhor do que {lista([nome(X[v['n']]) for v in zr])}. " if centrais and zr and laterais else "") + (f"Faça a bola sair por {lista([nome(X[v['n']]) for v in bom])}, que é a boa opção de passe. " if bom else "") + (f"Contra quem pressiona alto, teste {nome(alt)} (passe {a(alt, 'passing')}). " if alt and pct(alt, saida, "DC") >= 35 else "") + ("Se perder bola perto da área, troque Sair da pressão pela opção equilibrada." if risco else ""))
    if g_("pressao") == "Com muito mais frequência":
        fora = [v for v in tem if gc[v["n"]] not in ("GK", "DC")]; cansa = sorted((v for v in fora if a(X[v["n"]], "stamina") + a(X[v["n"]], "work_rate") <= 21), key=lambda v: a(X[v["n"]], "stamina") + a(X[v["n"]], "work_rate"))
        if cansa:
            achado(4, "Jogadores", 3 if len(cansa) > 2 else 2, "A pressão no máximo pede mais fôlego do que alguns titulares têm", ("O bloco médio já poupa fôlego, mas a frequência da pressão segue no máximo e com contra-pressão. " if g_("bloco") == "Bloco médio" else "Pressão alta, com muito mais frequência e contra-pressão é o jeito mais cansativo de jogar. ") + lista([f"{nome(X[v['n']])} (resistência {a(X[v['n']], 'stamina')}, trabalho {a(X[v['n']], 'work_rate')})" for v in cansa[:4]]) + (" ficam para trás" if len(cansa) > 1 else " fica para trás") + " no segundo tempo.",
                   "Baixe um nível a frequência da pressão" + (", sem mexer na linha alta" if g_("linha") == "Mais avançada" else "") + ", ou programe a troca desses jogadores por volta dos 60 minutos.")
    if curto and g_("largura") == "Largura": achado(11, "Instruções", 1, "Campo aberto deixa os passes mais longos", "Com o ataque bem aberto, os jogadores ficam mais longe um do outro. Ajuda a abrir defesa fechada, mas atrapalha a tabela curta.", "Contra quem pressiona, volte a largura para o equilíbrio. Contra time fechado, deixe como está.")
    arm = [v for v in tem if v["com"] == "Armador avançado"]
    if len(arm) > 1:
        pior = min(arm, key=lambda v: L[v["n"]]["c"]); p = X[pior["n"]]; bom = next(v for v in arm if v is not pior); op = L[pior["n"]].get("funcao")
        achado(2.5, "Funções", 3, f"Dois armadores: {nome(X[bom['n']])} e {nome(p)}", f"Os dois jogam de {COM['Armador avançado'][0]} e chamam a mesma bola na mesma faixa do campo. {nome(p)} é quem menos combina com isso" + (f": {lista(L[pior['n']]['fc'])}." if L[pior["n"]]["fc"] else ".") + rende(p),
               f"Deixe {nome(X[bom['n']])} como único armador e teste {nome(p)} de {op[0] if op else COM['Meia ofensivo'][0]}: ele passa a chegar na área em vez de vir buscar o jogo." + (f" Sem a bola, {nome(X[bom['n']])} ajuda pouco a marcar, então o companheiro dele no meio precisa ser marcador." if (100 if L[bom["n"]]["s"] is None else L[bom["n"]]["s"]) < 25 and gc[bom["n"]] == "MC" else ""))
    aberto = set()   # quem já foi tratado como corredor sem ninguém aberto
    for e in (0, 1):   # corredor sem ninguém aberto
        lado = [v for v in V if (v["x"] < 30, v["x"] > 70)[e]]; la = next((v for v in lado if gc[v["n"]] == "FB"), None); po = next((v for v in lado if gc[v["n"]] == "IF"), None)
        if la and po and po["com"] in ("Atacante interior", "Atacante aberto", "Ponta invertido"):
            nl, ld = ("esquerdo", "direito")[e], nome(X[la["n"]]) if X[la["n"]] else "O lateral"; np = nome(X[po["n"]]) if X[po["n"]] else "O ponta"
            if la["com"] == "Lateral" and X[la["n"]] and X[po["n"]]:
                aberto |= {la["n"], po["n"]}; ql, qp = X[la["n"]], X[po["n"]]; ga, gp = (pct(X[z["n"]], COM[k][1], gc[z["n"]]) for z, k in ((la, "Ala"), (po, "Ponta aberto"))); ca, cp = L[la["n"]]["c"] or 0, L[po["n"]]["c"] or 0
                pl, pp = forca_pe(ql, la, "Ala"), forca_pe(qp, po, "Ponta aberto"); lado_pe = "direito" if e else "esquerdo"
                um = f"{np} de {COM['Ponta aberto'][0]}: nessa função ele {supera(gp)} dos pontas da liga, contra {cp}% na atual"
                dois = f"{ld} de Ala: ele {supera(ga)} dos laterais da liga, contra {ca}% como {COM['Lateral'][0]}"
                if ga * fator(ql, la, "Ala") - ca > gp * fator(qp, po, "Ponta aberto") - cp or rende(qp): um, dois = dois, um
                teste = f"Teste {um}. Outra saída é {dois}. Escolha um dos dois, para não abrir as costas."
                bons = sorted(((pct(p, COM["Ala"][1], "FB") * fator(p, la, "Ala"), mins(p), p) for p in meus if p.uid not in onze and (p.uid not in usados or (L[la["n"]].get("troca") or {}).get("nome") == nome(p)) and serve(p, la) and forca_pe(p, la, "Ala") >= 12), key=lambda x: -x[0]) if max(pl, pp) < 12 else []
                if max(pl, pp) < 12:
                    so = f"{ld} e {np} são {destro(ql)}s: nenhum dos dois cruza bem com o pé {lado_pe} ({ld} tem {pl} de 20 e {np}, {pp})."
                    teste = so + (f" Quem abre esse lado com o pé certo é {nome(bons[0][2])} (pé {lado_pe} {forca_pe(bons[0][2], la, "Ala")}): teste-o de Ala. Ele {supera(pct(bons[0][2], COM['Ala'][1], 'FB'))} dos laterais da liga" + (f", mas só jogou {bons[0][1]} minutos na temporada." if bons[0][1] < 450 else ".") if bons and bons[0][0] >= ga * fator(ql, la, "Ala") - 5 else f" A saída mais simples é {um}. É uma vaga para um reforço {'destro' if e else 'canhoto'}.")
                elif min(pl, pp) < 12:   # só um dos dois tem o pé do lado
                    q = f"{ld} de Ala" if pl >= 12 else f"{np} de {COM['Ponta aberto'][0]}"
                    teste = f"Teste {q}, que cruza com o pé {lado_pe}, o certo para esse lado. {np if pl >= 12 else ld} teria de cruzar com o pé ruim."
                achado(2.8, "Formação", 3 if min(ca, cp) < MUITO_FRACO and not rende(X[po["n"]]) else 2, f"Falta alguém para abrir o lado {nl}", f"{np} ataca a área como {COM[po['com']][0]}{' (' + lista([z.split(' (')[0] for z in L[po['n']]['fc']]) + ')' if cp < FRACO and L[po['n']]['fc'] else ''} e {ld} fica como {COM['Lateral'][0]}, mais preso. Sem ninguém na linha, a defesa adversária se fecha no meio{", onde você quer tocar curto" if curto else ""}." + rende(X[po["n"]]),
                    teste)
            elif la["com"] == "Ala" and X[po["n"]] and (X[po["n"]].left_foot if e else X[po["n"]].right_foot) >= 12: B.append(f"Lado {nl}: {np} entra e {ld} passa por fora como Ala. É o corredor mais bem montado da tática.")
    for v in tem:
        p, l = X[v["n"]], L[v["n"]]; dir_ = v["x"] > 50
        if v["com"] in ("Atacante interior", "Ponta invertido") and (p.left_foot if dir_ else p.right_foot) < 12:
            q = COM["Ponta aberto"]; outro = next((o for o in tem if gc[o["n"]] == "IF" and o is not v), None); r = outro and X[outro["n"]]; n = pct(p, q[1], "IF")
            inverte = r and serve(p, outro) and serve(r, v) and (r.right_foot if dir_ else r.left_foot) >= 15
            la = [next((nome(X[o["n"]]) for o in tem if gc[o["n"]] == "FB" and (o["x"] > 50) == k), "o lateral") for k in (not dir_, dir_)]
            achado(7, "Funções", 2, f"{nome(p)} corta para o meio com o pé ruim", f"{'Canhoto' if not dir_ else 'Destro'} pela {'direita' if dir_ else 'esquerda'}: como {com(v)[0]} ele entra na área com a bola no pé {'esquerdo' if dir_ else 'direito'}, que vale {p.left_foot if dir_ else p.right_foot} de 20.",
                (("Se não quiser mexer no lado sem ninguém aberto, outra solução é trocar" if aberto else "Troque") + f" os pontas de lado: {nome(p)} pela {'esquerda' if dir_ else 'direita'} entra com o pé bom, e {nome(r)} pela {'direita' if dir_ else 'esquerda'}, de {q[0]}, cruza com o pé dele. Nesse caso, o lateral da {'esquerda' if dir_ else 'direita'} precisa subir de Ala para abrir o campo, e {la[1]} fica de Defesa Lateral, mais preso." if inverte else f"Teste {q[0]}, em que ele supera {n}% dos pontas da liga, contra {l['c']}% na função atual."))
        elif com(v) and l["c"] < FRACO and v not in (arm if len(arm) > 1 else []) and v["n"] not in aberto and gc[v["n"]] not in ("GK", "DC") and not (rende(p) and not l.get("funcao")):   # rende em campo e não há função melhor: nada a dizer
            op, tr = l.get("funcao"), l.get("troca"); usual = tr and tr["mais"]
            achado(1.5 if gc[v["n"]] == "MC" and not usual else 8, "Funções", 2 if usual or l["c"] >= MUITO_FRACO else 3, f"{nome(p)} não tem o perfil de {com(v)[0]}", f"Entre os {NOMEG[gc[v['n']]]} da liga, ele {supera(l['c'])} no que a função pede com a bola" + (f": {lista(l['fc'])}." if l["fc"] else ".") + rende(p),
                " ".join(x for x in (f"Teste {op[0]}, em que ele supera {op[1]}%." if op else "", (f"{tr['nome']}, que já jogou mais ({tr['min']} minutos contra {mins(p)}), encaixa bem melhor aqui. Deixe {nome(p)} para o rodízio." if usual else f"No elenco, {tr['nome']} encaixa melhor na vaga: somando com e sem a bola, supera {tr['t']}% da liga, contra {l['t']}% dele.") if tr else "") if x) or "Ninguém do elenco resolve melhor hoje. É uma vaga para reforço.")
    ce = next((v for v in tem if gc[v["n"]] == "ST"), None)
    if ce and ce["com"] == "Centroavante de referência" and curto:
        op = L[ce["n"]].get("funcao"); r = pct(X[ce["n"]], COM["Centroavante recuado"][1], "ST")
        achado(6.5, "Funções", 2, f"{nome(X[ce['n']])} está de pivô para bola alta num time de passe curto", f"{COM[ce['com']][0]} pede bola no peito, no alto e disputa com o zagueiro. O seu time toca no chão e quase não usa isso.",
               f"Teste {COM['Centroavante recuado'][0]}: ele vem tabelar, e supera {r}% dos centroavantes da liga nisso." + (f" A alternativa é {op[0]}, com {op[1]}%, se quiser alguém fixo na área." if op and op[0] != COM["Centroavante recuado"][0] else ""))
    for v in V:
        l = L[v["n"]]; tr = l.get("troca")
        if tr and l["t"] < 50 and not rende(X[v["n"]]) and gc[v["n"]] in ("MC", "DC", "FB", "GK", "AMC") and not any(tr["nome"] in x["f"] for x in A):
            novo = next((p for p in meus if nome(p) == tr["nome"]), None)
            if curto and gc[v["n"]] == "DC" and novo and pct(novo, saida, "DC") < pct(X[v["n"]], saida, "DC") - 5:   # defende melhor, mas piora a saída curta
                achado(10, "Jogadores", 1, f"{tr['nome']} ou {l['tit']}: marcar melhor ou sair jogando melhor", f"Vaga: {v['nome'].lower()}. No que as duas funções pedem, com e sem a bola, {tr['nome']} supera {tr['t']}% da liga e {l['tit']} {supera(l['t'])}. Mas {l['tit']} tem passe {a(X[v['n']], 'passing')} e {tr['nome']}, {a(novo, 'passing')}.", f"Para tocar curto desde a defesa, fique com {l['tit']}. Use {tr['nome']} quando o jogo pedir mais marcação do que saída de bola.")
                continue
            achado(4.5 if gc[v["n"]] == "MC" else 10, "Jogadores", 2, f"{tr['nome']} encaixa melhor que {l['tit']}", f"Vaga: {v['nome'].lower()}. No que as duas funções pedem, com e sem a bola, {l['tit']} {supera(l['t'])} da liga e {tr['nome']} supera {tr['t']}%." + (f" O que falta: {lista((l['fc'] + l['fs'])[:2])}." if l["fc"] + l["fs"] else ""), f"Dê a vaga a {tr['nome']} por alguns jogos" + (f". Ele já tem {tr['min']} minutos na temporada." if tr["min"] else ". Ele ainda não jogou nesta temporada."))
    troca_meio = [v for v in V if v["cod"] == "AMC" and gs[v["n"]] == "MC"]
    zag = [X[v["n"]] for v in tem if gc[v["n"]] == "DC"]
    if g_("linha") == "Mais avançada" and zag:
        vel = sum(a(p, "pace") + a(p, "acceleration") for p in zag) / 2 / len(zag); mz = (media("DC", "pace") + media("DC", "acceleration")) / 2
        if vel >= mz: B.append(f"Linha alta com zaga rápida: {lista([nome(p) for p in zag])} têm velocidade e aceleração {'acima da' if vel >= mz + .5 else 'na'} média da liga.")
        else: achado(3.5, "Jogadores", 3, "Linha alta com zaga lenta", f"{lista([nome(p) for p in zag])} têm velocidade abaixo da média da liga, e a bola nas costas vira chance clara.", "Baixe a linha defensiva um ponto.")
    zs = [v for v in tem if gc[v["n"]] == "DC" and v["x"] != 50]
    if len(zs) == 2 and all(forca_pe(X[v["n"]], v, v["com"]) >= 12 for v in zs): B.append(f"{lista([nome(X[v['n']]) for v in zs])} jogam cada um no lado do seu pé bom: a saída de bola tem os dois lados abertos.")
    if g_("bloco") == "Pressão alta" and g_("linha") == "Mais avançada" and g_("transicao_def") == "Contra-pressão": B.append("Pressão alta, linha avançada e contra-pressão falam a mesma língua: o time fica junto e não abre buraco entre as linhas.")
    if g_("linha") == "Normal" and zag:
        lentos = sorted((p for p in meus if "DC" in p.natural_positions and a(p, "pace") + a(p, "acceleration") <= media("DC", "pace") + media("DC", "acceleration") - 3), key=lambda p: a(p, "pace") + a(p, "acceleration"))
        B.append("Linha defensiva no Normal deixa menos campo nas costas da zaga" + (f": protege {lista([nome(p) for p in lentos[:3]])}, mais {'lentos' if len(lentos) > 1 else 'lento'} que a média da liga." if lentos else "."))
        if g_("bloco") == "Bloco médio": B.append("Bloco médio com linha normal mantém as linhas próximas: não abre buraco entre a zaga e o meio.")
        if g_("bloco") == "Pressão alta": achado(3.5, "Instruções", 2, "A frente pressiona alto e a zaga fica atrás", "Com a pressão alta e a linha no Normal, sobra campo entre a zaga e o meio para o rival receber livre.", "Use o bloco médio com essa linha, ou suba as duas juntas.")
    if g_("bloco") == "Bloco médio" and g_("linha") == "Mais avançada": B.append("Bloco médio com linha avançada deixa o time curto entre as linhas" + (", e chama o rival para a frente: é o espaço de que o contra-ataque precisa." if g_("transicao_of") == "Contra-ataque" else "."))
    if curto and g_("recepcao") == "Equilibrado": B.append("Recepção do passe equilibrada combina com o passe curto: a bola chega no pé, e o time acelera quando dá.")
    dr = [nome(X[v["n"]]) for v in tem if gc[v["n"]] in ("IF", "AMC") and (conduz(X[v["n"]]) or a(X[v["n"]], "dribbling") >= 13)]
    if dr and g_("finta_final") == "Equilibrado": B.append(f"Finta liberada no último terço: {lista(dr)} {'têm' if len(dr) > 1 else 'tem'} drible para usar ali.")
    sa = next((v for v in tem if v["com"] == "Segundo atacante"), None)
    if sa and ce and ce["com"] == "Centroavante recuado": B.append(f"{nome(X[ce['n']])} vem buscar o jogo e {nome(X[sa['n']])} ataca o espaço que ele deixa. É a troca que o passe curto pede.")
    if curto and g_("tiro_de_meta") == "Curta" and g_("paciencia") == "Levar a bola até à área": B.append("Passe curto, tiro de meta curto e levar a bola até a área são coerentes com o jogo de controle.")
    if g_("por_fora") == "Obrigar a jogar por fora" and g_("cruzamentos_def") == "Impedir cruzamentos": B.append("Você empurra o rival para fora e depois impede o cruzamento. Uma instrução completa a outra.")
    for v in troca_meio: B.append(f"{nome(X[v['n']]) if X[v['n']] else 'O meia'} {'joga perto do ataque' if v['com'] == 'Segundo atacante' else 'arma' if v['com'] in COM else 'joga à frente do meio'} com a bola e desce para fechar o meio sem ela. Isso dá três no meio na hora de defender.")
    A.sort(key=lambda x: (x["o"], -x["p"]))
    # 4. veredito
    q, top, seg = est[foco], estilos[0], estilos[1]; onde = lambda n: "acima da média" if n >= 55 else "na média" if n >= 45 else "abaixo da média"
    txt = [f"Para {foco.lower()}, seus titulares superam em média {q['atual']}% dos jogadores da mesma posição na liga: {onde(q['atual'])}."]
    if top is q: txt.append("É o jeito de jogar que mais combina com eles.")
    elif top["atual"] - q["atual"] >= 5: txt.append(f"O que esse onze faz melhor é {top['nome'].lower()} ({top['atual']}%)" + (f" e {seg['nome'].lower()} ({seg['atual']}%)." if seg is not q and seg["atual"] >= max(50, q["atual"] + 5) else ".") + (" Pelas características, ele pende mais para roubar a bola e acelerar do que para trocar passes." if top["nome"] in ("Contra-ataque veloz", "Pressão alta") else ""))
    else: txt.append("Nenhum outro jeito de jogar combina muito mais do que esse.")
    if q["melhor"] and q["melhor"] >= q["atual"] + 8: txt.append(f"Boa parte se resolve em casa: com o melhor onze do elenco para esse estilo, o número vai a {q['melhor']}%.")
    return dict(estilos=estilos, jogadores=linhas, achados=A, combina=B, quer=foco, texto=" ".join(txt), onze=onzes.get(foco, []), lido=quando, vale=vale, valores=I, numeros=numeros, antes=antes, base=len(rivais))

def painel(taticas, clube_uid, todos, jogou, da_liga, guardadas, fichas, querido=""):
    """Uma análise por tática. jogou: número -> minutos; da_liga: diz se o clube é da liga de comparação."""
    meus = [p for p in todos.values() if p.club_uid == clube_uid and p.team_slot == 0]
    rivais = [p for p in todos.values() if p.club_uid != clube_uid and p.team_slot == 0 and jogou.get(p.uid, 0) >= 90 and da_liga(p)]
    if len(rivais) < 100: raise ValueError("poucos jogadores da liga com minutos para comparar")
    return [analisar(t, meus, rivais, guardadas, fichas, jogou, querido) for t in taticas]
