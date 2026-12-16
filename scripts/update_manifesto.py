import os
import json
import pymupdf

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROVAS_DIR = os.path.join(BASE_DIR, "provas_anteriores")

EXAMS_SPEC = [
    {
        "id": "petrobras_2022_cebraspe_especifica",
        "orgao": "Petrobras",
        "ano": 2022,
        "banca": "Cebraspe",
        "cargo": "Engenharia de Equipamentos – Mecânica (Ênfase 14 - Específicos)",
        "formato": "certo_errado",
        "faixa_questoes": "51-120",
        "arquivo_prova": "provas_anteriores/cebraspe/petrobras_2022_cebraspe_especifica_enfase14_prova.pdf",
        "arquivo_gabarito": "provas_anteriores/cebraspe/petrobras_2022_cebraspe_especifica_enfase14_gabarito.pdf",
        "fonte": "Cebraspe CDN Oficial (PETROBRAS_21_NS)"
    },
    {
        "id": "petrobras_2022_cebraspe_basicos",
        "orgao": "Petrobras",
        "ano": 2022,
        "banca": "Cebraspe",
        "cargo": "Conhecimentos Básicos – Nível Superior (Português e Inglês)",
        "formato": "certo_errado",
        "faixa_questoes": "1-50",
        "arquivo_prova": "provas_anteriores/cebraspe/petrobras_2022_cebraspe_basicos_prova.pdf",
        "arquivo_gabarito": "provas_anteriores/cebraspe/petrobras_2022_cebraspe_basicos_gabarito.pdf",
        "fonte": "Cebraspe CDN Oficial (PETROBRAS_21_NS)"
    },
    {
        "id": "transpetro_2026_cesgranrio",
        "orgao": "Transpetro",
        "ano": 2026,
        "banca": "Cesgranrio",
        "cargo": "Engenharia Mecânica – Nível Superior (Prova 53 / Ênfase 25)",
        "formato": "multipla_escolha",
        "faixa_questoes": "1-70",
        "prova_codigo_gabarito": "PROVA 53",
        "arquivo_prova": "provas_anteriores/cesgranrio/transpetro_2026_cesgranrio_engenharia_mecanica_prova.pdf",
        "arquivo_gabarito": "provas_anteriores/cesgranrio/transpetro_2026_cesgranrio_nivel_superior_gabarito.pdf",
        "fonte": "Fundação Cesgranrio Portal Oficial (Evento 22)"
    },
    {
        "id": "transpetro_2023_cesgranrio",
        "orgao": "Transpetro",
        "ano": 2023,
        "banca": "Cesgranrio",
        "cargo": "Engenharia Mecânica – Nível Superior (Prova 24 / Ênfase 24)",
        "formato": "multipla_escolha",
        "faixa_questoes": "1-70",
        "prova_codigo_gabarito": "PROVA 24",
        "arquivo_prova": "provas_anteriores/cesgranrio/transpetro_2023_cesgranrio_engenharia_mecanica_prova.pdf",
        "arquivo_gabarito": "provas_anteriores/cesgranrio/transpetro_2023_cesgranrio_nivel_superior_gabarito_final.pdf",
        "fonte": "Fundação Cesgranrio Portal Oficial (Evento 12)"
    },
    {
        "id": "petrobras_2018_cesgranrio",
        "orgao": "Petrobras",
        "ano": 2018,
        "banca": "Cesgranrio",
        "cargo": "Engenheiro(a) de Equipamentos Júnior – Mecânica",
        "formato": "multipla_escolha",
        "faixa_questoes": "1-70",
        "arquivo_prova": "provas_anteriores/cesgranrio/petrobras_2018_cesgranrio_engenheiro_mecanica_prova.pdf",
        "arquivo_gabarito": "provas_anteriores/cesgranrio/petrobras_2018_cesgranrio_superior_gabarito.pdf",
        "fonte": "Fundação Cesgranrio (via Internet Archive)"
    },
    {
        "id": "transpetro_2018_cesgranrio",
        "orgao": "Transpetro",
        "ano": 2018,
        "banca": "Cesgranrio",
        "cargo": "Engenheiro(a) Júnior – Mecânica (Prova 25)",
        "formato": "multipla_escolha",
        "faixa_questoes": "1-70",
        "prova_codigo_gabarito": "PROVA 25",
        "arquivo_prova": "provas_anteriores/cesgranrio/transpetro_2018_cesgranrio_engenheiro_mecanica_prova.pdf",
        "arquivo_gabarito": "provas_anteriores/cesgranrio/transpetro_2018_cesgranrio_superior_gabarito.pdf",
        "fonte": "Fundação Cesgranrio (via Internet Archive)"
    },
    {
        "id": "petrobras_2014_2_cesgranrio",
        "orgao": "Petrobras",
        "ano": 2014,
        "banca": "Cesgranrio",
        "cargo": "Engenheiro(a) de Equipamentos Júnior – Mecânica (2014.2)",
        "formato": "multipla_escolha",
        "faixa_questoes": "1-70",
        "arquivo_prova": "provas_anteriores/cesgranrio/petrobras_2014_2_cesgranrio_engenheiro_mecanica_prova.pdf",
        "arquivo_gabarito": "provas_anteriores/cesgranrio/petrobras_2014_2_cesgranrio_superior_gabarito.pdf",
        "fonte": "Fundação Cesgranrio (via Internet Archive)"
    },
    {
        "id": "petrobras_2012_cesgranrio",
        "orgao": "Petrobras",
        "ano": 2012,
        "banca": "Cesgranrio",
        "cargo": "Engenheiro(a) de Equipamentos Júnior – Mecânica",
        "formato": "multipla_escolha",
        "faixa_questoes": "1-70",
        "arquivo_prova": "provas_anteriores/cesgranrio/petrobras_2012_cesgranrio_engenheiro_mecanica_prova.pdf",
        "arquivo_gabarito": "provas_anteriores/cesgranrio/petrobras_2012_cesgranrio_superior_gabarito.pdf",
        "fonte": "Fundação Cesgranrio (via Internet Archive)"
    },
]

