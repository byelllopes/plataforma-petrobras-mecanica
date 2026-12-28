import os
import re
import sys
import json
import unicodedata
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from app.db import (
    init_db,
    get_conn,
    load_edital,
    get_all_disciplinas,
    list_usuarios,
    seed_progresso_for_user,
    upsert_trilha_aula,
    checkpoint_db,
    format_hours_short,
)

RAW_SEFAZ_PATH = os.path.join(BASE_DIR, "data", "trilha_sefaz_ba_raw.txt")
EDITAL_SEFAZ_PATH = os.path.join(BASE_DIR, "edital_sefaz_ba.json")

BLOCOS_ORDEM_SEFAZ = [
    "Básicos & Exatas",
    "Direito & Legislação",
    "Núcleo Fiscal",
    "Contabilidade, Gestão & TI",
    "Bônus (Opcional)",
]

SEFAZ_DISCIPLINA_META = {
    "Língua Portuguesa": {
        "id": "sefaz_lingua_portuguesa",
        "bloco": "Básicos & Exatas",
        "peso": "Muito Alto",
    },
    "Estatística e Raciocínio Lógico": {
        "id": "sefaz_estatistica_rl",
        "bloco": "Básicos & Exatas",
        "peso": "Alto",
    },
    "Raciocínio Lógico Matemático": {
        "id": "sefaz_rlm",
        "bloco": "Básicos & Exatas",
        "peso": "Alto",
    },
    "Matemática Financeira": {
        "id": "sefaz_matematica_financeira",
        "bloco": "Básicos & Exatas",
        "peso": "Médio",
    },
    "Direito Constitucional": {
        "id": "sefaz_direito_constitucional",
        "bloco": "Direito & Legislação",
        "peso": "Alto",
    },
    "Direito Administrativo": {
        "id": "sefaz_direito_administrativo",
        "bloco": "Direito & Legislação",
        "peso": "Alto",
    },
    "Noções de Igualdade Racial e de Gênero": {
        "id": "sefaz_igualdade_racial_genero",
        "bloco": "Direito & Legislação",
        "peso": "Complementar",
    },
    "Direito Tributário": {
        "id": "sefaz_direito_tributario",
        "bloco": "Núcleo Fiscal",
        "peso": "Muito Alto",
    },
    "Legislação Tributária": {
        "id": "sefaz_legislacao_tributaria",
        "bloco": "Núcleo Fiscal",
        "peso": "Muito Alto",
    },
    "Contabilidade Geral": {
        "id": "sefaz_contabilidade_geral",
        "bloco": "Contabilidade, Gestão & TI",
        "peso": "Muito Alto",
    },
    "Tecnologia da Informação": {
        "id": "sefaz_tecnologia_informacao",
        "bloco": "Contabilidade, Gestão & TI",
        "peso": "Muito Alto",
    },
    "Gestão Organizacional": {
        "id": "sefaz_gestao_organizacional",
        "bloco": "Contabilidade, Gestão & TI",
        "peso": "Médio",
    },
    "Bônus - Inteligência e Equilíbrio Emocional": {
        "id": "sefaz_bonus_emocional",
        "bloco": "Bônus (Opcional)",
        "peso": "Opcional",
    },
}

PAT_TOPICO = re.compile(r"^\s*Tópico\s+(\d+)\s*$")
PAT_AULA = re.compile(r"^\s*(\d+)\s*-\s*(.+?)\s*$")
PAT_DUR = re.compile(r"^\s*(\d{1,2}):(\d{2}):(\d{2})\s*$")
PAT_PROF = re.compile(r"^\s*Prof\.?\s+(.+?)\s*$")

IGNORED_HEADERS = {"Conteúdo deste curso", "Videoaulas", "Aulas em PDF"}


def normalize_ascii(text: str) -> str:
    nfkd = unicodedata.normalize("NFKD", text or "")
    return "".join(ch for ch in nfkd if not unicodedata.combining(ch)).lower()


def slugify_disc(name: str) -> str:
    clean = re.sub(r"[^a-z0-9]+", "_", normalize_ascii(name)).strip("_")
    return f"sefaz_{clean}"


