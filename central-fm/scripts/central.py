"""Central de observação: lê o save (só leitura) e gera os dados da tela.
Uso: central.py diagnostico [save.fm]   confere o que dá para ler e sugere as ligas
     central.py gerar [save.fm]         gera dados.json e Central.html
     central.py moeda R$ "Nome do jogador" 45000 [mes|semana|ano] [save.fm]
                                        acerta a moeda pelo salário que o jogo mostra
Ajustes: config.json, na mesma pasta."""
import bisect, contextlib, dataclasses, datetime, json, math, os, re, shutil, statistics, struct, sys, tempfile, time, traceback, warnings
from collections import Counter, defaultdict
from pathlib import Path
import fmsave
import analise as A
import emprestados as Q
import estilos as E
import interesse as I
import nucleo as N
import recomenda as R
import tatica as T
from paises import NATIONS, LEAGUES

AQUI = Path(__file__).resolve().parent
CONFIG, PASTA = AQUI / "config.json", AQUI / "central"
MEMO = PASTA / "temporada_passada.json"
DADOS, HIST, OBS = PASTA / "dados.json", PASTA / "historico.json", PASTA / "observados.json"
RECUSAS = PASTA / "recusas.json"    # quem recusou uma proposta sua, por carreira: fica guardado porque some do save depois
INSTRUCOES = PASTA / "instrucoes.json"   # instruções de equipe lidas na tela do jogo; opcional
QUEM = PASTA / "identidades.json"   # nascimento de cada número de jogador: o jogo reaproveita o número de quem se aposenta
TELA, LOCAL = AQUI / "central.html", AQUI.parent / "Central.html"
PADRAO = {"jogos": "", "clube": "", "liga_base": "", "max_ligas": 15, "ligas": {},
          "parte_dos_minutos": 0.37, "piso_minutos": 90, "saves_no_grafico": 12,
          "minutos_livre": 900,      # livre: minutos numa mesma temporada (esta ou a passada) para ganhar nota
          "livres_sem_nota": 40,     # por posição, os livres mais conhecidos sem esses minutos
          "paises_jovens": [],       # países dos clubes na aba Jovens; vazio = o do seu clube e os das ligas usadas
          "idade_jovem": 20, "parte_jovem": 0.5, "dias_fim": 183, "por_brecha": 60,
          "multa_baixa": 0,          # na moeda do jogo; 0 = perto de 270 mil libras
          "estilo_de_jogo": "",      # aba Análise: o jeito de jogar que a pessoa quer, com o nome que aparece lá; vazio = o que mais combina com o elenco
          "moeda": {"simbolo": "£", "cambio": 1, "salario": "semana", "conferida": False}}   # o save guarda libras; use "central.py moeda"

MEDIA_FIRME = 6.7       # "firme no profissional": metade do mínimo de um jogador comum no país do clube, só em jogos oficiais do profissional, com esta média no jogo (a do profissional típico é 6,8)
PISO_FIRME = 270        # e nunca com menos minutos que isto (3 jogos inteiros)
PONTOS_ESTRELA = 16     # estrelas dos jovens: 3 é a capacidade média do seu time principal, e cada estrela vale tantos pontos, na escala de 0 a 200 do jogo
AMISTOSO = 104551       # número do FM para amistosos de clube

def avisar(t): print(t, flush=True)
def carregar(c, padrao): return json.loads(c.read_text(encoding="utf-8-sig")) if c.exists() else padrao
def config(): return PADRAO | carregar(CONFIG, {})
def gravar_texto(caminho, texto):
    t = caminho.with_suffix(".tmp"); t.write_text(texto, encoding="utf-8")
    for k in range(20):                 # no Windows a troca falha enquanto outro programa lê o arquivo
        try: return os.replace(t, caminho)
        except PermissionError:
            if k == 19: raise
            time.sleep(.25)
def gravar(caminho, obj, **k): gravar_texto(caminho, json.dumps(obj, ensure_ascii=False, **(k or {"separators": (",", ":")})))

@contextlib.contextmanager
def trava():
    """Impede duas gerações ao mesmo tempo (app e atalho)."""
    f = open(PASTA / ".trava", "a+")
    try:
        if os.name == "nt":
            import msvcrt
            for k in range(240):
                try: f.seek(0); msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1); break
                except OSError: time.sleep(1)
            else: sys.exit("Outra atualização ainda está rodando")
        else:
            import fcntl; fcntl.flock(f, fcntl.LOCK_EX)
        yield
    finally: f.close()

def achar_save(cfg, arg):
    if arg: return Path(arg)
    if not cfg["jogos"]: sys.exit("Falta a pasta dos saves: rode preparar.py")
    s = [f for f in Path(cfg["jogos"]).glob("*.fm") if "overwrite backup" not in f.name]
    if not s: sys.exit(f"Nenhum save em {cfg['jogos']}")
    return max(s, key=lambda f: f.stat().st_mtime)

@contextlib.contextmanager
def abrir(save):
    """Lê uma cópia: o jogo pode estar aberto."""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:
        c = Path(t) / "save.fm"
        for k in range(5):
            try: shutil.copyfile(save, c); break
            except PermissionError:
                if k == 4: raise
                time.sleep(2)
        with fmsave.open(c) as s: yield s

def observados_do_jogo(s):
    """Lista de observados do treinador (primeira lista de scout_man). O fmsave não lê isto; formato descoberto no FM 26.
    Linha de 22 bytes: 02, jogador (u32), data de entrada, 0, data em que expira (1900 = nunca), -1, 0. None = não deu para ler."""
    try:
        with s._context.section("scout_man") as f: f = bytes(f[:200_000])
        i = f.index(b"rSrP\0") + 5; n = struct.unpack_from("<I", f, i)[0]; i += 4
        if n > 5000 or i + 22 * n > len(f): return None
        rec = s._context.player_records(); out = {}
        def data(b):
            d, a = struct.unpack("<HH", b)
            if a <= 1900: return None
            if not 2020 <= a <= 2150: raise ValueError("data fora do esperado")
            return (datetime.date(a, 1, 1) + datetime.timedelta(d & 0x1FF)).isoformat()
        for k in range(n):
            r = f[i + 22 * k:i + 22 * k + 22]
            if r[0] != 2: return None
            p = rec.position_by_pindex.get(struct.unpack("<I", r[1:5])[0] - 1)
            if p is not None: out[rec.uids[p]] = {"desde": data(r[5:9]), "ate": data(r[13:17])}
        return out if len(out) >= .8 * n else None   # muitos sem dono = formato diferente
    except Exception as e:
        avisar(f"Aviso: não li a lista de observados do jogo ({type(e).__name__})"); return None

def tentar(nome, f, padrao, rel):
    try:
        v = f(); rel[nome] = {"ok": True, "registros": len(v) if hasattr(v, "__len__") else 1}; return v
    except Exception as e:
        rel[nome] = {"ok": False, "erro": f"{type(e).__name__}: {e}"[:300]}; return padrao

def bloco(nome, f, falhas):
    """Uma aba que falha não derruba as outras."""
    try: return f()
    except Exception as e:
        falhas[nome] = f"{type(e).__name__}: {e}"[:300]; avisar(f"Aviso: não montei {nome} ({falhas[nome]})"); return None

def genero(c): return c.gender.raw if c is not None and c.gender is not None else None

def ler(save, manuais, cfg):
    rel = {}; RESPOSTA.clear(); EMPRESTIMO.clear(); Q.PAPEL.clear(); tentar("preparar_respostas", ler_respostas, None, rel); tentar("preparar_tempo_de_jogo", Q.ligar, None, rel)
    with abrir(save) as s:
        info = s.info; rel["build"] = str(getattr(info, "build", "?"))
        K = fmsave.SeasonStatsKind
        linhas = tentar("estatisticas", lambda: [r for r in s.player_season_stats() if r.kind in (K.OVERALL, K.NON_COMPETITIVE) and r.minutes], [], rel)
        stats = [r for r in linhas if r.kind == K.OVERALL]; amistosos = [r for r in linhas if r.kind == K.NON_COMPETITIVE]
        clubes = {c.uid: c for c in tentar("clubes", s.clubs, [], rel)}
        paises = {n.nation_id: NATIONS.get(n.database_id, f"País {n.database_id}") for n in tentar("paises", s.nations, [], rel)}
        dbid = {c.id: c.database_id for c in tentar("competicoes", s.competitions, [], rel)}
        tabelas = [(dbid.get(t.competition_id) or -t.competition_id, [(r.team_id, r.club_uid, r.team_slot, r.played) for r in t.rows])
                   for t in tentar("tabelas_das_ligas", s.league_tables, [], rel) if t.competition_id is not None]
        meus = tentar("clube_treinado", s.managed_clubs, [], rel)
        jogadores = tentar("jogadores", s.players, [], rel)
        jogo = observados_do_jogo(s); rel["observados_do_jogo"] = {"ok": jogo is not None, "registros": len(jogo or {})}
        ids = {r.player_uid for r in stats} | set(jogo or {}) | manuais
        jog = {p.uid: p for p in jogadores if p.uid in ids}
        def calendario():      # (data, temporada, jogado, time da casa, time de fora, país; None se for jogo internacional, competição, clubes)
            n = lambda u: clubes[u].nation_id if u in clubes else None
            return [(j.date, j.season_start_year, j.played, j.home_team_id, j.away_team_id, paises.get(a) if (a := n(j.home_club_uid)) is not None and a == n(j.away_club_uid) and j.round_index is not None else None,
                     dbid.get(c) or -c if (c := getattr(j, "competition_id", None)) is not None else None, j.home_club_uid, j.away_club_uid)
                    for j in s.fixtures() if j.date and j.home_team_slot in (None, 0) and j.away_team_slot in (None, 0)]
        jogos = tentar("calendario", calendario, [], rel)
        data, carreira = info.game_date, getattr(info, "career_id", None)
        meu = meus[0].club_uid if len(meus) else None
        if cfg["clube"]: meu = next((u for u, c in clubes.items() if cfg["clube"].lower() in ((c.name or "").lower(), (c.short_name or "").lower())), meu)
        if data is None: data = datetime.date.fromtimestamp(save.stat().st_mtime)
        fm27 = rel["build"].startswith("27")
        sem = {p.uid: p for p in jogadores if p.club_uid is None and p.team_id is None
               and not (p.contract and (p.contract.club_uid or any(e.club_uid != meu for e in acordos(p, data, fm27))))}
        historico = tentar("temporadas_passadas", lambda: historico_de(s, set(sem)), None, rel)
        taticas = tentar("taticas", lambda: T.ler([t for t in s.tactics() if t.club_uid in (None, meu)], [x for x in s.selections() if x.club_uid in (None, meu)]), None, rel) if meu is not None else None
        verba = tentar("verba", lambda: max((f for f in s.finances() if f.club_uid == meu), key=lambda f: f.month), None, rel) if meu is not None else None
        emprestados = tentar("emprestados", lambda: Q.ler(s, meu, jogadores), None, rel) if meu is not None else None
        onde = tentar("onde_os_jovens_jogaram", lambda: onde_jogaram(s, clubes, dbid), None, rel)
        ofertas = propostas_do_jogo(s, rel) if fm27 else None     # o FM 26 não permite ler
    return dict(rel=rel, stats=stats, amistosos=amistosos, clubes=clubes, paises=paises, tabelas=tabelas, meu=meu, jogo=jogo, jog=jog, data=data, carreira=carreira,
                jogos=jogos, todos=jogadores, sem_clube=sem, historico=historico, ofertas=ofertas, taticas=taticas, verba=verba, emprestados=emprestados, onde=onde, fm27=fm27)

