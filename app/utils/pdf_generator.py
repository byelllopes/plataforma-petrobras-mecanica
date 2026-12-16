import os
import io
import re
import json
import tempfile
from datetime import datetime
from fpdf import FPDF
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
APOSTILAS_DIR = os.path.join(BASE_DIR, "apostilas_geradas")
TEORIA_DIR = os.path.join(BASE_DIR, "data", "teoria")
os.makedirs(APOSTILAS_DIR, exist_ok=True)


def _find_unicode_fonts():
    """Localiza fontes TrueType Unicode com suporte completo a grego/símbolos matemáticos."""
    mpl_ttf = os.path.join(os.path.dirname(matplotlib.__file__), "mpl-data", "fonts", "ttf")
    candidates = [
        (
            os.path.join(mpl_ttf, "DejaVuSans.ttf"),
            os.path.join(mpl_ttf, "DejaVuSans-Bold.ttf"),
            os.path.join(mpl_ttf, "DejaVuSans-Oblique.ttf"),
        ),
        (
            r"C:\Windows\Fonts\arial.ttf",
            r"C:\Windows\Fonts\arialbd.ttf",
            r"C:\Windows\Fonts\ariali.ttf",
        ),
        (
            r"C:\Windows\Fonts\segoeui.ttf",
            r"C:\Windows\Fonts\segoeuib.ttf",
            r"C:\Windows\Fonts\segoeuii.ttf",
        ),
    ]
    for reg, bold, ital in candidates:
        if os.path.exists(reg) and os.path.exists(bold):
            return reg, bold, ital if os.path.exists(ital) else reg
    return None, None, None


def render_latex_to_png(latex_str: str, out_path: str, fontsize: int = 13) -> tuple:
    """
    Renderiza uma equação LaTeX usando matplotlib mathtext em PNG transparente/branco 220 DPI.
    Retorna (ok, width_mm, height_mm).
    """
    if not latex_str or not latex_str.strip():
        return False, 0, 0

    # Garantir compatibilidade mathtext
    expr = latex_str.strip()
    expr = expr.replace(r"\Longleftrightarrow", r"\Leftrightarrow")
    expr = expr.replace(r"\text{", r"\mathrm{")
    expr = expr.replace(r"\text{--}", r"-")
    expr = expr.replace(r"\,", r"\ ")

    try:
        fig = plt.figure(figsize=(8.0, 1.2), dpi=220)
        fig.patch.set_facecolor("#F8FAFC")
        ax = fig.add_axes([0, 0, 1, 1])
        ax.axis("off")
        ax.text(
            0.5, 0.5, f"${expr}$",
            fontsize=fontsize,
            ha="center", va="center",
            color="#0F172A",
        )
        buf = io.BytesIO()
        fig.savefig(buf, format="png", dpi=220, bbox_inches="tight", pad_inches=0.14, facecolor="#F8FAFC")
        plt.close(fig)
        buf.seek(0)

        img = Image.open(buf)
        img.save(out_path)
        px_w, px_h = img.size
        # Converter px em 220 DPI para mm (ajustado para largura maxima de 165 mm na folha A4)
        w_mm = (px_w / 220.0) * 25.4
        h_mm = (px_h / 220.0) * 25.4
        max_w = 162.0
        if w_mm > max_w:
            scale = max_w / w_mm
            w_mm *= scale
            h_mm *= scale
        return True, w_mm, h_mm
    except Exception:
        plt.close("all")
        return False, 0, 0


