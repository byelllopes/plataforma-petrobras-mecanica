import os
import re
import sys
import json
import unicodedata
from datetime import datetime
import pymupdf

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)

from app.db import init_db, get_conn, load_edital, get_all_disciplinas

IMGS_DIR = os.path.join(BASE_DIR, "data", "questoes_imgs")
os.makedirs(IMGS_DIR, exist_ok=True)


def normalize_text(s: str) -> str:
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode("ascii")
    return s.lower()


def clean_extracted_text(s: str) -> str:
    if not s:
        return ""
    # Remover hifenizacao de quebra de linha tipica de PDF (soft hyphen \xad ou hifen no fim de linha)
    s = s.replace("\xad\n", "").replace("\xad", "")
    s = re.sub(r"-\n([a-záéíóúâêôãõç])", r"\1", s)
    s = re.sub(r"[ \t]+", " ", s)
    s = re.sub(r"\n{3,}", "\n\n", s)
    return s.strip()


# =====================================================================
# 1. EXTRATORES DE GABARITOS OFICIAIS (100% AUDITADOS POR FORMATO)
# =====================================================================

def parse_gabarito_cebraspe(pdf_path: str) -> dict:
    """Extrai {numero: (gabarito, anulada)} dos gabaritos oficiais em matriz do Cebraspe."""
    doc = pymupdf.open(pdf_path)
    full = "\n".join(p.get_text("text") for p in doc)
    doc.close()

    tokens = [t.strip() for t in full.splitlines() if t.strip()]
    gabarito = {}
    i = 0
    while i < len(tokens):
        # Detectar inicio de bloco de 20 numeros consecutivos (ex: 1..20, 51..70, 111..120 + 0s)
        if tokens[i].isdigit() and 1 <= int(tokens[i]) <= 120:
            nums = []
            j = i
            while j < len(tokens) and tokens[j].isdigit() and len(nums) < 20:
                nums.append(int(tokens[j]))
                j += 1
            if len(nums) == 20 and nums[0] > 0:
                # Proximos 20 tokens sao as respostas (C, E, X, 0)
                ans = tokens[j : j + 20]
                if len(ans) == 20 and all(a in ("C", "E", "X", "0") for a in ans):
                    for n, a in zip(nums, ans):
                        if n > 0 and a in ("C", "E", "X"):
                            gabarito[n] = (a, 1 if a == "X" else 0)
                    i = j + 20
                    continue
        i += 1
    return gabarito


def _extract_pairs_from_text(text: str) -> dict:
    """Extrai pares '21 - C' ou '25 - ANULADA' de texto livre."""
    res = {}
    t = re.sub(r"ANU-\s*LADA", "ANULADA", text, flags=re.I)
    t = re.sub(r"\s+", " ", t)
    for m in re.finditer(r"\b(\d{1,2})\s*[-–]\s*(ANULADA?|[A-E])\b", t, re.I):
        num = int(m.group(1))
        val = m.group(2).upper()
        if "ANUL" in val:
            res[num] = ("X", 1)
        else:
            res[num] = (val, 0)
    return res


def parse_gabarito_cesgranrio_table_single(pdf_path: str, prova_marker: str) -> dict:
    """Usado para Transpetro 2026 (PROVA 53), Petrobras 2018 (PROVA 5) e Transpetro 2018 (PROVA 25)."""
    doc = pymupdf.open(pdf_path)
    gab = {}

    # 1. Conhecimentos Basicos (pagina 1)
    p0_text = doc[0].get_text("text")
    idx_esp = p0_text.upper().find("CONHECIMENTOS ESPEC")
    bas_text = p0_text[:idx_esp] if idx_esp != -1 else p0_text
    for k, v in _extract_pairs_from_text(bas_text).items():
        if 1 <= k <= 20:
            gab[k] = v

    # 2. Tabela da prova especifica
    marker_norm = normalize_text(prova_marker)
    for page in doc:
        if marker_norm not in normalize_text(page.get_text("text")):
            continue
        tabs = page.find_tables()
        for tab in tabs.tables:
            rows = tab.extract()
            header_text = " ".join(
                str(c or "") for r in rows[:3] for c in r
            )
            if marker_norm in normalize_text(header_text):
                # Juntar celulas de cada linha preservando ordem
                for r in rows[1:]:
                    line = " ".join(str(c).strip() for c in r if c and str(c).strip())
                    # Tambem juntar casos onde "21 -" e "D" estao em celulas separadas
                    for k, v in _extract_pairs_from_text(line).items():
                        if 21 <= k <= 70:
                            gab[k] = v
                break
    doc.close()
    return gab