def onde_jogaram(s, clubes, num):
    """Separa profissional, base e amistosos. No FM 26 a linha OVERALL soma só liga, copa e continental do profissional, mesmo para quem está inscrito no sub-20,
    e a NON_COMPETITIVE junta campeonatos de base e amistosos (conferido com o jogo a jogo e com as tabelas de base; o time da linha é o de inscrição, não o do jogo).
    Devolve os clubes cujo time principal joga uma liga amadora, dividida com times de base, e o jogo a jogo que o save guarda de alguns jogadores."""
    vaga = {x.team_id: x.slot for c in clubes.values() for x in c.teams or () if not x.is_affiliate}; dono = {x.team_id: c.uid for c in clubes.values() for x in c.teams or () if not x.is_affiliate}
    ligas = defaultdict(set)
    for tb in s.league_tables():
        if tb.competition_id is not None and len(tb.rows) >= 8: ligas[tb.competition_id] |= {r.team_id for r in tb.rows if r.team_id in vaga}
    amadores = {dono[t] for l in ligas.values() if sum(vaga[t] == 0 for t in l) < len(l) / 2 for t in l if vaga[t] == 0}
    quem = defaultdict(lambda: [0, 0, 0]); jogos = defaultdict(list)
    for r in s.player_match_stats():
        if r.opponent_club_uid is not None: quem[r.competition_id][0 if r.opponent_team_slot == 0 else 1] += 1
        jogos[r.player_uid].append(r)
    def tipo(r):
        if num.get(r.competition_id) == AMISTOSO: return "ami"
        a, b, _ = quem[r.competition_id]
        return "pro" if a > b else "bas" if b else None   # None = seleção
    return amadores, {u: [(r, k) for r in l if (k := tipo(r))] for u, l in jogos.items()}

def partes_do_jovem(linhas, amador, registro, inicio):
    """{parte: [minutos, jogos, gols, assistências, média]}: pro, ama (liga amadora), bas e ami, ou nof quando o save não deixa separar base de amistoso."""
    K = fmsave.SeasonStatsKind; q = {}
    for nome, tipo in (("ama" if amador else "pro", K.OVERALL), ("nof", K.NON_COMPETITIVE)):
        l = [r for r in linhas if r.kind == tipo and r.minutes]
        if l:
            n = sum((r.rated_appearances or 0) for r in l if r.average_rating); m = sum(r.average_rating * (r.rated_appearances or 0) for r in l if r.average_rating) / n if n else None
            q[nome] = [sum(r.minutes for r in l), sum((r.starts or 0) + (r.substitute_appearances or 0) for r in l), sum(r.goals or 0 for r in l), sum(r.assists or 0 for r in l), m and round(m, 2)]
    if "nof" in q and not amador:   # o jogo a jogo só vale quando está completo, ou seja, quando soma os mesmos minutos
        j = [(r, k) for r, k in registro or () if r.date >= inicio and r.minutes]; soma = lambda *ks: sum(r.minutes for r, k in j if k in ks)
        if abs(soma("pro") - q.get("pro", [0])[0]) <= 15 and abs(soma("bas", "ami") - q["nof"][0]) <= 15:
            for nome in ("bas", "ami"):
                l = [r for r, k in j if k == nome]; ns = [r.rating for r in l if r.rating]
                if l: q[nome] = [sum(r.minutes for r in l), len(l), sum(r.goals or 0 for r in l), sum(r.assists or 0 for r in l), round(statistics.mean(ns), 2) if ns else None]
            del q["nof"]
    return q

def historico_de(s, uids):
    """Temporadas passadas só destes jogadores: montar o histórico de todos (1 milhão de linhas) seria lento."""
    from fmsave import _save
    original = getattr(_save, "build_history", None)
    if original is None: return [r for r in s.player_season_history() if r.player_uid in uids]
    def so_estes(index, archive, selectors, players, *a, **k): return original(index, archive, selectors, {u: p for u, p in players.items() if u in uids}, *a, **k)
    _save.build_history = so_estes
    try: return list(s.player_season_history())
    finally: _save.build_history = original

RESPOSTA = {}     # (jogador, time, início) -> 1 esperando o jogador, 2 aceitou, 3 recusou
EMPRESTIMO = {}   # (jogador, time, início) -> fim do empréstimo que ainda vai começar
def ler_respostas():
    """O save guarda uma proposta de contrato para cada clube que foi aceito, e não só a que o jogador assinou.
    No FM 27 o fmsave lê a resposta. No FM 26 não, mas ela está no mesmo lugar: 52 bytes antes das cláusulas.
    A data da proposta, 20 bytes antes, confirma o lugar; se não fizer sentido, nada é anotado."""
    from fmsave.readers.contracts import ContractDecoder as C
    if getattr(C, "_central", 0): return
    decodificar, registro, bloco, atual = C.decode, C.decode_chain_record, C._locate_block, [None]; C._locate_tail; C._locate_clause_base; C._locate_clause_base_fallback
    def decode(self, db, inicio, fim, ultimo, pindex, uid, *a, **k):
        atual[0] = uid
        try: return decodificar(self, db, inicio, fim, ultimo, pindex, uid, *a, **k)
        finally: atual[0] = None
    def decode_chain_record(self, db, onde, *a, **k):
        r = registro(self, db, onde, *a, **k)
        try:
            if atual[0] is not None and not r[6] and r[4] and r[4] > self.clock:      # sem termos, com a marca e o fim no bloco, é empréstimo: a mesma regra com que o fmsave acha o empréstimo atual
                b = bloco(self, db, onde)
                if b and b[0] == 0xFFFFFFFF and b[1] and b[1] > r[4]: EMPRESTIMO[atual[0], r[2], r[4]] = b[1]
            if atual[0] is not None and r[6] and r[4] and r[4] > self.clock:
                cauda = self._locate_tail(db, onde); base = (self._locate_clause_base(db, cauda) or self._locate_clause_base_fallback(db, cauda))[0]
                d, ano = struct.unpack_from("<HH", db, base - 20); dia = datetime.date(ano, 1, 1) + datetime.timedelta((d & 0x1FF) - 1)
                if 0 <= (self.clock - dia).days <= 1500 and db[base - 52] in (1, 2, 3): RESPOSTA[atual[0], r[2], r[4]] = db[base - 52]
        except Exception: pass
        return r
    C.decode, C.decode_chain_record, C._central = decode, decode_chain_record, 1

def oferta(p, e):
    """Resposta do jogador: a do fmsave (FM 27) ou a nossa. None = não deu para ler."""
    r = e.offer_status.raw if e.offer_status is not None else None
    return r if r in (1, 2, 3) else RESPOSTA.get((p.uid, e.team_id, e.start))
def recusaram(L):
    """Quem recusou um contrato com o clube treinado e ainda aparece no save."""
    c = L["clubes"].get(L["meu"]); times = {t.team_id for t in c.teams} if c else set()
    return {u for (u, t, _), r in RESPOSTA.items() if r == 3 and t in times} | {p.uid for p in L["todos"] for e in futuros(p, L["data"]) if e.club_uid == L["meu"] and L["meu"] is not None and oferta(p, e) == 3}
def futuros(p, data): return [e for e in p.contract.chain or () if e.start and e.start > data] if p.contract else []
def acordos(p, data, fm27):
    """Contratos que o jogador já aceitou e que começam depois da data do save. Resposta ilegível conta como aceita só no FM 26.
    Empréstimo não entra: não é contrato com o clube."""
    return [e for e in futuros(p, data) if e.has_terms and ((r := oferta(p, e)) == 2 or r is None and not fm27)]
def marcados(p, data):
    """Empréstimos já combinados que ainda vão começar: [(registro, fim)]."""
    return [(e, f) for e in futuros(p, data) if not e.has_terms and (f := EMPRESTIMO.get((p.uid, e.team_id, e.start)))]
def estendido(p, data):
    """Novo fim do empréstimo, quando o jogador já combinou continuar no time em que está emprestado."""
    return max((f for e, f in marcados(p, data) if p.on_loan and e.team_id == p.team_id), default=None)
def mudancas(p, data, fm27):
    """Tudo que muda o jogador de time: contratos assinados e empréstimos para outro time. Extensão de empréstimo não é mudança."""
    return acordos(p, data, fm27) + [e for e, _ in marcados(p, data) if e.team_id != p.team_id]