def classify_tag_tipo(titulo: str) -> str:
    t = normalize_ascii(titulo)
    if "simulado" in t:
        return "simulado"
    if any(k in t for k in ("atualizacao", "atualiza valores", "reforma", "lc 214", "ec 132")):
        return "atualizacao"
    if any(k in t for k in ("exercicio", "questoes", "questao")):
        return "exercicios"
    return "teoria"


def parse_duration_seg(dur_str: str) -> int:
    m = PAT_DUR.match(dur_str or "")
    if not m:
        return 0
    h, mn, s = int(m.group(1)), int(m.group(2)), int(m.group(3))
    return h * 3600 + mn * 60 + s


def short_topic_title(topico_numero: int, ementa: str) -> str:
    clean = re.sub(r"\s+", " ", (ementa or "").strip())
    if not clean:
        return f"Tópico {topico_numero}"
    if len(clean) <= 130:
        return clean
    cut = clean[:127].rsplit(" ", 1)[0].rstrip(".,;:- ")
    return f"{cut}..."


def parse_sefaz_raw(raw_path: str = RAW_SEFAZ_PATH) -> list:
    """
    Lê o arquivo bruto no formato:
      Disciplina -> Tópico N -> ementa -> aulas (N - Título, [Assistir], [HH:MM:SS | Em produção], Prof. Nome)
    Retorna lista estruturada de disciplinas e tópicos com todas as aulas classificadas.
    """
    if not os.path.exists(raw_path):
        raise FileNotFoundError(f"Arquivo bruto não encontrado: {raw_path}")

    with open(raw_path, "r", encoding="utf-8") as f:
        lines = [line.rstrip("\r\n") for line in f]

    disciplinas_parsed = []
    cur_disc = None
    cur_topic = None
    in_profs_footer = False
    i = 0
    n = len(lines)

    while i < n:
        raw_line = lines[i]
        s = raw_line.strip()
        if not s or s in IGNORED_HEADERS:
            i += 1
            continue

        # Bloco de rodapé "Professores deste curso"
        if s == "Professores deste curso":
            in_profs_footer = True
            i += 1
            continue

        if in_profs_footer:
            if s.startswith("Foto do professor") or s.startswith("Professor sem foto"):
                # Pula a linha de avatar e a linha imediatamente seguinte com o nome do professor
                i += 2
                continue
            # Verifica se chegamos a um novo Tópico ou nova Disciplina
            nxt_s = lines[i + 1].strip() if i + 1 < n else ""
            if PAT_TOPICO.match(raw_line) or PAT_TOPICO.match(nxt_s):
                in_profs_footer = False
            else:
                # Linha solta de nome de professor dentro do rodapé
                i += 1
                continue

        # Início de nova Disciplina: linha atual seguida imediatamente por "Tópico 1" (ou "Tópico N")
        nxt_line = lines[i + 1] if i + 1 < n else ""
        if not PAT_TOPICO.match(raw_line) and PAT_TOPICO.match(nxt_line):
            disc_name = s
            meta = SEFAZ_DISCIPLINA_META.get(
                disc_name,
                {"id": slugify_disc(disc_name), "bloco": "Outros", "peso": "Médio"},
            )
            cur_disc = {
                "id": meta["id"],
                "nome": disc_name,
                "bloco": meta["bloco"],
                "peso_estrategico": meta["peso"],
                "topicos": [],
            }
            disciplinas_parsed.append(cur_disc)
            cur_topic = None
            i += 1
            continue

        # Início de Tópico N
        m_top = PAT_TOPICO.match(raw_line)
        if m_top and cur_disc is not None:
            top_num = int(m_top.group(1))
            ementa = ""
            if i + 1 < n:
                cand_ementa = lines[i + 1].strip()
                if not PAT_AULA.match(cand_ementa) and not PAT_TOPICO.match(cand_ementa) and cand_ementa != "Professores deste curso":
                    ementa = cand_ementa
                    i += 2
                else:
                    i += 1
            else:
                i += 1

            cur_topic = {
                "topico_numero": top_num,
                "ementa": ementa,
                "aulas": [],
            }
            cur_disc["topicos"].append(cur_topic)
            continue

        # Item de Aula: "N - Título"
        m_aula = PAT_AULA.match(raw_line)
        if m_aula and cur_topic is not None:
            aula_num = int(m_aula.group(1))
            titulo = m_aula.group(2).strip()
            duracao_seg = 0
            em_producao = False
            professor = ""
            i += 1

            # Consumir linhas opcionais associadas a esta aula: Assistir, HH:MM:SS / Em produção, Prof. Nome
            while i < n:
                sub_s = lines[i].strip()
                if not sub_s:
                    i += 1
                    continue
                if sub_s == "Assistir":
                    i += 1
                    continue
                if PAT_DUR.match(sub_s):
                    duracao_seg = parse_duration_seg(sub_s)
                    i += 1
                    continue
                if normalize_ascii(sub_s) == "em producao":
                    em_producao = True
                    i += 1
                    continue
                m_prof = PAT_PROF.match(sub_s)
                if m_prof:
                    professor = m_prof.group(1).strip()
                    i += 1
                    break
                # Chegou no próximo bloco/aula/tópico sem linha de professor
                break

            is_inativo = ("inativo" in normalize_ascii(titulo)) or em_producao
            ativa = 0 if is_inativo else 1
            tag_tipo = classify_tag_tipo(titulo)

            # Evitar colisão se houver número de aula repetido no mesmo tópico
            existing_nums = {a["aula_numero"] for a in cur_topic["aulas"]}
            while aula_num in existing_nums:
                aula_num += 1

            cur_topic["aulas"].append(
                {
                    "aula_numero": aula_num,
                    "titulo": titulo,
                    "duracao_seg": duracao_seg,
                    "professor": professor,
                    "formato": "video",
                    "tag_tipo": tag_tipo,
                    "ativa": ativa,
                    "em_producao": em_producao,
                }
            )
            continue

        # Fallback: avançar linha desconhecida sem travar
        i += 1

    # Ordenar disciplinas pela ordem oficial dos blocos solicitados
    bloco_rank = {b: idx for idx, b in enumerate(BLOCOS_ORDEM_SEFAZ)}
    disciplinas_parsed.sort(key=lambda d: bloco_rank.get(d["bloco"], 99))
    return disciplinas_parsed


