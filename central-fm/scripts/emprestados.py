"""Aba Emprestados: os seus que estão fora e os de outros clubes que estão com você. Só números de campo, contrato e datas, nada de potencial."""
import datetime, statistics, struct
from collections import defaultdict
from paises import LEAGUES

ULTIMOS = 5            # jogos mostrados de cada um
JANELA = 10            # "quase não joga" olha os últimos jogos oficiais do time desde que o empréstimo começou
JOGOS_MIN = 4          # com menos jogos que isto não dá para dizer que ele não joga
POUCO = 0.25           # jogou menos que esta parte dos minutos possíveis
DIAS_EMPRESTIMO = 60   # avisa quando o empréstimo acaba em até tantos dias
DIAS_CONTRATO = 183    # além de "neste ano": em dezembro, um contrato que acaba em janeiro também avisa
MIN_COLEGA = 270       # minutos para um companheiro entrar na comparação de nota
COLEGAS_MIN = 5
ANO_CIVIL = {"Brasil", "Argentina", "Uruguai", "Paraguai", "Chile", "Colômbia", "Equador", "Peru", "Bolívia", "Venezuela"}   # temporada de janeiro a dezembro quando o calendário do save não diz; nos outros vale de julho a junho
AMISTOSO = {104551}    # número do FM para amistosos de clube
DIVISOES = LEAGUES | {102422: "Argentina, 2ª divisão", 129645: "Croácia, 1ª divisão"}   # nomes conhecidos; as outras ficam só com o país

# tempo de jogo combinado no empréstimo: código do FM -> (nome na tela, parte dos minutos que é comum, abaixo disto é pouco, acima disto é mais que o combinado)
# As três partes são ESTIMATIVA: saíram de cerca de 1.100 jogadores com o mesmo papel em um save do FM 26 (o meio e os quartos de baixo e de cima). O FM não publica uma conta.
PAPEIS = {1: ("Estrela do time", .85, .70, None), 2: ("Jogador importante", .85, .65, None), 3: ("Titular regular", .70, .47, None), 4: ("Jogador do elenco", .30, .10, .55),
          5: ("Opção no banco", .15, .05, .35), 7: ("Reserva pouco usado", .15, None, .30), 9: ("Reserva de emergência", 0, None, .10), 10: ("Jovem para lançar", None, None, None), 11: ("Promessa", None, None, None),
          13: ("Jovem da base", None, None, None), 14: ("Titular do time B", None, None, None), 15: ("Goleiro titular", .80, .60, None), 16: ("Goleiro das copas", None, None, None), 17: ("Goleiro da copa nacional", None, None, None),
          18: ("Goleiro da copa continental", None, None, None), 20: ("Goleiro reserva", .10, None, .40), 21: ("Goleiro de emergência", 0, None, .10), 22: ("Fora dos planos", None, None, None)}
REGISTRO_CHEIO = 20    # em time grande o save só guarda jogo a jogo os últimos 20
PAPEL = {}             # jogador -> código combinado no empréstimo atual (0 = nada combinado)

def ligar():
    """O fmsave só lê o papel do contrato com o clube dono. O papel combinado no empréstimo fica no bloco das datas do empréstimo, no mesmo lugar
    em que o contrato guarda o dele (byte 36). Conferido no FM 26: em 2.312 empréstimos os papéis de goleiro reserva, titular e de copa só aparecem em goleiros."""
    from fmsave.readers.contracts import ContractDecoder as C
    if getattr(C, "_emprestimo", 0): return
    C._emprestimo = 1; decodificar, datas, bloco, quem, achado = C.decode, C._loan_dates, C._locate_block, [None], [None]
    def _locate_block(self, db, onde):
        r = bloco(self, db, onde); achado[0] = None
        try:
            for n in range(self.loan_block_max_event_count + 1) if r else ():
                b = onde - self.tail_base_offset - n * self.tail_step_bytes; fim = b + self.tail_end_offset; bruto = struct.unpack_from("<I", db, fim)[0]
                if struct.unpack_from("<I", db, b + self.tail_event_count_offset)[0] == n and (bruto == 0xFFFFFFFF or self._cached_date(db, bruto, fim)): achado[0] = db[b + 36]; break
        except Exception: pass
        return r
    def _loan_dates(self, *a, **k):
        achado[0] = None; r = datas(self, *a, **k)
        if r and quem[0] is not None and achado[0] is not None: PAPEL[quem[0]] = achado[0]
        return r
    def decode(self, db, inicio, fim, ultimo, pindex, uid, *a, **k):
        quem[0] = uid
        try: return decodificar(self, db, inicio, fim, ultimo, pindex, uid, *a, **k)
        finally: quem[0] = None
    C.decode, C._loan_dates, C._locate_block = decode, _loan_dates, _locate_block