def propostas_do_jogo(s, rel):
    """Só no FM 27: propostas em andamento que envolvem o clube treinado."""
    def f():
        out = []
        for o in s.transfer_offers(): out.append(dict(u=o.player_uid, n=o.player_name, de=o.seller_club_name, para=o.buyer_club_name, para_uid=o.buyer_club_uid, v=o.fee, emp=0, st=o.status.raw, dia=o.submitted_on.isoformat() if o.submitted_on else None))
        for o in s.loan_offers(): out.append(dict(u=o.player_uid, n=o.player_name, de=o.lender_club_name, para=o.borrower_club_name, para_uid=o.borrower_club_uid, v=None, emp=1, st=o.status.raw, dia=None))
        return out
    return tentar("propostas_em_andamento", f, None, rel)

def preparar_linhas(L):
    """Uma linha por jogador: a passagem com mais minutos na temporada."""
    melhor = {}
    for r in L["stats"]:
        if r.player_uid in L["jog"] and (r.player_uid not in melhor or r.minutes > melhor[r.player_uid].minutes): melhor[r.player_uid] = r
    tem_dist = any(r.distance_km for r in melhor.values()); g0 = genero(L["clubes"].get(L["meu"])) or 0
    out = {}
    for uid, r in melhor.items():
        p, c = L["jog"][uid], L["clubes"].get(r.club_uid); g = genero(c)
        pos = set(p.natural_positions or ()) or set(p.accomplished_positions or ())
        out[uid] = dict(uid=uid, r=r, vale=bool(r.possession_won and (r.distance_km or not tem_dist) and (g is None or g == g0)), funcoes=[g for g in N.P if pos & N.LUGARES[g]])
    return out

def capacidade(p): return p.ability.current if p.ability is not None else None

def virada(L, alvo, outros):
    """Cada país zera as estatísticas num dia. Quando um já está na temporada nova, os que ainda guardam a anterior ficam de fora, senão as notas misturam as duas.
    O começo e o fim de cada temporada vêm do calendário de jogos do save, então vale para ligas de ano civil e para as que cruzam o ano.
    alvo = país -> times das ligas usadas; outros = países só da aba Jovens. Devolve (atrasados, zerados, alguma temporada cruza o ano)."""
    temporadas, feitos, minutos, donos = defaultdict(dict), defaultdict(list), defaultdict(float), defaultdict(set)
    for d, ano, jogado, a, b, pais, *_ in L["jogos"]:
        if jogado: feitos[a].append(d); feitos[b].append(d)
        if pais is None or ano is None: continue
        x = temporadas[pais].setdefault(ano, [d, d, 0, 0]); x[0] = min(x[0], d); x[1] = max(x[1], d); x[2 + bool(jogado)] += 1
    for r in L["stats"]:
        minutos[r.team_id] += r.minutes / 990; c = L["clubes"].get(r.club_uid)
        if c is not None: donos[L["paises"].get(c.nation_id)].add(r.team_id)
    comeco, fim, zerados, cruza = {}, {}, set(), False
    for pais in set(alvo) | set(outros):
        T, times = temporadas.get(pais, {}), alvo.get(pais) or donos.get(pais); anos = sorted(a for a, x in T.items() if x[3] and x[2] + x[3] >= 20)      # calendário com meia dúzia de jogos não diz quando a temporada começa nem acaba
        if not anos or not times: continue
        ini, ult, faltam, _ = T[anos[-1]]; prox = min((a for a in T if a > anos[-1]), default=None)
        jogou = statistics.median(sum(d >= ini for d in feitos[k]) for k in times); tem = statistics.median(minutos.get(k, 0) for k in times)
        if pais in alvo: cruza |= ini.year != ult.year
        if len(anos) > 1 and tem > 1.6 * jogou + 10: fim[pais] = T[anos[-2]][1]       # a nova já começou, mas os números ainda são da anterior
        elif faltam: comeco[pais] = ini
        elif jogou >= 5 and tem < .5 * jogou:
            if pais in alvo: zerados.add(pais); comeco[pais] = T[prox][0] if prox else L["data"]
        else: fim[pais] = ult
    return {p for p, f in fim.items() if any(c > f for q, c in comeco.items() if q in alvo)}, zerados, cruza

def times_do_calendario(L, cand):
    """Competição -> {time: (clube, jogos)} da temporada que vale, só para liga em que todos se enfrentam.
    O save guarda pedaços de tabelas da temporada passada e, às vezes, parte a atual: quem subiu ou caiu aparece em duas ligas, e outros somem.
    Vale a temporada mais nova que já começou em alguma liga do país; assim a segunda divisão acompanha a primeira mesmo que comece meses depois."""
    times, rivais = defaultdict(dict), defaultdict(lambda: defaultdict(set)); comecou, g0 = {}, genero(L["clubes"].get(L["meu"])) or 0
    for _, ano, jogado, a, b, pais, d, ca, cb in L["jogos"]:
        if d not in cand or ano is None or pais is None or a is None or b is None: continue
        if any(genero(L["clubes"].get(c)) not in (None, g0) for c in (ca, cb)): continue
        for x, y, c in ((a, b, ca), (b, a, cb)):
            rivais[d, ano][x].add(y); times[d, ano][x] = (c, times[d, ano].get(x, (c, 0))[1] + bool(jogado))
    cheias = {k for k, r in rivais.items() if len(r) >= 8 and statistics.median(map(len, r.values())) >= .9 * (len(r) - 1)}      # copa, estadual e liga em zonas não passam
    for d, ano in cheias:
        if any(j for _, j in times[d, ano].values()): comecou[cand[d][0]] = max(ano, comecou.get(cand[d][0], ano))
    vale = {}
    for d, ano in cheias:
        if ano <= comecou.get(cand[d][0], ano - 1): vale[d] = max(ano, vale.get(d, ano))
    return {d: times[d, ano] for d, ano in vale.items()}

def ligas_do_save(L, lin, cfg, memo={}):
    """Descobre as ligas nacionais pelas tabelas: o save não guarda nomes de competições.
    De cada time vale a competição com a maior tabela única (desempate: mais jogos), o que separa liga de estadual e de copa em grupos."""
    comp, todos = defaultdict(dict), defaultdict(set); maior = Counter(); g0 = genero(L["clubes"].get(L["meu"])) or 0
    for d, rows in L["tabelas"]:
        todos[d] |= {r[0] for r in rows}
        if len(rows) < 5: continue          # fase final, triangular, grupo de copa
        maior[d] = max(maior[d], len(rows))
        for t, c, slot, j in rows:
            if slot in (None, 0) and genero(L["clubes"].get(c)) in (None, g0): comp[d][t] = (c, max(j, comp[d].get(t, (0, 0))[1]))
    det = Counter(j["r"].team_id for j in lin.values() if j["vale"]); cand = {}; antes = memo.get("ligas", {}); minutos = defaultdict(int)
    for r in L["stats"]: minutos[r.team_id] += r.minutes / 11
    for d, ts in comp.items():
        pais = Counter(L["clubes"][c].nation_id for c, _ in ts.values() if c in L["clubes"]).most_common(1)
        if len(ts) < 8 or maior[d] < 8 or not pais or pais[0][1] < .8 * len(ts): continue     # pequeno demais ou internacional
        cand[d] = (pais[0][0], ts, statistics.mean(j for _, j in ts.values()))
    for d, ts in times_do_calendario(L, cand).items():      # o calendário corrige quem está em cada liga
        if set(ts) == set(cand[d][1]): continue      # nada a corrigir: a tabela conta também os jogos contra times B
        cand[d] = (cand[d][0], ts, statistics.mean(j for _, j in ts.values())); maior[d] = len(ts); todos[d] = set(ts)
    # liga em zonas: no fim da temporada o save pode pôr uma das zonas em outra competição, mas os times seguem nas tabelas pequenas da liga
    for z in sorted(cand, key=lambda d: len(todos[d])):
        for d in [d for d in cand if d != z and cand[d][0] == cand[z][0] and len(todos[d]) > len(todos[z])]:
            tz = set(cand[z][1])
            if len(tz & todos[d]) >= .8 * len(tz) and len(tz & set(cand[d][1])) <= .2 * len(tz):
                ts = cand[z][1] | cand[d][1]; cand[d] = (cand[d][0], ts, statistics.mean(j for _, j in ts.values())); maior[d] += maior[z]; del cand[z]; break
    dono = {}
    for d in sorted(cand, key=lambda d: (maior[d], cand[d][2])):
        for t in cand[d][1]: dono[t] = d
    # uma liga forçada em config.json vence a escolha automática
    for d in cand:
        if cfg["ligas"].get(str(d), {}).get("usar"):
            for t in cand[d][1]: dono[t] = d
    out = {}
    for d, (pais, ts, jogos) in cand.items():
        meus = [t for t, x in dono.items() if x == d]; com = [t for t in meus if det[t] >= 8]
        aj = cfg["ligas"].get(str(d), {})
        if not aj.get("usar") and str(d) not in antes and (len(meus) < .6 * len(ts) or len(com) < .6 * len(ts)): continue
        a = [(capacidade(L["jog"][j["uid"]]), j["r"].minutes) for j in lin.values() if j["vale"] and dono.get(j["r"].team_id) == d]
        a = [(x, m) for x, m in a if x]
        nivel = sum(x * m for x, m in a) / sum(m for _, m in a) if a else None
        if str(d) in antes and (not meus or statistics.median(minutos.get(t, 0) for t in meus) < 1000): nivel = antes[str(d)]["nivel"] or nivel      # poucos jogos: vale o nível da temporada passada
        nomes = [L["clubes"][ts[t][0]].short_name or L["clubes"][ts[t][0]].name for t in meus if ts[t][0] in L["clubes"]]
        np = L["paises"].get(pais, "?"); certo = LEAGUES.get(d, "")
        out[d] = dict(times=meus, clubes=nomes, nivel=nivel, jogos=round(jogos), pais=np, usar=aj.get("usar"), meu=any(ts[t][0] == L["meu"] for t in meus),
                      nome=aj.get("nome") or (certo if certo.startswith(np) else None))
    for k, a in antes.items():      # entre temporadas a tabela de uma liga pode sumir do save
        d = int(k) if k.lstrip("-").isdigit() else k; aj = cfg["ligas"].get(k, {})
        if d not in out and isinstance(d, int): out[d] = dict(times=[x for x in a["times"] if x not in dono], clubes=a["clubes"], nivel=a["nivel"], jogos=0, pais=a["pais"], usar=aj.get("usar"), meu=False, nome=aj.get("nome") or a["nome"])
    ordem = sorted(out, key=lambda d: (-bool(out[d]["usar"]), -out[d]["meu"], -(out[d]["nivel"] or 0)))
    conta = Counter()
    for d in sorted(out, key=lambda d: -(out[d]["nivel"] or 0)):
        conta[out[d]["pais"]] += 1
        if not out[d]["nome"]: out[d]["nome"] = f"{out[d]['pais']} - liga {conta[out[d]['pais']]}"
    vistos = Counter(x["nome"] for x in out.values())
    for d, x in out.items():
        if vistos[x["nome"]] > 1: x["nome"] += f" ({d})"
    ativos = [d for d in ordem if out[d]["usar"] is not False][:cfg["max_ligas"]]
    for d in out: out[d]["usar"] = d in ativos
    if not out and lin:      # sem tabelas: junta por país do clube
        por = defaultdict(list)
        for j in lin.values():
            c = L["clubes"].get(j["r"].club_uid)
            if j["vale"] and c is not None: por[L["paises"].get(c.nation_id, "?")].append(j)
        for k, (np, js) in enumerate(sorted(por.items(), key=lambda x: -len(x[1]))[:cfg["max_ligas"]]):
            if len(js) < 50: continue
            a = [(capacidade(L["jog"][j["uid"]]), j["r"].minutes) for j in js]; a = [(x, m) for x, m in a if x]
            out[f"pais-{k}"] = dict(times=list({j["r"].team_id for j in js}), clubes=[], nivel=sum(x * m for x, m in a) / sum(m for _, m in a) if a else None, jogos=0, pais=np, usar=True, meu=False, nome=np)
    return out

