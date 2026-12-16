import os
import json
import time
import urllib.parse
import requests
import pymupdf

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CESG_DIR = os.path.join(BASE_DIR, "provas_anteriores", "cesgranrio")
CEBRASPE_DIR = os.path.join(BASE_DIR, "provas_anteriores", "cebraspe")
PROVAS_DIR = os.path.join(BASE_DIR, "provas_anteriores")

H = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}

CONTESTS = [
    ("petrobras_2018", "cesgranrio.org.br/pdf/petrobras0118/*"),
    ("transpetro_2018", "cesgranrio.org.br/pdf/transpetro0118/*"),
    ("petrobras_2014_2", "cesgranrio.org.br/pdf/petrobras0214/*"),
    ("petrobras_2014_1", "cesgranrio.org.br/pdf/petrobras0114/*"),
    ("petrobras_2012", "cesgranrio.org.br/pdf/petrobras0112/*"),
    ("transpetro_2012", "cesgranrio.org.br/pdf/transpetro0112/*"),
    ("petrobras_2011", "cesgranrio.org.br/pdf/petrobras0111/*"),
]

def download_wayback_pdf(timestamp, orig_url, dest):
    if os.path.exists(dest) and os.path.getsize(dest) > 1000:
        print(f"    [SKIP] {os.path.basename(dest)}")
        return True
    wb_url = f"https://web.archive.org/web/{timestamp}id_/{orig_url}"
    try:
        r = requests.get(wb_url, headers=H, timeout=45)
        if r.status_code == 200 and r.content.startswith(b"%PDF"):
            with open(dest, "wb") as f:
                f.write(r.content)
            doc = pymupdf.open(dest)
            pgs = len(doc)
            doc.close()
            print(f"    [OK] {os.path.basename(dest)} ({len(r.content)//1024} KB, {pgs} págs)")
            return True
        print(f"    [ERRO {r.status_code}] {os.path.basename(dest)} (bytes={len(r.content)})")
        return False
    except Exception as e:
        print(f"    [EXCEÇÃO] {os.path.basename(dest)}: {e}")
        return False

def main():
    downloaded = []
    for label, pattern in CONTESTS:
        print(f"\n=== CDX: {label} ({pattern}) ===")
        try:
            r = requests.get(
                "https://web.archive.org/cdx/search/cdx",
                params={"url": pattern, "output": "json", "filter": "statuscode:200", "collapse": "urlkey"},
                headers=H,
                timeout=25,
            )
            if r.status_code != 200:
                print(f"  HTTP {r.status_code}")
                continue
            rows = r.json()[1:]
            prova_hit = None
            gab_hit = None
            for row in rows:
                ts, orig = row[1], row[2]
                decoded = urllib.parse.unquote(orig).lower()
                if not decoded.endswith(".pdf"):
                    continue
                # Prova de Engenheiro Mecânica (não técnico!)
                if ("engenheir" in decoded) and ("mec" in decoded) and ("pleno" not in decoded):
                    print(f"  [PROVA] {ts} | {urllib.parse.unquote(orig)}")
                    prova_hit = (ts, orig)
                elif ("gabarito" in decoded or "gabalterado" in decoded) and ("medio" not in decoded and "médio" not in decoded):
                    print(f"  [GAB]   {ts} | {urllib.parse.unquote(orig)}")
                    # Preferir gabarito alterado/superior se houver
                    if gab_hit is None or "superior" in decoded or "apos" in decoded or "alterado" in decoded:
                        gab_hit = (ts, orig)

            if prova_hit:
                p_dest = os.path.join(CESG_DIR, f"{label}_cesgranrio_engenheiro_mecanica_prova.pdf")
                ok_p = download_wayback_pdf(prova_hit[0], prova_hit[1], p_dest)
                ok_g = False
                g_dest = None
                if gab_hit:
                    g_dest = os.path.join(CESG_DIR, f"{label}_cesgranrio_superior_gabarito.pdf")
                    ok_g = download_wayback_pdf(gab_hit[0], gab_hit[1], g_dest)
                if ok_p:
                    downloaded.append({
                        "label": label,
                        "prova": os.path.relpath(p_dest, BASE_DIR).replace("\\", "/"),
                        "gabarito": os.path.relpath(g_dest, BASE_DIR).replace("\\", "/") if ok_g else None,
                    })
            time.sleep(0.5)
        except Exception as e:
            print(f"  ERR: {e}")

    print(f"\nTotal provas históricas baixadas via Wayback: {len(downloaded)}")
    for d in downloaded:
        print(" ", d)

if __name__ == "__main__":
    main()
