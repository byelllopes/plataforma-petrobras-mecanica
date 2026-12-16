import os
import sys
import streamlit as st

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from app.db import (
    get_conn,
    load_edital,
    get_all_disciplinas,
    get_anotacao_disciplina,
    save_anotacao_disciplina,
)
from app.utils.ui_theme import inject_theme, render_sidebar
from app.utils.pdf_generator import load_teoria, gerar_apostila_pdf

st.set_page_config(
    page_title="Sala de Aula por Tópico • Petrobras Mecânica",
    page_icon="🎓",
    layout="wide",
)

inject_theme()
active_user = render_sidebar()
user_id = active_user["id"]

edital = load_edital()
disciplinas = get_all_disciplinas(edital)
disc_map = {d["id"]: d for d in disciplinas}

st.markdown(
    f"""
    <div class="hero-banner">
        <div class="hero-badge">SALA DE AULA INTERATIVA • TEORIA LATEX + VIDEOAULAS + APOSTILA PDF • PERFIL: {active_user['nome'].upper()}</div>
        <h1>🎓 Sala de Aula por Tópico de Engenharia Mecânica</h1>
        <p>Estude resumos teóricos rigorosos com equações em LaTeX, assista às 3 melhores videoaulas gratuitas curadas do YouTube e compile sua Apostila PDF sob demanda com suas anotações pessoais.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

# ===================== SELETOR DE DISCIPLINA =====================
col_sel1, col_sel2, col_pdf = st.columns([1.4, 2.2, 1.4])

blocos = ["Todos os Blocos"] + list(dict.fromkeys(d["bloco"] for d in disciplinas))
bloco_filtro = col_sel1.selectbox("Bloco do Edital", blocos)

disc_opcoes = [d for d in disciplinas if bloco_filtro == "Todos os Blocos" or d["bloco"] == bloco_filtro]
ids_opcoes = [d["id"] for d in disc_opcoes]

default_did = st.session_state.get("sala_disciplina_id", "termodinamica")
default_idx = ids_opcoes.index(default_did) if default_did in ids_opcoes else 0

selected_id = col_sel2.selectbox(
    "Selecione a Disciplina",
    options=ids_opcoes,
    index=default_idx,
    format_func=lambda x: f"{disc_map[x]['nome']} ({disc_map[x]['bloco']})",
)
st.session_state["sala_disciplina_id"] = selected_id
disc_atual = disc_map[selected_id]

# Carregar dados da disciplina (teoria e vídeos compartilhados; progresso e anotações individuais)
teoria = load_teoria(selected_id) or {}
notas_salvas = get_anotacao_disciplina(user_id, selected_id)

with get_conn() as conn:
    vids = [
        dict(r)
        for r in conn.execute(
            "SELECT titulo, canal, duracao_seg, url, tipo FROM videoaulas WHERE disciplina_id = ? ORDER BY ordem",
            (selected_id,),
        ).fetchall()
    ]
    qtd_questoes = conn.execute(
        "SELECT COUNT(*) FROM questoes WHERE disciplina_id = ?", (selected_id,)
    ).fetchone()[0]
    prog = conn.execute(
        """
        SELECT COUNT(*) AS tot, SUM(teoria_ok) AS t_ok,
               SUM(teoria_ok + rev_24h_ok + rev_7d_ok + rev_30d_ok + questoes_ok) AS pts
        FROM progresso_subtopicos WHERE user_id = ? AND disciplina_id = ?
        """,
        (user_id, selected_id),
    ).fetchone()

if not vids:
    vids = disc_atual.get("videoaulas", [])

pct_disc = round(100.0 * (prog["pts"] or 0) / max(1, (prog["tot"] or 1) * 5), 1)

# ===================== BOTÃO GERAR APOSTILA PDF (FPDF2) =====================
pdf_key = f"pdf_bytes_{user_id}_{selected_id}"
path_key = f"pdf_path_{user_id}_{selected_id}"

with col_pdf:
    st.markdown("<div style='height:26px'></div>", unsafe_allow_html=True)
    if st.button("📄 Gerar Apostila PDF", type="primary", width="stretch"):
        with st.spinner("Compilando teoria, equações LaTeX (220 DPI) e exemplos em PDF..."):
            pdf_bytes, saved_path = gerar_apostila_pdf(
                disc_atual,
                videoaulas=vids,
                notas_pessoais=notas_salvas,
                nome_usuario=active_user["nome"],
            )
            st.session_state[pdf_key] = pdf_bytes
            st.session_state[path_key] = saved_path
        st.toast("Apostila PDF compilada com sucesso!", icon="📘")

if pdf_key in st.session_state:
    dl1, dl2 = st.columns([2, 3])
    dl1.download_button(
        label=f"⬇️ Baixar Apostila_{selected_id}.pdf",
        data=st.session_state[pdf_key],
        file_name=f"Apostila_Petrobras_{selected_id}.pdf",
        mime="application/pdf",
        width="stretch",
    )
    dl2.caption(f"📁 Cópia salva em: `{st.session_state[path_key]}`")

mc1, mc2, mc3, mc4 = st.columns(4)
mc1.metric("Progresso no Tópico", f"{pct_disc}%")
mc2.metric("Peso Estratégico", disc_atual.get("peso_estrategico", "Alto"))
mc3.metric("Videoaulas Curadas", len(vids))
mc4.metric("Questões Reais no Banco", qtd_questoes)

st.markdown("")

# ===================== ABAS DA SALA DE AULA =====================
tab_teoria, tab_exemplos, tab_videos, tab_notas = st.tabs(
    [
        "📘 Teoria & Formulário LaTeX",
        "🧮 Exemplos Resolvidos Passo a Passo",
        f"🎬 Videoaulas Curadas ({len(vids)})",
        "📝 Caderno de Anotações & Subtópicos",
    ]
)

with tab_teoria:
    if teoria.get("visao_geral"):
        st.info(f"**Visão Estratégica para a Prova:** {teoria['visao_geral']}")

    for sec in teoria.get("secoes", []):
        st.markdown(f"### {sec['titulo']}")
        st.markdown(sec.get("conteudo", ""))

        for eq in sec.get("equacoes", []):
            st.markdown(
                f"<div class='eq-card'><div class='eq-title'>📐 {eq.get('nome', 'Equação')}</div></div>",
                unsafe_allow_html=True,
            )
            st.latex(eq["latex"])
            if eq.get("descricao"):
                st.caption(f"💡 {eq['descricao']}")

        st.markdown("---")

    pegadinhas = teoria.get("pegadinhas_banca", [])
    if pegadinhas:
        st.markdown("### ⚠️ Pegadinhas Clássicas das Bancas (Cebraspe vs Cesgranrio)")
        for peg in pegadinhas:
            st.markdown(f"<div class='trap-box'>⚠️ {peg}</div>", unsafe_allow_html=True)

with tab_exemplos:
    exemplos = teoria.get("exemplos_resolvidos", [])
    if not exemplos:
        st.info("Nenhum exemplo numérico cadastrado para este tópico ainda.")
    else:
        for idx, ex in enumerate(exemplos, 1):
            with st.container(border=True):
                st.markdown(f"#### 🧮 {ex.get('titulo', f'Exemplo {idx}')}")
                st.markdown(f"**Enunciado:** {ex.get('enunciado', '')}")
                st.markdown("**Resolução Passo a Passo:**")
                for passo in ex.get("passos", []):
                    st.markdown(f"- {passo}")
                if ex.get("equacao_chave"):
                    st.latex(ex["equacao_chave"])
                if ex.get("resposta_final"):
                    st.success(f"**Resposta Final:** {ex['resposta_final']}")

with tab_videos:
    st.markdown(
        f"As **3 melhores videoaulas gratuitas no YouTube** curadas automaticamente via `yt-dlp` para **{disc_atual['nome']}**:"
    )
    if not vids:
        st.warning("Nenhuma videoaula curada encontrada para esta disciplina.")
    else:
        for idx, v in enumerate(vids, 1):
            mins = int(v.get("duracao_seg") or 0) // 60
            with st.container(border=True):
                vc1, vc2 = st.columns([3.2, 1.2])
                vc1.markdown(f"#### {idx}. {v['titulo']}")
                vc1.caption(f"📺 Canal: **{v.get('canal', 'YouTube')}**  •  ⏱️ Duração aproximada: **{mins} min**")
                vc2.link_button("🔗 Abrir no YouTube", v["url"], width="stretch")

                with st.expander("▶️ Assistir aqui na Sala de Aula", expanded=(idx == 1)):
                    st.video(v["url"])

with tab_notas:
    nc1, nc2 = st.columns([1.3, 1.0])
    with nc1:
        st.markdown(f"### 📝 Anotações Pessoais ({active_user['nome']})")
        st.caption("Anotações individuais persistidas no SQLite e incluídas automaticamente na sua **Apostila PDF**!")
        novo_texto = st.text_area(
            "Resumo pessoal, fórmulas de memorização rápida ou erros recorrentes:",
            value=notas_salvas,
            height=280,
            key=f"notas_area_{user_id}_{selected_id}",
        )
        if st.button("💾 Salvar Anotações", type="primary", key=f"save_notas_{user_id}_{selected_id}"):
            save_anotacao_disciplina(user_id, selected_id, novo_texto)
            st.toast("Anotações salvas no seu perfil!", icon="✅")
            st.rerun()

    with nc2:
        st.markdown("### 📌 Subtópicos Oficiais do Edital")
        for sub in disc_atual.get("subtopicos", []):
            st.markdown(f"- **`{sub['codigo']}`** — {sub['titulo']}")

        st.markdown("")
        if st.button(f"🎯 Ir para as {qtd_questoes} Questões de {disc_atual['nome'][:28]}", width="stretch"):
            st.session_state["filtro_disciplina_questoes"] = selected_id
            st.switch_page("pages/3_Banco_de_Questoes.py")