def ligas_nacionais(L):
    """Time -> liga, no mundo todo: entre as tabelas do time, a maior em que quase todos são do mesmo país."""
    pais = {r[0]: L["clubes"][r[1]].nation_id for _, rows in L["tabelas"] for r in rows if r[1] in L["clubes"]}; melhor = {}
    for d, rows in L["tabelas"]:
        n = [pais.get(r[0]) for r in rows]
        if len(n) < 8 or n.count(max(set(n), key=n.count)) < .8 * len(n): continue
        for r in rows:
            if len(n) > melhor.get(r[0], (0, 0))[0]: melhor[r[0]] = (len(n), d)
    return {t: d for t, (_, d) in melhor.items()}

def nome_clube(L, e): c = L["clubes"].get(e.club_uid); return (c and (c.short_name or c.name)) or e.club_name or "?"
def fama(p): return p.reputation.current if p.reputation is not None else 0
def lugares(p): return list((p.natural_positions or ()) + (p.accomplished_positions or ()))
def funcoes_de(p):
    pos = set(p.natural_positions or ()) or set(p.accomplished_positions or ()); return [g for g in N.P if pos & N.LUGARES[g]]

def nomes(p):
    """Nome completo, quando difere do nome curto, e nascimento: distinguem jogadores de mesmo nome."""
    x = {}
    if p.full_name and p.full_name != p.name: x["nc"] = p.full_name
    if p.birth_date: x["nas"] = p.birth_date.isoformat()
    return x

def estilos_da_vaga(x, r, refs, tem_dist):
    """A vaga da tática pode pedir uma posição secundária do jogador: completa o estilo dele nela também."""
    if novos := E.estilos_de(r, [g for g in x.get("tm", {}) if g not in x.get("es", {})], refs, tem_dist): x["es"] = {**x.get("es", {}), **novos}

def paises_de_ano_civil(L):
    """Países em que a temporada mais nova já começada cabe num ano só, pelo calendário do save."""
    T = defaultdict(dict)
    for d, ano, jogado, _, _, pais, *_ in L["jogos"]:
        if pais is None or ano is None: continue
        x = T[pais].setdefault(ano, [d, d, 0, 0]); x[0] = min(x[0], d); x[1] = max(x[1], d); x[2] += 1; x[3] += bool(jogado)
    novas = {pais: max((a for a, x in t.items() if x[2] >= 20 and x[3]), default=None) for pais, t in T.items()}
    return {pais for pais, a in novas.items() if a is not None and T[pais][a][0].year == T[pais][a][1].year}

def negocios_do_jogo(L):
    """Quem vem, quem sai e quem chegou há pouco no clube treinado."""
    if L["meu"] not in L["clubes"]: raise ValueError("nenhum clube treinado neste save")
    data, meu = L["data"], L["meu"]; fora = dict(chegando=[], saindo=[], recentes=[], ofertas=[], propostas=L["ofertas"])
    for p in L["todos"]:
        ct = p.contract; nosso = meu in (p.club_uid, p.loan_parent_club_uid)
        abertas = [e for e in futuros(p, data) if e.club_uid == meu and oferta(p, e) == 1]
        ac = mudancas(p, data, L["fm27"])
        if not ac and not nosso and not abertas: continue
        fim = ct.end if ct else None
        base = dict(**nomes(p), u=p.uid, n=p.name or f"Jogador {p.uid}", i=p.age or 0, pos=lugares(p), clube=p.club_short_name or "Sem clube", v=p.transfer_value)
        vem = [e for e in ac if e.club_uid == meu]; vai = [e for e in ac if e.club_uid != meu]
        if vem and not nosso:
            e = vem[-1]; ate = e.end if e.has_terms else EMPRESTIMO.get((p.uid, e.team_id, e.start)); tipo = "emp" if not e.has_terms else "livre" if p.club_uid is None else "fim" if fim and fim < e.start else "compra"
            fora["chegando"].append(dict(base, dia=e.start.isoformat(), fim=ate.isoformat() if ate else None, sal=e.wage, tipo=tipo, outros=sorted({nome_clube(L, x) for x in vai})))
        elif vai and nosso:
            fora["saindo"].append(dict(base, dia=min(e.start for e in vai).isoformat(), destino=sorted({nome_clube(L, e) for e in vai}), fim=fim.isoformat() if fim else None))
        elif abertas and not nosso: fora["ofertas"].append(dict(base, dia=abertas[-1].start.isoformat(), sal=abertas[-1].wage))
        elif p.club_uid == meu and p.club_join_date and 0 <= (data - p.club_join_date).days <= 180 and ct and (p.age or 0) > 17:
            fora["recentes"].append(dict(base, dia=p.club_join_date.isoformat(), fim=fim.isoformat() if fim else None, sal=ct.wage))
    for k in ("chegando", "saindo", "recentes", "ofertas"): fora[k].sort(key=lambda x: (x["dia"], x["n"]))
    return fora

NAO_SOMA = {"player_uid", "player_name", "kind", "team_id", "club_uid", "club_name", "club_short_name", "team_slot", "average_rating", "season_year", "competition_reference", "minutes_since_last_goal"}
def somar(linhas, escala=1):
    """Junta as linhas de uma temporada numa só; escala reduz os totais (as médias por 90 não mudam)."""
    base = max(linhas, key=lambda r: r.minutes); novo = {}
    for f in dataclasses.fields(base):
        if f.name in NAO_SOMA: continue
        v = [x for r in linhas if isinstance(x := getattr(r, f.name), (int, float))]
        if v: novo[f.name] = sum(v) * escala
    n = sum(r.rated_appearances or 0 for r in linhas if r.average_rating)
    novo["average_rating"] = sum(r.average_rating * (r.rated_appearances or 0) for r in linhas if r.average_rating) / n if n else None
    return dataclasses.replace(base, **novo)

def peso_de_qualquer_liga(L, tabela, pesos, liga, base, memo={}, cedo=False):
    """O mesmo peso por liga, para qualquer país. Time sem tabela usa a qualidade do próprio time; sem isso, a liga mais fraca do país."""
    por_liga, por_time, pais_liga = defaultdict(lambda: [0, 0]), defaultdict(lambda: [0, 0]), defaultdict(set); g0 = genero(L["clubes"].get(L["meu"])) or 0
    for r in L["stats"]:
        p, c = L["jog"].get(r.player_uid), tabela.get(r.team_id); x = capacidade(p) if p else None
        if not x: continue
        for d in [por_time[r.team_id]] + ([por_liga[c]] if c is not None else []): d[0] += x * r.minutes; d[1] += r.minutes
        k = L["clubes"].get(r.club_uid)
        if c is not None and k and genero(k) in (None, g0): pais_liga[k.nation_id].add(c)
    media = lambda d: round(d[0] / d[1] / base, 2) if d[1] and base else None
    ligas = memo.get("mundo", {}) | {str(c): m for c in por_liga if (m := media(por_liga[c]))}; passado = memo.get("times", {})      # parados: vale a temporada passada
    def peso(r):
        if not base: return 1.0            # sem capacidade no save, todas as ligas pesam igual
        if r.team_id in liga: return pesos[liga[r.team_id]]
        c = tabela.get(r.team_id); k = L["clubes"].get(r.club_uid)
        return ligas.get(str(c)) or passado.get(str(r.team_id)) or media(por_time[r.team_id]) or min((ligas[str(x)] for x in pais_liga.get(k.nation_id if k else None, ()) if str(x) in ligas), default=None) or 0.5
    times = {str(k): peso(r) for k, r in {r.team_id: r for r in L["stats"]}.items()}
    return peso, ligas, times | passado if cedo else passado | times