def build_edital_sefaz_json(disciplinas_parsed: list) -> dict:
    disciplinas_out = []
    for d in disciplinas_parsed:
        subtopicos = []
        disc_aulas_ativas = 0
        disc_aulas_inativas = 0
        disc_duracao_seg = 0

        for t in d["topicos"]:
            t_num = t["topico_numero"]
            ativas = [a for a in t["aulas"] if a["ativa"] == 1]
            inativas = [a for a in t["aulas"] if a["ativa"] == 0]
            t_dur = sum(a["duracao_seg"] for a in ativas)

            disc_aulas_ativas += len(ativas)
            disc_aulas_inativas += len(inativas)
            disc_duracao_seg += t_dur

            subtopicos.append(
                {
                    "id": f"{d['id']}_t{t_num}",
                    "codigo": f"T{t_num:02d}",
                    "topico_numero": t_num,
                    "titulo": short_topic_title(t_num, t["ementa"]),
                    "ementa": t["ementa"],
                    "total_aulas_ativas": len(ativas),
                    "total_aulas_inativas": len(inativas),
                    "duracao_total_seg": t_dur,
                    "controle_manual": len(ativas) == 0,
                    "aulas": [
                        {
                            "aula_numero": a["aula_numero"],
                            "titulo": a["titulo"],
                            "duracao_seg": a["duracao_seg"],
                            "professor": a["professor"],
                            "formato": a["formato"],
                            "tag_tipo": a["tag_tipo"],
                            "ativa": a["ativa"],
                        }
                        for a in t["aulas"]
                    ],
                }
            )

        disciplinas_out.append(
            {
                "id": d["id"],
                "nome": d["nome"],
                "bloco": d["bloco"],
                "peso_estrategico": d["peso_estrategico"],
                "total_topicos": len(subtopicos),
                "total_aulas_ativas": disc_aulas_ativas,
                "total_aulas_inativas": disc_aulas_inativas,
                "duracao_total_seg": disc_duracao_seg,
                "subtopicos": subtopicos,
            }
        )

    return {
        "concurso_id": "sefaz_ba",
        "concurso": "SEFAZ-BA — Área Fiscal (Trilha Completa)",
        "bloco_bonus": "Bônus (Opcional)",
        "blocos_ordem": BLOCOS_ORDEM_SEFAZ,
        "atualizado_em": datetime.now().isoformat(timespec="seconds"),
        "disciplinas": disciplinas_out,
    }


