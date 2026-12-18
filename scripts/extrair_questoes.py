import os
import re
import sys
import json
import glob
import hashlib
import unicodedata
from collections import Counter
from datetime import datetime
import pymupdf

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)

from app.db import init_db, get_conn, load_edital, get_all_disciplinas, checkpoint_db
from scripts.auditar_questoes import run_audit, audit_question_record, file_md5

IMGS_DIR = os.path.join(BASE_DIR, "data", "questoes_imgs")
os.makedirs(IMGS_DIR, exist_ok=True)


def normalize_text(s: str) -> str:
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode("ascii")
    return s.lower()


def clean_extracted_text(s: str, unwrap_lines: bool = True) -> str:
    """
    Limpa hifenizações de PDF e reconstrói parágrafos contínuos (evitando quebras
    artificiais no meio de frases que deixam o enunciado picotado).
    """
    if not s:
        return ""
    s = s.replace("\r\n", "\n").replace("\r", "\n")
    s = s.replace("\xad\n", "").replace("\xad", "")
    # Deshifenizar quebra de linha (ex: "com-\npressor" -> "compressor", mantendo "eixo-árvore" se houver espaço)
    s = re.sub(r"([a-zA-Záéíóúâêôãõç])-\n([a-záéíóúâêôãõç])", r"\1\2", s)
    s = re.sub(r"[ \t]+", " ", s)

    if unwrap_lines:
        raw_lines = [ln.strip() for ln in s.splitlines()]
        out_lines = []
        for ln in raw_lines:
            if not ln:
                if out_lines and out_lines[-1] != "":
                    out_lines.append("")
                continue
            if not out_lines or out_lines[-1] == "":
                out_lines.append(ln)
                continue

            prev = out_lines[-1]
            # Manter quebra de linha antes de bullets, alternativas, itens romanos ou numerados
            starts_new_item = bool(
                re.match(r"^([•●▪■\-–—*]|\([A-E]\)|[IVX]{1,4}\s*[-–.)]|\d+\s*[-–.)])", ln)
            )
            # Manter quebra após dois-pontos ou fim de parágrafo claro seguido de nova frase longa/título
            ends_block = prev.endswith(":")
            if starts_new_item or ends_block:
                out_lines.append(ln)
            else:
                out_lines[-1] = prev + " " + ln
        s = "\n".join(out_lines)

    s = re.sub(r"[ \t]+", " ", s)
    s = re.sub(r"\n{3,}", "\n\n", s)
    return s.strip()


# =====================================================================
# 1. EXTRATORES DE GABARITOS OFICIAIS (100% AUDITADOS)
# =====================================================================

def parse_gabarito_cebraspe(pdf_path: str) -> dict:
    doc = pymupdf.open(pdf_path)
    full = "\n".join(p.get_text("text") for p in doc)
    doc.close()

    tokens = [t.strip() for t in full.splitlines() if t.strip()]
    gabarito = {}
    i = 0
    while i < len(tokens):
        if tokens[i].isdigit() and 1 <= int(tokens[i]) <= 120:
            nums = []
            j = i
            while j < len(tokens) and tokens[j].isdigit() and len(nums) < 20:
                nums.append(int(tokens[j]))
                j += 1
            if len(nums) == 20 and nums[0] > 0:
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
    doc = pymupdf.open(pdf_path)
    gab = {}

    p0_text = doc[0].get_text("text")
    idx_esp = p0_text.upper().find("CONHECIMENTOS ESPEC")
    bas_text = p0_text[:idx_esp] if idx_esp != -1 else p0_text
    for k, v in _extract_pairs_from_text(bas_text).items():
        if 1 <= k <= 20:
            gab[k] = v

    marker_norm = normalize_text(prova_marker)
    for page in doc:
        if marker_norm not in normalize_text(page.get_text("text")):
            continue
        tabs = page.find_tables()
        for tab in tabs.tables:
            rows = tab.extract()
            header_text = " ".join(str(c or "") for r in rows[:3] for c in r)
            if marker_norm in normalize_text(header_text):
                for r in rows[1:]:
                    line = " ".join(str(c).strip() for c in r if c and str(c).strip())
                    for k, v in _extract_pairs_from_text(line).items():
                        if 21 <= k <= 70:
                            gab[k] = v
                break
    doc.close()
    return gab