def montar_livres(L, cfg, tem_dist, avaliar, peso_time, tipico_ref, refs_estilo, encaixe, cruza=False):
    """Sem time e sem contrato com clube. O sexo vem dos clubes por onde passou; sem nenhum clube conhecido, fica de fora."""
    if L["historico"] is None: raise ValueError("o save não entregou as temporadas passadas")
    hist, sexo, com, sem = defaultdict(list), defaultdict(set), [], defaultdict(list); g0 = genero(L["clubes"].get(L["meu"])) or 0
    for r in L["historico"]:
        g = genero(L["clubes"].get(r.club_uid))
        if g is not None: sexo[r.player_uid].add(g)
        if r.minutes and r.kind.value in ("league", "cup", "continental"): hist[r.player_uid].append(r)
    for uid, p in L["sem_clube"].items():
        if sexo[uid] != {g0}: continue
        h, funcoes, temporada = hist[uid], funcoes_de(p), None
        a = L["data"].year      # logo depois da virada, a última temporada completa pode ser a de dois anos antes
        for ano in (a, a - 1, a - 2)[:3 if L["data"].month <= (7 if cruza else 2) else 2]:
            l = [r for r in h if r.season_year == ano]
            if sum(r.minutes for r in l) >= cfg["minutos_livre"]: temporada = l; break
        u = max(temporada, key=lambda r: r.minutes) if temporada else max(h, key=lambda r: (r.season_year, r.minutes), default=None)
        x = dict(**nomes(p), u=uid, n=p.name or f"Jogador {uid}", i=p.age or 0, nac=L["paises"].get(p.nation_id), pos=lugares(p), clube="Sem clube", v=None, fim=None, liga=None, livre=1,
                 ult=(u.club_short_name or u.club_name) if u else None, ano=u.season_year if u else None, min=0, gol=0, ast=0, nm=None, f={}, g=funcoes, rep=fama(p))
        if u:
            t = somar(temporada or [r for r in h if r.season_year == u.season_year]); x.update(min=t.minutes, gol=t.goals or 0, ast=t.assists or 0, nm=round(t.average_rating, 2) if t.average_rating else None)
            if es := E.estilos_de(t, funcoes, refs_estilo, tem_dist): x["es"] = es
            if temporada and t.possession_won and (t.distance_km or not tem_dist):
                x["peso"] = peso_time(u); x["f"] = avaliar(somar(temporada, min(1, tipico_ref / t.minutes)), funcoes, x["peso"], t); x.update(encaixe(t, p, x["peso"])); estilos_da_vaga(x, t, refs_estilo, tem_dist)
        if x["f"]: com.append(x)
        else:
            for g in funcoes: sem[g].append(x)
    fora = {x["u"]: x for g in sem for x in sorted(sem[g], key=lambda x: -(x["rep"] or 0))[:cfg["livres_sem_nota"]]}
    return com + list(fora.values())

def clausulas(p, data, mesmo):
    """Cláusulas de rescisão, em libras. mesmo = o clube dele é do mesmo país que o seu. mu = a menor que vale hoje para o seu clube; mp = até quando, se tiver prazo;
    mo = as outras, que só valem com condição: [tipo, valor, até quando]. Os tipos: reb = se o clube cair, acesso = se não subir, acima = clube do país em divisão acima,
    pais = só clubes do país dele, fora = só clubes de outro país. O código 0 (cláusula geral) é "falso" em Python: o teste tem de ser com None."""
    ct = p.contract
    if not ct: return {}
    vale, outras = [], []
    for c in ct.clauses or ():
        k = c.kind.raw
        if k not in (0, 1, 2, 16, 17, 18) or not c.value: continue
        fim = ct.start + datetime.timedelta(c.parameter) if k in (0, 17, 18) and c.parameter and ct.start else None   # prazo em dias, contado do início do contrato (na geral o fmsave não confirma, mas as datas caem nos mesmos dias do ano)
        if fim and fim < data: continue
        if k == 0 or k == (18 if mesmo else 16): vale.append((c.value, fim.isoformat() if fim else None))
        else: outras.append([{1: "reb", 2: "acesso", 16: "fora", 17: "acima", 18: "pais"}[k], c.value] + ([fim.isoformat()] if fim else []))
    x = {}
    if vale:
        v, fim = min(vale, key=lambda z: z[0]); x["mu"] = v
        if fim: x["mp"] = fim
    if outras: x["mo"] = outras
    return x

def do_meu_pais(L, p):
    """O dono do jogador é do mesmo país que o seu clube?"""
    c, dono = L["clubes"].get(L["meu"]), L["clubes"].get(p.loan_parent_club_uid) if p.on_loan else None
    return c is not None and (dono.nation_id if dono else p.club_nation_id) == c.nation_id

def brechas(L, cfg, p, multa_baixa):
    """Jeitos baratos de tirar um jovem do clube: [tipo, custo em libras, detalhe]."""
    ct = p.contract
    if not ct: return []
    b, tipo, cl = [], ct.kind.raw if ct.kind else None, ct.clauses or ()
    multa = clausulas(p, L["data"], do_meu_pais(L, p)).get("mu")      # só a que vale hoje, sem condição
    if ct.end is None and not ct.wage: b.append(["amador", 0, None])
    elif tipo == 3: b.append(["base", None, None])
    if ct.end and (ct.end - L["data"]).days <= cfg["dias_fim"] and not any(e.club_uid == p.club_uid for e in acordos(p, L["data"], L["fm27"])):
        x = next((x for x in cl if x.kind.raw == 22), None); b.append(["fim", 0, (x.parameter or 1) if x else 0])   # 22 = o clube pode estender
    if multa and multa <= multa_baixa: b.append(["multa", multa, None])
    return b