def sync_sefaz_to_db(edital_sefaz: dict) -> dict:
    upserted = 0
    ativas = 0
    inativas = 0
    duracao_meta_seg = 0
    bloco_bonus = edital_sefaz.get("bloco_bonus")

    with get_conn() as conn:
        for disc in edital_sefaz.get("disciplinas", []):
            is_bonus = bool(bloco_bonus and disc["bloco"] == bloco_bonus)
            for sub in disc.get("subtopicos", []):
                t_num = sub["topico_numero"]
                ementa = sub.get("ementa", "")
                for a in sub.get("aulas", []):
                    upsert_trilha_aula(
                        concurso_id="sefaz_ba",
                        bloco=disc["bloco"],
                        disciplina=disc["nome"],
                        disciplina_id=disc["id"],
                        topico_numero=t_num,
                        topico_ementa=ementa,
                        aula_numero=a["aula_numero"],
                        titulo=a["titulo"],
                        duracao_seg=a["duracao_seg"],
                        professor=a["professor"],
                        formato=a["formato"],
                        tag_tipo=a["tag_tipo"],
                        ativa=a["ativa"],
                        url="",
                        conn=conn,
                    )
                    upserted += 1
                    if a["ativa"]:
                        ativas += 1
                        if not is_bonus:
                            duracao_meta_seg += int(a["duracao_seg"] or 0)
                    else:
                        inativas += 1

    return {
        "upserted": upserted,
        "ativas": ativas,
        "inativas": inativas,
        "duracao_meta_seg": duracao_meta_seg,
    }


def sync_petrobras_to_trilha_aulas() -> dict:
    """
    Mapeia as videoaulas curadas existentes da Petrobras (`videoaulas` / `edital_petrobras_mecanica.json`)
    + 1 entrada de Apostila Teórica PDF por disciplina em `trilha_aulas`,
    habilitando controle de horas e progresso parcial também na Petrobras.
    """
    edital_pet = load_edital("petrobras_mecanica")
    discs = get_all_disciplinas(edital_pet, "petrobras_mecanica")
    n_videos = 0
    n_pdfs = 0
    total_dur = 0

    with get_conn() as conn:
        for disc in discs:
            did = disc["id"]
            vids = conn.execute(
                """
                SELECT titulo, canal, duracao_seg, url, ordem
                FROM videoaulas
                WHERE disciplina_id = ?
                ORDER BY ordem ASC, id ASC
                """,
                (did,),
            ).fetchall()

            if not vids:
                vids = [
                    {
                        "titulo": v.get("titulo", ""),
                        "canal": v.get("canal", "YouTube"),
                        "duracao_seg": int(v.get("duracao_seg") or 0),
                        "url": v.get("url", ""),
                        "ordem": idx,
                    }
                    for idx, v in enumerate(disc.get("videoaulas", []), 1)
                ]

            ementa_resumo = "; ".join(s["titulo"] for s in disc.get("subtopicos", [])[:5])
            for idx, v in enumerate(vids, 1):
                dur = int(v["duracao_seg"] or 0)
                tag = classify_tag_tipo(v["titulo"])
                upsert_trilha_aula(
                    concurso_id="petrobras_mecanica",
                    bloco=disc["bloco"],
                    disciplina=disc["nome"],
                    disciplina_id=did,
                    topico_numero=0,
                    topico_ementa=ementa_resumo,
                    aula_numero=idx,
                    titulo=v["titulo"],
                    duracao_seg=dur,
                    professor=v["canal"] or "YouTube",
                    formato="video",
                    tag_tipo=tag,
                    ativa=1,
                    url=v["url"] or "",
                    conn=conn,
                )
                n_videos += 1
                total_dur += dur

            # Entrada correspondente à Apostila Teórica PDF (fpdf2) da disciplina
            upsert_trilha_aula(
                concurso_id="petrobras_mecanica",
                bloco=disc["bloco"],
                disciplina=disc["nome"],
                disciplina_id=did,
                topico_numero=0,
                topico_ementa=ementa_resumo,
                aula_numero=1,
                titulo=f"Apostila Teórica LaTeX (PDF) — {disc['nome']}",
                duracao_seg=0,
                professor="Plataforma Mecânica (Gerador PDF)",
                formato="pdf",
                tag_tipo="teoria",
                ativa=1,
                url="",
                conn=conn,
            )
            n_pdfs += 1

    return {"videos": n_videos, "pdfs": n_pdfs, "duracao_seg": total_dur}


