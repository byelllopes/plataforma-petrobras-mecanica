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

from app.db import get_conn, load_edital, get_all_disciplinas, update_subtopico_progresso
from app.utils.ui_theme import inject_theme, render_sidebar, get_quick_stats

st.set_page_config(
    page_title="Petrobras Mecânica • Dashboard",
    page_icon="⚙️",
    layout="wide",
    initial_sidebar_state="expanded",
)

inject_theme()
active_user = render_sidebar()
user_id = active_user["id"]

edital = load_edital()
disciplinas = get_all_disciplinas(edital)
disc_map = {d["id"]: d for d in disciplinas}
stats = get_quick_stats(user_id)

# Mapeamento exclusivo de rótulos curtos/quebrados com <br> para os 8 eixos do Radar
RADAR_LABELS = {
    "termodinamica": "Termodinâmica",
    "mecanica_fluidos": "Mecânica dos<br>Fluidos",
    "resistencia_materiais": "Resistência<br>dos Materiais",
    "metalurgia_materiais": "Metalurgia &<br>Materiais",
    "maquinas_fluxo": "Máquinas<br>de Fluxo",
    "vibracoes_mecanicas": "Vibrações<br>Mecânicas",
    "transmissao_calor": "Transmissão<br>de Calor",
    "soldagem": "Soldagem",
}
RADAR_ORDER = list(RADAR_LABELS.keys())