def papeis():
    """Se aparecer código demais que não existe, o formato mudou: melhor não mostrar nada do que mostrar errado."""
    return PAPEL if PAPEL and sum(v in PAPEIS or v == 0 for v in PAPEL.values()) >= .98 * len(PAPEL) else {}

def tempo_real(p, minutos, jogos, datas_time, data):
    """(minutos, jogos do time) desde que o empréstimo começou, nesta temporada."""
    ini = p.loan_start or data; log = {j.date for j in jogos}
    time = {d for d in datas_time if ini < d <= data} | log
    if len(jogos) >= REGISTRO_CHEIO and (min(log) - ini).days > 14 and not any(d < min(log) for d in time):   # começo do empréstimo sem calendário no save: conta só os jogos guardados
        return sum(min(j.minutes or 0, 90) for j in jogos), len(log)
    return min(minutos, 90 * len(time)), len(time)

def ler(s, eu, jogadores):
    """Dentro do save aberto: quem está emprestado e os jogos deles, um a um. Vale também para divisões que o save não detalha."""
    P = [p for p in jogadores if p.on_loan and eu in (p.club_uid, p.loan_parent_club_uid) and p.club_uid != p.loan_parent_club_uid]
    ids = {p.uid for p in P}; num = {c.id: c.database_id for c in s.competitions()}; jogos, de_clube = defaultdict(list), set()
    for r in s.player_match_stats():
        if r.opponent_club_uid is not None: de_clube.add(r.competition_id)   # competição sem nenhum clube é de seleção
        if r.player_uid in ids: jogos[r.player_uid].append(r)
    oficial = lambda r: r.competition_id in de_clube and num.get(r.competition_id) not in AMISTOSO and not r.opponent_team_slot   # slot: 0 = time principal, outro = base ou reservas
    return P, {u: sorted((r for r in l if oficial(r)), key=lambda r: r.date) for u, l in jogos.items()}, num, calendario(s, P, num), lesoes(s, ids)

def calendario(s, P, num):
    """Datas dos jogos oficiais já disputados por cada time. As divisões menores podem faltar: aí valem os jogos do próprio jogador."""
    times = {p.team_id for p in P}; datas = defaultdict(set)
    try:
        for f in s.fixtures():
            if f.played and num.get(f.competition_id) not in AMISTOSO:
                for t in (f.home_team_id, f.away_team_id):
                    if t in times: datas[t].add(f.date)
    except Exception: pass
    return datas

def lesoes(s, ids):
    d = defaultdict(set)
    try:
        for i in s.injuries():
            if i.player_uid in ids and i.date: d[i.player_uid].add(i.date)
    except Exception: pass
    return d