def parse_gabarito_transpetro_2023(pdf_path: str) -> dict:
    doc = pymupdf.open(pdf_path)
    gab = {}

    p0_text = doc[0].get_text("text")
    for k, v in _extract_pairs_from_text(p0_text).items():
        if 1 <= k <= 20:
            gab[k] = v

    for page in doc:
        txt = page.get_text("text")
        if "PROVA 24" not in txt.upper():
            continue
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
    doc = pymupdf.open(pdf_path)
    gab = {}

    p0_text = doc[0].get_text("text")
    idx_esp = p0_text.upper().find("CONHECIMENTOS ESPEC")
    bas_text = p0_text[:idx_esp] if idx_esp != -1 else p0_text
    for k, v in _extract_pairs_from_text(bas_text).items():
        if 1 <= k <= 20:
            gab[k] = v

    p1 = doc[1]
    tabs = p1.find_tables()
    if tabs.tables:
        rows = tabs.tables[0].extract()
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
                c0 = str(r[col_idx] or "").strip() if col_idx < len(r) else ""
                c1 = str(r[col_idx + 1] or "").strip() if col_idx + 1 < len(r) else ""
                if c0 or c1:
                    col_texts.append(f"{c0} {c1}")
            for k, v in _extract_pairs_from_text("\n".join(col_texts)).items():
                if 21 <= k <= 70:
                    gab[k] = v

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
# 2. EXTRATOR DE FIGURAS RASTER + VETORIAIS DE ALTA PRECISÃO
# =====================================================================

def extract_visual_crops(
    page,
    col_x0: float,
    col_x1: float,
    y_top: float,
    y_bot: float,
    prefix: str,
    max_height_pt: float = 430.0,
    force_full_region: bool = False,
) -> list:
    """
    Recorta figuras raster ou aglomerados de desenhos vetoriais (incluindo linhas
    horizontais/verticais de vigas, eixos e diagramas) dentro da faixa [y_top, y_bot].
    Ignora divisórias verticais centrais de página e linhas finas solitárias de sublinhado.
    """
    if y_bot - y_top < 22:
        return []

    w_page = page.rect.width
    h_page = page.rect.height
    mid_page = w_page / 2.0
    region = pymupdf.Rect(max(12, col_x0), max(50, y_top), min(w_page - 12, col_x1), min(h_page - 36, y_bot))

    if region.width < 40 or region.height < 22:
        return []

    if force_full_region:
        crop = pymupdf.Rect(region.x0, region.y0, region.x1, min(region.y1, region.y0 + max_height_pt))
        if crop.height < 30 or crop.width < 50:
            return []
        fname = f"{prefix}.png"
        fpath = os.path.join(IMGS_DIR, fname)
        pix = page.get_pixmap(clip=crop, dpi=180)
        pix.save(fpath)
        return [f"data/questoes_imgs/{fname}"]

    # 1. Imagens raster válidas na região
    img_rects = []
    for info in page.get_image_info(xrefs=False):
        r = pymupdf.Rect(info["bbox"])
        if r.intersects(region) and r.width > 24 and r.height > 18:
            if r.height < h_page * 0.65 and r.y0 > 45 and r.y1 < h_page - 32:
                img_rects.append(r & region)

    # 2. Desenhos vetoriais (agora incluindo segmentos horizontais/verticais de vigas e gráficos!)
    draw_rects = []
    try:
        for d in page.get_drawings():
            r = pymupdf.Rect(d["rect"])
            if not r.intersects(region):
                continue
            if r.y0 < 52 or r.y1 > h_page - 36:
                continue
            # Ignorar linha divisória vertical central da página (quase toda a altura da folha)
            if r.width < 4 and r.height > 200 and abs(((r.x0 + r.x1) / 2.0) - mid_page) < 15:
                continue
            # Ignorar molduras externas de página inteira
            if r.width > w_page * 0.92 and r.height > h_page * 0.7:
                continue
            # Ignorar pontinhos/riscos microscópicos (ex: traço de fração ou hífen isolado)
            if max(r.width, r.height) < 6:
                continue
            draw_rects.append(r & region)
    except Exception:
        pass

    # Filtrar se há apenas poucos traços rasos (ex: 1-3 linhas de fração ou sublinhado de texto)
    valid_vectors = False
    if len(draw_rects) >= 4:
        vx0 = min(r.x0 for r in draw_rects)
        vy0 = min(r.y0 for r in draw_rects)
        vx1 = max(r.x1 for r in draw_rects)
        vy1 = max(r.y1 for r in draw_rects)
        # Só considerar desenho real se ocupar altura >= 26 pt e largura >= 35 pt
        if (vy1 - vy0) >= 26 and (vx1 - vx0) >= 35:
            valid_vectors = True

    if not img_rects and not valid_vectors:
        return []

    # Se houver ambos (ex: imagem + vetores), unir; se vetores gigantes extrapolarem muito, preferir img_rects se existir
    if img_rects and not valid_vectors:
        all_r = img_rects
    elif valid_vectors and not img_rects:
        all_r = draw_rects
    else:
        all_r = img_rects + draw_rects

    ux0 = max(region.x0, min(r.x0 for r in all_r) - 10)
    uy0 = max(region.y0, min(r.y0 for r in all_r) - 10)
    ux1 = min(region.x1, max(r.x1 for r in all_r) + 10)
    uy1 = min(region.y1, max(r.y1 for r in all_r) + 10)
    crop = pymupdf.Rect(ux0, uy0, ux1, uy1)

    # Evitar recortes deformados ou gigantes de coluna inteira
    if crop.width < 38 or crop.height < 26:
        return []
    if crop.height > max_height_pt:
        # Se há imagens raster menores, tentar apenas o cluster de imagens raster
        if img_rects:
            ix0 = max(region.x0, min(r.x0 for r in img_rects) - 8)
            iy0 = max(region.y0, min(r.y0 for r in img_rects) - 8)
            ix1 = min(region.x1, max(r.x1 for r in img_rects) + 8)
            iy1 = min(region.y1, max(r.y1 for r in img_rects) + 8)
            crop = pymupdf.Rect(ix0, iy0, ix1, iy1)
        if crop.height > max_height_pt:
            crop = pymupdf.Rect(crop.x0, crop.y0, crop.x1, crop.y0 + max_height_pt)

    ratio = crop.height / max(1.0, crop.width)
    if ratio > 3.0 or ratio < 0.09:
        return []

    fname = f"{prefix}.png"
    fpath = os.path.join(IMGS_DIR, fname)
    pix = page.get_pixmap(clip=crop, dpi=180)
    pix.save(fpath)
    return [f"data/questoes_imgs/{fname}"]


