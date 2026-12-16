import os
import re
import json
import time
import urllib.parse
import requests
from bs4 import BeautifulSoup
import fitz  # PyMuPDF

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROVAS_DIR = os.path.join(BASE_DIR, "provas_anteriores")
CEBRASPE_DIR = os.path.join(PROVAS_DIR, "cebraspe")
CESGRANRIO_DIR = os.path.join(PROVAS_DIR, "cesgranrio")
EDITAL_DIR = os.path.join(BASE_DIR, "data", "editais")

os.makedirs(CEBRASPE_DIR, exist_ok=True)
os.makedirs(CESGRANRIO_DIR, exist_ok=True)
os.makedirs(EDITAL_DIR, exist_ok=True)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}


def download_file(url: str, dest_path: str, referer: str = None) -> bool:
    if os.path.exists(dest_path) and os.path.getsize(dest_path) > 1000:
        print(f"  [SKIP] Já existe: {os.path.basename(dest_path)}")
        return True
    h = dict(HEADERS)
    if referer:
        h["Referer"] = referer
    try:
        r = requests.get(url, headers=h, timeout=30, stream=True)
        if r.status_code != 200:
            print(f"  [ERRO {r.status_code}] {url}")
            return False
        content = r.content
        if not content.startswith(b"%PDF"):
            print(f"  [AVISO] Não parece PDF válido ({len(content)} bytes): {url}")
            return False
        with open(dest_path, "wb") as f:
            f.write(content)
        print(f"  [OK] {os.path.basename(dest_path)} ({len(content)//1024} KB)")
        return True
    except Exception as e:
        print(f"  [EXCEÇÃO] {url}: {e}")
        return False


