"""Confere quais views de moneyball o jogo já importou.
Uso: views.py [--traduzir]   --traduzir troca o nome original em inglês pelo nome em português, sem sobrescrever nada."""
import json, os, sys
from pathlib import Path

NOMES = {"GK": "Goleiro", "CB": "Zagueiro", "FB-WB": "Lateral e Ala", "CDM": "Volante", "CM-AM": "Meia Central e Ofensivo", "W-IF": "Ponta e Atacante Interior", "ST": "Centroavante"}
TIPOS = (("Recrutamento", "Recruitment", "PlayerSearchResultsViewCollection"), ("Plantel", "Squad", "FirstTeamSquadAndYouthTeamSquadCollection"))

def main():
    for f in (sys.stdout, sys.stderr): f.reconfigure(encoding="utf-8", errors="replace")
    cfg = json.loads((Path(__file__).resolve().parent / "config.json").read_text(encoding="utf-8-sig")); fm = Path(cfg["jogos"]).parent
    for pt, en, pasta in TIPOS:
        d = fm / pasta; js = {" ".join(f.stem.split()): f for f in d.glob("*.json")} if d.is_dir() else {}
        falta = []
        for sigla, pos in NOMES.items():
            novo = f"Moneyball {pt} - {pos}"; velho = js.get(f"Moneyball v1 {sigla} {en} View")
            if velho and "--traduzir" in sys.argv and not (d / f"{novo}.json").exists():
                os.rename(velho, d / f"{novo}.json"); velho = None; del js[f"Moneyball v1 {sigla} {en} View"]; js[novo] = d / f"{novo}.json"; print("Renomeada:", novo)
            if not velho and novo not in js: falta.append(novo)
        print(f"{pt}: {7 - len(falta)} de 7 importadas" + (f". Faltam: {'; '.join(falta)}" if falta else ""))
        outras = [n for n in js if "Moneyball" in n and not n.startswith(f"Moneyball {pt} - ")]
        if outras: print("  Com outro nome:", "; ".join(outras))
if __name__ == "__main__": main()
