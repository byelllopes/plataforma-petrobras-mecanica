import os
import sys
import json
import time
from datetime import datetime
import yt_dlp

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)

from app.db import init_db, get_conn, load_edital, EDITAL_PATH

QUERIES_POR_DISCIPLINA = {
    "portugues": "Língua Portuguesa concurso Petrobras Cebraspe Cesgranrio interpretação gramática aula completa",
    "ingles": "Inglês técnico concurso Petrobras Transpetro interpretação de textos aula completa",
    "termodinamica": "Termodinâmica engenharia mecânica primeira segunda lei entropia concurso Petrobras aula",
    "mecanica_fluidos": "Mecânica dos Fluidos engenharia mecânica Bernoulli perda de carga Moody concurso Petrobras",
    "resistencia_materiais": "Resistência dos Materiais engenharia mecânica flexão torção círculo de Mohr concurso Petrobras",
    "dinamica_mecanismos": "Dinâmica corpo rígido mecanismos engrenagens engenharia mecânica aula completa",
    "metalurgia_materiais": "Metalurgia diagrama ferro carbono tratamentos térmicos engenharia mecânica concurso Petrobras",
    "vibracoes_mecanicas": "Vibrações mecânicas frequência natural ressonância amortecimento engenharia mecânica aula",
    "maquinas_fluxo": "Bombas centrífugas NPSH cavitação compressores engenharia mecânica aula",
    "ciclos_potencia_refrigeracao": "Ciclo Rankine Brayton refrigeração compressão de vapor engenharia mecânica Petrobras",
    "transmissao_calor": "Transferência de calor condução convecção radiação trocadores de calor engenharia mecânica",
    "motores_combustao_interna": "Motores de combustão interna ciclo Otto Diesel engenharia mecânica concurso Petrobras",
    "corrosao": "Corrosão eletroquímica proteção catódica engenharia mecânica concurso Petrobras",
    "selecao_materiais": "Seleção de materiais engenharia mecânica aços inoxidáveis ligas metálicas concurso",
    "soldagem": "Soldagem metalurgia ZTA processos SMAW TIG MIG MAG arco submerso concurso Petrobras",
    "instrumentacao_controle": "Instrumentação industrial controlador PID medição pressão vazão temperatura Petrobras",
    "fabricacao_mecanica": "Processos de fabricação mecânica usinagem conformação fundição engenharia concurso Petrobras",
    "ciencia_dados_digital": "Programação orientada a objetos ciência de dados estatística concurso Petrobras aula",
    "eletrotecnica": "Eletrotécnica motores elétricos indução geradores engenharia concurso Petrobras",
    "elementos_maquinas_normas": "Elementos de máquinas fadiga rolamentos NR-13 ensaios não destrutivos engenharia",
}

BONUS_TERMS = [
    "petrobras", "transpetro", "concurso", "engenharia", "mecânica", "mecanica",
    "aula", "curso", "completo", "revisão", "revisao", "questões", "questoes",
    "cebraspe", "cesgranrio", "univesp", "usp", "unicamp", "cpws", "estratégia", "gran"
]


def score_entry(entry: dict) -> float:
    title = (entry.get("title") or "").lower()
    channel = (entry.get("channel") or entry.get("uploader") or "").lower()
    dur = entry.get("duration") or 0
    views = entry.get("view_count") or 0

    if not title or not entry.get("id"):
        return -999.0
    # Evitar Shorts e videos muito curtos (< 5 min)
    if dur and dur < 300:
        return -100.0
    if "#shorts" in title or "shorts" in (entry.get("url") or "").lower():
        return -100.0

    score = 0.0
    for term in BONUS_TERMS:
        if term in title:
            score += 3.0
        if term in channel:
            score += 2.0

    # Preferencia por aulas substanciais (12 min a 3h)
    if 720 <= dur <= 10800:
        score += 6.0
    elif 300 <= dur < 720:
        score += 2.0
    elif dur > 10800:
        score += 3.0

    # Log-bonus leve por visualizacoes (qualidade/popularidade)
    if views > 50000:
        score += 4.0
    elif views > 10000:
        score += 2.5
    elif views > 1000:
        score += 1.0

    return score