# =====================================================================
# 3. LEITOR DE BLOCOS CIENTE DE FAIXAS FULL-WIDTH + 2 COLUNAS
# =====================================================================

def get_ordered_page_blocks(page, header_y: float = 55.0, footer_margin: float = 35.0, support_full_width: bool = True):
    """
    Ordena blocos respeitando layout misto (blocos full-width que cruzam a página inteira
    intercalados com seções de 2 colunas).
    Retorna lista de tuplas: (col_flag, (x0, y0, x1, y1, txt))
      onde col_flag = -1 (full-width), 0 (coluna esquerda) ou 1 (coluna direita).
    """
    w = page.rect.width
    h = page.rect.height
    mid = w / 2.0
    raw_blocks = []

    for b in page.get_text("blocks"):
        x0, y0, x1, y1, text, bno, btype = b
        if btype != 0:
            continue
        if y1 < header_y or y0 > h - footer_margin:
            continue
        txt = text.strip()
        if not txt:
            continue
        low = txt.lower()
        if any(skip in low for skip in [
            "cebraspe | petrobras",
            "espaço livre",
            "espaco livre",
            "página ",
            "rascunho",
        ]):
            continue
        is_fw = support_full_width and (x0 < mid - 45) and (x1 > mid + 45) and ((x1 - x0) > w * 0.56)
        raw_blocks.append((is_fw, x0, y0, x1, y1, txt))

    if not any(b[0] for b in raw_blocks):
        # Página puramente 2 colunas
        left = [(0, (x0, y0, x1, y1, txt)) for _, x0, y0, x1, y1, txt in raw_blocks if x0 < mid - 20]
        right = [(1, (x0, y0, x1, y1, txt)) for _, x0, y0, x1, y1, txt in raw_blocks if x0 >= mid - 20]
        left.sort(key=lambda item: (item[1][1], item[1][0]))
        right.sort(key=lambda item: (item[1][1], item[1][0]))
        return left + right

    # Página mista: ordenar full-width por y0 e fatiar em bandas verticais
    fw_blocks = sorted([b for b in raw_blocks if b[0]], key=lambda b: b[2])
    col_blocks = [b for b in raw_blocks if not b[0]]

    ordered = []
    y_cursor = 0.0
    for fw in fw_blocks:
        _, fx0, fy0, fx1, fy1, ftxt = fw
        # Blocos de 2 colunas cuja metade vertical fica acima deste bloco full-width
        band = [b for b in col_blocks if y_cursor <= ((b[2] + b[4]) / 2.0) < fy0]
        left = [(0, (b[1], b[2], b[3], b[4], b[5])) for b in band if b[1] < mid - 20]
        right = [(1, (b[1], b[2], b[3], b[4], b[5])) for b in band if b[1] >= mid - 20]
        left.sort(key=lambda item: (item[1][1], item[1][0]))
        right.sort(key=lambda item: (item[1][1], item[1][0]))
        ordered.extend(left)
        ordered.extend(right)
        ordered.append((-1, (fx0, fy0, fx1, fy1, ftxt)))
        y_cursor = fy0

    # Banda final abaixo do último bloco full-width
    tail = [b for b in col_blocks if ((b[2] + b[4]) / 2.0) >= y_cursor]
    left = [(0, (b[1], b[2], b[3], b[4], b[5])) for b in tail if b[1] < mid - 20]
    right = [(1, (b[1], b[2], b[3], b[4], b[5])) for b in tail if b[1] >= mid - 20]
    left.sort(key=lambda item: (item[1][1], item[1][0]))
    right.sort(key=lambda item: (item[1][1], item[1][0]))
    ordered.extend(left)
    ordered.extend(right)
    return ordered


