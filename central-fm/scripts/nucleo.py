"""Estatísticas e pesos por posição da central.

Como a nota é feita: cada estatística vira "quantos desvios acima ou abaixo da média da posição"
(limitado a 3, para um número fora da curva não decidir tudo) e entra com o peso em pontos de pesos.json.
Assim, um peso 20 vale o dobro de um peso 10, não importa a unidade da estatística. Peso negativo: quanto menos, melhor.
Para mudar o gosto da central, edite pesos.json; os nomes possíveis são as chaves de E."""
import json
from pathlib import Path

por90 = lambda c: (lambda r: None if getattr(r, c) is None or not r.minutes else getattr(r, c) * 90 / r.minutes)
pct = lambda c: (lambda r: None if getattr(r, c) is None else getattr(r, c) / 100)
def defesa_acima(r):
    if not r.shots_on_target_faced or r.expected_goals_prevented is None: return None
    return r.expected_goals_prevented / r.shots_on_target_faced
def gols_acima(r):
    a = r.non_penalty_expected_goals
    return None if a is None or r.goals is None or not r.minutes else (r.goals - (r.penalties_scored or 0) - a) * 90 / r.minutes
def gols_sem_penalti(r): return None if r.goals is None or not r.minutes else (r.goals - (r.penalties_scored or 0)) * 90 / r.minutes

# chave: (nome na tela, como calcular, é porcentagem?)
E = {
 "gols_evitados": ("Gols evitados", por90("expected_goals_prevented"), 0), "defesa_acima": ("Gols evitados por chute no alvo", defesa_acima, 0),
 "defesas_pct": ("Defesas %", pct("save_percent"), 1), "sem_sofrer": ("Jogos sem sofrer gol", por90("clean_sheets"), 0), "gols_sofridos": ("Gols sofridos", por90("goals_allowed"), 0),
 "desarmes": ("Desarmes", por90("tackles_completed"), 0), "desarmes_pct": ("Desarmes certos %", pct("tackle_completion_percent"), 1), "interceptacoes": ("Interceptações", por90("interceptions"), 0),
 "bloqueios": ("Bloqueios", por90("blocks"), 0), "cortes": ("Cortes", por90("clearances"), 0), "recuperadas": ("Bolas recuperadas", por90("possession_won"), 0), "perdidas": ("Bolas perdidas", por90("possession_lost"), 0),
 "faltas": ("Faltas cometidas", por90("fouls_made"), 0), "erros": ("Erros que viraram gol", por90("mistakes_leading_to_goal"), 0), "pressoes": ("Pressões certas", por90("pressures_completed"), 0),
 "cabeceios": ("Cabeceios ganhos", por90("headers_won"), 0), "cabeceios_pct": ("Cabeceios ganhos %", pct("headers_won_percent"), 1), "arrancadas": ("Arrancadas", por90("high_intensity_sprints"), 0),
 "passes_pct": ("Passes certos %", pct("pass_completion_percent"), 1), "progressivos": ("Passes progressivos", por90("progressive_passes"), 0), "decisivos": ("Passes decisivos", por90("open_play_key_passes"), 0),
 "chances": ("Chances claras criadas", por90("clear_cut_chances_created"), 0), "xa": ("Assistências esperadas (xA)", por90("expected_assists"), 0), "dribles": ("Dribles", por90("dribbles"), 0),
 "cruzamentos": ("Cruzamentos certos", por90("open_play_crosses_completed"), 0), "cruzamentos_pct": ("Cruzamentos certos %", pct("open_play_cross_completion_percent"), 1),
 "xg": ("Gols esperados sem pênalti", por90("non_penalty_expected_goals"), 0), "gols": ("Gols sem pênalti", gols_sem_penalti, 0), "gols_acima": ("Gols acima do esperado", gols_acima, 0),
 "chutes": ("Finalizações", por90("shots"), 0), "alvo_pct": ("Chutes no alvo %", pct("shots_on_target_percent"), 1),
}
# posição da central: lugares do campo no jogo
LUGARES = {"GK": {"GK"}, "CB": {"DC"}, "FB": {"DL", "DR", "WBL", "WBR"}, "CDM": {"DM"}, "CM": {"MC", "AMC"}, "IF": {"AML", "AMR", "ML", "MR"}, "ST": {"STC"}}
P = {g: list(p.items()) for g, p in json.loads((Path(__file__).parent / "pesos.json").read_text(encoding="utf-8-sig")).items() if g in LUGARES}

def metricas(g, r): return [E[k][1](r) for k, _ in P[g]]
def escala(am):
    """Média e desvio de cada estatística entre os jogadores comparados."""
    out = []
    for c in zip(*am):
        c = [x for x in c if x is not None]; m = sum(c) / len(c) if c else 0
        out.append([m, (sum((x - m) ** 2 for x in c) / len(c)) ** .5 if c else 0])
    return out
def nota(g, vals, esc):
    """Soma ponderada; estatística que falta conta como a média da posição."""
    return sum(w * max(-3, min(3, (v - m) / d)) for v, (_, w), (m, d) in zip(vals, P[g], esc) if v is not None and d)