# ===================== HERO BANNER =====================
st.markdown(
    f"""
    <div class="hero-banner">
        <div class="hero-badge">PLATAFORMA DE PREPARAÇÃO • CONCURSO PETROBRAS & TRANSPETRO • PERFIL: {active_user['nome'].upper()}</div>
        <h1>⚙️ Engenheiro(a) de Equipamentos Júnior — Mecânica</h1>
        <p>Painel Executivo de Progresso Individual no Edital Verticalizado (Ênfase 14), Revisões Espaçadas (24h / 7d / 30d), Caderno de Erros Automático, Sala de Aula com LaTeX + Apostilas PDF e Banco de Questões Oficiais Cebraspe & Cesgranrio.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

# ===================== ONBOARDING DIA 1 (QUANDO O PAINEL ESTÁ ZERADO) =====================
is_zero_state = (stats["total_respostas"] == 0 and stats["pct_geral"] == 0.0)
if is_zero_state:
    st.markdown(
        f"""
        <div class="onboarding-card">
            <h4>🚀 Primeiros Passos (Dia 1) — Bem-vindo(a), {active_user['nome']}!</h4>
            <p>
                Seu painel começa zerado por design: cada perfil acompanha o próprio avanço de forma independente.<br/>
                Escolha uma <b>disciplina âncora</b> abaixo e dê o primeiro passo — seus KPIs, gráficos, radar e revisões serão atualizados automaticamente.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )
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
        key=f"ancora_dia1_{user_id}",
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
            <b>1. Crie seu perfil (e IA opcional)</b><br/>
            Selecione ou crie seu perfil na barra lateral (PIN opcional). O <b>modo técnico offline funciona sem chave</b>; se quiser IA sob demanda, cole sua própria <code>GEMINI_API_KEY</code> — ela fica ativa apenas nesta sessão do navegador.
        </div>
        """,
        unsafe_allow_html=True,
    )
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
c1, c2, c3, c4, c5, c6 = st.columns(6)
c1.metric(
    "Progresso Geral",
    f"{stats['pct_geral']}%",
    help=f"Média ponderada de Teoria + Rev. 24h/7d/30d + Questões em todos os {stats['total_subtopicos']} subtópicos.",
)
c2.metric("Teoria Estudada", f"{stats['teoria_ok']}/{stats['total_subtopicos']}", f"{stats['pct_teoria']}%")
c3.metric("Revisões Hoje", stats["rev_vencidas"], delta_color="inverse")
c4.metric("Caderno de Erros", stats["erros_pendentes"], "pendentes", delta_color="inverse")
c5.metric("Resolvidas", stats["total_respostas"], f"de {stats['total_questoes_banco']}")
c6.metric("Taxa de Acerto", f"{stats['taxa_acerto']}%", f"{stats['total_acertos']} acertos")

st.markdown("")

# ===================== DADOS AGREGADOS POR DISCIPLINA (DO USUÁRIO ATIVO) =====================
with get_conn() as conn:
    df_prog = pd.read_sql_query(
        """
        SELECT disciplina_id, bloco,
               COUNT(*) AS total_sub,
               SUM(teoria_ok) AS teoria_ok,
               SUM(rev_24h_ok) AS rev24_ok,
               SUM(rev_7d_ok) AS rev7_ok,
               SUM(rev_30d_ok) AS rev30_ok,
               SUM(questoes_ok) AS questoes_ok
        FROM progresso_subtopicos
        WHERE user_id = ?
        GROUP BY disciplina_id, bloco
        """,
        conn,
        params=(user_id,),
    )

    df_perf = pd.read_sql_query(
        """
        SELECT q.disciplina_id,
               COUNT(r.id) AS respondidas,
               SUM(r.acertou) AS acertos
        FROM respostas_usuario r
        JOIN questoes q ON q.id = r.questao_id
        WHERE r.user_id = ?
        GROUP BY q.disciplina_id
        """,
        conn,
        params=(user_id,),
    )

    df_qcount = pd.read_sql_query(
        "SELECT disciplina_id, COUNT(*) AS qtd_banco FROM questoes GROUP BY disciplina_id",
        conn,
    )

    df_provas = pd.read_sql_query(
        "SELECT orgao, ano, banca, cargo, formato, total_questoes FROM provas ORDER BY ano DESC, orgao",
        conn,
    )

    hoje_str = date.today().isoformat()
    prox_7_str = (date.today() + timedelta(days=7)).isoformat()
    df_revisoes = pd.read_sql_query(
        """
        SELECT subtopico_id, disciplina_id, codigo, titulo,
               teoria_ok, rev_24h_ok, rev_7d_ok, rev_30d_ok, questoes_ok,
               data_teoria, proxima_revisao
        FROM progresso_subtopicos
        WHERE user_id = ?
          AND proxima_revisao IS NOT NULL
          AND proxima_revisao != 'CONCLUIDO'
          AND proxima_revisao <= ?
        ORDER BY proxima_revisao ASC
        """,
        conn,
        params=(user_id, prox_7_str),
    )

    total_videos = conn.execute("SELECT COUNT(*) FROM videoaulas").fetchone()[0]

# Enriquecer DataFrame por disciplina
df_prog["nome"] = df_prog["disciplina_id"].map(lambda x: disc_map.get(x, {}).get("nome", x))
df_prog["nome_curto"] = df_prog["nome"].apply(lambda s: s.split("(")[0].strip()[:34])
df_prog["peso"] = df_prog["disciplina_id"].map(lambda x: disc_map.get(x, {}).get("peso_estrategico", "Médio"))
df_prog["progresso_pct"] = (
    100.0
    * (df_prog["teoria_ok"] + df_prog["rev24_ok"] + df_prog["rev7_ok"] + df_prog["rev30_ok"] + df_prog["questoes_ok"])
    / (df_prog["total_sub"] * 5.0)
).round(1)

df_prog = df_prog.merge(df_perf, on="disciplina_id", how="left").merge(df_qcount, on="disciplina_id", how="left")
df_prog["respondidas"] = df_prog["respondidas"].fillna(0).astype(int)
df_prog["acertos"] = df_prog["acertos"].fillna(0).astype(int)
df_prog["qtd_banco"] = df_prog["qtd_banco"].fillna(0).astype(int)
df_prog["taxa_acerto"] = df_prog.apply(
    lambda r: round(100.0 * r["acertos"] / r["respondidas"], 1) if r["respondidas"] > 0 else 0.0, axis=1
)

# ===================== GRÁFICOS PRINCIPAIS =====================
col_left, col_right = st.columns([1.25, 1.05])

with col_left:
    st.subheader("📊 Progresso por Disciplina do Edital")
    df_plot = df_prog.sort_values(["bloco", "progresso_pct"], ascending=[True, True])
    fig_bar = px.bar(
        df_plot,
        x="progresso_pct",
        y="nome_curto",
        color="bloco",
        orientation="h",
        text="progresso_pct",
        hover_data=["nome", "peso", "teoria_ok", "total_sub", "qtd_banco", "taxa_acerto"],
        labels={"progresso_pct": "Progresso (%)", "nome_curto": "", "bloco": "Bloco"},
        color_discrete_sequence=["#008542", "#0EA5E9", "#F59E0B", "#6366F1", "#14B8A6"],
    )
    fig_bar.update_traces(texttemplate="%{text:.0f}%", textposition="outside")
    fig_bar.update_layout(
        xaxis=dict(range=[0, 114]),
        height=560,
        margin=dict(l=10, r=25, t=20, b=15),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
        plot_bgcolor="white",
    )
    st.plotly_chart(fig_bar, width="stretch")

with col_right:
    st.subheader("🎯 Radar Técnico dos Pilares da Mecânica")

    # Radar dos 8 pilares com rótulos quebrados (<br>), margens amplas e eixo radial limpo
    prog_by_id = df_prog.set_index("disciplina_id")
    radar_thetas = [RADAR_LABELS[did] for did in RADAR_ORDER if did in prog_by_id.index]
    radar_hover_names = [prog_by_id.loc[did, "nome"] for did in RADAR_ORDER if did in prog_by_id.index]
    radar_prog_vals = [float(prog_by_id.loc[did, "progresso_pct"]) for did in RADAR_ORDER if did in prog_by_id.index]
    radar_acc_vals = [float(prog_by_id.loc[did, "taxa_acerto"]) for did in RADAR_ORDER if did in prog_by_id.index]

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
                line=dict(color="#008542", width=2.5),
                fillcolor="rgba(0, 133, 66, 0.22)",
                marker=dict(size=6),
            )
        )
        fig_radar.add_trace(
            go.Scatterpolar(
                r=radar_acc_vals + [radar_acc_vals[0]],
                theta=radar_thetas + [radar_thetas[0]],
                customdata=radar_hover_names + [radar_hover_names[0]],
                hovertemplate="<b>%{customdata}</b><br>% Acerto em Questões: %{r:.1f}%<extra></extra>",
                fill="toself",
                name="% Acerto em Questões",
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
    df_prog.groupby("bloco", as_index=False)
    .agg(
        subtopicos=("total_sub", "sum"),
        teoria=("teoria_ok", "sum"),
        pontos=("progresso_pct", "mean"),
        questoes_banco=("qtd_banco", "sum"),
        respondidas=("respondidas", "sum"),
        acertos=("acertos", "sum"),
    )
)
df_bloco["progresso_medio"] = df_bloco["pontos"].fillna(0.0).round(1)
df_bloco["acerto_bloco"] = df_bloco.apply(
    lambda r: round(100.0 * r["acertos"] / r["respondidas"], 1) if r["respondidas"] > 0 else 0.0, axis=1
)

st.dataframe(
    df_bloco[["bloco", "subtopicos", "teoria", "progresso_medio", "questoes_banco", "acerto_bloco"]].rename(
        columns={
            "bloco": "Bloco",
            "subtopicos": "Subtópicos",
            "teoria": "Teoria Concluída",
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
st.subheader(f"⏰ Central de Revisões Espaçadas — {active_user['nome']} (24h / 7d / 30d)")

if df_revisoes.empty:
    st.info(
        "Nenhuma revisão agendada para os próximos 7 dias neste perfil. "
        "Marque o checkbox **Teoria** em qualquer tópico na página **Edital Verticalizado** para ativar automaticamente o ciclo de revisões 24h → 7d → 30d!"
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
st.subheader("🗂️ Acervo Oficial Compartilhado na Plataforma")
ac1, ac2, ac3 = st.columns(3)
ac1.info(f"📄 **{len(df_provas)} Provas Oficiais** extraídas via `PyMuPDF` ({stats['total_questoes_banco']} questões com gabarito definitivo)")
ac2.info(f"🎬 **{total_videos} Videoaulas Gratuitas** curadas no YouTube via `yt-dlp` (3 por disciplina)")
ac3.info(f"📘 **{len(disciplinas)} Módulos Teóricos** com LaTeX + Guia de Normas (NR-13/ASME/API/AWS) + Apostila PDF")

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