def parse_gabarito_transpetro_2023(pdf_path: str) -> dict:
    """Transpetro 2023 tem 4 provas lado a lado na pagina 7; PROVA 24 e a coluna mais a direita."""
    doc = pymupdf.open(pdf_path)
    gab = {}

    # Basicos na pag 1
    p0_text = doc[0].get_text("text")
    for k, v in _extract_pairs_from_text(p0_text).items():
        if 1 <= k <= 20:
            gab[k] = v

    # Especificos: achar pagina com "PROVA 24"
    for page in doc:
        txt = page.get_text("text")
        if "PROVA 24" not in txt.upper():
            continue
        # Achar x0 da palavra "PROVA 24" via search_for
        rects = page.search_for("PROVA 24")
        if not rects:
            continue
        x_start = max(0, rects[0].x0 - 35)
        clip = pymupdf.Rect(x_start, rects[0].y0, page.rect.width, page.rect.height)
        col_text = page.get_text("text", clip=clip)
        for k, v in _extract_pairs_from_text(col_text).items():
            if 21 <= k <= 70:
                gab[k] = v
    doc.close()
    return gab


def parse_gabarito_petrobras_2012(pdf_path: str) -> dict:
    """Petrobras 2012 tem tabela multi-coluna; Prova 17 (Eng. Equipamentos Jr - Mecanica) fica na pag 2."""
    doc = pymupdf.open(pdf_path)
    gab = {}

    # Basicos na pag 1 (antes de CONHECIMENTOS ESPECIFICOS)
    p0_text = doc[0].get_text("text")
    idx_esp = p0_text.upper().find("CONHECIMENTOS ESPEC")
    bas_text = p0_text[:idx_esp] if idx_esp != -1 else p0_text
    for k, v in _extract_pairs_from_text(bas_text).items():
        if 1 <= k <= 20:
            gab[k] = v

    # Especificos na pag 2: localizar coluna "Mecânica" (Prova 17)
    p1 = doc[1]
    tabs = p1.find_tables()
    if tabs.tables:
        rows = tabs.tables[0].extract()
        # Encontrar indice da coluna que contem "Mecânica"
        col_idx = None
        for r in rows[:5]:
            for ci, cell in enumerate(r):
                if cell and "mecânica" in cell.lower():
                    col_idx = ci
                    break
            if col_idx is not None:
                break
        if col_idx is not None:
            col_texts = []
            for r in rows:
                # Algumas linhas podem espalhar numero e letra em col_idx e col_idx+1
                c0 = str(r[col_idx] or "").strip() if col_idx < len(r) else ""
                c1 = str(r[col_idx + 1] or "").strip() if col_idx + 1 < len(r) else ""
                if c0 or c1:
                    col_texts.append(f"{c0} {c1}")
            for k, v in _extract_pairs_from_text("\n".join(col_texts)).items():
                if 21 <= k <= 70:
                    gab[k] = v

    # Fallback via bounding box caso a tabela tenha dividido colunas
    if len([k for k in gab if k >= 21]) < 45:
        rects_17 = p1.search_for("Mecânica")
        rects_18 = p1.search_for("Terminais")
        if rects_17 and rects_18:
            x0 = rects_17[0].x0 - 8
            x1 = rects_18[0].x0 - 5
            clip = pymupdf.Rect(x0, rects_17[0].y1, x1, p1.rect.height)
            col_text = p1.get_text("text", clip=clip)
            for k, v in _extract_pairs_from_text(col_text).items():
                if 21 <= k <= 70:
                    gab[k] = v

    doc.close()
    return gab


# =====================================================================
# 2. EXTRATOR DE IMAGENS / FIGURAS POR COLUNA E REGIÃO
# =====================================================================

def extract_visual_crops(page, col_x0: float, col_x1: float, y_top: float, y_bot: float, prefix: str) -> list:
    """
    Detecta se há imagens raster ou desenhos vetoriais (gráficos, diagramas, equações em vetor)
    dentro da faixa [y_top, y_bot] na coluna [col_x0, col_x1] e salva um recorte PNG nítido.
    """
    if y_bot - y_top < 18:
        return []
    region = pymupdf.Rect(col_x0, max(0, y_top), col_x1, min(page.rect.height, y_bot))

    # Checar imagens raster na regiao
    img_rects = []
    for info in page.get_image_info(xrefs=False):
        r = pymupdf.Rect(info["bbox"])
        if r.intersects(region) and r.width > 25 and r.height > 18:
            # Ignorar logos gigantes de cabecalho/marca d'agua
            if r.height < page.rect.height * 0.7 and r.y0 > 45:
                img_rects.append(r & region)

    # Checar aglomerados de desenhos vetoriais (ex: diagramas de vigas, ciclos P-V, tabelas graficas)
    draw_rects = []
    try:
        for d in page.get_drawings():
            r = pymupdf.Rect(d["rect"])
            if r.intersects(region) and r.y0 > 50 and r.y1 < page.rect.height - 40:
                # Ignorar linhas finas simples de sublinhado ou bordas de pagina inteira
                if (r.width > 12 and r.height > 12) and r.width < (col_x1 - col_x0) * 0.98:
                    draw_rects.append(r & region)
    except Exception:
        pass

    has_graphic = bool(img_rects) or (len(draw_rects) >= 6)
    if not has_graphic:
        return []

    # Calcular caixa unida dos elementos visuais
    all_r = img_rects if img_rects else draw_rects
    ux0 = max(col_x0, min(r.x0 for r in all_r) - 6)
    uy0 = max(region.y0, min(r.y0 for r in all_r) - 6)
    ux1 = min(col_x1, max(r.x1 for r in all_r) + 6)
    uy1 = min(region.y1, max(r.y1 for r in all_r) + 6)
    crop = pymupdf.Rect(ux0, uy0, ux1, uy1)

    if crop.width < 35 or crop.height < 25:
        return []

    fname = f"{prefix}.png"
    fpath = os.path.join(IMGS_DIR, fname)
    pix = page.get_pixmap(clip=crop, dpi=180)
    pix.save(fpath)
    return [f"data/questoes_imgs/{fname}"]