def fetch_cebraspe_edital_and_files():
    """Consulta a API pública do Cebraspe para o concurso PETROBRAS_21_NS e baixa o Edital de Abertura."""
    print("\n=== 1. CEBRASPE API (PETROBRAS_21_NS) ===")
    api_url = "https://apis.cebraspe.org.br/cebraspe/eventos/PETROBRAS_21_NS"
    downloaded = []
    try:
        r = requests.get(api_url, headers=HEADERS, timeout=20)
        print(f"API status: {r.status_code}")
        if r.status_code == 200:
            data = r.json()
            # Salvar JSON bruto para referência
            with open(os.path.join(EDITAL_DIR, "cebraspe_petrobras_21_ns_api.json"), "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)

            # Percorrer recursivamente procurando arquivos PDF
            arquivos = []
            def walk(obj):
                if isinstance(obj, dict):
                    if any(k in obj for k in ["arquivo", "nomeArquivo", "url", "link"]) and any(
                        isinstance(v, str) and v.lower().endswith(".pdf") for v in obj.values()
                    ):
                        arquivos.append(obj)
                    for v in obj.values():
                        walk(v)
                elif isinstance(obj, list):
                    for item in obj:
                        walk(item)

            walk(data)
            print(f"Total de registros PDF encontrados na API: {len(arquivos)}")
            for a in arquivos:
                desc = str(a.get("descricao") or a.get("titulo") or a.get("nome") or "")
                fname = str(a.get("arquivo") or a.get("nomeArquivo") or a.get("link") or "")
                low = (desc + " " + fname).lower()
                if "edital" in low and ("abertura" in low or "nº 1" in low or "ed_1" in low or "edital_1" in low):
                    url = fname if fname.startswith("http") else f"https://cdn.cebraspe.org.br/concursos/PETROBRAS_21_NS/arquivos/{fname}"
                    dest = os.path.join(EDITAL_DIR, "edital_petrobras_2021_cebraspe.pdf")
                    print(f"  Encontrado Edital: {desc} -> {url}")
                    if download_file(url, dest):
                        downloaded.append({"tipo": "edital", "desc": desc, "path": dest, "url": url})
                        break
    except Exception as e:
        print(f"Erro na API Cebraspe: {e}")
    return downloaded


def fetch_pci_exam(slug: str, meta: dict):
    """Acessa uma página de download do PCI Concursos, localiza os PDFs de prova e gabarito e baixa-os."""
    page_url = f"https://www.pciconcursos.com.br/provas/download/{slug}"
    print(f"\n-> PCI: {meta['orgao']} {meta['ano']} ({meta['banca']}) - {meta['cargo']}")
    try:
        r = requests.get(page_url, headers=HEADERS, timeout=20)
        if r.status_code != 200:
            print(f"  [ERRO {r.status_code}] página {page_url}")
            return None
        soup = BeautifulSoup(r.text, "html.parser")
        pdf_links = []
        for a in soup.find_all("a", href=True):
            href = a["href"]
            txt = a.get_text(" ", strip=True)
            if ".pdf" in href.lower():
                full_url = urllib.parse.urljoin(page_url, href)
                pdf_links.append((txt, full_url))

        if not pdf_links:
            print("  [AVISO] Nenhum link .pdf encontrado na página.")
            return None

        target_dir = CEBRASPE_DIR if meta["banca"].lower() in ("cebraspe", "cespe") else CESGRANRIO_DIR
        prefix = f"{meta['orgao'].lower()}_{meta['ano']}_{meta['banca'].lower()}"
        saved_files = {"prova": None, "gabarito": None, "outros": []}

        for txt, url in pdf_links:
            low = (txt + " " + url).lower()
            if "gabarito" in low or "gab" in os.path.basename(url).lower():
                fname = f"{prefix}_gabarito.pdf"
                dest = os.path.join(target_dir, fname)
                if download_file(url, dest, referer=page_url):
                    saved_files["gabarito"] = os.path.relpath(dest, BASE_DIR).replace("\\", "/")
            else:
                # Evitar sobrescrever se houver múltiplos cadernos
                fname = f"{prefix}_prova.pdf" if saved_files["prova"] is None else f"{prefix}_extra_{len(saved_files['outros'])+1}.pdf"
                dest = os.path.join(target_dir, fname)
                if download_file(url, dest, referer=page_url):
                    rel = os.path.relpath(dest, BASE_DIR).replace("\\", "/")
                    if saved_files["prova"] is None:
                        saved_files["prova"] = rel
                    else:
                        saved_files["outros"].append(rel)

        # Contar páginas dos PDFs baixados
        pages_prova = 0
        if saved_files["prova"]:
            try:
                doc = fitz.open(os.path.join(BASE_DIR, saved_files["prova"]))
                pages_prova = len(doc)
                doc.close()
            except Exception:
                pass

        return {
            **meta,
            "fonte_url": page_url,
            "arquivo_prova": saved_files["prova"],
            "arquivo_gabarito": saved_files["gabarito"],
            "arquivos_extras": saved_files["outros"],
            "paginas_prova": pages_prova,
        }
    except Exception as e:
        print(f"  [EXCEÇÃO] {page_url}: {e}")
        return None


def main():
    edital_files = fetch_cebraspe_edital_and_files()

    exams_to_download = [
        # Cebraspe / CESPE
        ("engenharia-de-equipamentos-mecanica-petrobras-cebraspe-2022", {
            "orgao": "Petrobras", "ano": 2022, "banca": "Cebraspe",
            "cargo": "Engenharia de Equipamentos - Mecânica (Ênfase 14)", "formato": "certo_errado"
        }),
        ("engenheiro-de-equipamentos-junior-mecanica-petrobras-cespe-2008", {
            "orgao": "Petrobras", "ano": 2008, "banca": "Cebraspe",
            "cargo": "Engenheiro de Equipamentos Júnior - Mecânica", "formato": "certo_errado"
        }),
        ("engenheiro-de-equipamentos-junior-mecanica-petrobras-cespe-2007", {
            "orgao": "Petrobras", "ano": 2007, "banca": "Cebraspe",
            "cargo": "Engenheiro de Equipamentos Júnior - Mecânica", "formato": "certo_errado"
        }),
        # Cesgranrio - Petrobras & Transpetro
        ("engenharia-mecanica-transpetro-cesgranrio-2026", {
            "orgao": "Transpetro", "ano": 2026, "banca": "Cesgranrio",
            "cargo": "Engenharia Mecânica", "formato": "multipla_escolha"
        }),
        ("engenharia-mecanica-transpetro-cesgranrio-2023", {
            "orgao": "Transpetro", "ano": 2023, "banca": "Cesgranrio",
            "cargo": "Engenharia Mecânica", "formato": "multipla_escolha"
        }),
        ("engenheiro-a-de-equipamentos-junior-mecanica-petrobras-cesgranrio-2018", {
            "orgao": "Petrobras", "ano": 2018, "banca": "Cesgranrio",
            "cargo": "Engenheiro(a) de Equipamentos Júnior - Mecânica", "formato": "multipla_escolha"
        }),
        ("engenheiro-junior-mecanica-transpetro-cesgranrio-2018", {
            "orgao": "Transpetro", "ano": 2018, "banca": "Cesgranrio",
            "cargo": "Engenheiro Júnior - Mecânica", "formato": "multipla_escolha"
        }),
        ("engenheiro-de-equipamentos-junior-mecanica-petrobras-cesgranrio-2014", {
            "orgao": "Petrobras", "ano": 2014, "banca": "Cesgranrio",
            "cargo": "Engenheiro de Equipamentos Júnior - Mecânica", "formato": "multipla_escolha"
        }),
        ("engenheiro-de-equipamentos-junior-mecanica-petrobras-cesgranrio-2012", {
            "orgao": "Petrobras", "ano": 2012, "banca": "Cesgranrio",
            "cargo": "Engenheiro de Equipamentos Júnior - Mecânica", "formato": "multipla_escolha"
        }),
        ("engenheiro-junior-mecanica-transpetro-cesgranrio-2012", {
            "orgao": "Transpetro", "ano": 2012, "banca": "Cesgranrio",
            "cargo": "Engenheiro Júnior - Mecânica", "formato": "multipla_escolha"
        }),
        ("engenheiro-de-equipamentos-junior-mecanica-petrobras-cesgranrio-2011", {
            "orgao": "Petrobras", "ano": 2011, "banca": "Cesgranrio",
            "cargo": "Engenheiro de Equipamentos Júnior - Mecânica", "formato": "multipla_escolha"
        }),
    ]

    manifesto = []
    for slug, meta in exams_to_download:
        res = fetch_pci_exam(slug, meta)
        if res and (res["arquivo_prova"] or res["arquivo_gabarito"]):
            manifesto.append(res)
        time.sleep(0.5)

    manifest_path = os.path.join(PROVAS_DIR, "manifesto_provas.json")
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump({
            "total_provas": len(manifesto),
            "editais": edital_files,
            "provas": manifesto
        }, f, ensure_ascii=False, indent=2)

    print(f"\n=== RESUMO FINAL ===")
    print(f"Editais baixados: {len(edital_files)}")
    print(f"Provas baixadas com sucesso: {len(manifesto)}")
    print(f"Manifesto salvo em: {manifest_path}")


if __name__ == "__main__":
    main()