# =====================================================================
# 4. PARSERS DE PROVAS (CEBRASPE E CESGRANRIO)
# =====================================================================

def parse_prova_cebraspe(pdf_path: str, prova_id: str, min_q: int, max_q: int, gabarito: dict) -> list:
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
        col_blocks = get_ordered_page_blocks(page, header_y=55.0, footer_margin=30.0, support_full_width=False)

        for col, (x0, y0, x1, y1, txt) in col_blocks:
            col_x0 = 15.0 if col == 0 else mid - 5.0
            col_x1 = mid + 5.0 if col == 0 else w - 15.0

            if col != last_col:
                last_item_y = 60.0
                last_col = col

            if p_idx == 0 and ("folha de respostas" in txt.lower() or "658cb1" in txt.lower() or "cada um dos itens das provas" in txt.lower()):
                continue

            m_bloco = re.search(r"\bBLOCO\s+(I{1,3})\b", txt)
            if m_bloco and len(txt) < 80:
                bloco_atual = f"Bloco {m_bloco.group(1)}"
                texto_base_buf = []
                continue
            if "CONHECIMENTOS BÁSICOS" in txt.upper() or "CONHECIMENTOS ESPECÍFICOS" in txt.upper():
                if len(txt) < 60:
                    continue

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
                    if (
                        current_q is not None
                        and not any(
                            kw in txt.lower()
                            for kw in ["julgue o", "julgue os", "texto ", "figura ", "gráfico ", "tabela ", "a respeito", "considerando", "com base", "em relação"]
                        )
                        and len(questoes[current_q]["enunciado"]) < 380
                        and not questoes[current_q]["enunciado"].endswith(".")
                    ):
                        questoes[current_q]["enunciado"] = clean_extracted_text(
                            questoes[current_q]["enunciado"] + " " + line
                        )
                    else:
                        if current_q is not None:
                            texto_base_buf = []
                            current_q = None
                        texto_base_buf.append(line)
                    i += 1

    doc.close()
    return [questoes[k] for k in sorted(questoes.keys())]


def _is_graph_garbage_alt(val: str) -> bool:
    """Detecta se o texto de uma alternativa é na verdade apenas rótulos soltos de um diagrama/gráfico."""
    s = (val or "").strip()
    if not s:
        return True
    lines = [l.strip() for l in s.splitlines() if l.strip()]
    if len(lines) >= 4 and (sum(len(l) for l in lines) / len(lines)) < 4.2:
        return True
    # Tokens super curtos sem palavras normais (ex: "T 3 2' 2 4 4' 1 s")
    toks = s.split()
    if len(toks) >= 5 and all(len(t) <= 3 for t in toks):
        return True
    return False


