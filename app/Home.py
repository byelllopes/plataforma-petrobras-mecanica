import os
import sys
from datetime import date, timedelta
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

import importlib
if "app.db" in sys.modules and not hasattr(sys.modules["app.db"], "get_concurso_info"):
    importlib.reload(sys.modules["app.db"])
if "app.utils.ui_theme" in sys.modules and not hasattr(sys.modules["app.utils.ui_theme"], "get_active_concurso_id"):
    importlib.reload(sys.modules["app.utils.ui_theme"])

from app.db import (
    get_conn,
    get_concurso_info,
    load_edital,
    get_all_disciplinas,
    update_subtopico_progresso,
    format_hours_short,
)
from app.utils.ui_theme import (
    inject_theme,
    render_sidebar,
    get_active_concurso_id,
    get_quick_stats,
)

st.set_page_config(
    page_title="Plataforma Multi-Concurso • Dashboard",
    page_icon="⚙️",
    layout="wide",
    initial_sidebar_state="expanded",
)

inject_theme()
active_user = render_sidebar()
user_id = active_user["id"]
concurso_id = get_active_concurso_id()
cinfo = get_concurso_info(concurso_id)
is_sefaz = (concurso_id == "sefaz_ba")

edital = load_edital(concurso_id)
disciplinas = get_all_disciplinas(edital, concurso_id)
disc_map = {d["id"]: d for d in disciplinas}
stats = get_quick_stats(user_id, concurso_id)

# Mapeamento exclusivo de rótulos curtos/quebrados com <br> para os eixos do Radar
RADAR_LABELS_BY_CONCURSO = {
    "petrobras_mecanica": {
        "termodinamica": "Termodinâmica",
        "mecanica_fluidos": "Mecânica dos<br>Fluidos",
        "resistencia_materiais": "Resistência<br>dos Materiais",
        "metalurgia_materiais": "Metalurgia &<br>Materiais",
        "maquinas_fluxo": "Máquinas<br>de Fluxo",
        "vibracoes_mecanicas": "Vibrações<br>Mecânicas",
        "transmissao_calor": "Transmissão<br>de Calor",
        "soldagem": "Soldagem",
    },
    "sefaz_ba": {
        "sefaz_direito_tributario": "Direito<br>Tributário",
        "sefaz_legislacao_tributaria": "Legislação<br>Tributária",
        "sefaz_contabilidade_geral": "Contabilidade<br>Geral",
        "sefaz_lingua_portuguesa": "Língua<br>Portuguesa",
        "sefaz_direito_constitucional": "Direito<br>Constitucional",
        "sefaz_direito_administrativo": "Direito<br>Administrativo",
        "sefaz_tecnologia_informacao": "Tecnologia da<br>Informação",
        "sefaz_estatistica_rl": "Estatística &<br>RL",
    },
}
radar_labels = RADAR_LABELS_BY_CONCURSO.get(concurso_id, {})
radar_order = list(radar_labels.keys())

