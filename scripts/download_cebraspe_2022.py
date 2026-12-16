import os
import requests

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EDITAL_DIR = os.path.join(BASE_DIR, "data", "editais")
CEBRASPE_DIR = os.path.join(BASE_DIR, "provas_anteriores", "cebraspe")
os.makedirs(EDITAL_DIR, exist_ok=True)
os.makedirs(CEBRASPE_DIR, exist_ok=True)

H = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}

# Testar pastas padrao do CDN Cebraspe (arquivos e gabaritos)
FILES = [
    ("ED_1_PETROBRAS_PSP1_2021_ABERTURA.PDF", os.path.join(EDITAL_DIR, "edital_petrobras_2021_cebraspe.pdf"), ["arquivos"]),
    ("ED_2_PETROBRAS_PSP1_2021_RET.PDF", os.path.join(EDITAL_DIR, "edital_petrobras_2021_ret1.pdf"), ["arquivos"]),
    ("658_PETROBRAS_014_01.PDF", os.path.join(CEBRASPE_DIR, "petrobras_2022_cebraspe_especifica_enfase14_prova.pdf"), ["gabaritos", "arquivos"]),
    ("GAB_DEFINITIVO_658_PETROBRAS_014_01.PDF", os.path.join(CEBRASPE_DIR, "petrobras_2022_cebraspe_especifica_enfase14_gabarito.pdf"), ["gabaritos", "arquivos"]),
    ("658_PETROBRAS_CB1_01.PDF", os.path.join(CEBRASPE_DIR, "petrobras_2022_cebraspe_basicos_prova.pdf"), ["gabaritos", "arquivos"]),
    ("GAB_DEFINITIVO_658_PETROBRAS_CB1_01.PDF", os.path.join(CEBRASPE_DIR, "petrobras_2022_cebraspe_basicos_gabarito.pdf"), ["gabaritos", "arquivos"]),
]

for fname, dest, subdirs in FILES:
    ok = False
    for sub in subdirs:
        url = f"https://cdn.cebraspe.org.br/concursos/PETROBRAS_21_NS/{sub}/{fname}"
        r = requests.get(url, headers=H, timeout=30)
        if r.status_code == 200 and r.content.startswith(b"%PDF"):
            with open(dest, "wb") as f:
                f.write(r.content)
            print(f"[OK] {os.path.basename(dest)} ({len(r.content)//1024} KB) <- {url}")
            ok = True
            break
        else:
            print(f"[MISS {r.status_code}] {url}")
    if not ok:
        print(f"[FALHA] Não foi possível baixar {fname}")