class ApostilaPDF(FPDF):
    def __init__(self, titulo_doc: str, bloco: str):
        super().__init__(orientation="P", unit="mm", format="A4")
        self.titulo_doc = titulo_doc
        self.bloco = bloco
        self.is_cover = True
        self.set_auto_page_break(auto=True, margin=18)

        reg, bold, ital = _find_unicode_fonts()
        if reg:
            self.add_font("AppFont", "", reg)
            self.add_font("AppFont", "B", bold)
            self.add_font("AppFont", "I", ital)
            self.font_family_name = "AppFont"
        else:
            self.font_family_name = "Helvetica"

    def header(self):
        if self.is_cover:
            return
        self.set_fill_color(0, 133, 66)  # Verde Petrobras
        self.rect(0, 0, 210, 3, "F")
        self.set_y(7)
        self.set_font(self.font_family_name, "B", 8)
        self.set_text_color(100, 116, 139)
        self.cell(120, 5, f"PETROBRAS — ENG. DE EQUIPAMENTOS JR. (MECÂNICA) | {self.bloco.upper()}", align="L")
        self.cell(0, 5, self.titulo_doc[:42], align="R", new_x="LMARGIN", new_y="NEXT")
        self.set_draw_color(226, 232, 240)
        self.line(15, 13, 195, 13)
        self.ln(4)

    def footer(self):
        if self.is_cover:
            return
        self.set_y(-13)
        self.set_draw_color(226, 232, 240)
        self.line(15, 282, 195, 282)
        self.set_font(self.font_family_name, "I", 8)
        self.set_text_color(100, 116, 139)
        self.cell(120, 5, "Plataforma de Preparação Petrobras • Apostila Técnica Compilada", align="L")
        self.cell(0, 5, f"Página {self.page_no()}", align="R")

    def section_heading(self, text: str):
        self.ln(3)
        if self.get_y() > 255:
            self.add_page()
        self.set_fill_color(240, 253, 244)
        self.set_draw_color(0, 133, 66)
        y = self.get_y()
        self.rect(15, y, 180, 9, "F")
        self.set_fill_color(0, 133, 66)
        self.rect(15, y, 2.5, 9, "F")
        self.set_xy(20, y + 1.5)
        self.set_font(self.font_family_name, "B", 11)
        self.set_text_color(15, 23, 42)
        self.cell(0, 6, text, new_x="LMARGIN", new_y="NEXT")
        self.ln(3)

    def body_text(self, text: str, size: int = 9.8):
        self.set_x(15)
        self.set_font(self.font_family_name, "", size)
        self.set_text_color(30, 41, 59)
        self.multi_cell(180, 5.4, text)
        self.ln(2)


def load_teoria(disciplina_id: str) -> dict:
    p = os.path.join(TEORIA_DIR, f"{disciplina_id}.json")
    if os.path.exists(p):
        with open(p, "r", encoding="utf-8") as f:
            return json.load(f)
    return None