def _split_cesgranrio_alternatives(raw_text: str) -> tuple:
    """
    Separa enunciado e alternativas (A)–(E) da Cesgranrio lidando com:
    - alternativas em linhas separadas
    - alternativas lado a lado na mesma linha
    - alternativas cujas letras aparecem fora de ordem (A, B, C na col. esq. e D, E na col. dir.)
    """
    # Encontrar todas as ocorrências de (A), (B), (C), (D), (E)
    # Aceita início de linha ou precedido por espaço/tab
    pat = re.compile(r"(?:^|\n|\s{2,}|\t)\(([A-E])\)(?:\s+|\n|$)")
    all_matches = list(pat.finditer(raw_text))

    # Filtrar para pegar uma sequência única de A..E (primeira ocorrência de cada letra após o início do bloco de alternativas)
    seen = {}
    ordered_matches = []
    for m in all_matches:
        ltr = m.group(1)
        if ltr not in seen:
            seen[ltr] = m
            ordered_matches.append(m)

    if len(ordered_matches) < 3:
        # Tentar padrão mais flexível (mesmo com 1 espaço antes) se todas as 5 letras A..E existirem
        pat2 = re.compile(r"(?:^|\s)\(([A-E])\)(?:\s|$)")
        cand = list(pat2.finditer(raw_text))
        seen2 = {}
        ord2 = []
        for m in cand:
            ltr = m.group(1)
            if ltr not in seen2:
                seen2[ltr] = m
                ord2.append(m)
        if len(ord2) >= 4:
            ordered_matches = ord2

    if len(ordered_matches) < 3:
        return clean_extracted_text(raw_text), {}, False

    ordered_matches.sort(key=lambda m: m.start())
    enunciado = clean_extracted_text(raw_text[: ordered_matches[0].start()])

    alts_raw = {}
    for idx_m, m in enumerate(ordered_matches):
        ltr = m.group(1)
        start = m.end()
        end = ordered_matches[idx_m + 1].start() if idx_m + 1 < len(ordered_matches) else len(raw_text)
        alts_raw[ltr] = raw_text[start:end].strip()

    # Verificar se as alternativas são diagramas/gráficos (ex: Q29 da Transpetro 2026)
    graph_count = sum(1 for v in alts_raw.values() if _is_graph_garbage_alt(v))
    is_graphical_alts = (graph_count >= 3)

    alts_clean = {}
    for ltr in ["A", "B", "C", "D", "E"]:
        if ltr in alts_raw:
            if is_graphical_alts:
                alts_clean[ltr] = f"Ver diagrama / expressão ({ltr}) na figura acima"
            else:
                alts_clean[ltr] = clean_extracted_text(alts_raw[ltr])

    return enunciado, alts_clean, is_graphical_alts