# =====================================================================
# 3. PARSERS DE PROVAS (CEBRASPE E CESGRANRIO)
# =====================================================================

def get_column_blocks(page, header_y: float = 55.0, footer_margin: float = 35.0):
    """Retorna blocos de texto ordenados por coluna (esquerda -> direita) e y0."""
    w = page.rect.width
    h = page.rect.height
    mid = w / 2.0
    blocks = page.get_text("blocks")
    left_col = []
    right_col = []
    for b in blocks:
        x0, y0, x1, y1, text, bno, btype = b
        if btype != 0:
            continue
        if y1 < header_y or y0 > h - footer_margin:
            continue
        txt = text.strip()
        if not txt:
            continue
        # Ignorar cabecalhos/rodapes repetidos
        low = txt.lower()
        if any(skip in low for skip in [
            "cebraspe | petrobras",
            "espaço livre",
            "espaco livre",
            "página ",
            "rascunho",
        ]):
            continue
        # Decidir coluna pelo ponto central
        cx = (x0 + x1) / 2.0
        # Se bloco cruza a pagina inteira (ex: titulo de bloco), tratar conforme x0
        if x0 < mid - 25:
            left_col.append((x0, y0, x1, y1, txt))
        else:
            right_col.append((x0, y0, x1, y1, txt))

    left_col.sort(key=lambda b: (b[1], b[0]))
    right_col.sort(key=lambda b: (b[1], b[0]))
    return [(0, b) for b in left_col] + [(1, b) for b in right_col]


def parse_prova_cebraspe(pdf_path: str, prova_id: str, min_q: int, max_q: int, gabarito: dict) -> list:
    """Extrai itens Certo/Errado do Cebraspe preservando texto-base compartilhado e figuras."""
    doc = pymupdf.open(pdf_path)
    questoes = {}
    bloco_atual = "Conhecimentos Básicos" if min_q == 1 else "Bloco I"
    texto_base_buf = []
    current_q = None
    last_item_y = 60.0
    last_col = 0

    for p_idx, page in enumerate(doc):
        w = page.rect.width
        mid = w / 2.0
        col_blocks = get_column_blocks(page, header_y=55.0, footer_margin=30.0)

        for col, (x0, y0, x1, y1, txt) in col_blocks:
            col_x0 = 15.0 if col == 0 else mid - 5.0
            col_x1 = mid + 5.0 if col == 0 else w - 15.0

            if col != last_col:
                last_item_y = 60.0
                last_col = col

            # Pular instrucoes iniciais da pagina 1 de Conhecimentos Basicos
            if p_idx == 0 and ("folha de respostas" in txt.lower() or "658cb1" in txt.lower() or "cada um dos itens das provas" in txt.lower()):
                continue

            # Detectar mudanca de Bloco
            m_bloco = re.search(r"\bBLOCO\s+(I{1,3})\b", txt)
            if m_bloco and len(txt) < 80:
                bloco_atual = f"Bloco {m_bloco.group(1)}"
                texto_base_buf = []
                continue
            if "CONHECIMENTOS BÁSICOS" in txt.upper() or "CONHECIMENTOS ESPECÍFICOS" in txt.upper():
                if len(txt) < 60:
                    continue

            # Normalizar casos onde o numero do item fica sozinho em uma linha (ex: "7 \nA supressao...")
            norm_txt = re.sub(r"(?m)^(\d{1,3})\s*\n\s*", r"\1 ", txt)
            lines = [l.strip() for l in norm_txt.splitlines() if l.strip()]
            i = 0
            while i < len(lines):
                line = lines[i]
                m_item = re.match(r"^(\d{1,3})\s+(.+)$", line)
                is_valid_num = False
                if m_item:
                    num = int(m_item.group(1))
                    if min_q <= num <= max_q and num not in questoes:
                        expected = max(questoes.keys()) + 1 if questoes else min_q
                        if num <= expected + 5:
                            is_valid_num = True

                if is_valid_num:
                    item_lines = [m_item.group(2).strip()]
                    i += 1
                    while i < len(lines):
                        nxt = lines[i]
                        m_nxt = re.match(r"^(\d{1,3})\s+(.+)$", nxt)
                        if m_nxt and min_q <= int(m_nxt.group(1)) <= max_q and int(m_nxt.group(1)) > num and int(m_nxt.group(1)) <= num + 3:
                            break
                        item_lines.append(nxt)
                        i += 1

                    enunciado = clean_extracted_text("\n".join(item_lines))
                    tbase = clean_extracted_text("\n".join(texto_base_buf))

                    # Recortar figura se houver entre ultimo item e este item (ou no texto-base)
                    imgs = extract_visual_crops(
                        page, col_x0, col_x1, last_item_y, y1, f"{prova_id}_q{num}"
                    )

                    gab_val, anulada = gabarito.get(num, (None, 0))
                    questoes[num] = {
                        "prova_id": prova_id,
                        "numero": num,
                        "bloco": bloco_atual,
                        "texto_base": tbase,
                        "enunciado": enunciado,
                        "alternativas": {"C": "Certo", "E": "Errado"},
                        "gabarito": gab_val,
                        "anulada": anulada,
                        "imagens": imgs,
                        "pagina_pdf": p_idx + 1,
                    }
                    current_q = num
                    last_item_y = y1
                else:
                    # Se a linha pertence a continuacao do item anterior ou e novo texto-base?
                    # No Cebraspe, comandos de novo texto-base costumam terminar com "julgue o(s) item(ns)" ou ser paragrafo apos um item completo
                    if current_q is not None and not any(
                        kw in txt.lower()
                        for kw in ["julgue o", "julgue os", "texto ", "figura ", "gráfico ", "tabela ", "a respeito", "considerando", "com base", "em relação"]
                    ) and len(questoes[current_q]["enunciado"]) < 350 and not questoes[current_q]["enunciado"].endswith("."):
                        questoes[current_q]["enunciado"] = clean_extracted_text(
                            questoes[current_q]["enunciado"] + " " + line
                        )
                    else:
                        # Iniciar/acumular novo texto-base se o item anterior ja terminou
                        if current_q is not None:
                            texto_base_buf = []
                            current_q = None
                        texto_base_buf.append(line)
                    i += 1

    doc.close()
    return [questoes[k] for k in sorted(questoes.keys())]


