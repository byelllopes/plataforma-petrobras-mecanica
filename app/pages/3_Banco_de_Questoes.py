import os
import sys
import html
import json
import time
from datetime import datetime
import pandas as pd
import plotly.express as px
import streamlit as st

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

import importlib
if "app.db" in sys.modules and not hasattr(sys.modules["app.db"], "get_concurso_info"):
    importlib.reload(sys.modules["app.db"])
if "app.utils.ui_theme" in sys.modules and not hasattr(sys.modules["app.utils.ui_theme"], "get_active_concurso_id"):
    importlib.reload(sys.modules["app.utils.ui_theme"])

from app.db import (
    MOTIVOS_ERRO,
    TIPOS_REPORTE_EXTRACAO,
    get_conn,
    get_concurso_info,
    load_edital,
    get_all_disciplinas,
    save_resposta,
    save_explicacao_questao,
    update_caderno_erro,
    toggle_erro_resolvido,
    save_reporte_extracao,
    get_reportes_questao,
)
from app.utils.ui_theme import inject_theme, render_sidebar, get_active_concurso_id
from app.utils.explainer import (
    gerar_explicacao_offline,
    gerar_explicacao_gemini,
    resolve_gemini_api_key,
)

PORTUGUES_SHARED_IDS = ("portugues", "sefaz_lingua_portuguesa")