def parse_prova_cesgranrio(pdf_path: str, prova_id: str, gabarito: dict) -> list:
    """Extrai questões 1..70 (múltipla escolha A–E) respeitando blocos full-width, colunas duplas e diagramas."""
    doc = pymupdf.open(pdf_path)

    stream = []
    for p_idx in range(1, len(doc)):
        page = doc[p_idx]
        col_blocks = get_ordered_page_blocks(page, header_y=55.0, footer_margin=62.0, support_full_width=True)

        filtered_col_blocks = []
        for idx_b, (col, b) in enumerate(col_blocks):
            x0, y0, x1, y1, txt = b
            t_strip = txt.strip()
            if re.match(r"^\d{1,2}$", t_strip):
                n_val = int(t_strip)
                if y0 < 82 and n_val <= len(doc) + 2:
                    continue
                # Número de linha de margem de textos de Português/Inglês
                is_line_num = False
                for j_b, (col2, b2) in enumerate(col_blocks):
                    if j_b == idx_b or col2 != col:
                        continue
                    bx0, by0, bx1, by1, btxt = b2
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
                "col_boxes": [(p_idx, col, x0, y0, x1, y1, txt)],
                "chunks": ["\n".join(rest_lines)] if rest_lines else [],
                "texto_base": clean_extracted_text("\n".join(shared_text_buf)) if cur_num <= 20 else "",
            }
            continue

        if re.match(r"^(Texto|Text)\s+[IVX123]+\b", first, re.I):
            shared_text_buf = [txt]
            cur_num = None
            continue

        if cur_num is None:
            if expected_next <= 21:
                shared_text_buf.append(txt)
        else:
            joined_cur = "\n".join(questoes_raw[cur_num]["chunks"])
            if cur_num <= 20 and "(E)" in joined_cur and len(txt) > 250 and "(A)" not in txt:
                shared_text_buf = [txt]
                cur_num = None
                continue
            questoes_raw[cur_num]["chunks"].append(txt)
            questoes_raw[cur_num]["col_boxes"].append((p_idx, col, x0, y0, x1, y1, txt))
            if p_idx not in questoes_raw[cur_num]["pages"]:
                questoes_raw[cur_num]["pages"].append(p_idx)

    result = []
    for num in sorted(questoes_raw.keys()):
        q = questoes_raw[num]
        raw_text = "\n".join(q["chunks"])
        enunciado, alternativas, is_graphical_alts = _split_cesgranrio_alternatives(raw_text)

        # Se for questão de alternativas gráficas (como Q29) e faltou preencher A..E completo, preencher A..E
        if is_graphical_alts:
            for ltr in ["A", "B", "C", "D", "E"]:
                alternativas.setdefault(ltr, f"Ver diagrama / expressão ({ltr}) na figura acima")

        # Recorte preciso de figuras (evitando duplicações e cortes de colunas full-width)
        imgs = []
        if q["col_boxes"]:
            by_page = {}
            for p_idx, col, x0, y0, x1, y1, btxt in q["col_boxes"]:
                by_page.setdefault(p_idx, []).append((col, x0, y0, x1, y1, btxt))

            for p_idx, boxes in by_page.items():
                page = doc[p_idx]
                w = page.rect.width
                mid = w / 2.0
                cols_present = set(b[0] for b in boxes)
                spans_both = (-1 in cols_present) or (0 in cols_present and 1 in cols_present)

                if is_graphical_alts:
                    # Recortar o painel de alternativas gráficas (de onde começa '(A)' até o fim dos diagramas)
                    alt_boxes = [b for b in boxes if b[0] != -1]
                    if not alt_boxes:
                        alt_boxes = boxes[1:] if len(boxes) > 1 else boxes
                    y_top = min(b[2] for b in alt_boxes) - 6
                    y_bot = max(b[4] for b in alt_boxes) + 14
                    x_left = 18.0 if spans_both else (18.0 if 0 in cols_present else mid - 5.0)
                    x_right = w - 18.0 if spans_both else (mid + 5.0 if 0 in cols_present else w - 18.0)
                    crops = extract_visual_crops(
                        page, x_left, x_right, y_top, y_bot,
                        f"{prova_id}_q{num}_p{p_idx+1}",
                        max_height_pt=460.0,
                        force_full_region=True,
                    )
                    imgs.extend(crops)
                    if imgs:
                        break
                else:
                    # Agrupar por coluna (ou full-width) e recortar apenas desenhos/imagens reais
                    if spans_both:
                        y_top = min(b[2] for b in boxes)
                        y_bot = max(b[4] for b in boxes)
                        crops = extract_visual_crops(
                            page, 18.0, w - 18.0, y_top, y_bot,
                            f"{prova_id}_q{num}_p{p_idx+1}",
                        )
                        imgs.extend(crops)
                    else:
                        col_id = next(iter(cols_present))
                        col_x0 = 15.0 if col_id == 0 else mid - 5.0
                        col_x1 = mid + 5.0 if col_id == 0 else w - 15.0
                        y_top = min(b[2] for b in boxes)
                        y_bot = max(b[4] for b in boxes)
                        crops = extract_visual_crops(
                            page, col_x0, col_x1, y_top, y_bot,
                            f"{prova_id}_q{num}_p{p_idx+1}",
                        )
                        imgs.extend(crops)
                    if imgs:
                        break

        # Deduplicar caminhos de imagem na mesma questão
        imgs = list(dict.fromkeys(imgs))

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
# 5. CLASSIFICADOR POR DISCIPLINA DO EDITAL
# =====================================================================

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

    if formato == "multipla_escolha":
        if 1 <= num <= 10:
            return "portugues"
        if 11 <= num <= 20:
            return "ingles"
    else:
        if prova_meta["id"].endswith("basicos"):
            en_hits = sum(1 for w in [" the ", " and ", " of ", " that ", " with ", " text ", " paragraph ", " word ", " means ", " refers "] if w in f" {text} ")
            if en_hits >= 3 or num >= 36:
                pt_hits = sum(1 for w in ["oracao", "crase", "virgula", "coesao", "periodo", "substituicao", "gramatical", "concordancia", "regencia"] if w in text)
                if en_hits >= 2 and pt_hits == 0:
                    return "ingles"
            return "portugues"

    scores = {}
    bloco_q = normalize_text(q.get("bloco") or "")

    for disc in disciplinas_esp:
        did = disc["id"]
        score = 0.0
        for kw in disc.get("palavras_chave", []):
            kwn = normalize_text(kw)
            if kwn in text:
                score += 2.0 if " " in kwn else 1.2
        for kw in BONUS_RULES.get(did, []):
            kwn = normalize_text(kw)
            if kwn in text:
                score += 4.0 if " " in kwn else 2.2

        disc_bloco = normalize_text(disc.get("bloco") or "")
        if prova_meta["banca"] == "Cebraspe" and bloco_q in ("bloco i", "bloco ii", "bloco iii"):
            if disc_bloco == bloco_q:
                score += 1.5
            elif disc_bloco in ("bloco i", "bloco ii", "bloco iii") and disc_bloco != bloco_q:
                score *= 0.45

        scores[did] = score

    best_id, best_score = max(scores.items(), key=lambda kv: kv[1])
    if best_score < 1.5:
        if "bloco i" == bloco_q:
            return "resistencia_materiais"
        if "bloco ii" == bloco_q:
            return "maquinas_fluxo"
        return "elementos_maquinas_normas"
    return best_id