def parse_prova_cesgranrio(pdf_path: str, prova_id: str, gabarito: dict) -> list:
    """Extrai questões 1..70 (múltipla escolha A–E) dos cadernos da Cesgranrio com recorte de figuras."""
    doc = pymupdf.open(pdf_path)

    # Coletar stream ordenado de blocos (pag, col, x0, y0, x1, y1, txt) pulando capa (pag 1)
    stream = []
    for p_idx in range(1, len(doc)):
        page = doc[p_idx]
        w = page.rect.width
        mid = w / 2.0
        col_blocks = get_column_blocks(page, header_y=55.0, footer_margin=35.0)

        # Identificar numeros de linha de margem de textos de Portugues/Ingles (ex: 5, 10, 15, 20... na mesma altura de um paragrafo)
        filtered_col_blocks = []
        for idx_b, (col, b) in enumerate(col_blocks):
            x0, y0, x1, y1, txt = b
            t_strip = txt.strip()
            if re.match(r"^\d{1,2}$", t_strip):
                n_val = int(t_strip)
                # Numero de pagina no topo
                if y0 < 82 and n_val <= len(doc) + 2:
                    continue
                # Numero de linha de texto na margem esquerda de coluna (multiplo de 5, ou linha isolada ao lado de texto)
                is_line_num = False
                for j_b, (col2, b2) in enumerate(col_blocks):
                    if j_b == idx_b or col2 != col:
                        continue
                    bx0, by0, bx1, by1, btxt = b2
                    # Bloco de texto na mesma coluna cobrindo verticalmente o numero de linha e a direita dele
                    if bx0 > x0 + 6 and (by0 - 6 <= y0 <= by1 + 6) and len(btxt) > 30:
                        is_line_num = True
                        break
                if is_line_num:
                    continue
            filtered_col_blocks.append((col, b))

        for col, (x0, y0, x1, y1, txt) in filtered_col_blocks:
            low = txt.lower().strip()
            if re.match(r"^(transpetro|petrobras|terra|prova \d+|profissional|engenheir|ênfase|conhecimentos|bloco \d)$", low):
                if "bloco" in low and len(low) < 20:
                    stream.append(("BLOCO", p_idx, col, x0, y0, x1, y1, txt.strip()))
                continue
            if ("prova " in low and ("mecânica" in low or "mecanica" in low)) and y0 < 120:
                continue
            if "profissional transpetro" in low or "engenheiro(a) de equipamentos" in low or "engenheiro(a) júnior" in low:
                if y0 < 130:
                    continue
            stream.append(("TEXT", p_idx, col, x0, y0, x1, y1, txt))

    # Agora identificar inicio de cada questao (1..70)
    questoes_raw = {}
    bloco_atual = "Conhecimentos Básicos"
    cur_num = None
    expected_next = 1
    shared_text_buf = []

    for kind, p_idx, col, x0, y0, x1, y1, txt in stream:
        if kind == "BLOCO":
            bloco_atual = txt.title()
            continue

        lines = [l.strip() for l in txt.splitlines() if l.strip()]
        if not lines:
            continue

        first = lines[0]
        m_only_num = re.match(r"^(\d{1,2})$", first)
        m_inline = re.match(r"^(\d{1,2})\s+([A-ZÁÉÍÓÚÂÊÔÃÕÇ\"“\(].+)$", first)

        detected_num = None
        rest_lines = None

        if m_only_num:
            cand = int(m_only_num.group(1))
            if 1 <= cand <= 70 and cand not in questoes_raw and expected_next <= cand <= expected_next + 5:
                # Se bloco tem apenas o numero (sem enunciado), aceitar somente se nao for numero de linha multiplo de 5 nas paginas de texto
                if len(lines) >= 2 or not (cand % 5 == 0 and p_idx <= 6 and cur_num is None):
                    detected_num = cand
                    rest_lines = lines[1:]
        elif m_inline:
            cand = int(m_inline.group(1))
            if 1 <= cand <= 70 and cand not in questoes_raw and expected_next <= cand <= expected_next + 4:
                if not (cand % 5 == 0 and p_idx <= 6 and cur_num is None):
                    detected_num = cand
                    rest_lines = [m_inline.group(2)] + lines[1:]

        if detected_num is not None:
            cur_num = detected_num
            expected_next = cur_num + 1
            if cur_num >= 21 and bloco_atual == "Conhecimentos Básicos":
                bloco_atual = "Conhecimentos Específicos"
            questoes_raw[cur_num] = {
                "numero": cur_num,
                "bloco": bloco_atual,
                "pages": [p_idx],
                "col_boxes": [(p_idx, col, x0, y0, x1, y1)],
                "chunks": ["\n".join(rest_lines)] if rest_lines else [],
                "texto_base": clean_extracted_text("\n".join(shared_text_buf)) if cur_num <= 20 else "",
            }
            continue

        # Se estamos antes de Q1 ou em textos de Portugues/Ingles (ex: Texto I, Text I, Text II)
        if re.match(r"^(Texto|Text)\s+[IVX123]+\b", first, re.I):
            shared_text_buf = [txt]
            cur_num = None
            continue

        if cur_num is None:
            if expected_next <= 21:
                shared_text_buf.append(txt)
        else:
            # Se ja temos a alternativa (E) na questao atual e estamos na secao de Basicos,
            # um texto longo seguinte pode ser o Texto II de Ingles!
            joined_cur = "\n".join(questoes_raw[cur_num]["chunks"])
            if cur_num <= 20 and "(E)" in joined_cur and len(txt) > 250 and "(A)" not in txt:
                shared_text_buf = [txt]
                cur_num = None
                continue
            questoes_raw[cur_num]["chunks"].append(txt)
            questoes_raw[cur_num]["col_boxes"].append((p_idx, col, x0, y0, x1, y1))
            if p_idx not in questoes_raw[cur_num]["pages"]:
                questoes_raw[cur_num]["pages"].append(p_idx)

    # Montar objetos finais separando enunciado e alternativas (A)..(E) + recortando figuras
    result = []
    for num in sorted(questoes_raw.keys()):
        q = questoes_raw[num]
        raw_text = "\n".join(q["chunks"])

        # Separar alternativas (A) (B) (C) (D) (E)
        alt_pattern = re.compile(r"(?:^|\n)\s*\(([A-E])\)\s*", re.M)
        matches = list(alt_pattern.finditer(raw_text))

        alternativas = {}
        if len(matches) >= 4:
            enunciado = clean_extracted_text(raw_text[: matches[0].start()])
            for idx_m, m in enumerate(matches):
                letra = m.group(1)
                start = m.end()
                end = matches[idx_m + 1].start() if idx_m + 1 < len(matches) else len(raw_text)
                alternativas[letra] = clean_extracted_text(raw_text[start:end])
        else:
            enunciado = clean_extracted_text(raw_text)

        # Recortar figura se houver dentro do bounding box da questao na pagina principal
        imgs = []
        if q["col_boxes"]:
            # Agrupar caixas por (p_idx, col)
            by_col = {}
            for p_idx, col, x0, y0, x1, y1 in q["col_boxes"]:
                by_col.setdefault((p_idx, col), []).append((x0, y0, x1, y1))
            for (p_idx, col), boxes in by_col.items():
                page = doc[p_idx]
                w = page.rect.width
                mid = w / 2.0
                col_x0 = 15.0 if col == 0 else mid - 5.0
                col_x1 = mid + 5.0 if col == 0 else w - 15.0
                y_top = min(b[1] for b in boxes)
                y_bot = max(b[3] for b in boxes)
                crops = extract_visual_crops(page, col_x0, col_x1, y_top, y_bot, f"{prova_id}_q{num}_p{p_idx+1}")
                imgs.extend(crops)
                if imgs:
                    break

        gab_val, anulada = gabarito.get(num, (None, 0))
        result.append({
            "prova_id": prova_id,
            "numero": num,
            "bloco": q["bloco"],
            "texto_base": q["texto_base"],
            "enunciado": enunciado,
            "alternativas": alternativas,
            "gabarito": gab_val,
            "anulada": anulada,
            "imagens": imgs,
            "pagina_pdf": q["pages"][0] + 1 if q["pages"] else 1,
        })

    doc.close()
    return result


