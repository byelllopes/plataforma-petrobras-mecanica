import os
import sys
import pandas as pd
import streamlit as st

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

import importlib
if "app.db" in sys.modules and not hasattr(sys.modules["app.db"], "get_aulas_for_concurso"):
    importlib.reload(sys.modules["app.db"])
if "app.utils.ui_theme" in sys.modules and not hasattr(sys.modules["app.utils.ui_theme"], "get_active_concurso_id"):
    importlib.reload(sys.modules["app.utils.ui_theme"])

from app.db import (
    TAG_TIPO_LABELS,
    get_conn,
    get_concurso_info,
    load_edital,
    get_all_disciplinas,
    get_anotacao_disciplina,
    save_anotacao_disciplina,
    get_aulas_for_concurso,
    format_duration_hms,
    format_hours_short,
)
from app.utils.ui_theme import (
    inject_theme,
    render_sidebar,
    get_active_concurso_id,
    get_quick_stats,
)
from app.utils.pdf_generator import load_teoria, gerar_apostila_pdf

st.set_page_config(
    page_title="Sala de Aula por Tópico",
    page_icon="🎓",
    layout="wide",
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

if not disciplinas:
    st.warning("Nenhuma disciplina carregada para este concurso. Execute `python scripts/importar_trilha.py`.")
    st.stop()

if is_sefaz:
    st.markdown(
        f"""
        <div class="hero-banner sefaz">
            <div class="hero-badge">SALA DE AULA • SEFAZ-BA • PERFIL: {active_user['nome'].upper()}</div>
            <h1>🎓 Sala de Aula & Caderno por Disciplina — SEFAZ-BA</h1>
            <p>Consulte a ementa verticalizada de cada tópico, navegue pelo índice completo de aulas (com professores, durações e tags) e salve suas anotações individuais por disciplina.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
else:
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
bloco_filtro = col_sel1.selectbox("Bloco do Edital", blocos, key=f"sala_bloco_{concurso_id}")

disc_opcoes = [d for d in disciplinas if bloco_filtro == "Todos os Blocos" or d["bloco"] == bloco_filtro]
ids_opcoes = [d["id"] for d in disc_opcoes]

default_did = st.session_state.get("sala_disciplina_id", ids_opcoes[0])
default_idx = ids_opcoes.index(default_did) if default_did in ids_opcoes else 0

selected_id = col_sel2.selectbox(
    "Selecione a Disciplina",
    options=ids_opcoes,
    index=default_idx,
    format_func=lambda x: f"{disc_map[x]['nome']} ({disc_map[x]['bloco']})",
    key=f"sala_disc_sel_{concurso_id}",
)
st.session_state["sala_disciplina_id"] = selected_id
disc_atual = disc_map[selected_id]
notas_salvas = get_anotacao_disciplina(user_id, selected_id)
disc_summary = next((x for x in stats["disciplinas"] if x["disciplina_id"] == selected_id), {})

# =====================================================================
# MODO SEFAZ-BA
# =====================================================================
if is_sefaz:
    with col_pdf:
        st.markdown("<div style='height:26px'></div>", unsafe_allow_html=True)
        if st.button("📋 Abrir na Trilha de Aulas", type="primary", width="stretch"):
            st.session_state["trilha_disc_pref"] = selected_id
            st.switch_page("pages/1_Edital_Verticalizado.py")

    mc1, mc2, mc3, mc4 = st.columns(4)
    mc1.metric("Progresso na Disciplina", f"{disc_summary.get('progresso_pct', 0.0)}%")
    mc2.metric(
        "Horas Estudadas",
        format_hours_short(disc_summary.get("horas_estudadas_seg", 0)),
        f"de {format_hours_short(disc_summary.get('horas_totais_seg', 0))}",
    )
    mc3.metric(
        "Aulas Concluídas",
        f"{disc_summary.get('aulas_concluidas', 0)}/{disc_summary.get('aulas_totais', 0)}",
    )
    mc4.metric("Tópicos na Ementa", len(disc_atual.get("subtopicos", [])))

    aulas_disc = [
        a for a in get_aulas_for_concurso(user_id, concurso_id, include_inactive=False)
        if a["disciplina_id"] == selected_id
    ]

    tab_ementa, tab_indice, tab_notas = st.tabs(
        [
            f"📌 Ementa por Tópico ({len(disc_atual.get('subtopicos', []))})",
            f"🎬 Índice de Aulas ({len(aulas_disc)})",
            "📝 Caderno de Anotações Pessoais",
        ]
    )

    with tab_ementa:
        for sub in disc_atual.get("subtopicos", []):
            t_num = sub.get("topico_numero", 1)
            with st.container(border=True):
                st.markdown(f"#### Tópico {t_num} (`{sub['codigo']}`)")
                st.markdown(sub.get("ementa") or sub["titulo"])
                if sub.get("controle_manual"):
                    st.caption("📝 Controle manual — sem videoaulas ativas listadas ainda.")
                else:
                    st.caption(
                        f"🎬 {sub.get('total_aulas_ativas', 0)} aulas ativas • "
                        f"⏱️ {format_hours_short(sub.get('duracao_total_seg', 0))}"
                    )

    with tab_indice:
        if not aulas_disc:
            st.info(
                "Esta disciplina está em **controle manual** (sem aulas cadastradas no índice ainda). "
                "Você pode marcar o progresso manualmente ou cadastrar PDFs na página **Edital Verticalizado**."
            )
        else:
            df_idx = pd.DataFrame(
                [
                    {
                        "Feita": "✅" if a["concluida"] else "⬜",
                        "Tópico": f"T{int(a['topico_numero']):02d}",
                        "#": int(a["aula_numero"]),
                        "Formato": "Vídeo" if a["formato"] == "video" else "PDF",
                        "Título": a["titulo"],
                        "Duração": format_duration_hms(a["duracao_seg"]),
                        "Professor": a["professor"] or "—",
                        "Tipo": TAG_TIPO_LABELS.get(a["tag_tipo"], a["tag_tipo"]),
                        "Nota": a["anotacao"] or "",
                    }
                    for a in aulas_disc
                ]
            )
            st.dataframe(df_idx, width="stretch", hide_index=True)

    with tab_notas:
        st.markdown(f"### 📝 Anotações Pessoais — {disc_atual['nome']} ({active_user['nome']})")
        st.caption("Persistidas no seu perfil individual no SQLite.")
        novo_texto = st.text_area(
            "Resumo pessoal, jurisprudência, artigos-chave e fórmulas:",
            value=notas_salvas,
            height=300,
            key=f"notas_area_sf_{user_id}_{selected_id}",
        )
        nb1, nb2 = st.columns([1.4, 2.0])
        if nb1.button("💾 Salvar Anotações", type="primary", key=f"save_notas_sf_{user_id}_{selected_id}", width="stretch"):
            save_anotacao_disciplina(user_id, selected_id, novo_texto, concurso_id=concurso_id)
            st.toast("Anotações salvas no seu perfil!", icon="✅")
            st.rerun()
        if nb2.button("⚖️ Abrir Guia Rápido Fiscal & Fórmulas", width="stretch"):
            st.switch_page("pages/4_Guia_Normas_e_Formulas.py")

# =====================================================================
# MODO PETROBRAS (100% PRESERVADO)
# =====================================================================
else:
    teoria = load_teoria(selected_id) or {}

    with get_conn() as conn:
        vids = [
            dict(r)
            for r in conn.execute(
                "SELECT titulo, canal, duracao_seg, url, tipo FROM videoaulas WHERE disciplina_id = ? ORDER BY ordem",
                (selected_id,),
            ).fetchall()
        ]
        qtd_questoes = conn.execute(
            "SELECT COUNT(*) FROM questoes WHERE concurso_id = ? AND disciplina_id = ?",
            (concurso_id, selected_id),
        ).fetchone()[0]
        prog = conn.execute(
            """
            SELECT COUNT(*) AS tot, SUM(teoria_ok) AS t_ok,
                   SUM(teoria_ok + rev_24h_ok + rev_7d_ok + rev_30d_ok + questoes_ok) AS pts
            FROM progresso_subtopicos WHERE user_id = ? AND concurso_id = ? AND disciplina_id = ?
            """,
            (user_id, concurso_id, selected_id),
        ).fetchone()

    if not vids:
        vids = disc_atual.get("videoaulas", [])

    pct_disc = round(100.0 * (prog["pts"] or 0) / max(1, (prog["tot"] or 1) * 5), 1)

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
                save_anotacao_disciplina(user_id, selected_id, novo_texto, concurso_id=concurso_id)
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
