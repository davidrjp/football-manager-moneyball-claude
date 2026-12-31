"""Prepara a central no computador: pasta, Python isolado, fmsave e atalho. Só usa a biblioteca padrão.
Uso: preparar.py [--destino PASTA] [--fm PASTA_DO_FM]
Pode rodar de novo, inclusive para atualizar uma instalação antiga: troca os programas e o fmsave, não apaga dados e mantém o config.json."""
import argparse, json, os, shutil, subprocess, sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
WIN = os.name == "nt"

def documentos():
    """Pasta Documentos real: no Windows pode estar no OneDrive ou em outro disco."""
    c = []
    if WIN:
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders") as k:
                c.append(Path(os.path.expandvars(winreg.QueryValueEx(k, "Personal")[0])))
        except OSError: pass
        for v in ("OneDrive", "OneDriveConsumer", "OneDriveCommercial"):
            if os.environ.get(v): c += [Path(os.environ[v]) / "Documents", Path(os.environ[v]) / "Documentos"]
        c += [Path.home() / "Documents", Path.home() / "Documentos"]
    else: c.append(Path.home() / "Library/Application Support")
    return list(dict.fromkeys(c))

def achar_fm():
    for ano in (27, 26):
        achadas = [p for d in documentos() if (p := d / "Sports Interactive" / f"Football Manager {ano}").is_dir()]
        com_save = [p for p in achadas if any((p / "games").glob("*.fm"))]
        if com_save or achadas: return (com_save or achadas)[0]

def rodar(*a): subprocess.run([str(x) for x in a], check=True)

def main():
    for f in (sys.stdout, sys.stderr): f.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(); ap.add_argument("--destino", type=Path, default=Path.home() / "Central FM"); ap.add_argument("--fm", type=Path)
    a = ap.parse_args()
    if sys.version_info < (3, 12): sys.exit(f"Python {sys.version.split()[0]} é antigo: instale o 3.12 ou mais novo")
    fm = a.fm or achar_fm()
    if not fm or not fm.is_dir(): sys.exit("Não achei a pasta do Football Manager. Procurei em:\n  " + "\n  ".join(map(str, documentos())) + "\nPasse --fm com a pasta que contém 'games'.")
    print("Pasta do FM:", fm)

    sis = a.destino / "sistema"; sis.mkdir(parents=True, exist_ok=True)
    for n in ("central.py", "analise.py", "emprestados.py", "estilos.py", "interesse.py", "recomenda.py", "tatica.py", "nucleo.py", "paises.py", "pesos.json", "views.py"): shutil.copyfile(RAIZ / "scripts" / n, sis / n)
    shutil.copyfile(RAIZ / "assets/central.html", sis / "central.html")
    py = sis / ".venv" / ("Scripts/python.exe" if WIN else "bin/python")
    if not py.exists(): print("Criando o ambiente Python..."); rodar(sys.executable, "-m", "venv", sis / ".venv")
    roda = next((RAIZ / "assets/pacotes").glob("fmsave-*.whl"))
    numero = lambda v: tuple(int(x) for x in v.split(".")[:3])
    r = subprocess.run([str(py), "-c", "import fmsave; print(fmsave.__version__)"], capture_output=True, text=True)
    try: tem = r.returncode == 0 and numero(r.stdout.strip()) >= numero(roda.name.split("-")[1])
    except ValueError: tem = False
    if not tem: rodar(py, "-m", "pip", "install", "-q", "--upgrade", "--disable-pip-version-check", roda)   # o complemento backports-zstd vem do PyPI
    rodar(py, "-c", "import fmsave; print('fmsave', fmsave.__version__)")

    cfg = sis / "config.json"; c = json.loads(cfg.read_text(encoding="utf-8-sig")) if cfg.exists() else {"clube": "", "liga_base": "", "max_ligas": 15, "ligas": {}}
    c["jogos"] = str(fm / "games"); cfg.write_text(json.dumps(c, ensure_ascii=False, indent=1), encoding="utf-8")
    saves = [f for f in (fm / "games").glob("*.fm") if "overwrite backup" not in f.name]
    print("Saves encontrados:", len(saves))

    (fm / "views").mkdir(exist_ok=True)      # onde a pessoa põe as views que baixar, se quiser
    guia = a.destino / "CLAUDE.md"      # orienta as próximas conversas do projeto nesta pasta
    if not guia.exists(): shutil.copyfile(RAIZ / "assets/CLAUDE.md", guia)
    if WIN:
        # %~dp0 evita escrever caminhos com acento dentro do arquivo
        (a.destino / "Atualizar central.bat").write_text('@echo off\r\ncd /d "%~dp0sistema"\r\n.venv\\Scripts\\python.exe -X utf8 -W ignore central.py gerar\r\nif errorlevel 1 (pause) else (start "" "%~dp0Central.html")\r\n', encoding="ascii", newline="")
    print("Pronto. Pasta da central:", a.destino); print("Python da central:", py)
if __name__ == "__main__": main()
