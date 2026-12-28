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
    update_subtopico_progresso,
    get_aulas_for_concurso,
    bulk_set_aulas_progresso,
    add_custom_pdf_aula,
    format_duration_hms,
    format_hours_short,
)
from app.utils.ui_theme import (
    inject_theme,
    render_sidebar,
    get_active_concurso_id,
    get_quick_stats,
)

st.set_page_config(
    page_title="Edital Verticalizado & Trilha de Aulas",
    page_icon="📋",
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

if is_sefaz:
    st.markdown(
        f"""
        <div class="hero-banner sefaz">
            <div class="hero-badge">TRILHA DE AULAS & PDFs • SEFAZ-BA • PERFIL: {active_user['nome'].upper()}</div>
            <h1>📋 Trilha Verticalizada — Videoaulas, PDFs & Progresso por Tópico</h1>
            <p>Controle individual de <b>{active_user['nome']}</b> por <b>Disciplina → Tópico → Aulas</b> com duração, professor, classificação (Teoria, Exercícios, Simulado, Atualização) e notas pessoais. Tópicos sem aulas cadastradas (como Matemática Financeira) mantêm controle manual completo.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
else:
    st.markdown(
        f"""
        <div class="hero-banner">
            <div class="hero-badge">EDITAL Nº 1 – PETROBRAS/PSP RH 2021.1 • ÊNFASE 14 • PERFIL: {active_user['nome'].upper()}</div>
            <h1>📋 Edital Verticalizado, Trilha de Videoaulas & Apostilas PDF</h1>
            <p>Progresso individual de <b>{active_user['nome']}</b>. Controle os 97 subtópicos com ciclo de revisões espaçadas (24h / 7d / 30d) e acompanhe também suas videoaulas curadas e apostilas PDF com horas estudadas.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

# ===================== CARREGAR DADOS DO CONCURSO ATIVO =====================
with get_conn() as conn:
    prog_rows = conn.execute(
        "SELECT * FROM progresso_subtopicos WHERE user_id = ? AND concurso_id = ?",
        (user_id, concurso_id),
    ).fetchall()
    q_counts = dict(
        conn.execute(
            "SELECT disciplina_id, COUNT(*) FROM questoes WHERE concurso_id = ? GROUP BY disciplina_id",
            (concurso_id,),
        ).fetchall()
    )

prog_map = {r["subtopico_id"]: dict(r) for r in prog_rows}

# ===================== FILTROS =====================
pref_disc = st.session_state.pop("trilha_disc_pref", None)
blocos_unicos = ["Todos"] + list(dict.fromkeys(d["bloco"] for d in disciplinas))

f1, f2, f3, f4 = st.columns([1.6, 1.9, 1.3, 1.8])
bloco_sel = f1.selectbox("Bloco", blocos_unicos, key=f"trilha_bloco_{concurso_id}")

disc_filtradas_bloco = [d for d in disciplinas if bloco_sel == "Todos" or d["bloco"] == bloco_sel]
disc_opts = ["TODAS"] + [d["id"] for d in disc_filtradas_bloco]
disc_default_idx = disc_opts.index(pref_disc) if (pref_disc and pref_disc in disc_opts) else 0

disc_sel = f2.selectbox(
    "Disciplina",
    options=disc_opts,
    index=disc_default_idx,
    format_func=lambda x: "Todas as Disciplinas" if x == "TODAS" else disc_map[x]["nome"],
    key=f"trilha_disc_{concurso_id}",
)

tipo_label_to_key = {
    "Todas": "TODAS",
    "Teoria": "teoria",
    "Exercícios": "exercicios",
    "Simulado": "simulado",
    "Atualização": "atualizacao",
}
tipo_sel_label = f3.selectbox("Tipo de Aula", list(tipo_label_to_key.keys()), key=f"trilha_tipo_{concurso_id}")
tipo_sel = tipo_label_to_key[tipo_sel_label]

busca_txt = f4.text_input(
    "Buscar tópico / aula / professor",
    placeholder="Ex: ICMS, LC 214, Sabbag, Rankine, Mohr..." if is_sefaz else "Ex: Rankine, Mohr, solda, NPSH...",
    key=f"trilha_busca_{concurso_id}",
)

opt_c1, opt_c2 = st.columns([1.5, 3.5])
show_inactive = opt_c1.checkbox(
    "Mostrar aulas inativas / Em produção",
    value=False,
    key=f"trilha_inativas_{concurso_id}",
)
status_sel = opt_c2.radio(
    "Filtro de conclusão",
    ["Todos", "Com pendências", "100% Concluídos"],
    horizontal=True,
    key=f"trilha_status_{concurso_id}",
    label_visibility="collapsed",
)

all_aulas = get_aulas_for_concurso(user_id, concurso_id, include_inactive=show_inactive)
aulas_by_topic = {}
aulas_by_disc = {}
for a in all_aulas:
    aulas_by_topic.setdefault((a["disciplina_id"], int(a["topico_numero"])), []).append(a)
    aulas_by_disc.setdefault(a["disciplina_id"], []).append(a)

# ===================== RESUMO VISUAL =====================
m1, m2, m3, m4 = st.columns(4)
m1.metric("Progresso do Edital", f"{stats['pct_geral']}%")
m2.metric("Aulas Concluídas", f"{stats['aulas_concluidas']}/{stats['aulas_totais']}", f"{stats['pct_aulas']}%")
m3.metric(
    "Horas Estudadas",
    format_hours_short(stats["horas_estudadas_seg"]),
    f"{stats['pct_horas']}% de {format_hours_short(stats['horas_totais_seg'])}",
)
m4.metric("Tópicos Fechados", f"{stats['teoria_ok']}/{stats['total_subtopicos']}", f"{stats['pct_teoria']}%")

st.divider()


def _render_aulas_editor(aulas_list: list, formato: str, editor_key: str, save_btn_label: str):
    """Renderiza checklist interativo + nota pessoal por aula para uma aba (Videoaulas ou PDFs)."""
    if not aulas_list:
        return

    rows = []
    for a in aulas_list:
        tag_lbl = TAG_TIPO_LABELS.get(a["tag_tipo"], a["tag_tipo"].title())
        status_lbl = "Ativa" if a["ativa"] else "Inativa / Em produção"
        row_data = {
            "aula_id": int(a["id"]),
            "ativa": int(a["ativa"]),
            "Concluída": bool(a["concluida"]),
            "#": int(a["aula_numero"]),
            "Título da Aula": a["titulo"],
            "Duração": format_duration_hms(a["duracao_seg"]),
            "Professor": a["professor"] or "—",
            "Tipo": tag_lbl,
            "Nota Pessoal": a["anotacao"] or "",
        }
        if formato == "video" and any(x.get("url") for x in aulas_list):
            row_data["Link"] = a.get("url") or ""
        if show_inactive:
            row_data["Status"] = status_lbl
        rows.append(row_data)

    df_ed = pd.DataFrame(rows)
    disabled_cols = ["aula_id", "ativa", "#", "Título da Aula", "Duração", "Professor", "Tipo"]
    col_cfg = {
        "aula_id": None,
        "ativa": None,
        "Concluída": st.column_config.CheckboxColumn("Feita", width="small"),
        "#": st.column_config.NumberColumn("#", width="small"),
        "Título da Aula": st.column_config.TextColumn("Título da Aula", width="large"),
        "Duração": st.column_config.TextColumn("Duração", width="small"),
        "Professor": st.column_config.TextColumn("Professor / Canal", width="medium"),
        "Tipo": st.column_config.TextColumn("Tipo", width="small"),
        "Nota Pessoal": st.column_config.TextColumn("Nota Pessoal", width="medium"),
    }
    if "Link" in df_ed.columns:
        disabled_cols.append("Link")
        col_cfg["Link"] = st.column_config.LinkColumn("YouTube", display_text="▶️ Abrir")
    if "Status" in df_ed.columns:
        disabled_cols.append("Status")
        col_cfg["Status"] = st.column_config.TextColumn("Status", width="small")

    edited = st.data_editor(
        df_ed,
        key=f"ed_{editor_key}",
        width="stretch",
        hide_index=True,
        disabled=disabled_cols,
        column_config=col_cfg,
    )

    bc1, bc2, bc3 = st.columns([1.8, 1.4, 1.4])
    if bc1.button(save_btn_label, key=f"save_{editor_key}", type="primary", width="stretch"):
        updates = [
            (int(r["aula_id"]), int(bool(r["Concluída"])), str(r["Nota Pessoal"] or ""))
            for _, r in edited.iterrows()
            if int(r["ativa"]) == 1
        ]
        bulk_set_aulas_progresso(user_id, updates)
        st.toast("Progresso e notas salvos!", icon="✅")
        st.rerun()

    if bc2.button("✅ Marcar Todas", key=f"all1_{editor_key}", width="stretch"):
        updates = [
            (int(r["aula_id"]), 1, str(r["Nota Pessoal"] or ""))
            for _, r in edited.iterrows()
            if int(r["ativa"]) == 1
        ]
        bulk_set_aulas_progresso(user_id, updates)
        st.toast("Todas as aulas ativas marcadas como concluídas!", icon="🎉")
        st.rerun()

    if bc3.button("⬜ Desmarcar Todas", key=f"all0_{editor_key}", width="stretch"):
        updates = [
            (int(r["aula_id"]), 0, str(r["Nota Pessoal"] or ""))
            for _, r in edited.iterrows()
            if int(r["ativa"]) == 1
        ]
        bulk_set_aulas_progresso(user_id, updates)
        st.toast("Marcações limpas.", icon="↩️")
        st.rerun()


def _render_add_pdf_controls(disc: dict, top_num: int, ementa: str, key_suffix: str):
    """Permite registrar metadados de Aulas em PDF (sem armazenar arquivos de terceiros)."""
    with st.expander("➕ Cadastrar Aula em PDF neste tópico (apenas metadados)", expanded=False):
        pc1, pc2, pc3 = st.columns([2.2, 1.5, 1.1])
        pdf_titulo = pc1.text_input(
            "Título do PDF",
            placeholder=f"Ex: Aula 0{top_num if top_num > 0 else 1} — Resumo e Questões Comentadas",
            key=f"pdf_tit_{key_suffix}",
        )
        pdf_prof = pc2.text_input("Professor / Fonte", placeholder="Ex: Prof. Eduardo Sabbag", key=f"pdf_prof_{key_suffix}")
        pdf_tag = pc3.selectbox(
            "Tipo",
            options=["teoria", "exercicios", "simulado", "atualizacao"],
            format_func=lambda k: TAG_TIPO_LABELS[k],
            key=f"pdf_tag_{key_suffix}",
        )
        pb1, pb2 = st.columns([1.4, 1.8])
        if pb1.button("💾 Adicionar PDF", key=f"btn_add_pdf_{key_suffix}", type="primary", width="stretch"):
            if not pdf_titulo.strip():
                st.warning("Informe um título para o PDF.")
            else:
                add_custom_pdf_aula(
                    concurso_id=concurso_id,
                    bloco=disc["bloco"],
                    disciplina=disc["nome"],
                    disciplina_id=disc["id"],
                    topico_numero=top_num,
                    topico_ementa=ementa,
                    titulo=pdf_titulo.strip(),
                    professor=pdf_prof.strip(),
                    tag_tipo=pdf_tag,
                )
                st.toast("Aula em PDF registrada na trilha!", icon="📄")
                st.rerun()
        if pb2.button("⚡ Criar PDF Padrão do Tópico", key=f"btn_quick_pdf_{key_suffix}", width="stretch"):
            label_num = f"Tópico {top_num}" if top_num > 0 else disc["nome"]
            add_custom_pdf_aula(
                concurso_id=concurso_id,
                bloco=disc["bloco"],
                disciplina=disc["nome"],
                disciplina_id=disc["id"],
                topico_numero=top_num,
                topico_ementa=ementa,
                titulo=f"Material em PDF — {label_num}",
                professor="Material de Estudo",
                tag_tipo="teoria",
            )
            st.toast("PDF padrão adicionado!", icon="📄")
            st.rerun()


# =====================================================================
# VISUALIZAÇÃO SEFAZ-BA: DISCIPLINA -> TÓPICO (EXPANDER) -> VIDEOAULAS / PDFs
# =====================================================================
displayed = 0

if is_sefaz:
    q_low = busca_txt.strip().lower()
    bloco_bonus = cinfo.get("bloco_bonus")

    for disc in disciplinas:
        if bloco_sel != "Todos" and disc["bloco"] != bloco_sel:
            continue
        if disc_sel != "TODAS" and disc["id"] != disc_sel:
            continue

        is_bonus_disc = bool(bloco_bonus and disc["bloco"] == bloco_bonus)
        subs = disc.get("subtopicos", [])
        matching_topics = []

        for sub in subs:
            t_num = int(sub.get("topico_numero", 1))
            t_aulas_all = aulas_by_topic.get((disc["id"], t_num), [])
            t_ativas = [a for a in t_aulas_all if a["ativa"] == 1]

            # Calcular progresso real do tópico (antes dos filtros de tipo/busca)
            if t_ativas:
                n_ok = sum(1 for a in t_ativas if a["concluida"])
                pct_top = round(100.0 * n_ok / len(t_ativas), 1)
                dur_tot = sum(int(a["duracao_seg"] or 0) for a in t_ativas)
                dur_ok = sum(int(a["duracao_seg"] or 0) for a in t_ativas if a["concluida"])
                modo_manual = False
            else:
                p = prog_map.get(sub["id"], {})
                pts = (
                    int(p.get("teoria_ok", 0))
                    + int(p.get("rev_24h_ok", 0))
                    + int(p.get("rev_7d_ok", 0))
                    + int(p.get("rev_30d_ok", 0))
                    + int(p.get("questoes_ok", 0))
                )
                pct_top = round(100.0 * pts / 5.0, 1)
                dur_tot = 0
                dur_ok = 0
                modo_manual = True

            if status_sel == "100% Concluídos" and pct_top < 100.0:
                continue
            if status_sel == "Com pendências" and pct_top >= 100.0:
                continue

            # Filtrar aulas por tipo e busca
            t_aulas_f = t_aulas_all
            if tipo_sel != "TODAS":
                t_aulas_f = [a for a in t_aulas_f if a["tag_tipo"] == tipo_sel]
                if not t_aulas_f and not modo_manual:
                    continue
                if modo_manual and tipo_sel != "teoria":
                    continue

            if q_low:
                in_topic_meta = (
                    q_low in disc["nome"].lower()
                    or q_low in (sub.get("ementa") or "").lower()
                    or q_low in (sub.get("titulo") or "").lower()
                )
                aulas_match = [
                    a for a in t_aulas_f
                    if q_low in a["titulo"].lower() or q_low in (a["professor"] or "").lower()
                ]
                if not in_topic_meta and not aulas_match:
                    continue
                if not in_topic_meta and aulas_match:
                    t_aulas_f = aulas_match

            matching_topics.append(
                {
                    "sub": sub,
                    "t_num": t_num,
                    "aulas_f": t_aulas_f,
                    "aulas_ativas_total": len(t_ativas),
                    "aulas_concluidas": sum(1 for a in t_ativas if a["concluida"]),
                    "pct_top": pct_top,
                    "dur_tot": dur_tot,
                    "dur_ok": dur_ok,
                    "modo_manual": modo_manual,
                }
            )

        if not matching_topics:
            continue

        displayed += 1
        disc_summary = next((x for x in stats["disciplinas"] if x["disciplina_id"] == disc["id"]), {})
        disc_pct = disc_summary.get("progresso_pct", 0.0)
        disc_h_est = format_hours_short(disc_summary.get("horas_estudadas_seg", 0))
        disc_h_tot = format_hours_short(disc_summary.get("horas_totais_seg", 0))
        bonus_badge = "  •  🎁 *Bônus (fora da meta do edital)*" if is_bonus_disc else ""

        st.markdown(
            f"### 📚 {disc['nome']}  —  `{disc['bloco']}`  •  **{disc_pct}%**  •  ⏱️ {disc_h_est} / {disc_h_tot}{bonus_badge}"
        )

        for idx_t, item in enumerate(matching_topics):
            sub = item["sub"]
            t_num = item["t_num"]
            pct_top = item["pct_top"]
            aulas_f = item["aulas_f"]
            vids_f = [a for a in aulas_f if a["formato"] == "video"]
            pdfs_f = [a for a in aulas_f if a["formato"] == "pdf"]

            if item["modo_manual"]:
                resumo_str = "Controle Manual"
            else:
                resumo_str = (
                    f"{item['aulas_concluidas']}/{item['aulas_ativas_total']} aulas  •  "
                    f"⏱️ {format_hours_short(item['dur_ok'])}/{format_hours_short(item['dur_tot'])}"
                )

            exp_label = (
                f"**Tópico {t_num}** — {sub['titulo'][:95]}  •  **{pct_top}%**  •  `{resumo_str}`"
            )

            with st.expander(exp_label, expanded=(displayed == 1 and idx_t == 0)):
                st.progress(min(1.0, pct_top / 100.0))
                if sub.get("ementa"):
                    st.caption(f"📌 **Ementa:** {sub['ementa']}")

                tab_vid, tab_pdf = st.tabs(
                    [f"🎬 Videoaulas ({len(vids_f)})", f"📄 Aulas em PDF ({len(pdfs_f)})"]
                )

                with tab_vid:
                    if item["modo_manual"]:
                        st.info(
                            "📝 **Controle Manual Ativo:** este tópico ainda não possui videoaulas ativas listadas. "
                            "Acompanhe seu progresso diretamente pelos checkboxes abaixo (com revisões 24h / 7d / 30d)!"
                        )
                        p = prog_map.get(sub["id"], {})
                        mc1, mc2, mc3, mc4, mc5 = st.columns(5)
                        t_ok = mc1.checkbox("📘 Teoria", value=bool(p.get("teoria_ok", 0)), key=f"man_t_{user_id}_{sub['id']}")
                        r24 = mc2.checkbox("🔁 Rev. 24h", value=bool(p.get("rev_24h_ok", 0)), key=f"man_24_{user_id}_{sub['id']}")
                        r7 = mc3.checkbox("🔁 Rev. 7d", value=bool(p.get("rev_7d_ok", 0)), key=f"man_7_{user_id}_{sub['id']}")
                        r30 = mc4.checkbox("🔁 Rev. 30d", value=bool(p.get("rev_30d_ok", 0)), key=f"man_30_{user_id}_{sub['id']}")
                        q_ok = mc5.checkbox("🎯 Questões", value=bool(p.get("questoes_ok", 0)), key=f"man_q_{user_id}_{sub['id']}")
                        nota_m = st.text_input(
                            "Nota pessoal do tópico:",
                            value=p.get("notas_pessoais") or "",
                            placeholder="Registre fórmulas, capítulos ou pendências deste tópico...",
                            key=f"man_nota_{user_id}_{sub['id']}",
                        )
                        if st.button("💾 Salvar Controle Manual", key=f"save_man_{user_id}_{sub['id']}", type="primary"):
                            update_subtopico_progresso(
                                user_id=user_id,
                                subtopico_id=sub["id"],
                                teoria_ok=int(t_ok),
                                rev_24h_ok=int(r24),
                                rev_7d_ok=int(r7),
                                rev_30d_ok=int(r30),
                                questoes_ok=int(q_ok),
                                notas_pessoais=nota_m,
                            )
                            st.toast(f"Tópico {t_num} salvo!", icon="✅")
                            st.rerun()

                        if vids_f:
                            st.caption("Itens inativos / Em produção neste tópico:")
                            _render_aulas_editor(
                                vids_f,
                                formato="video",
                                editor_key=f"sf_vid_{user_id}_{disc['id']}_{t_num}",
                                save_btn_label="💾 Salvar Videoaulas",
                            )
                    elif not vids_f:
                        st.info("Nenhuma videoaula corresponde aos filtros ativos neste tópico.")
                    else:
                        _render_aulas_editor(
                            vids_f,
                            formato="video",
                            editor_key=f"sf_vid_{user_id}_{disc['id']}_{t_num}",
                            save_btn_label="💾 Salvar Videoaulas do Tópico",
                        )

                with tab_pdf:
                    if pdfs_f:
                        _render_aulas_editor(
                            pdfs_f,
                            formato="pdf",
                            editor_key=f"sf_pdf_{user_id}_{disc['id']}_{t_num}",
                            save_btn_label="💾 Salvar Aulas em PDF",
                        )
                    else:
                        st.caption(
                            "Nenhuma aula em PDF cadastrada neste tópico ainda. "
                            "Use o botão abaixo para registrar apenas os metadados dos seus PDFs (título, professor e notas)."
                        )
                    _render_add_pdf_controls(
                        disc=disc,
                        top_num=t_num,
                        ementa=sub.get("ementa") or sub["titulo"],
                        key_suffix=f"sf_{user_id}_{disc['id']}_{t_num}",
                    )

        st.markdown("---")

# =====================================================================
# VISUALIZAÇÃO PETROBRAS: SUBTÓPICOS (24H/7D/30D) + VIDEOAULAS + PDFs
# =====================================================================
else:
    q_low = busca_txt.strip().lower()
    for disc in disciplinas:
        if bloco_sel != "Todos" and disc["bloco"] != bloco_sel:
            continue
        if disc_sel != "TODAS" and disc["id"] != disc_sel:
            continue

        subs = disc.get("subtopicos", [])
        disc_aulas = aulas_by_disc.get(disc["id"], [])
        if tipo_sel != "TODAS":
            disc_aulas_f = [a for a in disc_aulas if a["tag_tipo"] == tipo_sel]
        else:
            disc_aulas_f = disc_aulas

        if q_low:
            in_disc_name = q_low in disc["nome"].lower()
            if not in_disc_name:
                subs = [s for s in subs if q_low in s["titulo"].lower() or q_low in s["codigo"].lower()]
                aulas_match = [
                    a for a in disc_aulas_f
                    if q_low in a["titulo"].lower() or q_low in (a["professor"] or "").lower()
                ]
                if not subs and not aulas_match:
                    continue
                if aulas_match:
                    disc_aulas_f = aulas_match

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
        vids_d = [a for a in disc_aulas_f if a["formato"] == "video"]
        pdfs_d = [a for a in disc_aulas_f if a["formato"] == "pdf"]
        h_est = format_hours_short(sum(int(a["duracao_seg"] or 0) for a in disc_aulas if a["concluida"]))
        h_tot = format_hours_short(sum(int(a["duracao_seg"] or 0) for a in disc_aulas))

        header_label = (
            f"**{disc['nome']}**  •  `{disc['bloco']}`  •  Peso: `{peso_badge}`  •  "
            f"Progresso: **{pct_disc}%**  •  ⏱️ {h_est}/{h_tot}  •  {qtd_q} questões reais"
        )

        with st.expander(header_label, expanded=(displayed <= 2)):
            st.progress(min(1.0, pct_disc / 100.0))

            tab_sub, tab_vid, tab_pdf = st.tabs(
                [
                    f"📋 Subtópicos & Revisões ({len(subs)})",
                    f"🎬 Videoaulas ({len(vids_d)})",
                    f"📄 Aulas em PDF ({len(pdfs_d)})",
                ]
            )

            with tab_sub:
                records = []
                for s in (subs or disc["subtopicos"]):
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

            with tab_vid:
                if vids_d:
                    _render_aulas_editor(
                        vids_d,
                        formato="video",
                        editor_key=f"pet_vid_{user_id}_{disc['id']}",
                        save_btn_label="💾 Salvar Videoaulas",
                    )
                else:
                    st.info("Nenhuma videoaula corresponde ao filtro de tipo atual.")

            with tab_pdf:
                if pdfs_d:
                    _render_aulas_editor(
                        pdfs_d,
                        formato="pdf",
                        editor_key=f"pet_pdf_{user_id}_{disc['id']}",
                        save_btn_label="💾 Salvar Aulas em PDF",
                    )
                _render_add_pdf_controls(
                    disc=disc,
                    top_num=0,
                    ementa="; ".join(s["titulo"] for s in disc.get("subtopicos", [])[:4]),
                    key_suffix=f"pet_{user_id}_{disc['id']}",
                )

if displayed == 0:
    st.warning("Nenhuma disciplina ou tópico encontrado com os filtros selecionados.")
