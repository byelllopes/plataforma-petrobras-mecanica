import os
import re
import sys
import json
import hashlib
from collections import Counter
from PIL import Image

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)

from app.db import get_conn, load_edital, get_all_disciplinas


def file_md5(path: str) -> str:
    h = hashlib.md5()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


def audit_question_record(q: dict, img_hashes_global: Counter) -> list:
    """
    Avalia rigorosamente um registro de questão e retorna lista de problemas encontrados.
    Retorna lista vazia [] se a questão passou em todas as validações automáticas.
    """
    issues = []
    formato = q["formato"]
    enunc = (q.get("enunciado") or "").strip()
    alts = json.loads(q.get("alternativas_json") or "{}")
    imgs = json.loads(q.get("imagens_json") or "[]")
    gab = q.get("gabarito")
    did = q.get("disciplina_id") or ""
    num = int(q.get("numero") or 0)

    # 1. Enunciado ausente ou muito curto
    if len(enunc) < 20:
        issues.append(f"enunciado_muito_curto ({len(enunc)} chars)")

    # 2. Alternativas (Cesgranrio = multipla_escolha)
    if formato == "multipla_escolha":
        expected = ["A", "B", "C", "D", "E"]
        missing = [k for k in expected if k not in alts or not str(alts[k]).strip()]
        if missing:
            issues.append(f"alternativas_incompletas (faltam: {','.join(missing)})")

        # Alternativas coladas dentro do enunciado
        coladas_enunc = re.findall(r"(?:^|\s)\([A-E]\)(?:\s|$)", enunc)
        if len(coladas_enunc) >= 2:
            issues.append("alternativas_coladas_no_enunciado")

        # Verificar qualidade individual de cada alternativa
        for k, v in alts.items():
            v_str = str(v or "").strip()
            # Outra letra colada dentro desta alternativa
            others = [x for x in expected if x != k and re.search(rf"(?:^|\n)\s*\({x}\)(?:\s|$)", v_str)]
            if others:
                issues.append(f"alternativa_{k}_engoliu_{','.join(others)}")
            # Alternativa com texto gigante (provavelmente engoliu outra questão ou texto)
            if len(v_str) > 380:
                issues.append(f"alternativa_{k}_muito_longa ({len(v_str)} chars)")
            # Alternativa composta apenas de rótulos soltos de diagrama/gráfico (ex: "T\n3\n2'\n4\ns")
            lines_v = [l.strip() for l in v_str.splitlines() if l.strip()]
            if len(lines_v) >= 5 and (sum(len(l) for l in lines_v) / len(lines_v)) < 4.5:
                issues.append(f"alternativa_{k}_provavel_grafico_quebrado")

        # Verificar se enunciado engoliu numero da proxima questao ou de outra questao
        if re.search(r"\n\s*(A|B|C|D|E)\)\s+", enunc):
            issues.append("alternativa_sem_parentese_no_enunciado")

    elif formato == "certo_errado":
        if set(alts.keys()) != {"C", "E"}:
            issues.append("alternativas_cebraspe_invalidas")

    # 3. Gabarito
    if not gab:
        issues.append("gabarito_ausente")
    elif formato == "certo_errado" and gab not in ("C", "E", "X"):
        issues.append(f"gabarito_inconsistente ({gab})")
    elif formato == "multipla_escolha" and gab not in ("A", "B", "C", "D", "E", "X"):
        issues.append(f"gabarito_inconsistente ({gab})")

    # 4. Imagens (ausentes, duplicadas, proporcao suspeita, figura citada ausente)
    if len(imgs) != len(set(imgs)):
        issues.append("imagem_duplicada_na_questao")

    local_hashes = set()
    for rel in imgs:
        abs_p = os.path.join(BASE_DIR, *rel.replace("\\", "/").split("/"))
        if not os.path.exists(abs_p):
            issues.append(f"imagem_nao_encontrada ({rel})")
            continue
        h = file_md5(abs_p)
        if h in local_hashes:
            issues.append("imagem_hash_duplicado_na_questao")
        local_hashes.add(h)
        if img_hashes_global[h] > 1:
            issues.append("imagem_repetida_entre_questoes")
        try:
            with Image.open(abs_p) as im:
                w, ht = im.size
                ratio = ht / max(1, w)
                if w < 45 or ht < 30:
                    issues.append(f"imagem_muito_pequena ({w}x{ht})")
                elif ratio > 3.2 or ratio < 0.08:
                    issues.append(f"imagem_proporcao_suspeita ({w}x{ht})")
                elif ht > 1400:
                    issues.append(f"imagem_muito_alta ({w}x{ht})")
        except Exception:
            issues.append("imagem_corrompida")

    # Figura explicitamente referenciada sem imagem recortada
    t_check = (enunc + " " + (q.get("texto_base") or "")).lower()
    ref_fig = bool(
        re.search(
            r"\b(figura\s+(a\s+seguir|abaixo|acima|precedente|mostra|ilustra)|"
            r"gráfico\s+(a\s+seguir|abaixo|acima)|diagrama\s+(a\s+seguir|abaixo|acima)|"
            r"esquema\s+(a\s+seguir|abaixo|acima)|conforme\s+(a\s+)?figura|"
            r"ilustra\s+a\s+figura|mostrada?\s+na\s+figura)\b",
            t_check,
        )
    )
    if ref_fig and not imgs:
        issues.append("figura_citada_sem_imagem")

    # 5. Classificação duvidosa (básico vs específico)
    if formato == "multipla_escolha":
        if 1 <= num <= 10 and did != "portugues":
            issues.append(f"classificacao_basico_duvidosa ({did})")
        elif 11 <= num <= 20 and did != "ingles":
            issues.append(f"classificacao_basico_duvidosa ({did})")
        elif num >= 21 and did in ("portugues", "ingles"):
            issues.append(f"especifica_classificada_como_basico ({did})")
    elif formato == "certo_errado":
        if num >= 51 and did in ("portugues", "ingles"):
            issues.append(f"especifica_classificada_como_basico ({did})")

    return issues


