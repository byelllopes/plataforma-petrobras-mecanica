import os
import json
import requests
import pymupdf

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CEBRASPE_DIR = os.path.join(BASE_DIR, "provas_anteriores", "cebraspe")
CESG_DIR = os.path.join(BASE_DIR, "provas_anteriores", "cesgranrio")
EDITAL_DIR = os.path.join(BASE_DIR, "data", "editais")
PROVAS_DIR = os.path.join(BASE_DIR, "provas_anteriores")

H = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}

def download_pdf(url, dest):
    if os.path.exists(dest) and os.path.getsize(dest) > 1000:
        print(f"  [SKIP] {os.path.basename(dest)}")
        return True
    try:
        r = requests.get(url, headers=H, timeout=45)
        if r.status_code == 200 and r.content.startswith(b"%PDF"):
            with open(dest, "wb") as f:
                f.write(r.content)
            doc = pymupdf.open(dest)
            pgs = len(doc)
            doc.close()
            print(f"  [OK] {os.path.basename(dest)} ({len(r.content)//1024} KB, {pgs} págs)")
            return True
        print(f"  [ERRO {r.status_code}] {os.path.basename(dest)} (bytes={len(r.content)})")
        return False
    except Exception as e:
        print(f"  [EXCEÇÃO] {os.path.basename(dest)}: {e}")
        return False

def main():
    # 1. Baixar arquivos oficiais da Cesgranrio (Transpetro 2026 e Transpetro 2023)
    print("=== BAIXANDO TRANSPETRO 2026 & 2023 (CESGRANRIO OFICIAL) ===")
    downloads = [
        # Transpetro 2026 - Engenharia Mecânica (Nível Superior - Prova 53 / Ênfase 25)
        (
            "https://concursos.cesgranrio.org.br/media/gpoweb-prd-hibrido3/eventos/22/conteudos/f6a733ef-cdbb-4c68-9514-6d321dec33f0.pdf?sv=2025-01-05&se=2036-12-13T11%3A33%3A02Z&sr=c&sp=r&sig=VHt6OAoYqAAm8g7ygem39ziRGOenNCBxGqH0RQy4ysk%3D",
            os.path.join(CESG_DIR, "transpetro_2026_cesgranrio_engenharia_mecanica_prova.pdf"),
        ),
        (
            "https://concursos.cesgranrio.org.br/media/gpoweb-prd-hibrido3/eventos/22/conteudos/016b8a49-f464-4eec-9720-8a9bac908c48.pdf?sv=2025-01-05&se=2036-12-13T11%3A33%3A02Z&sr=c&sp=r&sig=VHt6OAoYqAAm8g7ygem39ziRGOenNCBxGqH0RQy4ysk%3D",
            os.path.join(CESG_DIR, "transpetro_2026_cesgranrio_nivel_superior_gabarito.pdf"),
        ),
        (
            "https://concursos.cesgranrio.org.br/media/gpoweb-prd-hibrido3/eventos/22/conteudos/8c4cb6ed-5c0e-4a9b-a05a-182502a71717.pdf?sv=2025-01-05&se=2036-12-13T11%3A33%3A02Z&sr=c&sp=r&sig=VHt6OAoYqAAm8g7ygem39ziRGOenNCBxGqH0RQy4ysk%3D",
            os.path.join(EDITAL_DIR, "edital_transpetro_2026_nivel_superior_cesgranrio.pdf"),
        ),
        # Transpetro 2023 - Engenharia Mecânica (Nível Superior - Ênfase 24)
        (
            "https://transpetro.cesgranrio.org.br/media/gpoweb-prd/eventos/12/conteudos/52c0015e-3f7a-4012-a7bb-39907f7dc82a.pdf?sv=2021-08-06&se=2036-12-13T11%3A33%3A03Z&sr=c&sp=r&sig=jllNIx%2BSp0vCFFipKiB3e0SdvIBBJAJO%2FVipeEdG4SE%3D",
            os.path.join(CESG_DIR, "transpetro_2023_cesgranrio_engenharia_mecanica_prova.pdf"),
        ),
        (
            "https://transpetro.cesgranrio.org.br/media/gpoweb-prd/eventos/12/conteudos/f5caa934-1a4a-47ea-a78d-773b3993d5be.pdf?sv=2021-08-06&se=2036-12-13T11%3A33%3A03Z&sr=c&sp=r&sig=jllNIx%2BSp0vCFFipKiB3e0SdvIBBJAJO%2FVipeEdG4SE%3D",
            os.path.join(CESG_DIR, "transpetro_2023_cesgranrio_nivel_superior_gabarito_final.pdf"),
        ),
        (
            "https://transpetro.cesgranrio.org.br/media/gpoweb-prd/eventos/12/conteudos/e956d516-87e7-49c6-bdf2-53b431128195.pdf?sv=2021-08-06&se=2036-12-13T11%3A33%3A03Z&sr=c&sp=r&sig=jllNIx%2BSp0vCFFipKiB3e0SdvIBBJAJO%2FVipeEdG4SE%3D",
            os.path.join(EDITAL_DIR, "edital_transpetro_2023_nivel_superior_cesgranrio.pdf"),
        ),
    ]

    for url, dest in downloads:
        download_pdf(url, dest)

    # 2. Consultar Wayback Machine CDX API para PDFs oficiais antigos da Cesgranrio (Petrobras 2018 / 2014 / 2012)
    print("\n=== VERIFICANDO ARCHIVE.ORG (CESGRANRIO PETROBRAS 2018/2014/2012) ===")
    cdx_queries = [
        "cesgranrio.org.br/pdf/petrobras0118/*",
        "cesgranrio.org.br/pdf/petrobras0214/*",
        "cesgranrio.org.br/pdf/petrobras0114/*",
        "cesgranrio.org.br/pdf/petrobras0112/*",
        "cesgranrio.org.br/pdf/transpetro0118/*",
    ]
    for q in cdx_queries:
        try:
            r = requests.get(
                "https://web.archive.org/cdx/search/cdx",
                params={"url": q, "output": "json", "filter": "statuscode:200", "collapse": "urlkey", "limit": 50},
                headers=H,
                timeout=20,
            )
            if r.status_code == 200:
                rows = r.json()
                hits = [row for row in rows[1:] if any(k in row[2].lower() for k in ["mecan", "equip", "gab", "prova", "edital"])]
                print(f"  {q} -> {len(rows)-1} total, {len(hits)} relevantes")
                for row in hits[:12]:
                    print(f"    {row[1]} | {row[2]}")
        except Exception as e:
            print(f"  err {q}: {e}")


if __name__ == "__main__":
    main()