# =====================================================================
# 4. CLASSIFICADOR POR DISCIPLINA DO EDITAL
# =====================================================================

# Pesos extras para termos compostos de alta especificidade em Engenharia Mecanica
BONUS_RULES = {
    "termodinamica": ["primeira lei", "segunda lei", "entropia", "entalpia", "exergia", "carnot", "gás ideal", "gas perfeito", "gases perfeitos", "energia interna", "isentrópic", "adiabátic", "politrópic", "clausius", "vapor saturado", "título do vapor", "calor específico", "irreversibil", "disponibilidade"],
    "mecanica_fluidos": ["reynolds", "bernoulli", "perda de carga", "darcy", "moody", "viscosidade", "hidrostát", "empuxo", "manômetr", "diâmetro hidráulico", "camada limite", "arrasto", "sustentação", "análise dimensional", "buckingham", "escoamento", "laminar", "turbulento", "venturi", "pitot", "bocal", "número de mach"],
    "resistencia_materiais": ["círculo de mohr", "estado plano de tens", "momento fletor", "força cortante", "torção", "momento torsor", "von mises", "tresca", "critério de escoamento", "módulo de elasticidade", "lei de hooke", "poisson", "cisalhamento", "flambagem", "euler", "castigliano", "flexão", "linha elástica", "parede fina", "viga", "tensão normal", "tensão principal"],
    "dinamica_mecanismos": ["d'alembert", "giroscóp", "corpo rígido", "rotação sem deslizamento", "coriolis", "mecanismo", "quatro barras", "centro instantâneo", "momento de inércia de massa", "momento angular", "cinemática", "aceleração tangencial", "aceleração centrípeta", "trem de engrenagens"],
    "metalurgia_materiais": ["ferro-carbono", "austenita", "martensita", "ferrita", "cementita", "perlita", "bainita", "têmpera", "revenimento", "recozimento", "normalização", "cementação", "nitretação", "estrutura cristalina", "discordância", "brinell", "rockwell", "vickers", "charpy", "diagrama ttt", "eutetoide", "encruamento", "ferro fundido", "aço inoxidável"],
    "vibracoes_mecanicas": ["vibraç", "ressonância", "frequência natural", "amortecimento", "fator de amortecimento", "excitação harmônica", "transmissibilidade", "diagrama de bode", "resposta em frequência", "rotodinâmica", "velocidade crítica", "desbalanceamento", "autovalor", "autovetor", "modos de vibrar", "graus de liberdade", "decremento logarítmico"],
    "maquinas_fluxo": ["bomba centrífuga", "bombas centrífugas", "npsh", "cavitação", "altura manométrica", "curva característica", "compressor centrífugo", "compressor axial", "compressor alternativo", "surge", "stonewall", "turbina a vapor", "turbina a gás", "impelidor", "voluta", "leis de afinidade", "espaço morto", "rendimento volumétrico", "rendimento isentrópico", "máquinas de fluxo"],
    "ciclos_potencia_refrigeracao": ["ciclo rankine", "ciclo de rankine", "ciclo brayton", "ciclo de brayton", "reaquecimento", "regeneração", "cogeração", "ciclo combinado", "compressão de vapor", "absorção de amônia", "coeficiente de eficácia", "cop", "condensador", "evaporador", "válvula de expansão", "caldeira", "refrigerador"],
    "transmissao_calor": ["transferência de calor", "transmissão de calor", "lei de fourier", "condução", "convecção", "radiação", "stefan-boltzmann", "emissividade", "corpo negro", "trocador de calor", "lmtd", "dtlm", "nut", "efetividade", "aleta", "nusselt", "prandtl", "biot", "grashof", "resistência térmica", "casco e tubo", "incrustação"],
    "motores_combustao_interna": ["ciclo otto", "ciclo diesel", "combustão interna", "cilindrada", "razão de compressão", "taxa de compressão", "razão de corte", "ponto morto superior", "ponto morto inferior", "2 tempos", "4 tempos", "ignição por centelha", "detonação", "octanagem", "cetanagem"],
    "corrosao": ["corrosão", "galvânica", "pite", "fresta", "intergranular", "proteção catódica", "anodo de sacrifício", "ânodo de sacrifício", "corrente impressa", "passivação", "revestimento", "h2s", "fragilização por hidrogênio", "sulfetação", "pilha eletroquímica"],
    "selecao_materiais": ["seleção de materiais", "ashby", "superliga", "inconel", "monel", "polímero", "elastômero", "compósito", "cerâmica", "criogênic", "aço duplex", "aço austenítico"],
    "soldagem": ["soldagem", "solda", "zta", "zona termicamente afetada", "eletrodo revestido", "smaw", "tig", "gtaw", "mig", "mag", "gmaw", "arco submerso", "saw", "unionmelt", "oxicorte", "pré-aquecimento", "pós-aquecimento", "pwht", "trinca a frio", "trinca a quente", "decoesão lamelar", "carbono equivalente"],
    "instrumentacao_controle": ["instrumentação", "controlador pid", "proporcional", "integral", "derivativo", "termopar", "pt100", "rtd", "bourdon", "placa de orifício", "rotâmetro", "coriolis", "transmissor", "válvula de controle", "malha fechada", "setpoint", "isa", "p&id", "simbologia", "transdutor"],
    "fabricacao_mecanica": ["usinagem", "torneamento", "fresamento", "furação", "retificação", "cavaco", "velocidade de corte", "fundição", "massalote", "conformação", "laminação", "forjamento", "extrusão", "trefilação", "estampagem", "rugosidade", "tolerância", "metalurgia do pó"],
    "ciencia_dados_digital": ["orientada a objeto", "herança", "polimorfismo", "encapsulamento", "python", "ciência de dados", "machine learning", "aprendizado de máquina", "regressão linear", "regressão", "desvio padrão", "distribuição normal", "inteligência artificial", "rede neural", "estatística", "correlação", "mediana", "variância", "amostra"],
    "eletrotecnica": ["motor elétrico", "motor de indução", "gerador", "síncrono", "assíncrono", "escorregamento", "fator de potência", "trifásico", "corrente alternada", "corrente contínua", "transformador", "inversor de frequência", "potência reativa", "potência ativa"],
    "elementos_maquinas_normas": ["rolamento", "mancal", "lubrificação", "parafuso", "chaveta", "mola", "acoplamento", "selo mecânico", "gaxeta", "fadiga", "soderberg", "goodman", "gerber", "nr-13", "nr 13", "asme", "api 610", "api 650", "api 617", "vaso de pressão", "tubulação industrial", "ensaio não destrutivo", "ultrassom", "líquido penetrante", "partícula magnética", "radiografia", "manutenção preditiva", "confiabilidade", "mtbf", "mttr", "fmea", "rcm", "engrenagem cilíndrica", "módulo da engrenagem"],
}