def run_audit(tag: str = "atual", save_reports: bool = True, baseline: dict = None) -> dict:
    edital = load_edital()
    disc_map = {d["id"]: d["nome"] for d in get_all_disciplinas(edital)}

    with get_conn() as conn:
        rows = [
            dict(r)
            for r in conn.execute(
                """
                SELECT q.*, p.orgao, p.ano, p.banca, p.formato
                FROM questoes q JOIN provas p ON p.id = q.prova_id
                ORDER BY p.ano DESC, p.orgao, q.numero ASC
                """
            ).fetchall()
        ]

    img_hashes = Counter()
    for r in rows:
        for rel in json.loads(r.get("imagens_json") or "[]"):
            abs_p = os.path.join(BASE_DIR, *rel.replace("\\", "/").split("/"))
            if os.path.exists(abs_p):
                img_hashes[file_md5(abs_p)] += 1

    problematic = []
    issue_counts = Counter()
    by_prova = {}

    for r in rows:
        pid = r["prova_id"]
        by_prova.setdefault(pid, {"total": 0, "ok": 0, "com_problemas": 0})
        by_prova[pid]["total"] += 1

        issues = audit_question_record(r, img_hashes)
        if issues:
            by_prova[pid]["com_problemas"] += 1
            for iss in issues:
                key = iss.split(" (")[0]
                issue_counts[key] += 1
            problematic.append({
                "id": r["id"],
                "prova_id": pid,
                "orgao": r["orgao"],
                "ano": r["ano"],
                "banca": r["banca"],
                "numero": r["numero"],
                "disciplina": disc_map.get(r["disciplina_id"], r["disciplina_id"]),
                "gabarito": r["gabarito"],
                "issues": issues,
                "enunciado_preview": (r["enunciado"] or "")[:140].replace("\n", " "),
            })
        else:
            by_prova[pid]["ok"] += 1

    report = {
        "tag": tag,
        "total_questoes": len(rows),
        "questoes_ok": len(rows) - len(problematic),
        "questoes_com_problemas": len(problematic),
        "resumo_por_tipo_problema": dict(issue_counts.most_common()),
        "resumo_por_prova": by_prova,
        "detalhes_questoes_problematicas": problematic,
    }
    if baseline:
        report["comparativo_antes_depois"] = {
            "antes_total": baseline["total_questoes"],
            "antes_ok": baseline["questoes_ok"],
            "antes_problemas": baseline["questoes_com_problemas"],
            "depois_total": report["total_questoes"],
            "depois_ok": report["questoes_ok"],
            "depois_revisao_pendente": report["questoes_com_problemas"],
            "corrigidas_liquido": baseline["questoes_com_problemas"] - report["questoes_com_problemas"],
        }

    if save_reports:
        jpath = os.path.join(BASE_DIR, "relatorio_auditoria_questoes.json")
        with open(jpath, "w", encoding="utf-8") as f:
            json.dump(report, f, ensure_ascii=False, indent=2)

        mpath = os.path.join(BASE_DIR, "relatorio_auditoria_questoes.md")
        md = [
            f"# Relatório de Auditoria do Banco de Questões ({tag})\n",
            f"- **Total de questões auditadas:** {report['total_questoes']}",
            f"- **Questões 100% válidas:** {report['questoes_ok']} ({round(100*report['questoes_ok']/max(1, report['total_questoes']), 1)}%)",
            f"- **Questões sinalizadas (`revisao_pendente = 1`):** {report['questoes_com_problemas']}\n",
        ]
        if baseline:
            comp = report["comparativo_antes_depois"]
            md.append("## Comparativo Antes vs. Depois do Saneamento\n")
            md.append("| Métrica | Antes | Depois |")
            md.append("| :--- | :---: | :---: |")
            md.append(f"| Total de Questões | {comp['antes_total']} | {comp['depois_total']} |")
            md.append(f"| Questões Válidas (OK) | {comp['antes_ok']} | {comp['depois_ok']} |")
            md.append(f"| Com Problemas / Revisão Pendente | {comp['antes_problemas']} | {comp['depois_revisao_pendente']} |")
            md.append("")
        md.append("## Resumo por Tipo de Problema\n")
        md.append("| Tipo de Problema | Ocorrências |")
        md.append("| :--- | :---: |")
        for k, v in issue_counts.most_common():
            md.append(f"| `{k}` | {v} |")
        md.append("\n## Resumo por Prova\n")
        md.append("| Prova | Total | OK | Revisão Pendente |")
        md.append("| :--- | :---: | :---: | :---: |")
        for pid, st_p in by_prova.items():
            md.append(f"| `{pid}` | {st_p['total']} | {st_p['ok']} | {st_p['com_problemas']} |")
        if problematic:
            md.append("\n## Lista de Questões Sinalizadas (`revisao_pendente = 1`)\n")
            md.append("| Prova | Q# | Disciplina | Problemas Detectados |")
            md.append("| :--- | :---: | :--- | :--- |")
            for item in problematic:
                md.append(f"| `{item['prova_id']}` | {item['numero']} | {item['disciplina']} | {', '.join(item['issues'])} |")
        with open(mpath, "w", encoding="utf-8") as f:
            f.write("\n".join(md))

    return report


if __name__ == "__main__":
    rep = run_audit(tag="antes_do_saneamento", save_reports=True)
    print(f"Total: {rep['total_questoes']} | OK: {rep['questoes_ok']} | Com problemas: {rep['questoes_com_problemas']}")
    print("Problemas por tipo:")
    for k, v in rep["resumo_por_tipo_problema"].items():
        print(f"  - {k:45s}: {v}")
    print("\nLista completa das sinalizadas:")
    for it in rep["detalhes_questoes_problematicas"]:
        print(f"  {it['prova_id']:36s} Q{it['numero']:<3d} | {it['issues']}")