st.set_page_config(
    page_title="Banco de Questões, Erros & Simulados",
    page_icon="🎯",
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
disc_name_map = {d["id"]: d["nome"] for d in disciplinas}
if "portugues" not in disc_name_map:
    disc_name_map["portugues"] = "Língua Portuguesa (Compartilhada)"
if "sefaz_lingua_portuguesa" not in disc_name_map:
    disc_name_map["sefaz_lingua_portuguesa"] = "Língua Portuguesa (SEFAZ-BA)"

if is_sefaz:
    st.markdown(
        f"""
        <div class="hero-banner sefaz">
            <div class="hero-badge">BANCO DE QUESTÕES • SEFAZ-BA & ACERVO COMPARTILHADO • PERFIL: {active_user['nome'].upper()}</div>
            <h1>🎯 Banco de Questões, Caderno de Erros & Simulados — SEFAZ-BA</h1>
            <p>Questões filtradas para <b>SEFAZ-BA</b>, com opção para aproveitar o acervo compartilhado de <b>Língua Portuguesa</b> (Cebraspe e Cesgranrio), correção imediata, explicação passo a passo (Offline ou Gemini IA) e Caderno de Erros individual.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
else:
    st.markdown(
        f"""
        <div class="hero-banner">
            <div class="hero-badge">BANCO OFICIAL PYMUPDF • CEBRASPE & CESGRANRIO • PERFIL: {active_user['nome'].upper()}</div>
            <h1>🎯 Banco de Questões, Caderno de Erros & Simulados</h1>
            <p>Filtre por disciplina, banca, órgão e ano. Toda questão errada entra automaticamente no seu <b>Caderno de Erros</b> individual para você diagnosticar o motivo e refazer até acertar.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

# Checkbox opcional para compartilhar questões de Língua Portuguesa entre os dois concursos
incluir_port_comp = st.checkbox(
    "Incluir questões compartilhadas de Língua Portuguesa",
    value=is_sefaz,
    key=f"q_incluir_port_comp_{concurso_id}",
    help="Quando marcado, inclui as questões oficiais de Língua Portuguesa do acervo compartilhado nos dois concursos (sem misturar matérias específicas).",
)


def load_questions_df(uid: int, cid: str, include_shared_port: bool) -> pd.DataFrame:
    if include_shared_port:
        where_clause = "(q.concurso_id = ? OR q.disciplina_id IN ('portugues', 'sefaz_lingua_portuguesa'))"
        params = (cid,)
    else:
        where_clause = "q.concurso_id = ?"
        params = (cid,)

    with get_conn() as conn:
        df = pd.read_sql_query(
            f"""
            SELECT q.id, q.concurso_id, q.prova_id, q.numero, q.disciplina_id, q.bloco,
                   q.texto_base, q.enunciado, q.alternativas_json,
                   q.gabarito, q.anulada, q.imagens_json, q.pagina_pdf,
                   q.explicacao_tecnica, q.revisao_pendente, q.motivo_revisao,
                   p.orgao, p.ano, p.banca, p.cargo, p.formato
            FROM questoes q
            JOIN provas p ON p.id = q.prova_id
            WHERE {where_clause}
            ORDER BY p.ano DESC, p.banca, q.numero ASC
            """,
            conn,
            params=params,
        )
        last_resp = pd.read_sql_query(
            """
            SELECT r1.questao_id, r1.resposta_usuario, r1.acertou, r1.respondido_em
            FROM respostas_usuario r1
            INNER JOIN (
                SELECT questao_id, MAX(id) AS max_id
                FROM respostas_usuario
                WHERE user_id = ?
                GROUP BY questao_id
            ) r2 ON r1.id = r2.max_id
            """,
            conn,
            params=(uid,),
        )
    if not last_resp.empty and not df.empty:
        df = df.merge(last_resp, left_on="id", right_on="questao_id", how="left")
    else:
        df["resposta_usuario"] = None
        df["acertou"] = None
        df["respondido_em"] = None
    return df


def load_caderno_erros_df(uid: int, cid: str, include_shared_port: bool) -> pd.DataFrame:
    if include_shared_port:
        where_clause = "ce.user_id = ? AND (q.concurso_id = ? OR q.disciplina_id IN ('portugues', 'sefaz_lingua_portuguesa'))"
    else:
        where_clause = "ce.user_id = ? AND q.concurso_id = ?"

    with get_conn() as conn:
        df = pd.read_sql_query(
            f"""
            SELECT ce.questao_id AS id, ce.motivo_erro, ce.observacao, ce.vezes_errou,
                   ce.resolvido, ce.ultimo_erro_em, ce.resolvido_em,
                   q.concurso_id, q.prova_id, q.numero, q.disciplina_id, q.bloco,
                   q.texto_base, q.enunciado, q.alternativas_json,
                   q.gabarito, q.anulada, q.imagens_json, q.pagina_pdf,
                   q.explicacao_tecnica, q.revisao_pendente, q.motivo_revisao,
                   p.orgao, p.ano, p.banca, p.cargo, p.formato
            FROM caderno_erros ce
            JOIN questoes q ON q.id = ce.questao_id
            JOIN provas p ON p.id = q.prova_id
            WHERE {where_clause}
            ORDER BY ce.resolvido ASC, ce.ultimo_erro_em DESC
            """,
            conn,
            params=(uid, cid),
        )
    return df


def get_explicacao_by_id(questao_id: int) -> str:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT explicacao_tecnica FROM questoes WHERE id = ?", (questao_id,)
        ).fetchone()
        return (row["explicacao_tecnica"] or "").strip() if row else ""


def render_explicacao_block(qrow, disc_nome: str, alternativas: dict, imagens: list, key_prefix: str, active_uid: int):
    qid = int(qrow["id"])
    q_dict = {
        "id": qid,
        "numero": int(qrow["numero"]),
        "disciplina_id": qrow["disciplina_id"],
        "orgao": qrow["orgao"],
        "ano": int(qrow["ano"]),
        "banca": qrow["banca"],
        "formato": qrow["formato"],
        "texto_base": qrow["texto_base"],
        "enunciado": qrow["enunciado"],
        "alternativas": alternativas,
        "gabarito": qrow["gabarito"],
        "anulada": int(qrow["anulada"] or 0),
        "imagens": imagens,
    }
    # Buscar explicação estritamente pelo questao_id atual (nunca de outra questão)
    explicacao_atual = get_explicacao_by_id(qid)
    if explicacao_atual:
        st.success(f"🤖 **Resolução Detalhada Salva (Gemini IA) — Q{qrow['numero']} ({qrow['orgao']} {qrow['ano']})**")
        st.markdown(explicacao_atual)
    else:
        st.markdown(gerar_explicacao_offline(q_dict, disc_nome))

    resolved_key, key_origin = resolve_gemini_api_key()
    if resolved_key:
        origem_label = "sua chave desta sessão" if key_origin == "sessao" else "chave do ambiente"
        if st.button(f"✨ Gerar / Atualizar Resolução Completa via Gemini IA ({origem_label})", key=f"btn_ai_{key_prefix}_{qid}"):
            with st.spinner("Consultando Gemini para resolução algébrica detalhada..."):
                try:
                    ai_text = gerar_explicacao_gemini(q_dict, disc_nome)
                    save_explicacao_questao(qid, ai_text)
                    # Preservar estritamente a questão atual e manter a explicação aberta após o rerun
                    st.session_state["q_selected_id"] = qid
                    if key_prefix.startswith("treino_"):
                        st.session_state[f"show_exp_{active_uid}_{qid}"] = True
                    else:
                        st.session_state[f"show_eexp_{active_uid}_{qid}"] = True
                    st.toast("Resolução gerada e salva em cache no SQLite!", icon="✨")
                    st.rerun()
                except Exception as e:
                    st.error(f"Falha ao chamar Gemini API: {e}")
    else:
        st.caption("💡 Quer resolução gerada por IA? Cole sua chave gratuita no campo **Sua GEMINI_API_KEY (opcional)** na barra lateral.")


df_all = load_questions_df(user_id, concurso_id, incluir_port_comp)
df_erros_all = load_caderno_erros_df(user_id, concurso_id, incluir_port_comp)
n_erros_pend = int((df_erros_all["resolvido"] == 0).sum()) if not df_erros_all.empty else 0

tab_treino, tab_erros, tab_simulado, tab_hist = st.tabs(
    [
        "📝 Modo Treino (Correção Imediata)",
        f"📕 Caderno de Erros ({n_erros_pend})",
        "⏱️ Simulado Oficial Cronometrado",
        "📈 Histórico de Simulados",
    ]
)

# =====================================================================
# ABA 1: MODO TREINO (FILTROS + CORREÇÃO IMEDIATA + EXPLICAÇÃO PASSO A PASSO)
# =====================================================================
with tab_treino:
    pref_disc = st.session_state.pop("filtro_disciplina_questoes", None)
    disc_opts = ["TODAS"] + [d["id"] for d in disciplinas]
    if pref_disc and pref_disc in disc_opts:
        st.session_state["q_filter_disc"] = pref_disc

    # Sanitizar filtros salvos na sessão ao trocar de concurso ou alternar checkbox
    bancas_opts = ["Todas"] + sorted(df_all["banca"].dropna().unique().tolist())
    orgaos_opts = ["Todos"] + sorted(df_all["orgao"].dropna().unique().tolist())
    anos_opts = ["Todos"] + sorted(df_all["ano"].dropna().unique().tolist(), reverse=True)

    if st.session_state.get("q_filter_disc") not in disc_opts:
        st.session_state["q_filter_disc"] = "TODAS"
    if st.session_state.get("q_filter_banca") not in bancas_opts:
        st.session_state["q_filter_banca"] = "Todas"
    if st.session_state.get("q_filter_orgao") not in orgaos_opts:
        st.session_state["q_filter_orgao"] = "Todos"
    if st.session_state.get("q_filter_ano") not in anos_opts:
        st.session_state["q_filter_ano"] = "Todos"

    fc1, fc2, fc3, fc4, fc5 = st.columns([2.1, 1.1, 1.1, 0.9, 1.2])
    sel_disc = fc1.selectbox(
        "Disciplina",
        options=disc_opts,
        key="q_filter_disc",
        format_func=lambda x: "Todas as Disciplinas" if x == "TODAS" else f"{disc_name_map.get(x, x)}",
    )
    sel_banca = fc2.selectbox("Banca", bancas_opts, key="q_filter_banca")
    sel_orgao = fc3.selectbox("Órgão", orgaos_opts, key="q_filter_orgao")
    sel_ano = fc4.selectbox("Ano", anos_opts, key="q_filter_ano")
    sel_status = fc5.selectbox(
        "Status",
        ["Todas", "Não respondidas", "Somente erradas", "Somente acertadas"],
        key="q_filter_status",
    )

    s_row1, s_row2 = st.columns([2.6, 1.4])
    busca_q = s_row1.text_input(
        "🔎 Buscar palavra-chave no enunciado",
        placeholder="Ex: crase, regência, ICMS, CTN..." if is_sefaz else "Ex: Carnot, NPSH, Mohr, martensita, NR-13...",
        key="q_filter_busca",
    )
    sel_curadoria = s_row2.selectbox(
        "Qualidade / Curadoria",
        ["Todas as questões", "Somente validadas (sem pendência)", "Somente em revisão pendente"],
        key="q_filter_curadoria",
    )

    df_f = df_all.copy()
    if sel_disc != "TODAS":
        if sel_disc in PORTUGUES_SHARED_IDS and incluir_port_comp:
            df_f = df_f[df_f["disciplina_id"].isin(PORTUGUES_SHARED_IDS)]
        else:
            df_f = df_f[df_f["disciplina_id"] == sel_disc]
    if sel_banca != "Todas":
        df_f = df_f[df_f["banca"] == sel_banca]
    if sel_orgao != "Todos":
        df_f = df_f[df_f["orgao"] == sel_orgao]
    if sel_ano != "Todos":
        df_f = df_f[df_f["ano"] == sel_ano]
    if sel_status == "Não respondidas":
        df_f = df_f[df_f["resposta_usuario"].isna()]
    elif sel_status == "Somente erradas":
        df_f = df_f[df_f["acertou"] == 0]
    elif sel_status == "Somente acertadas":
        df_f = df_f[df_f["acertou"] == 1]
    if sel_curadoria == "Somente validadas (sem pendência)":
        df_f = df_f[df_f["revisao_pendente"].fillna(0) == 0]
    elif sel_curadoria == "Somente em revisão pendente":
        df_f = df_f[df_f["revisao_pendente"].fillna(0) == 1]
    if busca_q.strip():
        kw = busca_q.strip().lower()
        df_f = df_f[
            df_f["enunciado"].fillna("").str.lower().str.contains(kw, regex=False)
            | df_f["texto_base"].fillna("").str.lower().str.contains(kw, regex=False)
        ]

    total_f = len(df_f)
    st.markdown(f"**{total_f} questões encontradas** com os filtros aplicados.")

    if total_f == 0:
        if is_sefaz and not incluir_port_comp:
            st.info(
                "Ainda não há provas específicas da SEFAZ-BA cadastradas no banco local. "
                "Marque o checkbox **'Incluir questões compartilhadas de Língua Portuguesa'** acima para treinar imediatamente com as **79 questões oficiais de Português** (Cebraspe e Cesgranrio)!"
            )
        else:
            st.warning("Nenhuma questão corresponde a esses filtros. Amplie a seleção acima.")
    else:
        df_f = df_f.reset_index(drop=True)
        filtered_ids = df_f["id"].astype(int).tolist()

        # Sincronizar posição pelo questao_id selecionado (preserva exatamente a questão após qualquer rerun)
        sel_qid = st.session_state.get("q_selected_id")
        if sel_qid in filtered_ids:
            cur_idx = filtered_ids.index(sel_qid)
        else:
            cur_idx = int(st.session_state.get("q_idx", 0))
            if cur_idx < 0 or cur_idx >= total_f:
                cur_idx = 0
            st.session_state["q_selected_id"] = filtered_ids[cur_idx]
        st.session_state["q_idx"] = cur_idx

        # Manter o number_input sincronizado com cur_idx sem forçar volta para Q1
        if st.session_state.get("q_nav_input") != cur_idx + 1:
            st.session_state["q_nav_input"] = cur_idx + 1

        def _on_nav_input_change():
            new_pos = int(st.session_state.get("q_nav_input", 1)) - 1
            new_pos = max(0, min(total_f - 1, new_pos))
            st.session_state["q_idx"] = new_pos
            st.session_state["q_selected_id"] = filtered_ids[new_pos]

        nav1, nav2, nav3, nav4 = st.columns([1, 2.5, 1, 1.5])
        if nav1.button("⬅️ Anterior", width="stretch"):
            new_pos = max(0, cur_idx - 1)
            st.session_state["q_idx"] = new_pos
            st.session_state["q_selected_id"] = filtered_ids[new_pos]
            st.session_state["q_nav_input"] = new_pos + 1
            st.rerun()

        nav2.number_input(
            f"Ir para questão (1 a {total_f})",
            min_value=1,
            max_value=total_f,
            step=1,
            key="q_nav_input",
            on_change=_on_nav_input_change,
            label_visibility="collapsed",
        )

        if nav3.button("Próxima ➡️", width="stretch"):
            new_pos = min(total_f - 1, cur_idx + 1)
            st.session_state["q_idx"] = new_pos
            st.session_state["q_selected_id"] = filtered_ids[new_pos]
            st.session_state["q_nav_input"] = new_pos + 1
            st.rerun()

        nav4.markdown(
            f"<div style='text-align:right; padding-top:6px; font-weight:600; color:#475569;'>"
            f"Questão {cur_idx + 1} de {total_f}</div>",
            unsafe_allow_html=True,
        )

        qrow = df_f.iloc[cur_idx]
        qid = int(qrow["id"])
        st.session_state["q_selected_id"] = qid
        alternativas = json.loads(qrow["alternativas_json"] or "{}")
        imagens = list(dict.fromkeys(json.loads(qrow["imagens_json"] or "[]")))
        disc_nome = disc_name_map.get(qrow["disciplina_id"], qrow["disciplina_id"])
        banca_cls = "tag-cebraspe" if qrow["banca"] == "Cebraspe" else "tag-cesgranrio"
        anulada_pill = "<span class='tag-pill tag-anulada'>ANULADA</span>" if int(qrow["anulada"] or 0) else ""
        em_revisao = bool(int(qrow["revisao_pendente"] or 0))
        revisao_pill = "<span class='tag-pill tag-revisao'>⚠️ REVISÃO PENDENTE</span>" if em_revisao else ""

        with st.container(border=True):
            st.markdown(
                f"""
                <div class="q-header">
                    <span class="tag-pill {banca_cls}">{qrow['banca']}</span>
                    <span class="tag-pill tag-orgao">{qrow['orgao']} • {qrow['ano']}</span>
                    <span class="tag-pill tag-disc">{disc_nome}</span>
                    <span style="color:#475569; font-weight:600;">Q{qrow['numero']} • {qrow['bloco'] or ''}</span>
                    {anulada_pill}
                    {revisao_pill}
                </div>
                """,
                unsafe_allow_html=True,
            )

            if em_revisao:
                motivo_rev = (qrow["motivo_revisao"] or "Extração sinalizada na auditoria automática").strip()
                st.warning(
                    f"⚠️ **Questão em revisão técnica de extração (`revisao_pendente`):** {motivo_rev}. "
                    f"Caso note alguma diferença em relação à prova original (pág. {qrow['pagina_pdf']}), use o botão **Reportar erro** abaixo."
                )

            if qrow["texto_base"] and str(qrow["texto_base"]).strip():
                with st.expander("📄 Ver Texto-Base / Comando Associado", expanded=(len(str(qrow["texto_base"])) < 600)):
                    st.markdown(qrow["texto_base"])

            enunc_html = html.escape(str(qrow["enunciado"] or "").strip())
            st.markdown(f"<div class='enunciado-box'>{enunc_html}</div>", unsafe_allow_html=True)

            for rel_img in imagens[:2]:
                abs_img = os.path.join(BASE_DIR, *rel_img.replace("\\", "/").split("/"))
                if os.path.exists(abs_img):
                    st.image(abs_img, caption=f"Figura extraída da prova original (pág. {qrow['pagina_pdf']})", width=500)

            if qrow["formato"] == "certo_errado":
                opcoes = ["C", "E"]
                fmt_fn = lambda x: "C — CERTO" if x == "C" else "E — ERRADO"
            else:
                opcoes = sorted(alternativas.keys()) if alternativas else ["A", "B", "C", "D", "E"]
                fmt_fn = lambda x: f"({x}) {alternativas.get(x, '')}"

            escolha = st.radio(
                "Selecione sua resposta:",
                options=opcoes,
                format_func=fmt_fn,
                index=None,
                key=f"radio_q_{user_id}_{qid}",
            )

            act1, act2, act3, act4 = st.columns([1.3, 1.5, 1.3, 1.4])
            if act1.button("✅ Responder e Corrigir", key=f"btn_resp_{user_id}_{qid}", type="primary", width="stretch"):
                if escolha is None:
                    st.warning("Selecione uma alternativa antes de corrigir.")
                else:
                    gab = qrow["gabarito"]
                    anulada = int(qrow["anulada"] or 0)
                    acertou = 1 if (not anulada and escolha == gab) else 0
                    save_resposta(user_id=user_id, questao_id=qid, resposta_usuario=escolha, acertou=acertou, anulada=anulada)
                    st.session_state[f"feedback_{user_id}_{qid}"] = {
                        "escolha": escolha,
                        "gabarito": gab,
                        "acertou": acertou,
                        "anulada": bool(anulada),
                    }
                    if not anulada and not acertou:
                        st.toast("Questão adicionada automaticamente ao seu Caderno de Erros!", icon="📕")
                    st.rerun()

            if act2.button("💡 Explicação Passo a Passo", key=f"btn_exp_{user_id}_{qid}", width="stretch"):
                st.session_state[f"show_exp_{user_id}_{qid}"] = True

            if act3.button("📖 Revisar Teoria", key=f"btn_teo_{user_id}_{qid}", width="stretch"):
                target_disc = (
                    "sefaz_lingua_portuguesa"
                    if (is_sefaz and qrow["disciplina_id"] == "portugues")
                    else qrow["disciplina_id"]
                )
                st.session_state["sala_disciplina_id"] = target_disc
                st.switch_page("pages/2_Sala_de_Aula.py")

            with act4.popover("🚩 Reportar erro", width="stretch"):
                st.markdown("**Sinalizar erro de extração / gabarito**")
                st.caption(f"Vinculado ao perfil **{active_user['nome']}** e à questão **#{qid}** (Q{qrow['numero']}).")
                rep_tipo = st.selectbox(
                    "Tipo do problema",
                    options=TIPOS_REPORTE_EXTRACAO,
                    key=f"rep_tipo_{user_id}_{qid}",
                )
                rep_obs = st.text_area(
                    "Detalhes (opcional)",
                    placeholder="Ex: Figura cortada à direita, alternativa (D) faltando...",
                    height=75,
                    key=f"rep_obs_{user_id}_{qid}",
                )
                if st.button("Enviar Reporte", type="primary", key=f"btn_send_rep_{user_id}_{qid}", width="stretch"):
                    save_reporte_extracao(user_id, qid, rep_tipo, rep_obs)
                    st.toast("Erro reportado e questão marcada em revisão pendente!", icon="🚩")
                    st.rerun()

                reportes_prev = get_reportes_questao(qid)
                if reportes_prev:
                    st.divider()
                    st.caption(f"Reportes anteriores ({len(reportes_prev)}):")
                    for rp in reportes_prev[:3]:
                        st.caption(f"• **{rp['usuario_nome']}** ({str(rp['criado_em'])[:10]}): {rp['tipo_problema']}")

            fb = st.session_state.get(f"feedback_{user_id}_{qid}")
            if fb is None and pd.notna(qrow["resposta_usuario"]):
                fb = {
                    "escolha": qrow["resposta_usuario"],
                    "gabarito": qrow["gabarito"],
                    "acertou": int(qrow["acertou"] or 0),
                    "anulada": bool(qrow["anulada"]),
                }

            if fb:
                if fb["anulada"] or fb["gabarito"] == "X":
                    st.warning(f"⚠️ Questão **ANULADA** no gabarito oficial definitivo (sua marcação: `{fb['escolha']}`).")
                elif fb["acertou"]:
                    st.success(f"🎉 **Correto!** Você marcou **`{fb['escolha']}`** — Gabarito Oficial: **`{fb['gabarito']}`**.")
                else:
                    st.error(
                        f"❌ **Incorreto.** Você marcou **`{fb['escolha']}`**, mas o Gabarito Oficial é **`{fb['gabarito']}`**. "
                        "Esta questão foi registrada no seu **Caderno de Erros**."
                    )

            if st.session_state.get(f"show_exp_{user_id}_{qid}"):
                st.divider()
                render_explicacao_block(qrow, disc_nome, alternativas, imagens, f"treino_{user_id}", user_id)

# =====================================================================
# ABA 2: CADERNO DE ERROS AUTOMÁTICO (INDIVIDUAL POR USUÁRIO E CONCURSO)
# =====================================================================
with tab_erros:
    st.subheader(f"📕 Caderno de Erros Automático — {active_user['nome']} ({cinfo['nome']})")
    st.caption(
        "Todas as questões respondidas incorretamente no Modo Treino ou nos Simulados aparecem aqui automaticamente. "
        "Classifique o motivo do erro, registre sua lição aprendida e refaça cada questão até acertar!"
    )

    if df_erros_all.empty:
        st.success(
            "🎉 Seu Caderno de Erros está vazio para este concurso no momento! "
            "À medida que você responder questões e simulados, qualquer erro será catalogado automaticamente aqui para revisão cirúrgica."
        )
    else:
        n_total_err = len(df_erros_all)
        n_sup = int((df_erros_all["resolvido"] == 1).sum())
        motivos_ativos = df_erros_all[df_erros_all["motivo_erro"] != "Não classificado"]["motivo_erro"]
        top_motivo = motivos_ativos.value_counts().index[0] if not motivos_ativos.empty else "Classifique seus erros"

        ek1, ek2, ek3, ek4 = st.columns(4)
        ek1.metric("Erros Pendentes", n_erros_pend, delta_color="inverse")
        ek2.metric("Erros Superados ✅", n_sup)
        ek3.metric("Total Catalogado", n_total_err)
        ek4.metric("Motivo Mais Frequente", top_motivo)

        with st.expander("📊 Diagnóstico de Causas de Erro", expanded=(n_total_err >= 2)):
            g1, g2 = st.columns(2)
            df_m = df_erros_all["motivo_erro"].value_counts().reset_index()
            df_m.columns = ["Motivo", "Quantidade"]
            fig_m = px.bar(
                df_m, x="Quantidade", y="Motivo", orientation="h",
                color="Motivo", text="Quantidade",
                title="Distribuição por Motivo do Erro",
            )
            fig_m.update_layout(height=260, showlegend=False, margin=dict(l=10, r=20, t=35, b=10))
            g1.plotly_chart(fig_m, width="stretch")

            df_d = df_erros_all["disciplina_id"].map(lambda x: disc_name_map.get(x, x).split("(")[0].strip()).value_counts().reset_index()
            df_d.columns = ["Disciplina", "Erros"]
            fig_d = px.bar(
                df_d.head(8), x="Erros", y="Disciplina", orientation="h",
                text="Erros", color_discrete_sequence=["#DC2626"],
                title="Disciplinas com Mais Erros Registrados",
            )
            fig_d.update_layout(height=260, margin=dict(l=10, r=20, t=35, b=10))
            g2.plotly_chart(fig_d, width="stretch")

        ef1, ef2, ef3 = st.columns([1.2, 1.8, 1.4])
        err_status_sel = ef1.selectbox("Situação", ["Somente Pendentes", "Somente Superados", "Todos"], key=f"err_status_{concurso_id}")
        err_disc_opts = ["TODAS"] + sorted(df_erros_all["disciplina_id"].unique().tolist())
        err_disc_sel = ef2.selectbox(
            "Disciplina",
            options=err_disc_opts,
            format_func=lambda x: "Todas" if x == "TODAS" else disc_name_map.get(x, x),
            key=f"err_disc_{concurso_id}",
        )
        err_motivo_sel = ef3.selectbox("Motivo do Erro", ["Todos"] + MOTIVOS_ERRO, key=f"err_mot_{concurso_id}")

        df_ef = df_erros_all.copy()
        if err_status_sel == "Somente Pendentes":
            df_ef = df_ef[df_ef["resolvido"] == 0]
        elif err_status_sel == "Somente Superados":
            df_ef = df_ef[df_ef["resolvido"] == 1]
        if err_disc_sel != "TODAS":
            df_ef = df_ef[df_ef["disciplina_id"] == err_disc_sel]
        if err_motivo_sel != "Todos":
            df_ef = df_ef[df_ef["motivo_erro"] == err_motivo_sel]

        if df_ef.empty:
            st.info("Nenhuma questão encontrada no Caderno de Erros com estes filtros.")
        else:
            df_ef = df_ef.reset_index(drop=True)
            st.markdown(f"**{len(df_ef)} questões** nesta fila de revisão de erros:")

            for idx_e, erow in df_ef.iterrows():
                qid = int(erow["id"])
                alts = json.loads(erow["alternativas_json"] or "{}")
                imgs = json.loads(erow["imagens_json"] or "[]")
                d_nome = disc_name_map.get(erow["disciplina_id"], erow["disciplina_id"])
                is_res = bool(erow["resolvido"])
                pill_status = (
                    "<span class='tag-pill tag-superado'>✅ SUPERADA</span>"
                    if is_res
                    else f"<span class='tag-pill tag-erro'>📕 PENDENTE ({int(erow['vezes_errou'])}x)</span>"
                )
                banca_cls = "tag-cebraspe" if erow["banca"] == "Cebraspe" else "tag-cesgranrio"

                with st.expander(
                    f"{'✅' if is_res else '📕'} Q{erow['numero']} ({erow['orgao']} {erow['ano']} • {erow['banca']}) — {d_nome} | Motivo: {erow['motivo_erro']}",
                    expanded=(idx_e == 0 and not is_res),
                ):
                    st.markdown(
                        f"""
                        <div class="q-header">
                            {pill_status}
                            <span class="tag-pill {banca_cls}">{erow['banca']}</span>
                            <span class="tag-pill tag-orgao">{erow['orgao']} • {erow['ano']}</span>
                            <span class="tag-pill tag-disc">{d_nome}</span>
                            <span style="color:#475569;">Último erro: {str(erow['ultimo_erro_em'])[:10]}</span>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )

                    if erow["texto_base"] and str(erow["texto_base"]).strip():
                        with st.expander("📄 Ver Texto-Base"):
                            st.markdown(erow["texto_base"])

                    if int(erow["revisao_pendente"] or 0):
                        st.warning(f"⚠️ **Em revisão de extração:** {erow['motivo_revisao'] or 'Sinalizada na auditoria'}")

                    erow_enunc_html = html.escape(str(erow["enunciado"] or "").strip())
                    st.markdown(f"<div class='enunciado-box'>{erow_enunc_html}</div>", unsafe_allow_html=True)

                    for rel_img in list(dict.fromkeys(imgs))[:2]:
                        abs_img = os.path.join(BASE_DIR, *rel_img.replace("\\", "/").split("/"))
                        if os.path.exists(abs_img):
                            st.image(abs_img, width=480)

                    col_refaz, col_diag = st.columns([1.35, 1.0])

                    with col_refaz:
                        st.markdown("##### 🔁 Refazer Questão (acerte para superar!)")
                        if erow["formato"] == "certo_errado":
                            e_opts = ["C", "E"]
                            e_fmt = lambda x: "C — CERTO" if x == "C" else "E — ERRADO"
                        else:
                            e_opts = sorted(alts.keys()) if alts else ["A", "B", "C", "D", "E"]
                            e_fmt = lambda x: f"({x}) {alts.get(x, '')}"

                        resp_refaz = st.radio(
                            "Nova tentativa:",
                            options=e_opts,
                            format_func=e_fmt,
                            index=None,
                            key=f"refaz_rad_{user_id}_{qid}",
                            label_visibility="collapsed",
                        )
                        rb1, rb2 = st.columns(2)
                        if rb1.button("✅ Verificar Nova Tentativa", key=f"btn_refaz_{user_id}_{qid}", type="primary", width="stretch"):
                            if resp_refaz is None:
                                st.warning("Escolha uma alternativa.")
                            else:
                                acertou_now = 1 if resp_refaz == erow["gabarito"] else 0
                                save_resposta(user_id=user_id, questao_id=qid, resposta_usuario=resp_refaz, acertou=acertou_now, anulada=0)
                                if acertou_now:
                                    st.toast("Parabéns! Erro superado e movido para 'Superados'!", icon="🎉")
                                else:
                                    st.toast(f"Ainda incorreta (Gabarito: {erow['gabarito']}). Revise a explicação!", icon="⚠️")
                                st.rerun()

                        if rb2.button("💡 Ver Explicação Passo a Passo", key=f"btn_eexp_{user_id}_{qid}", width="stretch"):
                            st.session_state[f"show_eexp_{user_id}_{qid}"] = True

                    with col_diag:
                        st.markdown("##### 🏷️ Classificação do Erro")
                        cur_mot = erow["motivo_erro"] if erow["motivo_erro"] in MOTIVOS_ERRO else "Não classificado"
                        new_mot = st.selectbox(
                            "Motivo principal:",
                            options=MOTIVOS_ERRO,
                            index=MOTIVOS_ERRO.index(cur_mot),
                            key=f"mot_sel_{user_id}_{qid}",
                        )
                        new_obs = st.text_area(
                            "Lição aprendida / alerta pessoal:",
                            value=erow["observacao"] or "",
                            height=95,
                            placeholder="Ex: Esqueci de converter °C para K no cálculo de Carnot...",
                            key=f"obs_err_{user_id}_{qid}",
                        )
                        db1, db2 = st.columns(2)
                        if db1.button("💾 Salvar Diagnóstico", key=f"save_err_{user_id}_{qid}", width="stretch"):
                            update_caderno_erro(user_id, qid, new_mot, new_obs)
                            st.toast("Diagnóstico salvo!", icon="✅")
                            st.rerun()
                        if is_res:
                            if db2.button("🔄 Reabrir Erro", key=f"reopen_{user_id}_{qid}", width="stretch"):
                                toggle_erro_resolvido(user_id, qid, 0)
                                st.rerun()
                        else:
                            if db2.button("✓ Marcar Superado", key=f"markok_{user_id}_{qid}", width="stretch"):
                                toggle_erro_resolvido(user_id, qid, 1)
                                st.rerun()

                    if st.session_state.get(f"show_eexp_{user_id}_{qid}"):
                        st.divider()
                        render_explicacao_block(erow, d_nome, alts, imgs, f"erro_{user_id}", user_id)

# =====================================================================
# ABA 3: MODO SIMULADO OFICIAL CRONOMETRADO (POR USUÁRIO E CONCURSO)
# =====================================================================
with tab_simulado:
    sim_active_key = f"sim_active_{concurso_id}_{user_id}"
    if sim_active_key not in st.session_state:
        st.session_state[sim_active_key] = False

    if not st.session_state[sim_active_key]:
        st.subheader(f"⚙️ Configurar Novo Simulado ({active_user['nome']} • {cinfo['nome']})")
        sc1, sc2, sc3 = st.columns([1.5, 1.1, 1.1])
        sim_banca = sc1.selectbox(
            "Estilo de Banca / Fonte",
            [
                "Cebraspe (Certo/Errado - 1 errada anula 1 certa)",
                "Cesgranrio (Múltipla Escolha A–E)",
                "Misto (Todas as Bancas)",
                f"Somente Erros Pendentes do Meu Caderno ({n_erros_pend})",
            ],
            key=f"sim_banca_{concurso_id}",
        )
        sim_qtd = sc2.selectbox("Quantidade de Questões", [10, 20, 30, 50, 70], index=1, key=f"sim_qtd_{concurso_id}")
        sim_nome = sc3.text_input(
            "Nome do Simulado",
            value=f"Simulado {cinfo['sigla'].split('•')[0].strip()} {active_user['nome']} {datetime.now().strftime('%d/%m %H:%M')}",
            key=f"sim_nome_{concurso_id}",
        )

        avail_sim_discs = sorted(df_all["disciplina_id"].dropna().unique().tolist())
        sim_discs = st.multiselect(
            "Disciplinas (deixe vazio para incluir todo o pool disponível)",
            options=avail_sim_discs,
            format_func=lambda x: disc_name_map.get(x, x),
            key=f"sim_discs_{concurso_id}",
        )

        if st.button("🚀 Iniciar Simulado Cronometrado", type="primary", key=f"btn_start_sim_{concurso_id}"):
            if "Caderno" in sim_banca:
                pool = df_erros_all[df_erros_all["resolvido"] == 0].copy()
                modo_banca = "Revisão de Erros"
            else:
                pool = df_all[(df_all["anulada"] == 0) & (df_all["revisao_pendente"].fillna(0) == 0)].copy()
                if "Cebraspe" in sim_banca:
                    pool = pool[pool["banca"] == "Cebraspe"]
                    modo_banca = "Cebraspe"
                elif "Cesgranrio" in sim_banca:
                    pool = pool[pool["banca"] == "Cesgranrio"]
                    modo_banca = "Cesgranrio"
                else:
                    modo_banca = "Misto"

            if sim_discs:
                pool = pool[pool["disciplina_id"].isin(sim_discs)]
            elif (not is_sefaz) and ("Caderno" not in sim_banca):
                pool = pool[~pool["disciplina_id"].isin(["portugues", "ingles"])]

            if pool.empty:
                st.error("Não há questões suficientes no banco para essa combinação de filtros.")
            else:
                sample = pool.sample(n=min(sim_qtd, len(pool)), random_state=int(time.time()) % 100000).reset_index(drop=True)
                st.session_state[sim_active_key] = True
                st.session_state[f"sim_questions_{concurso_id}_{user_id}"] = sample.to_dict("records")
                st.session_state[f"sim_answers_{concurso_id}_{user_id}"] = {}
                st.session_state[f"sim_start_ts_{concurso_id}_{user_id}"] = time.time()
                st.session_state[f"sim_meta_{concurso_id}_{user_id}"] = {"nome": sim_nome, "modo_banca": modo_banca}
                st.session_state[f"sim_result_{concurso_id}_{user_id}"] = None
                st.rerun()

    else:
        sim_qs = st.session_state[f"sim_questions_{concurso_id}_{user_id}"]
        sim_meta = st.session_state[f"sim_meta_{concurso_id}_{user_id}"]
        elapsed = int(time.time() - st.session_state[f"sim_start_ts_{concurso_id}_{user_id}"])
        mins, secs = divmod(elapsed, 60)

        h1, h2, h3 = st.columns([3, 1.2, 1.2])
        h1.markdown(f"### ⏱️ {sim_meta['nome']} (`{sim_meta['modo_banca']}`)")
        h2.metric("Tempo Decorrido", f"{mins:02d}:{secs:02d}")
        if h3.button("❌ Cancelar Simulado", width="stretch"):
            st.session_state[sim_active_key] = False
            st.session_state[f"sim_result_{concurso_id}_{user_id}"] = None
            st.rerun()

        if st.session_state.get(f"sim_result_{concurso_id}_{user_id}") is None:
            st.info(
                "No estilo **Cebraspe**, você pode selecionar **'Deixar em branco'** para não sofrer penalidade de -1 ponto por erro. "
                "Qualquer questão errada entrará automaticamente no seu **Caderno de Erros**."
            )
            for idx, q in enumerate(sim_qs, 1):
                alts = json.loads(q["alternativas_json"] or "{}")
                imgs = json.loads(q["imagens_json"] or "[]")
                d_nome = disc_name_map.get(q["disciplina_id"], q["disciplina_id"])

                with st.container(border=True):
                    st.markdown(f"**Questão {idx}/{len(sim_qs)}** • `{q['banca']} | {q['orgao']} {q['ano']}` • *{d_nome}*")
                    if q.get("texto_base"):
                        with st.expander("Texto-Base"):
                            st.markdown(q["texto_base"])
                    sim_enunc_html = html.escape(str(q["enunciado"] or "").strip())
                    st.markdown(f"<div class='enunciado-box'>{sim_enunc_html}</div>", unsafe_allow_html=True)
                    for rel_img in list(dict.fromkeys(imgs))[:2]:
                        abs_img = os.path.join(BASE_DIR, *rel_img.replace("\\", "/").split("/"))
                        if os.path.exists(abs_img):
                            st.image(abs_img, width=480)

                    if q["formato"] == "certo_errado":
                        opts = ["BRANCO", "C", "E"]
                        fmt = lambda x: "⬜ Deixar em branco (0 pt)" if x == "BRANCO" else ("✅ CERTO (C)" if x == "C" else "❌ ERRADO (E)")
                    else:
                        opts = ["BRANCO"] + (sorted(alts.keys()) if alts else ["A", "B", "C", "D", "E"])
                        fmt = lambda x: "⬜ Em branco" if x == "BRANCO" else f"({x}) {alts.get(x, '')}"

                    val = st.radio(
                        f"Resposta Q{idx}",
                        options=opts,
                        format_func=fmt,
                        key=f"sim_r_{concurso_id}_{user_id}_{q['id']}_{idx}",
                        label_visibility="collapsed",
                    )
                    st.session_state[f"sim_answers_{concurso_id}_{user_id}"][q["id"]] = None if val == "BRANCO" else val

            if st.button("🏁 Finalizar e Corrigir Simulado", type="primary", width="stretch"):
                acertos = 0
                erros = 0
                brancos = 0
                detalhes = []
                tempo_total = int(time.time() - st.session_state[f"sim_start_ts_{concurso_id}_{user_id}"])

                for q in sim_qs:
                    resp = st.session_state[f"sim_answers_{concurso_id}_{user_id}"].get(q["id"])
                    gab = q["gabarito"]
                    if resp is None:
                        brancos += 1
                        ok = None
                    elif resp == gab:
                        acertos += 1
                        ok = 1
                    else:
                        erros += 1
                        ok = 0
                    detalhes.append({
                        "id": q["id"],
                        "numero_orig": q["numero"],
                        "disciplina": disc_name_map.get(q["disciplina_id"], q["disciplina_id"]),
                        "banca": q["banca"],
                        "enunciado": q["enunciado"][:140] + "...",
                        "sua_resp": resp or "Em branco",
                        "gabarito": gab,
                        "status": "Em branco" if ok is None else ("Acerto" if ok == 1 else "Erro"),
                    })

                if sim_meta["modo_banca"] == "Cebraspe":
                    nota_liq = float(acertos - erros)
                else:
                    nota_liq = round(100.0 * acertos / max(1, len(sim_qs)), 1)

                now = datetime.now().isoformat(timespec="seconds")
                with get_conn() as conn:
                    cur = conn.execute(
                        """
                        INSERT INTO simulados
                        (user_id, concurso_id, nome, modo_banca, total_questoes, acertos, erros, em_branco, nota_liquida, tempo_total_seg, criado_em)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (user_id, concurso_id, sim_meta["nome"], sim_meta["modo_banca"], len(sim_qs), acertos, erros, brancos, nota_liq, tempo_total, now),
                    )
                    sim_id = cur.lastrowid

                for q in sim_qs:
                    resp = st.session_state[f"sim_answers_{concurso_id}_{user_id}"].get(q["id"])
                    if resp is not None:
                        save_resposta(
                            user_id=user_id,
                            questao_id=q["id"],
                            resposta_usuario=resp,
                            acertou=1 if resp == q["gabarito"] else 0,
                            anulada=int(q.get("anulada") or 0),
                            simulado_id=sim_id,
                        )

                st.session_state[f"sim_result_{concurso_id}_{user_id}"] = {
                    "acertos": acertos,
                    "erros": erros,
                    "brancos": brancos,
                    "nota_liq": nota_liq,
                    "tempo_total": tempo_total,
                    "detalhes": detalhes,
                }
                st.rerun()

        else:
            res = st.session_state[f"sim_result_{concurso_id}_{user_id}"]
            st.success(f"🏁 **Simulado Finalizado!** ({res['erros']} erros enviados automaticamente ao seu Caderno de Erros)")
            rm1, rm2, rm3, rm4 = st.columns(4)
            rm1.metric("Acertos", res["acertos"])
            rm2.metric("Erros", res["erros"])
            rm3.metric("Em Branco", res["brancos"])
            label_nota = "Nota Líquida (Cebraspe)" if sim_meta["modo_banca"] == "Cebraspe" else "Aproveitamento (%)"
            rm4.metric(label_nota, res["nota_liq"])

            df_det = pd.DataFrame(res["detalhes"])
            df_disc_sim = (
                df_det.groupby("disciplina", as_index=False)
                .apply(lambda g: pd.Series({
                    "Questões": len(g),
                    "Acertos": (g["status"] == "Acerto").sum(),
                    "Acerto (%)": round(100.0 * (g["status"] == "Acerto").sum() / len(g), 1),
                }), include_groups=False)
            )
            fig_sim = px.bar(
                df_disc_sim, x="Acerto (%)", y="disciplina", orientation="h",
                color="Acerto (%)", color_continuous_scale=["#DC2626", "#F59E0B", "#008542"],
                range_x=[0, 105], text="Acerto (%)",
            )
            fig_sim.update_layout(height=300, margin=dict(l=10, r=10, t=10, b=10))
            st.plotly_chart(fig_sim, width="stretch")

            st.subheader("📋 Gabarito Detalhado do Simulado")
            st.dataframe(df_det, width="stretch", hide_index=True)

            if st.button("🔄 Fazer Novo Simulado", type="primary"):
                st.session_state[sim_active_key] = False
                st.session_state[f"sim_result_{concurso_id}_{user_id}"] = None
                st.rerun()

# =====================================================================
# ABA 4: HISTÓRICO DE SIMULADOS (POR USUÁRIO E CONCURSO)
# =====================================================================
with tab_hist:
    with get_conn() as conn:
        df_sims = pd.read_sql_query(
            """
            SELECT id, nome, modo_banca, total_questoes, acertos, erros, em_branco,
                   nota_liquida, tempo_total_seg, criado_em
            FROM simulados
            WHERE user_id = ? AND concurso_id = ?
            ORDER BY id DESC
            """,
            conn,
            params=(user_id, concurso_id),
        )
    if df_sims.empty:
        st.info(f"O perfil **{active_user['nome']}** ainda não concluiu nenhum simulado cronometrado em **{cinfo['nome']}**.")
    else:
        df_sims["tempo_min"] = (df_sims["tempo_total_seg"] / 60.0).round(1)
        st.dataframe(
            df_sims[["nome", "modo_banca", "total_questoes", "acertos", "erros", "em_branco", "nota_liquida", "tempo_min", "criado_em"]].rename(
                columns={
                    "nome": "Simulado",
                    "modo_banca": "Estilo",
                    "total_questoes": "Questões",
                    "acertos": "Acertos",
                    "erros": "Erros",
                    "em_branco": "Branco",
                    "nota_liquida": "Nota / %",
                    "tempo_min": "Tempo (min)",
                    "criado_em": "Data",
                }
            ),
            width="stretch",
            hide_index=True,
        )
