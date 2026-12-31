"""O que fazer com cada emprestado. É OPINIÃO por regras fixas, não vem do jogo: idade, tempo de jogo, nota, contrato, multa e o lugar que ele teria no elenco.
O lugar no elenco compara só atributos visíveis, com o que os papéis da sua tática pedem (pesos do painel Análise). Potencial e capacidade, que o jogo esconde, não entram.
O save não mostra propostas recebidas, se dá para chamar de volta antes do prazo, nem se há opção de compra."""
import bisect, datetime
from analise import COM, SEM, PARTE_COM

JOVEM = 21             # até esta idade, jogar vale mais que vender
PERTO = 60             # empréstimo que acaba em até tantos dias já pede a próxima decisão
JOGA = 47              # % dos minutos a partir da qual ele joga bastante
NOTA_BOA = 7.0         # nota média que segura como reserva quem ficaria uma colocação fora do elenco
LADOS = [{"GK"}, {"DR", "WBR"}, {"DL", "WBL"}, {"DC"}, {"DM", "MC"}, {"AMR", "MR"}, {"AML", "ML"}, {"AMC"}, {"STC"}]
NOME = ["goleiro", "lateral-direito", "lateral-esquerdo", "zagueiro", "volante ou meia", "ponta direita", "ponta esquerda", "meia ofensivo", "centroavante"]
PAPEL = ["Goleiro", "Lateral", "Lateral", "Zagueiro", "Meio-campista", "Ponta aberto", "Ponta aberto", "Meia ofensivo", "Centroavante"]
SEMB = ["Goleiro", "Lateral", "Lateral", "Zagueiro", "Meio-campista", "Ponta que volta", "Ponta que volta", None, "Centroavante"]
GRUPO_DE = ["GK", "FB", "FB", "DC", "MC", "IF", "IF", "AMC", "ST"]
def pesos_de(tatica):
    """O que cada posição pede: os papéis da sua tática com e sem a bola, na proporção do painel Análise; sem papel conhecido, o papel comum da posição."""
    fora = []
    for i, l in enumerate(LADOS):
        d = {}
        for v in [v for v in tatica["vagas"] if v["cod"] in l] or [{}]:
            c = COM.get(v.get("com")) or COM[PAPEL[i]]; s = SEM.get(v.get("sem")) or (SEM[SEMB[i]] if SEMB[i] else None); parte = PARTE_COM[GRUPO_DE[i]] if s else 1
            for w, k in ((c[1], parte), (s[1] if s else {}, 1 - parte)):
                for a, n in w.items(): d[a] = d.get(a, 0) + k * n / sum(w.values())
        fora.append(d)
    return fora
def pontos(p, w): return sum(v * (getattr(p.attributes, k) or 0) for k, v in w.items()) / sum(w.values())

def dia(iso): return "/".join(reversed(iso.split("-")))
def dinheiro(libras, moeda):
    """O save guarda libras; mostra na moeda da pessoa, como a tela."""
    v = libras * moeda["cambio"]
    return moeda["simbolo"] + (" " if len(moeda["simbolo"]) > 1 else "") + (f"{v / 1e6:.1f} mi".replace(".", ",") if v >= 999500 else f"{round(v / 1e3)} mil" if v >= 1e3 else f"{round(v)}")

def lugar(p, elenco, liga, vagas, pesos):
    """(índice da posição, colocação no elenco, vagas na tática, % da liga que ele supera), na posição em que ele fica mais perto de jogar."""
    op = []; joga_em = lambda q: set(q.natural_positions or ()) if q.attributes else set()
    for i, l in enumerate(LADOS):
        if not vagas[i] or not l & joga_em(p): continue
        w = pesos[i]; meu = pontos(p, w); melhores = sum(pontos(q, w) > meu for q in elenco if q.uid != p.uid and l & joga_em(q))
        base = sorted(pontos(q, w) for q in liga if l & joga_em(q))
        op.append(((melhores + 1) / vagas[i], i, melhores + 1, vagas[i], round(100 * bisect.bisect_left(base, meu) / len(base)) if len(base) >= 20 else None))
    return min(op)[1:] if op else None

def frase_lugar(L, quando):
    if not L: return "A sua tática não usa a posição dele."
    i, n, v, _ = L; return f"Pelos atributos, seria o {n}º {NOME[i]} do elenco {quando}, e a tática usa {v}."