# ===================== HERO BANNER =====================
if is_sefaz:
    st.markdown(
        f"""
        <div class="hero-banner sefaz">
            <div class="hero-badge">PLATAFORMA MULTI-CONCURSO • TRILHA SEFAZ-BA • PERFIL: {active_user['nome'].upper()}</div>
            <h1>🏛️ SEFAZ-BA — Painel Executivo da Trilha Fiscal</h1>
            <p>Acompanhe seu progresso individual por <b>Disciplina → Tópico → Videoaulas & PDFs</b> com carga horária estudada, filtros por tipo de aula (Teoria, Exercícios, Simulado, Atualização), Guia Rápido Fiscal & Fórmulas e Banco de Questões com Português compartilhado.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
else:
    st.markdown(
        f"""
        <div class="hero-banner">
            <div class="hero-badge">PLATAFORMA DE PREPARAÇÃO • CONCURSO PETROBRAS & TRANSPETRO • PERFIL: {active_user['nome'].upper()}</div>
            <h1>⚙️ Engenheiro(a) de Equipamentos Júnior — Mecânica</h1>
            <p>Painel Executivo de Progresso Individual no Edital Verticalizado (Ênfase 14), Controle de Horas em Videoaulas & Apostilas PDF, Revisões Espaçadas (24h / 7d / 30d), Caderno de Erros Automático e Banco de Questões Oficiais Cebraspe & Cesgranrio.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

# ===================== ONBOARDING DIA 1 (QUANDO O PAINEL ESTÁ ZERADO) =====================
is_zero_state = (
    stats["total_respostas"] == 0
    and stats["pct_geral"] == 0.0
    and stats["aulas_concluidas"] == 0
)
if is_zero_state:
    st.markdown(
        f"""
        <div class="onboarding-card">
            <h4>🚀 Primeiros Passos (Dia 1) — Bem-vindo(a), {active_user['nome']}! ({cinfo['nome']})</h4>
            <p>
                Seu painel para <b>{cinfo['nome']}</b> começa zerado por design: cada perfil acompanha o próprio avanço de forma independente por concurso.<br/>
                Escolha uma <b>disciplina âncora</b> abaixo e dê o primeiro passo — seus KPIs, horas estudadas, gráficos e radar serão atualizados automaticamente.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    if is_sefaz:
        ancora_opcoes = {
            "sefaz_direito_tributario": "Direito Tributário (Núcleo Fiscal • Peso Muito Alto)",
            "sefaz_contabilidade_geral": "Contabilidade Geral (Contabilidade, Gestão & TI • Peso Muito Alto)",
            "sefaz_lingua_portuguesa": "Língua Portuguesa (Básicos & Exatas • Peso Muito Alto)",
        }
        oa1, oa2, oa3, oa4 = st.columns([2.2, 1.3, 1.2, 1.2])
        ancora_id = oa1.selectbox(
            "Disciplina âncora sugerida para começar",
            options=list(ancora_opcoes.keys()),
            format_func=lambda k: ancora_opcoes[k],
            label_visibility="collapsed",
            key=f"ancora_dia1_{concurso_id}_{user_id}",
        )
        if oa2.button("📋 Abrir Trilha de Aulas", type="primary", width="stretch", key=f"go_trilha_dia1_{user_id}"):
            st.session_state["trilha_disc_pref"] = ancora_id
            st.switch_page("pages/1_Edital_Verticalizado.py")
        if oa3.button("🎯 Banco de Questões", width="stretch", key=f"go_q_dia1_sf_{user_id}"):
            st.switch_page("pages/3_Banco_de_Questoes.py")
        if oa4.button("⚖️ Guia Fiscal", width="stretch", key=f"go_guia_dia1_sf_{user_id}"):
            st.switch_page("pages/4_Guia_Normas_e_Formulas.py")
    else:
        ancora_opcoes = {
            "termodinamica": "Termodinâmica (Bloco I • Peso Muito Alto)",
            "resistencia_materiais": "Resistência dos Materiais (Bloco I • Peso Muito Alto)",
            "mecanica_fluidos": "Mecânica dos Fluidos (Bloco I • Peso Muito Alto)",
        }
        oa1, oa2, oa3, oa4 = st.columns([2.2, 1.2, 1.2, 1.2])
        ancora_id = oa1.selectbox(
            "Disciplina âncora sugerida para começar",
            options=list(ancora_opcoes.keys()),
            format_func=lambda k: ancora_opcoes[k],
            label_visibility="collapsed",
            key=f"ancora_dia1_{concurso_id}_{user_id}",
        )
        if oa2.button("🎯 Banco de Questões", type="primary", width="stretch", key=f"go_q_dia1_{user_id}"):
            st.session_state["filtro_disciplina_questoes"] = ancora_id
            st.switch_page("pages/3_Banco_de_Questoes.py")
        if oa3.button("🎓 Sala de Aula", width="stretch", key=f"go_sala_dia1_{user_id}"):
            st.session_state["sala_disciplina_id"] = ancora_id
            st.switch_page("pages/2_Sala_de_Aula.py")
        if oa4.button("📐 Guia de Normas", width="stretch", key=f"go_norm_dia1_{user_id}"):
            st.switch_page("pages/4_Guia_Normas_e_Formulas.py")

# ===================== GUIA COMPACTO: COMO USAR EM 3 PASSOS =====================
with st.expander("🧭 Como usar em 3 passos (Regra prática: 30–40% Teoria / 60–70% Questões + Erros)", expanded=is_zero_state):
    s1, s2, s3 = st.columns(3)
    s1.markdown(
        """
        <div class="step-pill">
            <b>1. Escolha Perfil e Concurso</b><br/>
            Selecione seu perfil e alterne entre <b>Petrobras Mecânica</b> e <b>SEFAZ-BA</b> na barra lateral. O <b>modo offline funciona sem chave</b>; se quiser IA, cole sua própria <code>GEMINI_API_KEY</code> na sessão.
        </div>
        """,
        unsafe_allow_html=True,
    )
    if is_sefaz:
        s2.markdown(
            """
            <div class="step-pill">
                <b>2. Avance na Trilha (Vídeos & PDFs)</b><br/>
                Abra o <b>Edital Verticalizado / Trilha</b>, filtre por Bloco, Disciplina ou Tipo (Teoria, Exercícios, Simulado, Atualização) e marque as aulas concluídas para contabilizar suas <b>horas estudadas</b>.
            </div>
            """,
            unsafe_allow_html=True,
        )
        s3.markdown(
            """
            <div class="step-pill">
                <b>3. Consolide no Guia Fiscal & Questões</b><br/>
                Consulte o <b>Guia Rápido Fiscal</b> (CTN, LC 87/96, LC 214/2025, CPCs e Estatística/Mat. Fin.) e pratique Português compartilhado + simulados registrando seus erros.
            </div>
            """,
            unsafe_allow_html=True,
        )
    else:
        s2.markdown(
            """
            <div class="step-pill">
                <b>2. Diagnóstico ou Módulo Base</b><br/>
                Resolva <b>10–15 questões de diagnóstico</b> no Banco de Questões ou estude <b>1 disciplina âncora</b> (Termodinâmica, ResMat ou Mecânica dos Fluidos) na Sala de Aula e gere sua Apostila PDF.
            </div>
            """,
            unsafe_allow_html=True,
        )
        s3.markdown(
            """
            <div class="step-pill">
                <b>3. Caderno de Erros & Revisões</b><br/>
                Classifique o motivo de cada erro no <b>Caderno de Erros</b> e refaça até acertar. Marque os tópicos no Edital Verticalizado para ativar as revisões automáticas de <b>24h / 7d / 30d</b>.
            </div>
            """,
            unsafe_allow_html=True,
        )
    st.caption(
        "⚖️ **Regra prática de aprovação:** dedique **~30–40%** do tempo a teoria e fórmulas e **~60–70%** a questões oficiais + revisão ativa do Caderno de Erros."
    )

st.markdown("")

# ===================== KPI CARDS =====================
has_hours = stats["horas_totais_seg"] > 0
if is_sefaz:
    c1, c2, c3, c4, c5, c6 = st.columns(6)
    c1.metric(
        "Progresso do Edital",
        f"{stats['pct_geral']}%",
        help="Média de conclusão dos tópicos principais da SEFAZ-BA (o bloco Bônus não entra nesta meta).",
    )
    c2.metric(
        "Horas Estudadas",
        f"{format_hours_short(stats['horas_estudadas_seg'])}",
        f"{stats['pct_horas']}% de {format_hours_short(stats['horas_totais_seg'])}",
    )
    c3.metric(
        "Aulas Concluídas",
        f"{stats['aulas_concluidas']}/{stats['aulas_totais']}",
        f"{stats['pct_aulas']}%",
    )
    c4.metric(
        "Tópicos Fechados",
        f"{stats['teoria_ok']}/{stats['total_subtopicos']}",
        f"{stats['pct_teoria']}%",
    )
    c5.metric("Revisões Hoje", stats["rev_vencidas"], delta_color="inverse")
    c6.metric("Caderno de Erros", stats["erros_pendentes"], "pendentes", delta_color="inverse")

    bonus = stats.get("bonus_stats") or {}
    if bonus.get("aulas_totais", 0) > 0:
        st.caption(
            f"🎁 **Bloco Bônus (Opcional — excluído da meta do edital):** "
            f"{bonus['aulas_concluidas']}/{bonus['aulas_totais']} aulas ({bonus['pct']}%) • "
            f"{format_hours_short(bonus['horas_estudadas_seg'])} / {format_hours_short(bonus['horas_totais_seg'])}"
        )
else:
    c1, c2, c3, c4, c5, c6 = st.columns(6)
    c1.metric(
        "Progresso Geral",
        f"{stats['pct_geral']}%",
        help=f"Média ponderada de Teoria + Rev. 24h/7d/30d + Questões em todos os {stats['total_subtopicos']} subtópicos.",
    )
    c2.metric("Teoria Estudada", f"{stats['teoria_ok']}/{stats['total_subtopicos']}", f"{stats['pct_teoria']}%")
    if has_hours:
        c3.metric(
            "Horas (Videoaulas)",
            f"{format_hours_short(stats['horas_estudadas_seg'])}",
            f"{stats['pct_horas']}% de {format_hours_short(stats['horas_totais_seg'])}",
        )
    else:
        c3.metric("Revisões Hoje", stats["rev_vencidas"], delta_color="inverse")
    c4.metric("Revisões Hoje", stats["rev_vencidas"], delta_color="inverse")
    c5.metric("Caderno de Erros", stats["erros_pendentes"], "pendentes", delta_color="inverse")
    c6.metric(
        "Taxa de Acerto",
        f"{stats['taxa_acerto']}%",
        f"{stats['total_acertos']}/{stats['total_respostas']} resp.",
    )

st.markdown("")

# ===================== DATAFRAME UNIFICADO POR DISCIPLINA =====================
df_prog = pd.DataFrame(stats["disciplinas"])
if df_prog.empty:
    st.warning("Nenhuma disciplina carregada para este concurso. Execute `python scripts/importar_trilha.py`.")
    st.stop()

df_prog["horas_totais_fmt"] = df_prog["horas_totais_seg"].apply(format_hours_short)
df_prog["horas_estudadas_fmt"] = df_prog["horas_estudadas_seg"].apply(format_hours_short)
df_prog["horas_pct"] = df_prog.apply(
    lambda r: round(100.0 * r["horas_estudadas_seg"] / r["horas_totais_seg"], 1) if r["horas_totais_seg"] > 0 else 0.0,
    axis=1,
)

# ===================== GRÁFICOS PRINCIPAIS =====================
col_left, col_right = st.columns([1.25, 1.05])

with col_left:
    st.subheader("📊 Progresso por Disciplina do Edital")
    df_plot = df_prog.sort_values(["is_bonus", "bloco", "progresso_pct"], ascending=[False, True, True])
    hover_cols = ["nome", "peso", "total_sub", "aulas_concluidas", "aulas_totais", "horas_estudadas_fmt", "horas_totais_fmt"]
    if not is_sefaz:
        hover_cols.extend(["qtd_banco", "taxa_acerto"])

    fig_bar = px.bar(
        df_plot,
        x="progresso_pct",
        y="nome_curto",
        color="bloco",
        orientation="h",
        text="progresso_pct",
        hover_data=hover_cols,
        labels={"progresso_pct": "Progresso (%)", "nome_curto": "", "bloco": "Bloco"},
        color_discrete_sequence=["#008542", "#0EA5E9", "#F59E0B", "#6366F1", "#94A3B8"],
    )
    fig_bar.update_traces(texttemplate="%{text:.0f}%", textposition="outside")
    fig_bar.update_layout(
        xaxis=dict(range=[0, 114]),
        height=560 if len(df_plot) >= 14 else 480,
        margin=dict(l=10, r=25, t=20, b=15),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
        plot_bgcolor="white",
    )
    st.plotly_chart(fig_bar, width="stretch")

with col_right:
    radar_title = "🎯 Radar da Trilha Fiscal (Pilares SEFAZ-BA)" if is_sefaz else "🎯 Radar Técnico dos Pilares da Mecânica"
    st.subheader(radar_title)

    prog_by_id = df_prog.set_index("disciplina_id")
    radar_thetas = [radar_labels[did] for did in radar_order if did in prog_by_id.index]
    radar_hover_names = [prog_by_id.loc[did, "nome"] for did in radar_order if did in prog_by_id.index]
    radar_prog_vals = [float(prog_by_id.loc[did, "progresso_pct"]) for did in radar_order if did in prog_by_id.index]

    if is_sefaz:
        second_vals = [float(prog_by_id.loc[did, "horas_pct"]) for did in radar_order if did in prog_by_id.index]
        second_name = "% Horas Estudadas"
        second_hover = "% Horas Estudadas"
        line1_color = "#0284C7"
        fill1_color = "rgba(2, 132, 199, 0.22)"
    else:
        second_vals = [float(prog_by_id.loc[did, "taxa_acerto"]) for did in radar_order if did in prog_by_id.index]
        second_name = "% Acerto em Questões"
        second_hover = "% Acerto em Questões"
        line1_color = "#008542"
        fill1_color = "rgba(0, 133, 66, 0.22)"

    fig_radar = go.Figure()
    if radar_thetas:
        fig_radar.add_trace(
            go.Scatterpolar(
                r=radar_prog_vals + [radar_prog_vals[0]],
                theta=radar_thetas + [radar_thetas[0]],
                customdata=radar_hover_names + [radar_hover_names[0]],
                hovertemplate="<b>%{customdata}</b><br>% Edital Concluído: %{r:.1f}%<extra></extra>",
                fill="toself",
                name="% Edital Concluído",
                line=dict(color=line1_color, width=2.5),
                fillcolor=fill1_color,
                marker=dict(size=6),
            )
        )
        fig_radar.add_trace(
            go.Scatterpolar(
                r=second_vals + [second_vals[0]],
                theta=radar_thetas + [radar_thetas[0]],
                customdata=radar_hover_names + [radar_hover_names[0]],
                hovertemplate=f"<b>%{{customdata}}</b><br>{second_hover}: %{{r:.1f}}%<extra></extra>",
                fill="toself",
                name=second_name,
                line=dict(color="#F59E0B", width=2.5),
                fillcolor="rgba(245, 158, 11, 0.20)",
                marker=dict(size=6),
            )
        )

    fig_radar.update_layout(
        polar=dict(
            bgcolor="#FFFFFF",
            radialaxis=dict(
                visible=True,
                range=[0, 100],
                dtick=25,
                showticklabels=False,
                gridcolor="#E2E8F0",
                linecolor="#CBD5E1",
            ),
            angularaxis=dict(
                tickfont=dict(size=11, color="#1E293B"),
                gridcolor="#E2E8F0",
                linecolor="#CBD5E1",
                rotation=90,
                direction="clockwise",
            ),
        ),
        height=500,
        margin=dict(l=100, r=100, t=50, b=90),
        legend=dict(
            orientation="h",
            yanchor="top",
            y=-0.20,
            xanchor="center",
            x=0.5,
            font=dict(size=12),
        ),
        paper_bgcolor="rgba(0,0,0,0)",
    )
    st.plotly_chart(fig_radar, width="stretch")

# ===================== RESUMO POR BLOCO (LARGURA TOTAL, SEMPRE VISÍVEL) =====================
st.subheader("📋 Resumo por Bloco do Edital")
df_bloco = (
    df_prog.groupby(["bloco", "is_bonus"], as_index=False)
    .agg(
        subtopicos=("total_sub", "sum"),
        teoria=("teoria_ok", "sum"),
        pontos=("progresso_pct", "mean"),
        aulas_tot=("aulas_totais", "sum"),
        aulas_ok=("aulas_concluidas", "sum"),
        horas_tot=("horas_totais_seg", "sum"),
        horas_est=("horas_estudadas_seg", "sum"),
        questoes_banco=("qtd_banco", "sum"),
        respondidas=("respondidas", "sum"),
        acertos=("acertos", "sum"),
    )
)
df_bloco = df_bloco.sort_values(["is_bonus", "bloco"], ascending=[True, True])
df_bloco["progresso_medio"] = df_bloco["pontos"].fillna(0.0).round(1)
df_bloco["acerto_bloco"] = df_bloco.apply(
    lambda r: round(100.0 * r["acertos"] / r["respondidas"], 1) if r["respondidas"] > 0 else 0.0, axis=1
)
df_bloco["horas_fmt"] = df_bloco.apply(
    lambda r: f"{format_hours_short(r['horas_est'])} / {format_hours_short(r['horas_tot'])}", axis=1
)
df_bloco["aulas_fmt"] = df_bloco.apply(lambda r: f"{int(r['aulas_ok'])} / {int(r['aulas_tot'])}", axis=1)
df_bloco["meta_edital"] = df_bloco["is_bonus"].apply(lambda b: "Bônus (Fora da Meta)" if b else "Meta Principal")

if is_sefaz:
    st.dataframe(
        df_bloco[["bloco", "meta_edital", "subtopicos", "aulas_fmt", "horas_fmt", "progresso_medio"]].rename(
            columns={
                "bloco": "Bloco",
                "meta_edital": "Escopo",
                "subtopicos": "Tópicos",
                "aulas_fmt": "Aulas (Concl./Total)",
                "horas_fmt": "Horas (Estud./Total)",
                "progresso_medio": "Progresso (%)",
            }
        ),
        width="stretch",
        hide_index=True,
        column_config={
            "Progresso (%)": st.column_config.ProgressColumn("Progresso (%)", format="%.1f%%", min_value=0, max_value=100),
        },
    )
    st.caption("ℹ️ O bloco **Bônus (Opcional)** aparece listado para acompanhamento individual, mas **não entra no cálculo de % do Edital nem na carga horária meta** da SEFAZ-BA.")
else:
    st.dataframe(
        df_bloco[["bloco", "subtopicos", "teoria", "horas_fmt", "progresso_medio", "questoes_banco", "acerto_bloco"]].rename(
            columns={
                "bloco": "Bloco",
                "subtopicos": "Subtópicos",
                "teoria": "Teoria Concluída",
                "horas_fmt": "Horas Vídeos",
                "progresso_medio": "Progresso (%)",
                "questoes_banco": "Questões no Banco",
                "acerto_bloco": "Acerto (%)",
            }
        ),
        width="stretch",
        hide_index=True,
        column_config={
            "Progresso (%)": st.column_config.ProgressColumn("Progresso (%)", format="%.1f%%", min_value=0, max_value=100),
            "Acerto (%)": st.column_config.NumberColumn("Acerto (%)", format="%.1f%%"),
        },
    )

# ===================== CENTRAL DE REVISÕES ESPAÇADAS (24H / 7D / 30D) =====================
st.divider()
st.subheader(f"⏰ Central de Revisões Espaçadas — {active_user['nome']} ({cinfo['nome']})")

hoje_str = date.today().isoformat()
prox_7_str = (date.today() + timedelta(days=7)).isoformat()
with get_conn() as conn:
    df_revisoes = pd.read_sql_query(
        """
        SELECT subtopico_id, disciplina_id, codigo, titulo,
               teoria_ok, rev_24h_ok, rev_7d_ok, rev_30d_ok, questoes_ok,
               data_teoria, proxima_revisao
        FROM progresso_subtopicos
        WHERE user_id = ?
          AND concurso_id = ?
          AND proxima_revisao IS NOT NULL
          AND proxima_revisao != 'CONCLUIDO'
          AND proxima_revisao <= ?
        ORDER BY proxima_revisao ASC
        """,
        conn,
        params=(user_id, concurso_id, prox_7_str),
    )

    df_provas = pd.read_sql_query(
        "SELECT orgao, ano, banca, cargo, formato, total_questoes FROM provas WHERE concurso_id = ? ORDER BY ano DESC, orgao",
        conn,
        params=(concurso_id,),
    )
    total_videos_concurso = conn.execute(
        "SELECT COUNT(*) FROM trilha_aulas WHERE concurso_id = ? AND formato = 'video' AND ativa = 1",
        (concurso_id,),
    ).fetchone()[0]
    total_pdfs_concurso = conn.execute(
        "SELECT COUNT(*) FROM trilha_aulas WHERE concurso_id = ? AND formato = 'pdf' AND ativa = 1",
        (concurso_id,),
    ).fetchone()[0]

if df_revisoes.empty:
    st.info(
        f"Nenhuma revisão agendada para os próximos 7 dias em **{cinfo['nome']}**. "
        "Marque o checkbox **Teoria** em qualquer tópico manual na página **Edital Verticalizado** para ativar automaticamente o ciclo de revisões 24h → 7d → 30d!"
    )
else:
    for _, row in df_revisoes.head(12).iterrows():
        disc_nome = disc_map.get(row["disciplina_id"], {}).get("nome", row["disciplina_id"])
        etapa = "24h" if not row["rev_24h_ok"] else ("7d" if not row["rev_7d_ok"] else "30d")
        status_icon = "🔴 ATRASADA/HOJE" if row["proxima_revisao"] <= hoje_str else f"🟡 {row['proxima_revisao']}"

        rc1, rc2, rc3 = st.columns([4.5, 1.5, 1.3])
        rc1.markdown(f"**[{row['codigo']}] {row['titulo']}** — *{disc_nome}*")
        rc2.markdown(f"`Rev. {etapa}` • {status_icon}")
        if rc3.button(f"✓ Concluir {etapa}", key=f"rev_quick_{user_id}_{row['subtopico_id']}", width="stretch"):
            update_subtopico_progresso(
                user_id=user_id,
                subtopico_id=row["subtopico_id"],
                teoria_ok=int(row["teoria_ok"]),
                rev_24h_ok=1 if etapa == "24h" else int(row["rev_24h_ok"]),
                rev_7d_ok=1 if etapa == "7d" else int(row["rev_7d_ok"]),
                rev_30d_ok=1 if etapa == "30d" else int(row["rev_30d_ok"]),
                questoes_ok=int(row["questoes_ok"]),
            )
            st.rerun()

# ===================== RESUMO DO ACERVO COMPARTILHADO =====================
st.divider()
st.subheader(f"🗂️ Acervo Indexado — {cinfo['nome']}")
ac1, ac2, ac3 = st.columns(3)
if is_sefaz:
    ac1.info(f"🎬 **{total_videos_concurso} Videoaulas Ativas** mapeadas ({format_hours_short(stats['horas_totais_seg'])} na meta principal)")
    ac2.info(f"📄 **{total_pdfs_concurso} Aulas em PDF** registradas + cadastro livre por tópico na Trilha")
    ac3.info(f"⚖️ **{len(disciplinas)} Disciplinas** (4 blocos principais + Bônus) • Guia Rápido Fiscal & 79 questões compartilhadas de Português")
else:
    ac1.info(f"📄 **{len(df_provas)} Provas Oficiais** extraídas via `PyMuPDF` ({stats['total_questoes_banco']} questões com gabarito definitivo)")
    ac2.info(f"🎬 **{total_videos_concurso} Videoaulas Gratuitas** ({format_hours_short(stats['horas_totais_seg'])}) + {total_pdfs_concurso} Apostilas PDF")
    ac3.info(f"📘 **{len(disciplinas)} Módulos Teóricos** com LaTeX + Guia de Normas (NR-13/ASME/API/AWS)")

if not df_provas.empty:
    st.dataframe(
        df_provas.rename(
            columns={
                "orgao": "Órgão",
                "ano": "Ano",
                "banca": "Banca",
                "cargo": "Cargo / Prova",
                "formato": "Formato",
                "total_questoes": "Questões Extraídas",
            }
        ),
        width="stretch",
        hide_index=True,
    )