def classify_question(q: dict, prova_meta: dict, disciplinas_esp: list) -> str:
    num = q["numero"]
    formato = prova_meta["formato"]
    text = normalize_text(
        (q.get("texto_base") or "") + " " + (q.get("enunciado") or "") + " " + " ".join((q.get("alternativas") or {}).values())
    )

    # 1. Regras deterministicas para Conhecimentos Basicos
    if formato == "multipla_escolha":
        if 1 <= num <= 10:
            return "portugues"
        if 11 <= num <= 20:
            return "ingles"
    else:
        # Cebraspe: prova basica (1..50)
        if prova_meta["id"].endswith("basicos"):
            # Checar se texto tem forte assinatura de ingles
            en_hits = sum(1 for w in [" the ", " and ", " of ", " that ", " with ", " text ", " paragraph ", " word ", " means ", " refers "] if w in f" {text} ")
            if en_hits >= 3 or num >= 36:
                # Confirmar se nao e claramente portugues
                pt_hits = sum(1 for w in ["oracao", "crase", "virgula", "coesao", "periodo", "substituicao", "gramatical", "concordancia", "regencia"] if w in text)
                if en_hits >= 2 and pt_hits == 0:
                    return "ingles"
            return "portugues"

    # 2. Classificacao para Conhecimentos Especificos
    scores = {}
    bloco_q = normalize_text(q.get("bloco") or "")

    for disc in disciplinas_esp:
        did = disc["id"]
        score = 0.0
        # Termos do JSON
        for kw in disc.get("palavras_chave", []):
            kwn = normalize_text(kw)
            if kwn in text:
                score += 2.0 if " " in kwn else 1.2
        # Regras de bonus de alta especificidade
        for kw in BONUS_RULES.get(did, []):
            kwn = normalize_text(kw)
            if kwn in text:
                score += 4.0 if " " in kwn else 2.2

        # Bonus leve se o bloco da questao (no Cebraspe 2022) coincide com o bloco oficial da disciplina
        disc_bloco = normalize_text(disc.get("bloco") or "")
        if prova_meta["banca"] == "Cebraspe" and bloco_q in ("bloco i", "bloco ii", "bloco iii"):
            if disc_bloco == bloco_q:
                score += 1.5
            elif disc_bloco in ("bloco i", "bloco ii", "bloco iii") and disc_bloco != bloco_q:
                score *= 0.45

        scores[did] = score

    best_id, best_score = max(scores.items(), key=lambda kv: kv[1])
    if best_score < 1.5:
        # Fallback por bloco
        if "bloco i" == bloco_q:
            return "resistencia_materiais"
        if "bloco ii" == bloco_q:
            return "maquinas_fluxo"
        return "elementos_maquinas_normas"
    return best_id