def main():
    print("1) Inicializando/migrando banco SQLite de forma segura...")
    init_db()

    if os.path.exists(RAW_SEFAZ_PATH):
        print(f"2) Parseando trilha bruta SEFAZ-BA: {RAW_SEFAZ_PATH}")
        parsed = parse_sefaz_raw(RAW_SEFAZ_PATH)
        edital_sefaz = build_edital_sefaz_json(parsed)
        with open(EDITAL_SEFAZ_PATH, "w", encoding="utf-8") as f:
            json.dump(edital_sefaz, f, ensure_ascii=False, indent=2)
        print(f"   [OK] Exportado {EDITAL_SEFAZ_PATH} ({len(edital_sefaz['disciplinas'])} disciplinas)")
    elif os.path.exists(EDITAL_SEFAZ_PATH):
        print(f"2) Arquivo bruto local ausente; carregando metadados limpos de {EDITAL_SEFAZ_PATH}...")
        with open(EDITAL_SEFAZ_PATH, "r", encoding="utf-8") as f:
            edital_sefaz = json.load(f)
    else:
        raise FileNotFoundError("Nem data/trilha_sefaz_ba_raw.txt nem edital_sefaz_ba.json foram encontrados.")

    print("3) Populando trilha_aulas (SEFAZ-BA) via upsert seguro...")
    sefaz_stats = sync_sefaz_to_db(edital_sefaz)
    print(
        f"   [OK] SEFAZ-BA: {sefaz_stats['upserted']} aulas importadas "
        f"({sefaz_stats['ativas']} ativas, {sefaz_stats['inativas']} inativas/em produção) | "
        f"Carga horária meta (sem Bônus): {format_hours_short(sefaz_stats['duracao_meta_seg'])}"
    )

    print("4) Mapeando videoaulas e apostilas PDF da Petrobras em trilha_aulas...")
    pet_stats = sync_petrobras_to_trilha_aulas()
    print(
        f"   [OK] Petrobras: {pet_stats['videos']} videoaulas + {pet_stats['pdfs']} apostilas PDF | "
        f"Carga horária vídeos: {format_hours_short(pet_stats['duracao_seg'])}"
    )

    print("5) Garantindo tópicos semeados para todos os usuários em ambos os concursos...")
    for u in list_usuarios():
        seed_progresso_for_user(u["id"])

    checkpoint_db()

    # Resumo detalhado por disciplina SEFAZ-BA
    print("\n=== RESUMO SEFAZ-BA POR BLOCO / DISCIPLINA ===")
    for d in edital_sefaz["disciplinas"]:
        manual_tag = " [CONTROLE MANUAL]" if d["total_aulas_ativas"] == 0 else ""
        print(
            f"  [{d['bloco']}] {d['nome']}: "
            f"{d['total_topicos']} tópicos | {d['total_aulas_ativas']} ativas / {d['total_aulas_inativas']} inativas | "
            f"{format_hours_short(d['duracao_total_seg'])}{manual_tag}"
        )


if __name__ == "__main__":
    main()