def gerar_apostila_pdf(disciplina_edital: dict, videoaulas: list = None, notas_pessoais: str = "", nome_usuario: str = "") -> tuple:
    """
    Compila uma apostila PDF completa (capa, checklist do edital, teoria, fórmulas LaTeX renderizadas,
    pegadinhas Cebraspe/Cesgranrio, exemplos resolvidos, videoaulas e anotações) via fpdf2.
    Retorna (pdf_bytes, saved_path).
    """
    did = disciplina_edital["id"]
    teoria = load_teoria(did) or {
        "titulo": disciplina_edital["nome"],
        "bloco": disciplina_edital.get("bloco", ""),
        "visao_geral": f"Material de referência rápida para {disciplina_edital['nome']}.",
        "secoes": [],
        "pegadinhas_banca": [],
        "exemplos_resolvidos": [],
    }

    pdf = ApostilaPDF(teoria["titulo"], teoria.get("bloco", disciplina_edital.get("bloco", "")))
    pdf.set_margins(15, 16, 15)

    # ===================== CAPA =====================
    pdf.add_page()
    # Faixa superior azul-grafite + verde Petrobras + amarelo
    pdf.set_fill_color(15, 23, 42)
    pdf.rect(0, 0, 210, 105, "F")
    pdf.set_fill_color(0, 133, 66)
    pdf.rect(0, 105, 210, 6, "F")
    pdf.set_fill_color(253, 200, 47)
    pdf.rect(0, 111, 210, 2.5, "F")

    pdf.set_xy(18, 22)
    pdf.set_font(pdf.font_family_name, "B", 10)
    pdf.set_text_color(253, 200, 47)
    pdf.cell(0, 6, "CONCURSO PETROBRAS & TRANSPETRO • PREPARAÇÃO DE ALTO DESEMPENHO", new_x="LMARGIN", new_y="NEXT")

    pdf.set_xy(18, 34)
    pdf.set_font(pdf.font_family_name, "B", 21)
    pdf.set_text_color(255, 255, 255)
    pdf.multi_cell(174, 10, f"APOSTILA TÉCNICA:\n{teoria['titulo']}")

    pdf.set_xy(18, 76)
    pdf.set_font(pdf.font_family_name, "", 11)
    pdf.set_text_color(203, 213, 225)
    pdf.cell(0, 6, "Cargo: Engenheiro(a) de Equipamentos Júnior – Mecânica (Ênfase 14)", new_x="LMARGIN", new_y="NEXT")
    pdf.set_x(18)
    pdf.cell(0, 6, f"Bloco do Edital: {disciplina_edital.get('bloco', '')}  |  Peso Estratégico: {disciplina_edital.get('peso_estrategico', 'Alto')}", new_x="LMARGIN", new_y="NEXT")

    # Box de Visao Geral + Subtopicos do Edital na Capa
    pdf.set_y(124)
    pdf.set_font(pdf.font_family_name, "B", 11)
    pdf.set_text_color(0, 133, 66)
    pdf.cell(0, 7, "VISÃO ESTRATÉGICA PARA AS BANCAS CEBRASPE & CESGRANRIO", new_x="LMARGIN", new_y="NEXT")
    pdf.body_text(teoria.get("visao_geral", ""), size=10)

    pdf.ln(3)
    pdf.set_font(pdf.font_family_name, "B", 11)
    pdf.set_text_color(15, 23, 42)
    pdf.cell(0, 7, "CONTEÚDO PROGRAMÁTICO VERTICALIZADO (CHECKLIST DE REVISÃO)", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(1)

    for sub in disciplina_edital.get("subtopicos", []):
        if pdf.get_y() > 265:
            break
        pdf.set_x(17)
        pdf.set_font(pdf.font_family_name, "B", 9)
        pdf.set_text_color(0, 133, 66)
        pdf.cell(14, 5.5, f"[{sub['codigo']}]")
        pdf.set_font(pdf.font_family_name, "", 9)
        pdf.set_text_color(30, 41, 59)
        pdf.multi_cell(160, 5.5, f"{sub['titulo']}   (  ) Teoria  (  ) 24h  (  ) 7d  (  ) 30d")

    pdf.set_y(274)
    pdf.set_font(pdf.font_family_name, "I", 8.5)
    pdf.set_text_color(100, 116, 139)
    autor_txt = f" • Perfil: {nome_usuario}" if nome_usuario else ""
    pdf.cell(0, 5, f"Compilado automaticamente em {datetime.now().strftime('%d/%m/%Y às %H:%M')}{autor_txt} • Plataforma Local de Estudos", align="C")

    # ===================== CONTEÚDO TEÓRICO & FÓRMULAS =====================
    pdf.is_cover = False
    pdf.add_page()

    with tempfile.TemporaryDirectory() as tmpdir:
        eq_counter = 0

        for sec in teoria.get("secoes", []):
            pdf.section_heading(sec["titulo"])
            pdf.body_text(sec.get("conteudo", ""))

            for eq in sec.get("equacoes", []):
                eq_counter += 1
                img_path = os.path.join(tmpdir, f"eq_{eq_counter}.png")
                ok, w_mm, h_mm = render_latex_to_png(eq.get("latex", ""), img_path)

                box_h = (h_mm if ok else 8.0) + 15.0
                if pdf.get_y() + box_h > 272:
                    pdf.add_page()

                y0 = pdf.get_y()
                pdf.set_fill_color(248, 250, 252)
                pdf.set_draw_color(203, 213, 225)
                pdf.rect(15, y0, 180, box_h, "DF")
                pdf.set_fill_color(15, 118, 110)
                pdf.rect(15, y0, 2.2, box_h, "F")

                pdf.set_xy(20, y0 + 2)
                pdf.set_font(pdf.font_family_name, "B", 9.2)
                pdf.set_text_color(15, 23, 42)
                pdf.cell(0, 5, eq.get("nome", "Equação"), new_x="LMARGIN", new_y="NEXT")

                if ok:
                    x_img = 15 + (180 - w_mm) / 2.0
                    pdf.image(img_path, x=x_img, y=y0 + 7.5, w=w_mm, h=h_mm)
                    pdf.set_y(y0 + 8.5 + h_mm)
                else:
                    pdf.set_xy(20, y0 + 7.5)
                    pdf.set_font(pdf.font_family_name, "I", 9)
                    pdf.cell(0, 5, eq.get("latex", ""), new_x="LMARGIN", new_y="NEXT")

                if eq.get("descricao"):
                    pdf.set_x(20)
                    pdf.set_font(pdf.font_family_name, "I", 8.2)
                    pdf.set_text_color(71, 85, 105)
                    pdf.multi_cell(170, 4.2, eq["descricao"])

                pdf.set_y(max(pdf.get_y() + 2, y0 + box_h + 3))

        # ===================== PEGADINHAS DAS BANCAS =====================
        pegadinhas = teoria.get("pegadinhas_banca", [])
        if pegadinhas:
            pdf.section_heading("Alertas & Pegadinhas Clássicas (Cebraspe vs Cesgranrio)")
            for peg in pegadinhas:
                if pdf.get_y() > 260:
                    pdf.add_page()
                y_start = pdf.get_y()
                pdf.set_fill_color(255, 251, 235)
                pdf.set_draw_color(245, 158, 11)
                # Medir texto para desenhar barra lateral
                pdf.set_xy(20, y_start + 1.5)
                pdf.set_font(pdf.font_family_name, "", 9.2)
                pdf.set_text_color(120, 53, 15)
                pdf.multi_cell(172, 5.0, f"• {peg}")
                y_end = pdf.get_y() + 1.5
                pdf.set_fill_color(245, 158, 11)
                pdf.rect(15, y_start, 2.2, max(6, y_end - y_start), "F")
                pdf.set_y(y_end + 2)

        # ===================== EXEMPLOS RESOLVIDOS =====================
        exemplos = teoria.get("exemplos_resolvidos", [])
        if exemplos:
            pdf.section_heading("Exemplos Numéricos & Conceituais Resolvidos Passo a Passo")
            for ex in exemplos:
                if pdf.get_y() > 235:
                    pdf.add_page()
                pdf.set_x(15)
                pdf.set_font(pdf.font_family_name, "B", 10)
                pdf.set_text_color(0, 133, 66)
                pdf.multi_cell(180, 5.5, ex.get("titulo", "Exemplo Resolvido"))
                pdf.ln(1)

                pdf.set_x(15)
                pdf.set_font(pdf.font_family_name, "I", 9.5)
                pdf.set_text_color(30, 41, 59)
                pdf.multi_cell(180, 5.2, f"Enunciado: {ex.get('enunciado', '')}")
                pdf.ln(1.5)

                pdf.set_font(pdf.font_family_name, "", 9.3)
                for passo in ex.get("passos", []):
                    pdf.set_x(19)
                    pdf.multi_cell(175, 5.0, passo)

                if ex.get("equacao_chave"):
                    eq_counter += 1
                    img_path = os.path.join(tmpdir, f"ex_{eq_counter}.png")
                    ok, w_mm, h_mm = render_latex_to_png(ex["equacao_chave"], img_path, fontsize=12)
                    if ok:
                        if pdf.get_y() + h_mm + 6 > 272:
                            pdf.add_page()
                        pdf.ln(1)
                        pdf.image(img_path, x=15 + (180 - w_mm) / 2.0, y=pdf.get_y(), w=w_mm, h=h_mm)
                        pdf.ln(h_mm + 3)

                if ex.get("resposta_final"):
                    pdf.set_x(15)
                    pdf.set_font(pdf.font_family_name, "B", 9.5)
                    pdf.set_text_color(15, 23, 42)
                    pdf.multi_cell(180, 5.5, f"Resposta Final: {ex['resposta_final']}")
                pdf.ln(3)

        # ===================== VIDEOAULAS CURADAS =====================
        if videoaulas:
            pdf.section_heading("Videoaulas Gratuitas Curadas (YouTube)")
            for idx, v in enumerate(videoaulas, 1):
                if pdf.get_y() > 265:
                    pdf.add_page()
                mins = int(v.get("duracao_seg") or 0) // 60
                pdf.set_x(16)
                pdf.set_font(pdf.font_family_name, "B", 9.2)
                pdf.set_text_color(15, 23, 42)
                pdf.multi_cell(178, 5.0, f"{idx}. {v.get('titulo', '')} ({v.get('canal', 'YouTube')} • {mins} min)")
                pdf.set_x(20)
                pdf.set_font(pdf.font_family_name, "", 8.5)
                pdf.set_text_color(2, 132, 199)
                pdf.cell(0, 4.8, v.get("url", ""), link=v.get("url", ""), new_x="LMARGIN", new_y="NEXT")
                pdf.ln(1.5)

        # ===================== ANOTAÇÕES PESSOAIS =====================
        if notas_pessoais and notas_pessoais.strip():
            pdf.section_heading("Anotações Pessoais de Estudo")
            pdf.body_text(notas_pessoais.strip(), size=9.5)

    safe_name = re.sub(r"[^a-zA-Z0-9_-]", "_", did)
    out_path = os.path.join(APOSTILAS_DIR, f"Apostila_Petrobras_{safe_name}.pdf")
    pdf_bytes = bytes(pdf.output())
    with open(out_path, "wb") as f:
        f.write(pdf_bytes)
    return pdf_bytes, out_path