def montar(lido, eu, data, stats, liga, paises, clubes, acertado, nomes, civis=(), estendido=lambda p: None):
    """civis: países em que o calendário do save mostra a temporada dentro de um ano só."""
    P, jogos, num, datas, machucou = lido; combinado = papeis(); times = {p.team_id for p in P}; do_time = defaultdict(dict)
    for r in stats:
        if r.team_id in times and r.minutes: do_time[r.team_id][r.player_uid] = r
    fora, aqui = [], []
    for p in P:
        meu = p.loan_parent_club_uid == eu; ct = p.contract; r = do_time[p.team_id].get(p.uid); k = clubes.get(p.club_uid); novo = estendido(p); volta = novo or p.loan_end      # empréstimo já estendido: vale o fim novo
        desde = [j for j in jogos.get(p.uid, []) if (not p.loan_start or j.date >= p.loan_start) and j.date <= data]
        comp = defaultdict(int)
        for j in desde: comp[num.get(j.competition_id)] += 1
        pais = paises.get(k.nation_id) if k else None
        div = next((DIVISOES[c] for c in sorted(comp, key=lambda c: -comp[c]) if c in DIVISOES), None)
        x = dict(**nomes(p), u=p.uid, n=p.name or f"Jogador {p.uid}", i=p.age or 0, pos=list((p.natural_positions or ()) + (p.accomplished_positions or ())), clube=p.club_short_name or "?" if meu else (clubes[p.loan_parent_club_uid].short_name if p.loan_parent_club_uid in clubes else p.loan_parent_club_name),
                 jg=(r.starts or 0) + (r.substitute_appearances or 0) if r else 0, tit=(r.starts or 0) if r else 0, min=r.minutes if r else 0, gol=(r.goals or 0) if r else 0, ast=(r.assists or 0) if r else 0,
                 nm=round(r.average_rating, 2) if r and r.average_rating else None, ini=p.loan_start.isoformat() if p.loan_start else None, volta=volta.isoformat() if volta else None, fim=ct.end.isoformat() if ct and ct.end else None)
        if novo: x["ext"] = 1
        if meu: x["liga"] = (liga.get(p.team_id) or div or pais or "").replace(" - ", ", ") or None
        colegas = [o.average_rating for u, o in do_time[p.team_id].items() if u != p.uid and o.average_rating and o.minutes >= MIN_COLEGA]
        if x["nm"] and len(colegas) >= COLEGAS_MIN: x["col"] = [round(statistics.median(colegas), 2), 1 + sum(c > r.average_rating for c in colegas), len(colegas) + 1]   # mediana dos outros, lugar dele, de quantos
        x["ult"] = [[j.date.isoformat(), j.opponent_club_short_name, j.minutes or 0, j.goals or 0, j.assists or 0, round(j.rating, 1) if j.rating else None] for j in desde[-ULTIMOS:]][::-1]
        civil = pais in civis or pais in ANO_CIVIL; temporada = datetime.date(data.year if civil or data.month >= 7 else data.year - 1, 1 if civil else 7, 1)
        feitos, n = tempo_real(p, x["min"], [j for j in desde if j.date >= temporada], {d for d in datas.get(p.team_id, ()) if d >= temporada}, data)
        cod = combinado.get(p.uid); nome, comum, piso, teto = PAPEIS.get(cod, (None,) * 4); parte = feitos / (90 * n) if n else None
        como = None if parte is None or n < JOGOS_MIN or comum is None else "menos" if piso is not None and parte < piso else "mais" if teto is not None and parte > teto else "dentro"
        x["tj"] = dict(papel=nome, sem=cod == 0, parte=None if parte is None else round(100 * parte), jogos=n, min=feitos, comum=None if comum is None else round(100 * comum), como=como, les=sum(max(p.loan_start or data, temporada) <= d <= data for d in machucou.get(p.uid, ())))
        jan = desde[-JANELA:]; jogou = sum(min(j.minutes or 0, 90) for j in jan); av = []
        if como == "menos": av.append(["menos"])
        elif len(jan) >= JOGOS_MIN and jogou < POUCO * 90 * len(jan): av.append(["parado", jogou, len(jan)])
        if volta and 0 <= (volta - data).days <= DIAS_EMPRESTIMO: av.append(["volta", (volta - data).days])
        ac = acertado(p)
        if ac: x["ac"] = ac
        elif ct and ct.end and ct.end >= data and (ct.end.year == data.year or (ct.end - data).days <= DIAS_CONTRATO): av.append(["contrato"])
        x["av"] = av; (fora if meu else aqui).append(x)
    for l in (fora, aqui): l.sort(key=lambda x: (-x["min"], x["n"] or ""))
    return dict(fora=fora, aqui=aqui, dias=DIAS_EMPRESTIMO)