def main():
    provas_ok = []
    for spec in EXAMS_SPEC:
        p_abs = os.path.join(BASE_DIR, spec["arquivo_prova"])
        g_abs = os.path.join(BASE_DIR, spec["arquivo_gabarito"])
        if not os.path.exists(p_abs):
            continue
        doc = pymupdf.open(p_abs)
        p_pages = len(doc)
        doc.close()
        has_gab = os.path.exists(g_abs)
        g_pages = 0
        if has_gab:
            gdoc = pymupdf.open(g_abs)
            g_pages = len(gdoc)
            gdoc.close()
        provas_ok.append({
            **spec,
            "paginas_prova": p_pages,
            "tamanho_prova_kb": round(os.path.getsize(p_abs) / 1024, 1),
            "gabarito_disponivel": has_gab,
            "paginas_gabarito": g_pages,
        })

    out = {
        "total_provas": len(provas_ok),
        "editais_oficiais": [
            "data/editais/edital_petrobras_2021_cebraspe.pdf",
            "data/editais/edital_transpetro_2023_nivel_superior_cesgranrio.pdf",
            "data/editais/edital_transpetro_2026_nivel_superior_cesgranrio.pdf",
        ],
        "provas": provas_ok,
    }
    mpath = os.path.join(PROVAS_DIR, "manifesto_provas.json")
    with open(mpath, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(f"Manifesto atualizado: {len(provas_ok)} provas catalogadas em {mpath}")
    for p in provas_ok:
        print(f"  - {p['orgao']} {p['ano']} ({p['banca']}): {p['paginas_prova']} págs | gabarito={p['gabarito_disponivel']}")

if __name__ == "__main__":
    main()