# =====================================================================
# 6. DEDUPLICAÇÃO GLOBAL DE IMAGENS E SANEAMENTO FINAL
# =====================================================================

def deduplicate_global_images(all_questions: list) -> int:
    """
    Remove imagens idênticas (mesmo MD5) que se repetem em 3+ questões diferentes
    (ex.: marca d'água/logo repetido), e deduplica dentro de cada questão.
    """
    hash_counts = Counter()
    for q in all_questions:
        unique_local = []
        seen_local_hashes = set()
        for rel in q["imagens"]:
            abs_p = os.path.join(BASE_DIR, *rel.replace("\\", "/").split("/"))
            if not os.path.exists(abs_p):
                continue
            h = file_md5(abs_p)
            if h in seen_local_hashes:
                continue
            seen_local_hashes.add(h)
            unique_local.append((rel, h))
            hash_counts[h] += 1
        q["_imgs_with_hash"] = unique_local

    removed = 0
    for q in all_questions:
        cleaned = []
        for rel, h in q.pop("_imgs_with_hash", []):
            if hash_counts[h] >= 3:
                removed += 1
                continue
            cleaned.append(rel)
        q["imagens"] = cleaned
    return removed


def main():
    init_db()

    # Guardar baseline da auditoria ANTES do saneamento
    baseline = run_audit(tag="antes_do_saneamento", save_reports=False)
    print(f"Baseline ANTES: total={baseline['total_questoes']}, ok={baseline['questoes_ok']}, problemas={baseline['questoes_com_problemas']}")

    # Limpar imagens antigas órfãs antes de reprocessar
    for old_png in glob.glob(os.path.join(IMGS_DIR, "*.png")):
        try:
            os.remove(old_png)
        except Exception:
            pass

    edital = load_edital()
    disciplinas_esp = edital["conhecimentos_especificos"]
    disc_name_map = {d["id"]: d["nome"] for d in get_all_disciplinas(edital)}

    manifest_path = os.path.join(BASE_DIR, "provas_anteriores", "manifesto_provas.json")
    with open(manifest_path, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    all_parsed = []
    provas_meta_map = {}

    for p in manifest["provas"]:
        p_abs = os.path.join(BASE_DIR, p["arquivo_prova"])
        g_abs = os.path.join(BASE_DIR, p["arquivo_gabarito"]) if p.get("arquivo_gabarito") else None
        if not os.path.exists(p_abs):
            continue

        print(f"\n>>> Reprocessando: {p['id']} ({p['orgao']} {p['ano']} - {p['banca']})")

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

        if p["banca"] == "Cebraspe":
            min_q, max_q = (1, 50) if p["id"].endswith("basicos") else (51, 120)
            questoes = parse_prova_cebraspe(p_abs, p["id"], min_q, max_q, gab)
        else:
            questoes = parse_prova_cesgranrio(p_abs, p["id"], gab)

        provas_meta_map[p["id"]] = (p, len(questoes))
        for q in questoes:
            q["disciplina_id"] = classify_question(q, p, disciplinas_esp)
            q["_formato"] = p["formato"]
            all_parsed.append(q)

        com_img = sum(1 for q in questoes if q["imagens"])
        print(f"    Extraídas: {len(questoes)} | Gabaritos: {len(gab)} | Com figuras: {com_img}")

    rem_dups = deduplicate_global_images(all_parsed)
    print(f"\nDeduplicação global de imagens repetidas removidas: {rem_dups}")

    # Remover PNGs que ficaram sem referência após deduplicação
    referenced = {os.path.basename(rel) for q in all_parsed for rel in q["imagens"]}
    for fpath in glob.glob(os.path.join(IMGS_DIR, "*.png")):
        if os.path.basename(fpath) not in referenced:
            try:
                os.remove(fpath)
            except Exception:
                pass

    # Upsert seguro no SQLite (preservando IDs, respostas_usuario, caderno_erros e explicacao_tecnica!)
    with get_conn() as conn:
        for pid, (p, qtd) in provas_meta_map.items():
            conn.execute(
                """
                INSERT INTO provas
                (id, orgao, ano, banca, cargo, formato, arquivo_prova, arquivo_gabarito, total_questoes, importado_em)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    total_questoes = excluded.total_questoes,
                    importado_em = excluded.importado_em
                """,
                (
                    p["id"], p["orgao"], p["ano"], p["banca"], p["cargo"],
                    p["formato"], p["arquivo_prova"], p.get("arquivo_gabarito"),
                    qtd, datetime.now().isoformat(timespec="seconds"),
                ),
            )

        for q in all_parsed:
            conn.execute(
                """
                INSERT INTO questoes
                (prova_id, numero, disciplina_id, bloco, texto_base, enunciado,
                 alternativas_json, gabarito, anulada, imagens_json, pagina_pdf,
                 revisao_pendente, motivo_revisao)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, '')
                ON CONFLICT(prova_id, numero) DO UPDATE SET
                    disciplina_id = excluded.disciplina_id,
                    bloco = excluded.bloco,
                    texto_base = excluded.texto_base,
                    enunciado = excluded.enunciado,
                    alternativas_json = excluded.alternativas_json,
                    gabarito = excluded.gabarito,
                    anulada = excluded.anulada,
                    imagens_json = excluded.imagens_json,
                    pagina_pdf = excluded.pagina_pdf,
                    revisao_pendente = 0,
                    motivo_revisao = ''
                """,
                (
                    q["prova_id"], q["numero"], q["disciplina_id"], q["bloco"],
                    q["texto_base"], q["enunciado"],
                    json.dumps(q["alternativas"], ensure_ascii=False),
                    q["gabarito"], q["anulada"],
                    json.dumps(q["imagens"], ensure_ascii=False),
                    q["pagina_pdf"],
                ),
            )

    # Rodar auditoria pós-saneamento e gravar flag revisao_pendente = 1 no SQLite para qualquer pendência restante
    final_rep = run_audit(tag="pos_saneamento", save_reports=True, baseline=baseline)
    with get_conn() as conn:
        for item in final_rep["detalhes_questoes_problematicas"]:
            motivo = "; ".join(item["issues"])
            conn.execute(
                "UPDATE questoes SET revisao_pendente = 1, motivo_revisao = ? WHERE id = ?",
                (motivo, item["id"]),
            )
    checkpoint_db()

    print("\n================ RESUMO PÓS-SANEAMENTO ================")
    comp = final_rep["comparativo_antes_depois"]
    print(f"Antes : {comp['antes_total']} questões | {comp['antes_ok']} OK | {comp['antes_problemas']} com problemas")
    print(f"Depois: {comp['depois_total']} questões | {comp['depois_ok']} OK | {comp['depois_revisao_pendente']} em revisao_pendente")
    print("Problemas remanescentes por tipo:")
    for k, v in final_rep["resumo_por_tipo_problema"].items():
        print(f"  - {k:45s}: {v}")


if __name__ == "__main__":
    main()
