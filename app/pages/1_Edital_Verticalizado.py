import os
import sys
import pandas as pd
import streamlit as st

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from app.db import get_conn, load_edital, get_all_disciplinas, update_subtopico_progresso
from app.utils.ui_theme import inject_theme, render_sidebar, get_quick_stats

st.set_page_config(
    page_title="Edital Verticalizado • Petrobras Mecânica",
    page_icon="📋",
    layout="wide",
)

inject_theme()
active_user = render_sidebar()
user_id = active_user["id"]

edital = load_edital()
disciplinas = get_all_disciplinas(edital)
stats = get_quick_stats(user_id)

st.markdown(
    f"""
    <div class="hero-banner">
        <div class="hero-badge">EDITAL Nº 1 – PETROBRAS/PSP RH 2021.1 • ÊNFASE 14 • PERFIL: {active_user['nome'].upper()}</div>
        <h1>📋 Edital Verticalizado & Ciclo de Revisões (24h / 7d / 30d)</h1>
        <p>Progresso individual de <b>{active_user['nome']}</b>. Ao marcar Teoria em um subtópico, o sistema agenda automaticamente as revisões espaçadas de 24 horas, 7 dias e 30 dias.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

# ===================== CARREGAR PROGRESSO INDIVIDUAL DO SQLITE =====================
with get_conn() as conn:
    rows = conn.execute(
        "SELECT * FROM progresso_subtopicos WHERE user_id = ?", (user_id,)
    ).fetchall()
    q_counts = dict(
        conn.execute("SELECT disciplina_id, COUNT(*) FROM questoes GROUP BY disciplina_id").fetchall()
    )

prog_map = {r["subtopico_id"]: dict(r) for r in rows}

# ===================== FILTROS =====================
blocos_unicos = ["Todos"] + list(dict.fromkeys(d["bloco"] for d in disciplinas))
pesos_unicos = ["Todos", "Muito Alto", "Alto", "Médio", "Complementar"]

f1, f2, f3, f4 = st.columns([2, 1.3, 1.5, 1.8])
bloco_sel = f1.selectbox("Filtrar por Bloco", blocos_unicos)
peso_sel = f2.selectbox("Peso Estratégico", pesos_unicos)
status_sel = f3.selectbox("Status", ["Todos", "Com pendências", "100% Concluídos"])
busca_txt = f4.text_input("Buscar subtópico", placeholder="Ex: Rankine, Mohr, solda, NPSH...")

# ===================== RESUMO VISUAL =====================
m1, m2, m3, m4 = st.columns(4)
total_t = sum(p["teoria_ok"] for p in prog_map.values())
total_r24 = sum(p["rev_24h_ok"] for p in prog_map.values())
total_r7 = sum(p["rev_7d_ok"] for p in prog_map.values())
total_r30 = sum(p["rev_30d_ok"] for p in prog_map.values())
total_q = sum(p["questoes_ok"] for p in prog_map.values())
n_tot = max(1, len(prog_map))

m1.metric("Progresso Geral", f"{stats['pct_geral']}%")
m2.metric("Teoria Concluída", f"{total_t}/{n_tot}", f"{round(100*total_t/n_tot, 1)}%")
m3.metric("Ciclo 24h / 7d / 30d", f"{total_r24} / {total_r7} / {total_r30}")
m4.metric("Baterias de Questões", f"{total_q}/{n_tot}", f"{round(100*total_q/n_tot, 1)}%")

st.divider()

# ===================== LISTAGEM POR DISCIPLINA COM DATA EDITOR =====================
displayed = 0
for disc in disciplinas:
    if bloco_sel != "Todos" and disc["bloco"] != bloco_sel:
        continue
    if peso_sel != "Todos" and disc.get("peso_estrategico") != peso_sel:
        continue

    subs = disc.get("subtopicos", [])
    if busca_txt.strip():
        q_low = busca_txt.strip().lower()
        if q_low not in disc["nome"].lower():
            subs = [s for s in subs if q_low in s["titulo"].lower() or q_low in s["codigo"].lower()]
            if not subs:
                continue

    pts = 0
    max_pts = max(1, len(disc["subtopicos"]) * 5)
    for s in disc["subtopicos"]:
        p = prog_map.get(s["id"], {})
        pts += (
            int(p.get("teoria_ok", 0))
            + int(p.get("rev_24h_ok", 0))
            + int(p.get("rev_7d_ok", 0))
            + int(p.get("rev_30d_ok", 0))
            + int(p.get("questoes_ok", 0))
        )
    pct_disc = round(100.0 * pts / max_pts, 1)

    if status_sel == "100% Concluídos" and pct_disc < 100.0:
        continue
    if status_sel == "Com pendências" and pct_disc >= 100.0:
        continue

    displayed += 1
    qtd_q = q_counts.get(disc["id"], 0)
    peso_badge = disc.get("peso_estrategico", "Médio")
    header_label = (
        f"**{disc['nome']}**  •  `{disc['bloco']}`  •  Peso: `{peso_badge}`  •  "
        f"Progresso: **{pct_disc}%**  •  {qtd_q} questões reais"
    )

    with st.expander(header_label, expanded=(displayed <= 2)):
        st.progress(min(1.0, pct_disc / 100.0))

        records = []
        for s in subs:
            p = prog_map.get(s["id"], {})
            records.append(
                {
                    "subtopico_id": s["id"],
                    "Cód.": s["codigo"],
                    "Subtópico do Edital": s["titulo"],
                    "Teoria": bool(p.get("teoria_ok", 0)),
                    "Rev. 24h": bool(p.get("rev_24h_ok", 0)),
                    "Rev. 7d": bool(p.get("rev_7d_ok", 0)),
                    "Rev. 30d": bool(p.get("rev_30d_ok", 0)),
                    "Questões": bool(p.get("questoes_ok", 0)),
                    "Próxima Revisão": p.get("proxima_revisao") or "—",
                }
            )

        df_edit = pd.DataFrame(records)

        edited = st.data_editor(
            df_edit,
            key=f"editor_{user_id}_{disc['id']}",
            width="stretch",
            hide_index=True,
            disabled=["subtopico_id", "Cód.", "Subtópico do Edital", "Próxima Revisão"],
            column_config={
                "subtopico_id": None,
                "Cód.": st.column_config.TextColumn("Cód.", width="small"),
                "Subtópico do Edital": st.column_config.TextColumn("Subtópico do Edital", width="large"),
                "Teoria": st.column_config.CheckboxColumn("Teoria", width="small"),
                "Rev. 24h": st.column_config.CheckboxColumn("24h", width="small"),
                "Rev. 7d": st.column_config.CheckboxColumn("7d", width="small"),
                "Rev. 30d": st.column_config.CheckboxColumn("30d", width="small"),
                "Questões": st.column_config.CheckboxColumn("Questões", width="small"),
                "Próxima Revisão": st.column_config.TextColumn("Próx. Revisão", width="small"),
            },
        )

        b1, b2, b3, b4 = st.columns([1.4, 1.5, 1.5, 2.2])
        if b1.button("💾 Salvar Checklist", key=f"save_{user_id}_{disc['id']}", type="primary", width="stretch"):
            for _, r in edited.iterrows():
                update_subtopico_progresso(
                    user_id=user_id,
                    subtopico_id=r["subtopico_id"],
                    teoria_ok=int(bool(r["Teoria"])),
                    rev_24h_ok=int(bool(r["Rev. 24h"])),
                    rev_7d_ok=int(bool(r["Rev. 7d"])),
                    rev_30d_ok=int(bool(r["Rev. 30d"])),
                    questoes_ok=int(bool(r["Questões"])),
                )
            st.toast(f"Progresso de {disc['nome']} salvo para {active_user['nome']}!", icon="✅")
            st.rerun()

        if b2.button("✅ Marcar Toda Teoria", key=f"all_t_{user_id}_{disc['id']}", width="stretch"):
            for _, r in edited.iterrows():
                update_subtopico_progresso(
                    user_id=user_id,
                    subtopico_id=r["subtopico_id"],
                    teoria_ok=1,
                    rev_24h_ok=int(bool(r["Rev. 24h"])),
                    rev_7d_ok=int(bool(r["Rev. 7d"])),
                    rev_30d_ok=int(bool(r["Rev. 30d"])),
                    questoes_ok=int(bool(r["Questões"])),
                )
            st.toast(f"Teoria marcada para {disc['nome']}!", icon="📘")
            st.rerun()

        if b3.button("📖 Abrir Sala de Aula", key=f"go_sala_{user_id}_{disc['id']}", width="stretch"):
            st.session_state["sala_disciplina_id"] = disc["id"]
            st.switch_page("pages/2_Sala_de_Aula.py")

        if b4.button(f"🎯 Treinar {qtd_q} Questões desta Matéria", key=f"go_q_{user_id}_{disc['id']}", width="stretch"):
            st.session_state["filtro_disciplina_questoes"] = disc["id"]
            st.switch_page("pages/3_Banco_de_Questoes.py")

if displayed == 0:
    st.warning("Nenhuma disciplina encontrada com os filtros selecionados.")