# =====================================================================
# 5. EXECUÇÃO PRINCIPAL DO PIPELINE
# =====================================================================

def main():
    init_db()
    edital = load_edital()
    disciplinas_esp = edital["conhecimentos_especificos"]
    disc_name_map = {d["id"]: d["nome"] for d in get_all_disciplinas(edital)}

    manifest_path = os.path.join(BASE_DIR, "provas_anteriores", "manifesto_provas.json")
    with open(manifest_path, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    total_imported = 0
    dist_disciplina = {}

    with get_conn() as conn:
        # Limpar questoes antigas para reimportacao limpa
        conn.execute("DELETE FROM questoes")
        for p in manifest["provas"]:
            p_abs = os.path.join(BASE_DIR, p["arquivo_prova"])
            g_abs = os.path.join(BASE_DIR, p["arquivo_gabarito"]) if p.get("arquivo_gabarito") else None
            if not os.path.exists(p_abs):
                continue

            print(f"\n>>> Processando: {p['id']} ({p['orgao']} {p['ano']} - {p['banca']})")

            # 1. Extrair gabarito
            gab = {}
            if g_abs and os.path.exists(g_abs):
                if p["banca"] == "Cebraspe":
                    gab = parse_gabarito_cebraspe(g_abs)
                elif p["id"] == "transpetro_2023_cesgranrio":
                    gab = parse_gabarito_transpetro_2023(g_abs)
                elif p["id"] == "petrobras_2012_cesgranrio":
                    gab = parse_gabarito_petrobras_2012(g_abs)
                elif p["id"] == "petrobras_2018_cesgranrio":
                    gab = parse_gabarito_cesgranrio_table_single(g_abs, "PROVA 5")
                elif p["id"] == "transpetro_2018_cesgranrio":
                    gab = parse_gabarito_cesgranrio_table_single(g_abs, "PROVA 25")
                elif p["id"] == "transpetro_2026_cesgranrio":
                    gab = parse_gabarito_cesgranrio_table_single(g_abs, "PROVA 53")
            print(f"    Gabaritos extraídos: {len(gab)}")

            # 2. Extrair questoes
            if p["banca"] == "Cebraspe":
                min_q, max_q = (1, 50) if p["id"].endswith("basicos") else (51, 120)
                questoes = parse_prova_cebraspe(p_abs, p["id"], min_q, max_q, gab)
            else:
                questoes = parse_prova_cesgranrio(p_abs, p["id"], gab)

            com_gab = sum(1 for q in questoes if q["gabarito"])
            com_img = sum(1 for q in questoes if q["imagens"])
            print(f"    Questões extraídas: {len(questoes)} | Com gabarito: {com_gab} | Com figuras recortadas: {com_img}")

            # 3. Gravar prova no SQLite
            conn.execute(
                """
                INSERT OR REPLACE INTO provas
                (id, orgao, ano, banca, cargo, formato, arquivo_prova, arquivo_gabarito, total_questoes, importado_em)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    p["id"], p["orgao"], p["ano"], p["banca"], p["cargo"],
                    p["formato"], p["arquivo_prova"], p.get("arquivo_gabarito"),
                    len(questoes), datetime.now().isoformat(timespec="seconds"),
                ),
            )

            # 4. Classificar e gravar questoes
            for q in questoes:
                disc_id = classify_question(q, p, disciplinas_esp)
                dist_disciplina[disc_id] = dist_disciplina.get(disc_id, 0) + 1
                conn.execute(
                    """
                    INSERT OR REPLACE INTO questoes
                    (prova_id, numero, disciplina_id, bloco, texto_base, enunciado,
                     alternativas_json, gabarito, anulada, imagens_json, pagina_pdf)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        q["prova_id"], q["numero"], disc_id, q["bloco"],
                        q["texto_base"], q["enunciado"],
                        json.dumps(q["alternativas"], ensure_ascii=False),
                        q["gabarito"], q["anulada"],
                        json.dumps(q["imagens"], ensure_ascii=False),
                        q["pagina_pdf"],
                    ),
                )
                total_imported += 1

    print("\n================ RELATÓRIO DE EXTRACÃO ================")
    print(f"TOTAL DE QUESTÕES NO BANCO SQLITE: {total_imported}")
    for did, cnt in sorted(dist_disciplina.items(), key=lambda x: -x[1]):
        print(f"  - {disc_name_map.get(did, did):55s}: {cnt:3d} questões")


if __name__ == "__main__":
    main()