def search_top3_youtube(query: str) -> list:
    opts = {
        "quiet": True,
        "no_warnings": True,
        "extract_flat": True,
        "skip_download": True,
        "ignoreerrors": True,
    }
    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(f"ytsearch8:{query}", download=False)
            entries = info.get("entries") or []
    except Exception as e:
        print(f"    [ERRO yt-dlp] {e}")
        return []

    scored = []
    for e in entries:
        if not e:
            continue
        sc = score_entry(e)
        if sc < -50:
            continue
        vid = e.get("id")
        url = e.get("url") or f"https://www.youtube.com/watch?v={vid}"
        if not url.startswith("http"):
            url = f"https://www.youtube.com/watch?v={vid}"
        scored.append((
            sc,
            {
                "titulo": (e.get("title") or "Videoaula").strip(),
                "canal": (e.get("channel") or e.get("uploader") or "YouTube").strip(),
                "duracao_seg": int(e.get("duration") or 0),
                "url": url,
                "tipo": "playlist" if "playlist" in url else "video",
            },
        ))

    scored.sort(key=lambda x: -x[0])

    # Selecionar top 3 evitando URLs duplicadas (e tentando variar canais quando possivel)
    chosen = []
    seen_urls = set()
    channel_count = {}
    for sc, item in scored:
        if item["url"] in seen_urls:
            continue
        ch = item["canal"].lower()
        if channel_count.get(ch, 0) >= 2 and len(scored) > 3:
            continue
        seen_urls.add(item["url"])
        channel_count[ch] = channel_count.get(ch, 0) + 1
        chosen.append(item)
        if len(chosen) == 3:
            break

    # Se sobrou vaga por restricao de canal, completar com os melhores restantes
    if len(chosen) < 3:
        for sc, item in scored:
            if item["url"] not in seen_urls:
                seen_urls.add(item["url"])
                chosen.append(item)
                if len(chosen) == 3:
                    break

    return chosen


def main():
    init_db()
    edital = load_edital()
    now = datetime.now().isoformat(timespec="seconds")

    all_groups = [
        ("conhecimentos_basicos", edital["conhecimentos_basicos"]),
        ("conhecimentos_especificos", edital["conhecimentos_especificos"]),
    ]

    total_videos = 0
    with get_conn() as conn:
        for group_name, disciplinas in all_groups:
            for disc in disciplinas:
                did = disc["id"]
                query = QUERIES_POR_DISCIPLINA.get(did, f"{disc['nome']} engenharia mecânica concurso Petrobras")
                print(f">>> Curando: {disc['nome']} ({did})...")
                top3 = search_top3_youtube(query)
                disc["videoaulas"] = top3
                conn.execute("DELETE FROM videoaulas WHERE disciplina_id = ?", (did,))
                for idx, v in enumerate(top3, start=1):
                    conn.execute(
                        """
                        INSERT OR REPLACE INTO videoaulas
                        (disciplina_id, titulo, canal, duracao_seg, url, tipo, ordem, curado_em)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (did, v["titulo"], v["canal"], v["duracao_seg"], v["url"], v["tipo"], idx, now),
                    )
                    total_videos += 1
                    mins = v["duracao_seg"] // 60
                    print(f"    [{idx}] {v['titulo'][:65]} ({v['canal']} | {mins} min)")
                time.sleep(0.3)

    # Salvar JSON atualizado com os links de videoaulas curadas
    with open(EDITAL_PATH, "w", encoding="utf-8") as f:
        json.dump(edital, f, ensure_ascii=False, indent=2)

    print(f"\n=== CURADORIA CONCLUÍDA: {total_videos} videoaulas vinculadas ao JSON e ao SQLite ===")


if __name__ == "__main__":
    main()