def fora(x, p, L, dias, data):
    idade = p.age or 99; t = x["tj"]; parte = t["parte"] or 0; joga = parte >= JOGA or t["como"] in ("dentro", "mais"); titular = L and L[1] <= L[2]; reserva = L and L[1] <= 2 * L[2]; perto = dias is not None and dias <= PERTO
    curto = ["contrato"] in x["av"]; bem = bool(x.get("col")) and x["nm"] >= x["col"][0]; base = p.contract and p.contract.kind and p.contract.kind.raw == 3
    minutos = f"Joga {parte}% dos minutos." if t["parte"] is not None else ""; quando = "quando voltar"; por = []
    if x.get("ac"): return "Deixar sair", [f"Já acertou com {x['ac'][0]}."]
    if x.get("ext"): acao, por = "Continuar emprestado", [f"O empréstimo já foi estendido até {dia(x['volta'])}.", minutos]
    elif titular or (reserva and idade > JOVEM):
        por = [frase_lugar(L, quando), minutos]
        acao = "Receber de volta" if perto else "Continuar emprestado" if joga and not titular else "Chamar de volta"
        if not joga and not titular: acao = "Vender"; por.append("Reserva aqui e sem espaço lá: não compensa segurar.")
    elif idade > JOVEM and L and L[1] <= 2 * L[2] + 1 and joga and (x["nm"] or 0) >= NOTA_BOA:
        acao = "Receber de volta" if perto else "Continuar emprestado"; por = [frase_lugar(L, quando), f"Mas joga {parte}% dos minutos com nota {x['nm']:.2f}".replace(".", ",") + ": serve como reserva."]
    elif base: acao, por = "Voltar para a base", [f"Tem {idade} anos e ainda tem contrato de base.", minutos]
    elif idade <= JOVEM:
        acao = "Emprestar de novo" if perto else "Continuar emprestado" if joga else "Trocar de clube"
        por = [f"Tem {idade} anos. {minutos}", (f"Pelos atributos, já seria o {L[1]}º {NOME[L[0]]} do elenco, mas não o titular: jogando fora ele cresce mais." if reserva else "Ainda não tem lugar no seu elenco.") if L else "A sua tática não usa a posição dele."]
        if perto and joga and bem: por.append("A nota está acima da maioria do time: procure um clube mais forte.")
        if acao == "Trocar de clube": por.append("Parado ele não evolui: veja se dá para chamar de volta e emprestar a quem use.")
    else:
        acao = "Vender"; por = [f"Tem {idade} anos.", frase_lugar(L, quando), minutos]
        if joga and not perto: por.append("Está jogando, então pode ficar lá enquanto você procura comprador.")
    if curto: por.append(f"O contrato acaba em {dia(x['fim'])}: " + ("venda antes disso, ou ele sai de graça." if acao == "Vender" else "renove antes."))
    return acao, por

def aqui(x, p, L, data, verba, m, moeda):
    t = x["tj"]; parte = t["parte"] or 0; usa = parte >= JOGA; bem = bool(x.get("col")) and x["nm"] >= x["col"][0]; titular = L and L[1] <= L[2]
    por = [f"Joga {parte}% dos minutos" + (f", com nota {x['nm']:.2f}".replace(".", ",") if x["nm"] and usa else "") + "."]
    if x.get("ac"): return "Deixar voltar", [f"Já acertou com {x['ac'][0]}."]
    if not usa:
        por.append(frase_lugar(L, "hoje"))
        if titular and (p.age or 99) <= 23: return "Usar mais", por + (["O combinado pede mais jogos."] if t["como"] == "menos" else [])
        return "Deixar voltar", por + (["O combinado pede mais jogos do que você dá."] if t["como"] == "menos" else [])
    if not (bem or titular): return "Deixar voltar", por + ["A nota está abaixo da maioria do time.", frase_lugar(L, "hoje")]
    ext = any(c.kind.raw == 0x16 for c in p.contract.clauses or ()) if p.contract else False
    if ["contrato"] in x["av"]:
        return "Contratar", por + [f"O contrato dele com o {x['clube']} acaba em {dia(x['fim'])}: nos últimos seis meses você pode acertar de graça." + (" Mas o clube tem opção de estender." if ext else "")]
    if m and verba is not None and m <= verba: return "Contratar", por + [f"A multa, de {dinheiro(m, moeda)}, cabe na sua verba."]
    if x.get("ext"): return "Continuar emprestado", por + [f"O empréstimo já foi estendido até {dia(x['volta'])}."]
    return "Estender o empréstimo", por + [(f"A multa é de {dinheiro(m, moeda)}, acima da sua verba de {dinheiro(max(verba, 0), moeda)}. " if m and verba is not None else "") + f"O empréstimo acaba em {dia(x['volta'])}: tente estender antes disso."]

def montar(E, todos, clube_uid, pais, paises_clube, liga, tatica, neg, data, verba, moeda):
    """Escreve x["faz"] = [ação, motivo] em cada emprestado."""
    pesos = pesos_de(tatica); vagas = [sum(v["cod"] in l for v in tatica["vagas"]) for l in LADOS]; saem = {x["u"]: x["dia"] for x in neg["saindo"]}; vem = {x["u"]: x["dia"] for x in neg["chegando"]}
    fim = {x["u"]: x["volta"] for x in E["aqui"]}      # já com as extensões
    meus = [p for p in todos.values() if p.club_uid == clube_uid and p.team_slot == 0]
    def elenco(ate):   # quem ainda estará no time principal nesse dia, mais os que já estão contratados
        fica = [p for p in meus if not (p.on_loan and p.loan_end and (fim.get(p.uid) or p.loan_end.isoformat()) <= ate) and saem.get(p.uid, "9") > ate]
        return fica + [todos[u] for u, d in vem.items() if d <= ate and u in todos]
    for x in E["fora"]:
        p = todos[x["u"]]; L = lugar(p, elenco(x["volta"] or data.isoformat()), liga, vagas, pesos); a, por = fora(x, p, L, (datetime.date.fromisoformat(x["volta"]) - data).days if x["volta"] else None, data)
        x["faz"] = [a, " ".join(t for t in por if t)]; x["lug"] = L
    for x in E["aqui"]:
        p = todos[x["u"]]; ct = p.contract; mesmo = paises_clube(p.loan_parent_club_uid) == pais
        m = min((c.value for c in ct.clauses or () if c.value and c.kind.raw in ({0, 18} if mesmo else {0, 16})), default=None) if ct else None
        L = lugar(p, elenco(data.isoformat()), liga, vagas, pesos); a, por = aqui(x, p, L, data, verba, m, moeda)
        x["faz"] = [a, " ".join(t for t in por if t)]; x["lug"] = L