def montar_jovens(L, cfg, paises_ok, tem_dist, minimo, base_cap, peso_time, referencia, avaliar, acertado, vindo, obs, multa_baixa, estilo_antes, cedo, cortes):
    """Jovens com um jeito barato de contratar. A nota usa jogos do principal, da base e não oficiais, e compara só jovens entre si."""
    K, data, paises, clubes, meu = fmsave.SeasonStatsKind, L["data"], L["paises"], L["clubes"], L["meu"]; g0 = genero(clubes.get(meu)) or 0
    J = {p.uid: p for p in L["todos"] if p.age and p.age <= cfg["idade_jovem"] and genero(clubes.get(p.club_uid)) == g0 and paises.get(p.club_nation_id) in paises_ok}
    cap = {p.uid: capacidade(p) for p in L["todos"]}; jogos, time_ = defaultdict(list), defaultdict(lambda: [0, 0])
    for r in L["amistosos"]:
        if cap.get(r.player_uid): d = time_[r.team_id]; d[0] += cap[r.player_uid] * r.minutes; d[1] += r.minutes
    for r in L["stats"] + L["amistosos"]:
        if r.player_uid in J: jogos[r.player_uid].append(r)
    nivel = {t: a / m for t, (a, m) in time_.items()}; soma, peso, ref = {}, {}, {}; funcoes = {u: funcoes_de(p) for u, p in J.items()}
    for u, l in jogos.items():
        l = [r for r in l if r.possession_won and (r.distance_km or not tem_dist)]
        if not l: continue
        soma[u] = somar(l); m = sum(r.minutes for r in l)
        peso[u] = sum((peso_time(r) if r.kind == K.OVERALL else nivel.get(r.team_id, 0) / base_cap if base_cap else 1) * r.minutes for r in l) / m
    bons = [u for u in soma if soma[u].minutes >= minimo]
    for g in N.P:
        b = [N.metricas(g, soma[u]) for u in bons if g in funcoes[u]]
        if len(b) > 5: ref[g] = referencia(g, b)
    refs_estilo = E.referencias({g: [soma[u] for u in soma if soma[u].minutes >= max(minimo, E.MINUTOS_ESTILO) and g in funcoes[u]] for g in N.P}, estilo_antes, cedo)
    medio = statistics.mean(peso[u] for u in bons) if bons else 1; lista, gerais = [], set()      # gerais = multa baixa só pela cláusula geral: têm um limite próprio por posição, para não tirar a vaga de ninguém
    amadores, registro = L["onde"] or ((), {}); civis = paises_de_ano_civil(L); partes = {}
    def inicio(p):      # começo da temporada no país do clube: 1º de janeiro ou 1º de julho
        civil = paises.get(p.club_nation_id) in civis or paises.get(p.club_nation_id) in Q.ANO_CIVIL
        return datetime.date(data.year if civil or data.month >= 7 else data.year - 1, 1 if civil else 7, 1)
    if L["onde"]: partes = {u: partes_do_jovem(jogos.get(u, ()), p.club_uid in amadores, registro.get(u), inicio(p)) for u, p in J.items()}
    def grupo(u):      # 2 = firme no profissional, 1 = começando, 0 = só base ou amistosos
        q = partes[u].get("pro"); return 0 if not q else 2 if q[0] >= max(minimo, cortes[paises.get(J[u].club_nation_id)]) and (q[4] or 0) >= MEDIA_FIRME else 1
    for u, p in J.items():
        if (meu is not None and meu in (p.club_uid, p.loan_parent_club_uid)) or p.on_loan: continue
        ct = p.contract; bre = brechas(L, cfg, p, multa_baixa); ac = acertado(p)
        solto = bool(bre) and not acordos(p, data, L["fm27"]); firme = bool(partes) and grupo(u) == 2
        preso = firme and not solto and not ac and u not in vindo and not (bre and u in obs)      # firme no profissional, sem saída barata
        if u not in obs and (not solto or u in vindo) and not preso: continue      # quem já renovou deixou de ser barato
        t = soma.get(u); entrou = ct.chain[0].start if ct and ct.chain else None
        x = dict(**nomes(p), u=u, n=p.name or f"Jogador {u}", i=p.age, nac=paises.get(p.nation_id), pos=lugares(p), clube=p.club_short_name or "?", pais=paises.get(p.club_nation_id), v=p.transfer_value,
                 fim=ct.end.isoformat() if ct and ct.end else None, liga=None, jovem=1, min=t.minutes if t else 0, ofi=sum(r.minutes for r in jogos.get(u, ()) if r.kind == K.OVERALL), gol=(t.goals or 0) if t else 0, ast=(t.assists or 0) if t else 0,
                 nm=round(t.average_rating, 2) if t and t.average_rating else None, f={}, g=funcoes[u], rep=fama(p), b=bre, sal=ct.wage if ct else None, ent=entrou.isoformat() if entrou else None)
        if p.birth_date and p.age < 18: x["d18"] = f"{p.birth_date.year + 18}-{p.birth_date:%m-%d}"
        if ac and u not in vindo: x["ac"] = ac
        if u in vindo: x["meu"] = 1
        if partes:
            x.update(gp=grupo(u), pt=partes[u])
            if capacidade(p): x.update(ca=p.ability.current, pa=p.ability.potential)
        if any(b[0] == "multa" for b in bre) and not any(k.kind.raw == (18 if do_meu_pais(L, p) else 16) and k.value and k.value <= multa_baixa for k in ct.clauses or ()): gerais.add(u)
        if preso: x["sb"] = 1; x["b"] = []
        if es := E.estilos_de(t, funcoes[u], refs_estilo, tem_dist): x["es"] = es
        if t and t.minutes >= minimo: x["f"] = avaliar(t, funcoes[u], min(1.5, max(.5, peso[u] / medio)) if medio else 1, None, ref, True); x["peso"] = round(peso[u] / medio, 2) if medio else 1
        lista.append(x)
    fica = {x["u"] for x in lista if x["u"] in obs or x.get("gp") == 2}; n = cfg["por_brecha"]
    for g in N.P:       # os melhores de cada posição em cada brecha; sem nota, os mais conhecidos
        for tipo in ("amador", "base", "fim", "fim0", "multa", "geral"):
            l = [x for x in lista if x["u"] in gerais] if tipo == "geral" else [x for x in lista if any((b[0] == tipo and not (tipo == "multa" and x["u"] in gerais)) or (tipo == "fim0" and b[0] == "fim" and not b[2]) for b in x["b"])]
            fica |= {x["u"] for x in sorted((x for x in l if g in x["f"]), key=lambda x: -x["f"][g][0])[:n]}
            fica |= {x["u"] for x in sorted((x for x in l if not x["f"] and g in x["g"]), key=lambda x: -(x["rep"] or 0))[:n // 3]}
    # fornada de um clube: o dia do último ano em que ao menos 4 garotos de até 17 anos assinaram juntos.
    # Ficam de fora as datas padrão de contrato, que vêm do banco de dados inicial e não de uma fornada
    dias, por_pais, fornadas = defaultdict(Counter), defaultdict(list), []
    for p in J.values():
        e = p.contract.chain[0].start if p.contract and p.contract.chain else None
        if e and p.age <= 17 and 0 <= (data - e).days < 365 and (e.month, e.day) not in ((1, 1), (6, 30), (7, 1)): dias[p.club_uid][e] += 1
    for c, d in dias.items():
        q, k = max(d.items(), key=lambda x: x[1])
        if k >= 4: por_pais[paises.get(clubes[c].nation_id)].append((q, k, clubes[c]))
    for pais, l in por_pais.items():
        if len(l) < 3: continue
        l.sort(key=lambda x: x[0]); k = len(l) // 20
        if (l[len(l) - 1 - k][0] - l[k][0]).days > 60: continue      # espalhado demais para ser uma fornada
        fornadas.append(dict(pais=pais, ini=l[k][0].isoformat(), fim=l[len(l) - 1 - k][0].isoformat(), clubes=len(l), n=sum(x[1] for x in l),
                             top=[[c.short_name or c.name, q.isoformat(), k] for q, k, c in sorted(l, key=lambda x: -(x[2].reputation or 0))[:8]]))
    return [x for x in lista if x["u"] in fica], fornadas, refs_estilo

def multa_limite(cfg):
    """Em libras. Sem escolha da pessoa: perto de 270 mil libras, arredondado na moeda dela."""
    k = cfg["moeda"]["cambio"]
    if cfg["multa_baixa"]: return cfg["multa_baixa"] / k
    v = 270_000 * k; p = 10 ** math.floor(math.log10(v)); return round(v / p) * p / k

def montar(L, save, manuais, cfg, memo={}):
    if not L["stats"] or not L["jog"]: sys.exit("Este save não entregou estatísticas ou jogadores. Rode: central.py diagnostico")
    lin = preparar_linhas(L); ligas = ligas_do_save(L, lin, cfg, memo); jog, jogo, clubes = L["jog"], L["jogo"], L["clubes"]; tem_dist = any(j["r"].distance_km for j in lin.values())
    usadas = {d: x for d, x in ligas.items() if x["usar"]}; liga = {t: x["nome"] for x in usadas.values() for t in x["times"]}
    if not usadas: sys.exit("Nenhuma liga com estatística detalhada neste save. Rode: central.py diagnostico")
    falhas = {}; meu = L["meu"]; c = clubes.get(meu); meu_pais = L["paises"].get(c.nation_id) if c else None
    paises_ok = cfg["paises_jovens"] or sorted({x["pais"] for x in usadas.values()} | ({meu_pais} if meu_pais else set())); alvo = defaultdict(set)
    for x in usadas.values(): alvo[x["pais"]] |= set(x["times"])
    velhos, zerados, cruza = bloco("virada de temporada", lambda: virada(L, alvo, paises_ok), falhas) or (set(), set(), False)
    if velhos:      # os níveis das ligas já foram medidos acima; daqui em diante os números velhos não entram
        atual = lambda r: r.club_uid not in clubes or L["paises"].get(clubes[r.club_uid].nation_id) not in velhos
        L = L | {k: [r for r in L[k] if atual(r)] for k in ("stats", "amistosos")}; lin = preparar_linhas(L)
    minutos = defaultdict(int)
    for r in L["stats"]:
        if r.team_id in liga: minutos[r.team_id] += r.minutes / 11
    tipico = statistics.median(minutos.values()) if minutos else 0; piso = cfg["piso_minutos"]
    minimo = max(piso, round(cfg["parte_dos_minutos"] * tipico / 50) * 50)
    na_liga = [j for j in lin.values() if j["vale"] and j["r"].team_id in liga]
    niveis = {x["nome"]: x["nivel"] for x in usadas.values() if x["nivel"]}
    base = cfg["liga_base"] if cfg["liga_base"] in niveis else max(niveis, key=niveis.get, default="")
    pesos = {x["nome"]: round(x["nivel"] / niveis[base], 2) if x["nivel"] else 1.0 for x in usadas.values()}
    data = L["data"]; neg = bloco("negociações", lambda: negocios_do_jogo(L), falhas)
    vindo = {x["u"] for x in neg["chegando"]} if neg else set(); jog |= {p.uid: p for p in L["todos"] if p.uid in vindo}
    obs = set(jogo or {}) | manuais | vindo; ref = {}
    def referencia(g, am):
        esc = N.escala(am); sc = sorted(N.nota(g, v, esc) for v in am)
        return dict(esc=esc, sc=sc, med=statistics.mean(sc), dp=statistics.pstdev(sc) or 1, col=[sorted(x for x in c if x is not None) for c in zip(*am)])
    for g in N.P:
        am = [N.metricas(g, j["r"]) for j in na_liga if g in j["funcoes"] and j["r"].minutes >= minimo]
        if len(am) > 5: ref[g] = referencia(g, am)
    # livres trazem uma temporada inteira: enquanto a atual está no começo, comparam com a passada
    cedo = tipico < 1000 and bool(memo.get("ref")); ref_livres = memo["ref"] if cedo else ref
    meio = memo["meio"] if cedo else statistics.median([j["r"].minutes for j in na_liga if j["r"].minutes >= minimo] or [minimo])
    refs_estilo = E.referencias({g: [j["r"] for j in na_liga if g in j["funcoes"] and j["r"].minutes >= max(minimo, E.MINUTOS_ESTILO)] for g in N.P}, memo.get("estilo"), cedo)
    def pos(o, x): return round(100 * (bisect.bisect_left(o, x) + bisect.bisect_right(o, x)) / 2 / len(o)) if o else None
    def avaliar(r, funcoes, w, exibir=None, ref=ref, curva=False):
        f = {}
        for g in funcoes:
            if g not in ref: continue
            v, R = N.metricas(g, r), ref[g]; s = N.nota(g, v, R["esc"]); mostra = N.metricas(g, exibir) if exibir else v
            solta = 50 + 15 * (s - R["med"]) / R["dp"]; bruta = max(0, min(100, solta))
            nota = 100 / (1 + math.exp((55 - solta * w) / 16)) if curva else min(100, bruta * w)     # curva: evita vários jovens empatados em 100
            pc = [None if a is None or not c else (100 - pos(c, a) if m[1] < 0 else pos(c, a)) for a, m, c in zip(v, N.P[g], R["col"])]
            f[g] = [round(nota, 1), round(bruta, 1), pos(R["sc"], s), [None if a is None else round(a, 3) for a in mostra], pc]
        return f
    usa, encaixe = None, lambda *a: {}
    if L["taticas"]:
        amostra = {g: [j["r"] for j in na_liga if g in j["funcoes"] and j["r"].minutes >= minimo] for g in N.P}
        usa, encaixe = bloco("tática", lambda: T.avaliador(L["taticas"], amostra), falhas) or (None, encaixe)
    def acertado(p):      # já assinou com outro clube: [clubes, data]
        dono = p.loan_parent_club_uid if p.on_loan and p.loan_parent_club_uid is not None else p.club_uid      # emprestado que assina com o time onde está vai embora: renovação é só com o dono
        a = [e for e in (acordos if dono == meu else mudancas)(p, data, L["fm27"]) if e.club_uid not in (meu, dono)]     # com o seu clube é chegada; com o dono é renovação
        return [", ".join(sorted({nome_clube(L, e) for e in a})), min(e.start for e in a).isoformat()] if a else None
    jogadores = []
    for uid in {j["uid"] for j in na_liga if j["r"].minutes >= piso} | (obs & jog.keys()):
        j, p = lin.get(uid), jog[uid]; r = j["r"] if j else None; ct = p.contract
        x = dict(**nomes(p), u=uid, n=p.name or f"Jogador {uid}", i=p.age or 0, nac=L["paises"].get(p.nation_id, "?"), pos=list((p.natural_positions or ()) + (p.accomplished_positions or ())), clube=p.club_short_name or "Sem clube",
                 v=p.transfer_value, fim=ct.end.isoformat() if ct and ct.end else None, liga=liga.get(r.team_id, "Outra liga") if r else "Outra liga", min=r.minutes if r else 0,
                 gol=(r.goals or 0) if r else 0, ast=(r.assists or 0) if r else 0, nm=round(r.average_rating, 2) if r and r.average_rating else None, f={})
        if meu is not None and meu in (p.club_uid, p.loan_parent_club_uid) or uid in vindo: x["meu"] = 1
        if (a := acertado(p)) and uid not in vindo: x["ac"] = a
        if j and j["vale"]:
            w = pesos.get(x["liga"], min(pesos.values())); x["f"] = avaliar(r, j["funcoes"], w); x.update(encaixe(r, p, w))
            if es := E.estilos_de(r, j["funcoes"], refs_estilo, tem_dist): x["es"] = es
            estilos_da_vaga(x, r, refs_estilo, tem_dist)
        jogadores.append(x)
    base_cap = niveis.get(base); tabela = ligas_nacionais(L); peso_time, mundo, pesos_times = peso_de_qualquer_liga(L, tabela, pesos, liga, base_cap, memo, cedo)
    livres = bloco("livres", lambda: montar_livres(L, cfg, tem_dist, lambda r, f, w, x: avaliar(r, f, w, x, ref_livres), peso_time, meio, refs_estilo, encaixe, cruza), falhas)
    porl = {x["u"]: x for x in livres or []}; jogadores = [porl.get(x["u"], x) if x["clube"] == "Sem clube" else x for x in jogadores]
    for x in livres or []:
        if x["u"] in vindo: x["meu"] = 1
    multa_baixa = multa_limite(cfg)
    min_jovem = max(piso, round(cfg["parte_jovem"] * minimo / 50) * 50)
    def corte(pais):      # cada país joga num calendário: o corte sai das ligas usadas dele; sem nenhuma, vale o geral
        m = [minutos[k] for d, x in usadas.items() if x["pais"] == pais for k in x["times"] if k in minutos]
        return max(PISO_FIRME, round(cfg["parte_jovem"] * cfg["parte_dos_minutos"] * (statistics.median(m) if m else tipico) / 50) * 50)
    cortes = {k: corte(k) for k in paises_ok}
    jv = bloco("jovens", lambda: montar_jovens(L, cfg, paises_ok, tem_dist, min_jovem, base_cap, peso_time, referencia, avaliar, acertado, vindo, obs, multa_baixa, memo.get("estilo_jovem"), cedo, cortes), falhas)
    jovens, fornadas, estilo_jovem = jv or (None, [], memo.get("estilo_jovem")); porj = {x["u"]: x for x in jovens or []}; jogadores = [porj[x["u"]] if not x["f"] and x["u"] in porj else x for x in jogadores]
    todos = {p.uid: p for p in L["todos"]}; listas = list({id(x): x for l in (jogadores, livres or [], jovens or []) for x in l}.values())
    minha = next((x["nome"] for x in usadas.values() if x["meu"]), base)      # o elenco se compara com a própria liga; se ela não foi lida, com a mais forte
    tatica = bloco("tática", lambda: T.resumo(L["taticas"], usa, jogadores, minha, minimo), falhas) if usa else None
    if tatica:      # painel Análise: se falhar, o resto da aba continua
        def cruzar():
            jogou = defaultdict(int)
            for r in L["stats"]: jogou[r.player_uid] += r.minutes
            da_liga = lambda p: p.club_uid in clubes and any(liga.get(k.team_id) == minha for k in clubes[p.club_uid].teams)
            return A.painel(tatica["lista"], meu, todos, jogou, da_liga, carregar(INSTRUCOES, []), {x["u"]: x for x in jogadores if x.get("meu")}, cfg["estilo_de_jogo"])
        tatica["analise"] = bloco("análise da tática", cruzar, falhas)
    emprestados = bloco("emprestados", lambda: Q.montar(L["emprestados"], meu, data, L["stats"], liga, L["paises"], clubes, acertado, nomes, paises_de_ano_civil(L), lambda p: estendido(p, data)), falhas) if L["emprestados"] else None
    if emprestados and tatica and neg:      # o que fazer com cada emprestado; se falhar, a aba continua sem a recomendação
        def recomendar():
            da_minha = {u for u, l in liga.items() if l == minha}; jogou = {r.player_uid for r in L["stats"] if r.team_id in da_minha and r.minutes >= 90}
            R.montar(emprestados, todos, meu, c.nation_id if c else None, lambda u: clubes[u].nation_id if u in clubes else None, [todos[u] for u in jogou if u in todos and todos[u].club_uid != meu],
                     tatica["lista"][0], neg, data, L["verba"] and L["verba"].transfer_budget_remaining, cfg["moeda"])
        bloco("recomendação dos emprestados", recomendar, falhas)
    for x in listas:      # força dos pés, de 1 a 20: [esquerdo, direito]
        p = todos.get(x["u"])
        if p and p.left_foot and p.right_foot: x["pes"] = [p.left_foot, p.right_foot]
    def rescisao():
        for x in listas:
            if (p := todos.get(x["u"])) and not x.get("livre"): x.update(clausulas(p, data, do_meu_pais(L, p)))
        return 1
    com_clausulas = bloco("cláusulas", rescisao, falhas)
    elenco = [k for p in L["todos"] if p.club_uid == meu and p.team_slot == 0 and (k := capacidade(p))] if meu is not None and L["onde"] else []      # régua das estrelas dos jovens
    def marcar():      # estimativa: só anota quem tem algum sinal contra
        quer = I.avaliador(c.reputation if c else None, [p for p in L["todos"] if p.club_uid == meu and p.team_slot == 0])
        for x in listas:
            if not x.get("meu") and x["u"] in todos and (q := quer(todos[x["u"]])): x["q"] = q
        return 1
    interesse = bloco("interesse", marcar, falhas); v = L["verba"]
    met = {g: [[N.E[k][0], N.E[k][2]] for k, _ in N.P[g]] for g in N.P}
    st = save.stat()
    nova = None if cedo or tipico < 1000 or not ref or velhos else dict(ligas={str(d): {k: x[k] for k in ("nome", "nivel", "times", "clubes", "pais")} for d, x in usadas.items()}, ref=ref, pesos=N.P, meio=meio, mundo=mundo, times=pesos_times, estilo=refs_estilo, estilo_jovem=estilo_jovem)
    return dict(versao=8, estilos=E.explicacoes(), minEstilo=E.MINUTOS_ESTILO, save=save.name, mtime=st.st_mtime, data=L["data"].isoformat(), clube=(c.short_name or c.name) if c else "Sem clube", minimo=minimo, tipico=round(tipico),
                base=base, pesos=pesos, metricas=met, jogo=jogo, jogadores=jogadores,
                livres=livres, minLivre=cfg["minutos_livre"], negocios=neg, jovens=jovens, minJovem=min_jovem, idadeJovem=cfg["idade_jovem"], fornadas=fornadas, paisesJovens=paises_ok, meuPais=meu_pais,
                moeda=cfg["moeda"], multaBaixa=multa_baixa, clausulas=com_clausulas, regua=dict(media=round(statistics.mean(elenco), 1), passo=PONTOS_ESTRELA, firme=MEDIA_FIRME, cortes={k: max(min_jovem, v) for k, v in cortes.items()}) if elenco else None, fm27=L["fm27"], falhas=falhas, atrasados=sorted(velhos), zerados=sorted(zerados),
                tatica=tatica, emprestados=emprestados, interesse=interesse, verba=v and dict(mes=v.month.isoformat(), transf=v.transfer_budget_remaining, folha=v.wage_payroll_weekly, teto=v.wage_budget_weekly)), nova

def conferir_identidades(d, carreira):
    """{número: data} dos números que passaram para outra pessoa. O gráfico de antes dessa data era do jogador antigo, e a estrela dele também sai."""
    todos = carregar(QUEM, {}); q = todos.setdefault(carreira, {}); novos = set()
    for x in d["jogadores"] + (d["livres"] or []) + (d["jovens"] or []):
        k, nas = str(x["u"]), x.get("nas")
        if not nas: continue
        if k not in q: q[k] = [nas]
        elif q[k][0] != nas and d["data"] >= (q[k][1] if len(q[k]) > 1 else ""): q[k] = [nas, d["data"]]; novos.add(x["u"])
    obs = carregar(OBS, {"uids": []})
    if novos & {int(u) for u in obs["uids"]}: gravar(OBS, obs | {"uids": [u for u in obs["uids"] if int(u) not in novos]})
    gravar(QUEM, todos); return {k: v[1] for k, v in q.items() if len(v) > 1}

def guardar_recusas(d, novas, carreira, trocados):
    """{jogador: data do save em que a central viu}. Se o número passou para outra pessoa, a recusa antiga não vale."""
    todas = carregar(RECUSAS, {}); r = todas.setdefault(carreira, {})
    for u in novas: r.setdefault(str(u), d["data"])
    for u in trocados:
        if (r.get(u) or d["data"]) < trocados[u]: r.pop(u, None)
    gravar(RECUSAS, todas)
    for x in d["jogadores"] + (d["livres"] or []) + (d["jovens"] or []):
        if r.get(str(x["u"]), "9") <= d["data"] and not x.get("meu"): x["rec"] = r[str(x["u"])]

def melhor_nota(x): return max((f[0] for f in x["f"].values()), default=None)

def gerar(save, cfg):
    avisar(f"Lendo {save.name}")
    marcados = carregar(OBS, {"uids": []}); manuais = {int(u) for u in marcados["uids"]}; L = ler(save, manuais, cfg)
    chave = f"id {L['carreira']}" if L["carreira"] else re.sub(r"\s*\(v\d+\)$", "", save.stem)     # mesma carreira, mesmo gráfico
    memorias = carregar(MEMO, {}); memo = memorias.get(chave, {})
    if memo.get("data", "") > L["data"].isoformat(): memo = {}       # save mais antigo que a memória
    if memo and memo.get("pesos") != json.loads(json.dumps(N.P)): memo = {}      # pesos mudaram: as médias guardadas não servem
    d, nova = montar(L, save, manuais, cfg, memo)
    if nova: gravar(MEMO, {chave: nova | {"data": d["data"]}})      # só a carreira atual
    trocados = conferir_identidades(d, chave); guardar_recusas(d, recusaram(L), chave, trocados); marcados = carregar(OBS, marcados)
    todos = carregar(HIST, {}); h = todos.setdefault(chave, {})
    h[d["data"]] = {str(x["u"]): [x["min"], melhor_nota(x), x["v"], x["gol"], x["nm"], x["clube"]] for x in d["jogadores"]}
    for k in sorted(h)[:-60]: del h[k]
    gravar(HIST, todos)
    datas = sorted(k for k in h if k <= d["data"])[-cfg["saves_no_grafico"]:]; d["datas"] = datas
    for x in d["jogadores"]: x["h"] = [[i] + h[k][str(x["u"])] for i, k in enumerate(datas) if str(x["u"]) in h[k] and k >= trocados.get(str(x["u"]), "")]
    for x in d["jogadores"]:      # minutos que caem são temporada nova: o gráfico e as variações recomeçam ali
        x["h"] = x["h"][max((i for i in range(1, len(x["h"])) if x["h"][i][1] < .8 * x["h"][i - 1][1]), default=0):]
    gravar(DADOS, d)
    js = json.dumps({"dados": d, "obs": marcados}, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    vaga = '<script type="application/json" id="embutido"></script>'; tela = TELA.read_text(encoding="utf-8")
    if vaga not in tela: sys.exit("central.html foi alterado: falta o lugar dos dados")
    gravar_texto(LOCAL, tela.replace(vaga, vaga.replace("></", f">{js}</")))
    avisar(f"Pronto: {d['data']}, {len(d['jogadores'])} jogadores, {len(d['pesos'])} ligas, mínimo {d['minimo']} min, observados no jogo: {'não lidos' if d['jogo'] is None else len(d['jogo'])}")
    if d["atrasados"]: avisar(f"Fora até a temporada nova começar no save: {', '.join(d['atrasados'])}")
    conta = lambda x: "não lidos" if x is None else len(x)
    avisar(f"Livres: {conta(d['livres'])}, jovens: {conta(d['jovens'])}, chegando: {conta(d['negocios'] and d['negocios']['chegando'])}, moeda: {d['moeda']['simbolo']}{'' if d['moeda']['conferida'] else ' (ainda não conferida)'}")
    if d["tatica"]:
        falta = sorted({k for t in d["tatica"]["lista"] for v in t["vagas"] for k in v["falta"]})
        avisar(f"Táticas: {', '.join(t['nome'] for t in d['tatica']['lista'])}" + (f". Papéis sem nome: {', '.join(falta)}" if falta else ""))
    else: avisar("Táticas: não lidas")
    avisar(f"Tela: {LOCAL}")

def arredonda_bem(valores, r):
    """Quantos valores viram número redondo (2 algarismos) com este câmbio."""
    n = 0
    for v in valores:
        x = v * r; u = 10 ** (math.floor(math.log10(x)) - 1); n += abs(x / u - round(x / u)) * u <= max(.6 * r, 3e-5 * x)
    return n

def acertar_moeda(cfg, a):
    """O jogo mostra o salário na moeda da pessoa; o save guarda libras por semana. A divisão dá o câmbio, e as multas redondas dão as casas finas."""
    if len(a) < 3: sys.exit('Uso: central.py moeda R$ "Nome do jogador" 45000 [mes|semana|ano]')
    simbolo, nome, mostrado = a[0], a[1].lower(), float(a[2]); periodo = next((x for x in a[3:] if x in ("mes", "semana", "ano")), "mes")
    save = achar_save(cfg, next((x for x in a[3:] if x.lower().endswith(".fm")), None))
    with warnings.catch_warnings(): warnings.simplefilter("ignore"); L = ler(save, set(), cfg)
    achados = [p for p in L["todos"] if p.contract and p.contract.wage and nome in (p.name or "").lower()]
    do_clube = [p for p in achados if L["meu"] is not None and p.club_uid == L["meu"]]; achados = do_clube or achados
    if len(achados) != 1: sys.exit(f"Achei {len(achados)} jogadores com esse nome e com salário. Use o nome completo de alguém do seu elenco.")
    vezes = {"semana": 1, "mes": 52 / 12, "ano": 52}[periodo]; perto = mostrado / (achados[0].contract.wage * vezes)
    if simbolo == "£" and abs(perto - 1) < .03: r, certo = 1.0, True
    else:
        # as multas do próprio elenco foram negociadas na moeda da pessoa, então ficam redondas só com o câmbio certo
        multas = [x.value for p in L["todos"] if p.contract and L["meu"] is not None and p.club_uid == L["meu"] for x in p.contract.clauses or () if x.value and x.value >= 20_000 and x.kind.label and "RELEASE" in x.kind.label.name]
        r, certo = perto, False
        if len(multas) >= 8:
            grade = [perto * (1 + k * 2e-5) for k in range(-1500, 1501)]; pontos = [arredonda_bem(multas, x) for x in grade]; m = max(pontos)
            longe = [n for x, n in zip(grade, pontos) if abs(x / grade[pontos.index(m)] - 1) > 2e-3]
            if m >= max(5, .15 * len(multas), 2 * max(longe, default=0)): r, certo = statistics.mean(x for x, n in zip(grade, pontos) if n == m), True
    c = carregar(CONFIG, {}); c["moeda"] = {"simbolo": simbolo, "cambio": round(r, 6), "salario": periodo, "conferida": True}; gravar(CONFIG, c, indent=1)
    avisar(f"{achados[0].name}: {achados[0].contract.wage} libras por semana no save. Câmbio gravado: 1 libra = {simbolo} {r:.6g} " + ("(confirmado por valores redondos do jogo)" if certo else "(aproximado, só por este salário)"))

def diagnostico(save, cfg):
    """Só contagens, nomes de clubes e ligas. Nada é enviado."""
    with warnings.catch_warnings(record=True) as av:
        warnings.simplefilter("always"); L = ler(save, set(), cfg)
    lin = preparar_linhas(L); ligas = ligas_do_save(L, lin, cfg); rel = L["rel"]; bons = [j for j in lin.values() if j["vale"] and j["r"].minutes >= 90]
    c = L["clubes"].get(L["meu"]); cob = lambda f, xs: round(100 * sum(f(x) is not None for x in xs) / len(xs)) if xs else 0
    ps = [L["jog"][j["uid"]] for j in bons]
    rel |= {"fmsave": fmsave.__version__, "save": save.name, "data_no_jogo": L["data"].isoformat(), "clube": c.name if c else None, "jogadores_com_detalhe": len(bons),
            "preenchido_%": {"nome": cob(lambda p: p.name, ps), "idade": cob(lambda p: p.age, ps), "valor": cob(lambda p: p.transfer_value, ps), "capacidade": cob(capacidade, ps), "posicoes": cob(lambda p: p.natural_positions or None, ps)},
            "estatisticas_vazias": sorted({N.E[k][0] + f" ({g})" for g in N.P for k, _ in N.P[g] if not any(N.E[k][1](j["r"]) is not None for j in bons if g in j["funcoes"])}),
            "avisos": sorted({str(a.message)[:200] for a in av})[:15],
            "ligas": {str(d): {k: x[k] for k in ("nome", "usar", "pais", "jogos", "meu")} | {"nivel": x["nivel"] and round(x["nivel"], 1), "clubes": x["clubes"]} for d, x in sorted(ligas.items(), key=lambda i: -(i[1]["nivel"] or 0))}}
    abas = {}
    if any(x["usar"] for x in ligas.values()):
        try:
            d = montar(L, save, set(), cfg)[0]; n = d["negocios"]
            abas = {"livres": None if d["livres"] is None else {"total": len(d["livres"]), "com_nota": sum(bool(x["f"]) for x in d["livres"])},
                    "jovens": None if d["jovens"] is None else {"total": len(d["jovens"]), "com_nota": sum(bool(x["f"]) for x in d["jovens"]), "firmes_no_profissional": sum(x.get("gp") == 2 for x in d["jovens"]), "com_estrelas": bool(d["regua"]), "paises": d["paisesJovens"], "fornadas": [f"{f['pais']}: {f['ini']} a {f['fim']}" for f in d["fornadas"]]},
                    "tatica": d["tatica"] and {"taticas": len(d["tatica"]["lista"]), "papeis_sem_nome": sorted({k for t in d["tatica"]["lista"] for v in t["vagas"] for k in v["falta"]}), "analise": bool(d["tatica"].get("analise"))}, "verba": bool(d["verba"]),
                    "emprestados": d["emprestados"] and {k: {"total": len(l), "com_tempo_combinado": sum(bool(x["tj"]["papel"]) for x in l), "com_recomendacao": sum("faz" in x for x in l)} for k, l in d["emprestados"].items() if isinstance(l, list)},
                    "virada_de_temporada": {"fora": d["atrasados"], "zerados": d["zerados"]}, "negociacoes": n and {k: None if v is None else len(v) for k, v in n.items()}, "falhas": d["falhas"]}
        except Exception as e: abas = {"erro": f"{type(e).__name__}: {e}"[:300]}
    rel |= {"abas": abas, "moeda": cfg["moeda"],
            "respostas_dos_jogadores": {k: v for k, v in Counter({1: "esperando", 2: "aceitou", 3: "recusou"}.get(oferta(p, e), "nao_lida") for p in L["todos"] for e in futuros(p, L["data"]) if e.has_terms).items()}}
    faltou = [k for k in ("estatisticas", "jogadores", "clubes") if not rel[k]["ok"]]
    rel["resultado"] = "NÃO DÁ: falta " + ", ".join(faltou) if faltou or not bons else ("OK" if any(x["usar"] for x in ligas.values()) else "SEM LIGAS")
    gravar(AQUI / "diagnostico.json", rel, indent=1)
    for k, v in rel.items():
        if k != "ligas": avisar(f"{k}: {json.dumps(v, ensure_ascii=False)}")
    for d, x in rel["ligas"].items(): avisar(f"liga {d}: {x['nome']} | usar={x['usar']} | nível {x['nivel']} | {x['jogos']} jogos | {', '.join(x['clubes'][:6])}")

def main():
    for f in (sys.stdout, sys.stderr): f.reconfigure(encoding="utf-8", errors="replace")
    a = sys.argv[1:]; modo = a.pop(0) if a and a[0] in ("diagnostico", "gerar", "moeda") else "gerar"
    cfg = config(); PASTA.mkdir(exist_ok=True)
    if modo == "gerar": warnings.simplefilter("ignore")
    if modo == "moeda": return acertar_moeda(cfg, a)
    with trava(): (diagnostico if modo == "diagnostico" else gerar)(achar_save(cfg, a[0] if a else None), cfg)
if __name__ == "__main__": main()
