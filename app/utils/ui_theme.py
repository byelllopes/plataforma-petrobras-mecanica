import streamlit as st
from app.db import (
    CONCURSO_DEFAULT,
    CONCURSOS,
    get_concurso_info,
    get_concurso_progress_summary,
    format_hours_short,
    init_db,
    list_usuarios,
    create_usuario,
    verify_usuario_pin,
)
from app.utils.explainer import resolve_gemini_api_key, SESSION_KEY_NAME


CUSTOM_CSS = """
<style>
    /* Header Hero Petrobras Industrial */
    .hero-banner {
        background: linear-gradient(135deg, #0F172A 0%, #1E293B 60%, #064E3B 100%);
        border-left: 6px solid #FDC82F;
        border-radius: 12px;
        padding: 1.4rem 1.8rem;
        color: #FFFFFF;
        margin-bottom: 1.4rem;
        box-shadow: 0 4px 16px rgba(15, 23, 42, 0.14);
    }
    .hero-banner.sefaz {
        background: linear-gradient(135deg, #0F172A 0%, #1E3A5F 60%, #0C4A6E 100%);
        border-left: 6px solid #38BDF8;
    }
    .hero-banner h1 {
        color: #FFFFFF !important;
        font-size: 1.65rem !important;
        margin: 0 0 0.35rem 0 !important;
        letter-spacing: -0.01em;
    }
    .hero-banner p {
        color: #CBD5E1;
        margin: 0;
        font-size: 0.95rem;
    }
    .hero-badge {
        display: inline-block;
        background: rgba(253, 200, 47, 0.18);
        color: #FDC82F;
        border: 1px solid rgba(253, 200, 47, 0.45);
        padding: 2px 10px;
        border-radius: 999px;
        font-size: 0.75rem;
        font-weight: 700;
        letter-spacing: 0.04em;
        margin-bottom: 0.5rem;
    }
    .hero-banner.sefaz .hero-badge {
        background: rgba(56, 189, 248, 0.18);
        color: #7DD3FC;
        border: 1px solid rgba(56, 189, 248, 0.45);
    }

    /* Metric cards */
    div[data-testid="stMetric"] {
        background-color: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-top: 3px solid #008542;
        border-radius: 10px;
        padding: 0.85rem 1rem;
        box-shadow: 0 1px 4px rgba(15, 23, 42, 0.05);
    }

    /* Equation card */
    .eq-card {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-left: 4px solid #008542;
        border-radius: 8px;
        padding: 0.85rem 1.1rem;
        margin: 0.6rem 0;
        box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
    }
    .eq-title {
        font-weight: 700;
        color: #0F172A;
        font-size: 0.93rem;
        margin-bottom: 0.3rem;
    }
    .eq-desc {
        color: #475569;
        font-size: 0.84rem;
        font-style: italic;
        margin-top: 0.25rem;
    }

    /* Alert / Trap box */
    .trap-box {
        background: #FFFBEB;
        border: 1px solid #FDE68A;
        border-left: 4px solid #D97706;
        border-radius: 8px;
        padding: 0.75rem 1rem;
        margin: 0.45rem 0;
        color: #78350F;
        font-size: 0.92rem;
    }

    /* Norm badge card */
    .norm-header {
        background: linear-gradient(90deg, #0F172A 0%, #1E3A5F 100%);
        color: #FFFFFF;
        border-left: 5px solid #FDC82F;
        border-radius: 8px;
        padding: 0.85rem 1.2rem;
        margin-bottom: 0.9rem;
    }
    .norm-header h3 {
        color: #FFFFFF !important;
        margin: 0 0 0.2rem 0 !important;
    }
    .norm-header span {
        color: #CBD5E1;
        font-size: 0.88rem;
    }

    /* Question card */
    .q-header {
        background: #F1F5F9;
        border: 1px solid #CBD5E1;
        border-radius: 8px;
        padding: 0.65rem 1rem;
        margin-bottom: 0.8rem;
        display: flex;
        flex-wrap: wrap;
        gap: 0.5rem;
        align-items: center;
        font-size: 0.85rem;
    }
    .tag-pill {
        display: inline-block;
        padding: 2px 9px;
        border-radius: 6px;
        font-weight: 600;
        font-size: 0.78rem;
    }
    .tag-cebraspe { background: #DBEAFE; color: #1E40AF; }
    .tag-cesgranrio { background: #DCFCE7; color: #166534; }
    .tag-orgao { background: #FEF3C7; color: #92400E; }
    .tag-disc { background: #E2E8F0; color: #0F172A; }
    .tag-anulada { background: #FEE2E2; color: #991B1B; }
    .tag-erro { background: #FEE2E2; color: #991B1B; }
    .tag-superado { background: #DCFCE7; color: #166534; }
    .tag-revisao { background: #FEF3C7; color: #92400E; border: 1px solid #F59E0B; }
    .tag-teoria { background: #E0F2FE; color: #0369A1; }
    .tag-exercicios { background: #DCFCE7; color: #166534; }
    .tag-simulado { background: #FEF3C7; color: #92400E; }
    .tag-atualizacao { background: #EDE9FE; color: #5B21B6; }
    .tag-inativa { background: #F1F5F9; color: #64748B; border: 1px dashed #94A3B8; }

    /* Enunciado uniforme (evita quebrar 1ª frase como título desconexo) */
    .enunciado-box {
        background: #FFFFFF;
        color: #0F172A;
        font-size: 1.03rem;
        line-height: 1.62;
        padding: 0.45rem 0.2rem 0.75rem 0.2rem;
        white-space: pre-line;
    }

    /* Limitar altura das figuras de questões para evitar distorção/overflow */
    div[data-testid="stImage"] img {
        max-height: 440px !important;
        width: auto !important;
        max-width: 100% !important;
        object-fit: contain !important;
        border: 1px solid #E2E8F0;
        border-radius: 8px;
        background: #FFFFFF;
        padding: 4px;
    }

    /* Onboarding Day-1 card */
    .onboarding-card {
        background: linear-gradient(135deg, #F0FDF4 0%, #FFFFFF 65%, #FFFBEB 100%);
        border: 1px solid #BBF7D0;
        border-left: 5px solid #008542;
        border-radius: 10px;
        padding: 1rem 1.25rem;
        margin-bottom: 0.75rem;
        box-shadow: 0 2px 8px rgba(0, 133, 66, 0.07);
    }
    .onboarding-card h4 {
        color: #064E3B !important;
        margin: 0 0 0.35rem 0 !important;
        font-size: 1.05rem !important;
    }
    .onboarding-card p {
        color: #1E293B;
        margin: 0;
        font-size: 0.91rem;
        line-height: 1.45;
    }
    .step-pill {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-top: 3px solid #008542;
        border-radius: 8px;
        padding: 0.75rem 0.9rem;
        height: 100%;
    }
    .step-pill b {
        color: #064E3B;
    }

    /* Sidebar polish */
    section[data-testid="stSidebar"] {
        background-color: #0F172A;
        color: #F8FAFC;
    }
    section[data-testid="stSidebar"] * {
        color: #E2E8F0;
    }
    section[data-testid="stSidebar"] input,
    section[data-testid="stSidebar"] div[data-baseweb="select"] > div {
        color: #0F172A !important;
        background-color: #F8FAFC !important;
    }
    section[data-testid="stSidebar"] div[data-baseweb="select"] * {
        color: #0F172A !important;
    }
    section[data-testid="stSidebar"] div[data-baseweb="select"] svg,
    section[data-testid="stSidebar"] div[data-baseweb="input"] svg {
        fill: #0F172A !important;
        color: #0F172A !important;
    }
    section[data-testid="stSidebar"] [data-testid="stAlert"],
    section[data-testid="stSidebar"] [data-testid="stAlert"] > div,
    section[data-testid="stSidebar"] [data-testid="stAlertContainer"],
    section[data-testid="stSidebar"] .stAlert,
    section[data-testid="stSidebar"] [role="alert"] {
        background-color: #064E3B !important;
        border: 1px solid #10B981 !important;
        color: #ECFDF5 !important;
    }
    section[data-testid="stSidebar"] [data-testid="stAlert"] p,
    section[data-testid="stSidebar"] [data-testid="stAlert"] span,
    section[data-testid="stSidebar"] [data-testid="stAlert"] div,
    section[data-testid="stSidebar"] [data-testid="stAlert"] svg {
        color: #ECFDF5 !important;
        fill: #ECFDF5 !important;
    }
    section[data-testid="stSidebar"] [data-testid="stAlert"] div {
        background-color: #064E3B !important;
    }
    section[data-testid="stSidebar"] code {
        background-color: #1E293B !important;
        color: #38BDF8 !important;
        border: 1px solid #334155 !important;
        padding: 1px 6px !important;
        border-radius: 5px !important;
    }
    section[data-testid="stSidebar"] button {
        color: #0F172A !important;
        background-color: #E2E8F0 !important;
        border: none !important;
    }
</style>
"""


def inject_theme():
    init_db()
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


def get_active_concurso_id() -> str:
    cid = st.session_state.get("concurso_id", CONCURSO_DEFAULT)
    if cid not in CONCURSOS:
        cid = CONCURSO_DEFAULT
        st.session_state["concurso_id"] = cid
    return cid


def get_quick_stats(user_id: int, concurso_id: str = None) -> dict:
    cid = concurso_id or get_active_concurso_id()
    return get_concurso_progress_summary(user_id, cid)


def render_sidebar() -> dict:
    """
    Renderiza a barra lateral com seletor/cadastro multiusuário (com PIN opcional),
    seletor de Concurso / Trilha Ativa (Petrobras | SEFAZ-BA), indicadores dinâmicos
    de progresso e configuração isolada de GEMINI_API_KEY por sessão.
    Retorna o dicionário do usuário ativo (`id`, `nome`, `tem_pin`).
    """
    usuarios = list_usuarios()
    user_ids = [u["id"] for u in usuarios]
    user_map = {u["id"]: u for u in usuarios}

    if "usuario_ativo_id" not in st.session_state or st.session_state["usuario_ativo_id"] not in user_map:
        st.session_state["usuario_ativo_id"] = user_ids[0]
    if "unlocked_users" not in st.session_state:
        st.session_state["unlocked_users"] = set()
    if "concurso_id" not in st.session_state or st.session_state["concurso_id"] not in CONCURSOS:
        st.session_state["concurso_id"] = CONCURSO_DEFAULT

    concurso_id = st.session_state["concurso_id"]
    cinfo = get_concurso_info(concurso_id)
    concurso_opts = list(CONCURSOS.keys())

    with st.sidebar:
        st.markdown(
            f"""
            <div style="padding: 0.3rem 0 0.7rem 0; border-bottom: 1px solid #334155; margin-bottom: 0.75rem;">
                <div style="color:#FDC82F; font-size:0.72rem; font-weight:700; letter-spacing:0.08em;">{cinfo['sigla']}</div>
                <div style="color:#FFFFFF; font-size:1.10rem; font-weight:800; line-height:1.25; margin-top:2px;">
                    {cinfo['titulo_sidebar']}<br/><span style="color:{cinfo['cor_destaque']};">{cinfo['subtitulo_sidebar']}</span>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # ===================== SELETOR DE PERFIL (MULTIUSUÁRIO) =====================
        st.markdown("**👤 Perfil de Estudo Ativo**")
        sel_uid = st.selectbox(
            "Selecionar estudante",
            options=user_ids,
            index=user_ids.index(st.session_state["usuario_ativo_id"]),
            format_func=lambda uid: f"{'🔒 ' if user_map[uid]['tem_pin'] else '👤 '}{user_map[uid]['nome']}",
            label_visibility="collapsed",
            key="sidebar_user_select",
        )
        if sel_uid != st.session_state["usuario_ativo_id"]:
            st.session_state["usuario_ativo_id"] = sel_uid
            st.rerun()

        active_user = user_map[sel_uid]
        is_locked = bool(active_user["tem_pin"]) and (sel_uid not in st.session_state["unlocked_users"])

        if is_locked:
            pin_try = st.text_input("Digite o PIN do perfil", type="password", max_chars=6, key=f"pin_in_{sel_uid}")
            if st.button("🔓 Desbloquear Perfil", key=f"btn_unlock_{sel_uid}", width="stretch"):
                if verify_usuario_pin(sel_uid, pin_try):
                    st.session_state["unlocked_users"].add(sel_uid)
                    st.toast(f"Bem-vindo(a), {active_user['nome']}!", icon="🔓")
                    st.rerun()
                else:
                    st.error("PIN incorreto.")

        # Cadastro rápido de novo amigo
        with st.expander("➕ Criar Novo Perfil / Amigo", expanded=False):
            new_name = st.text_input("Nome ou apelido", placeholder="Ex: Carlos, Ana...", key="new_user_name")
            new_pin = st.text_input(
                "PIN (opcional, 4–6 dígitos)",
                type="password",
                max_chars=6,
                placeholder="Deixe vazio para acesso livre",
                key="new_user_pin",
            )
            if st.button("Criar Perfil", key="btn_create_user", width="stretch"):
                ok, msg, new_id = create_usuario(new_name, new_pin)
                if ok and new_id is not None:
                    st.session_state["usuario_ativo_id"] = new_id
                    if new_pin.strip():
                        st.session_state["unlocked_users"].add(new_id)
                    st.toast(msg, icon="🎉")
                    st.rerun()
                else:
                    st.error(msg)

        # ===================== SELETOR DE CONCURSO / TRILHA ATIVA =====================
        st.markdown("**🎯 Concurso / Trilha Ativa**")
        sel_cid = st.selectbox(
            "Concurso / Trilha Ativa",
            options=concurso_opts,
            index=concurso_opts.index(concurso_id),
            format_func=lambda cid: CONCURSOS[cid]["nome"],
            label_visibility="collapsed",
            key="sidebar_concurso_select",
        )
        if sel_cid != st.session_state["concurso_id"]:
            st.session_state["concurso_id"] = sel_cid
            # Limpar filtros efêmeros de página para evitar disciplinas de outro concurso
            for stale_key in ("q_selected_id", "q_idx", "q_nav_input", "q_filter_disc", "sala_disciplina_id"):
                st.session_state.pop(stale_key, None)
            st.rerun()

        st.divider()

        # Estatísticas individuais dinâmicas do perfil + concurso ativo
        stats = get_quick_stats(active_user["id"], sel_cid)
        st.markdown(f"**Progresso ({active_user['nome']}):** `{stats['pct_geral']}%`")
        st.progress(min(1.0, stats["pct_geral"] / 100.0))

        if stats["horas_totais_seg"] > 0:
            st.markdown(
                f"<div style='font-size:0.81rem; color:#CBD5E1; margin-bottom:0.45rem;'>"
                f"⏱️ Horas: <b>{format_hours_short(stats['horas_estudadas_seg'])}</b> / "
                f"{format_hours_short(stats['horas_totais_seg'])} (<code>{stats['pct_horas']}%</code>)<br/>"
                f"🎬 Aulas: <b>{stats['aulas_concluidas']}</b> / {stats['aulas_totais']}"
                f"</div>",
                unsafe_allow_html=True,
            )

        if stats["rev_vencidas"] > 0:
            st.warning(f"⏰ **{stats['rev_vencidas']} revisões** pendentes hoje!")
        else:
            st.success("✅ Sem revisões atrasadas hoje.")

        if stats["erros_pendentes"] > 0:
            st.error(f"📕 **{stats['erros_pendentes']} erros** no Caderno de Erros")

        st.markdown(
            f"<div style='font-size:0.82rem; color:#94A3B8; margin-top:0.4rem;'>"
            f"📚 Questões do concurso: <b>{stats['total_questoes_banco']}</b><br/>"
            f"🎯 Suas respostas: <b>{stats['total_respostas']}</b> ({stats['taxa_acerto']}% acerto)"
            f"</div>",
            unsafe_allow_html=True,
        )

        st.divider()
        st.markdown("**🤖 IA Opcional (Chave por Sessão)**")
        st.text_input(
            "Sua GEMINI_API_KEY (opcional)",
            type="password",
            key=SESSION_KEY_NAME,
            placeholder="Cole sua chave AIza...",
            help="Fica salva apenas na memória desta sessão do navegador (nunca no banco de dados ou no Git).",
        )

        _, key_origin = resolve_gemini_api_key()
        if key_origin == "sessao":
            st.caption("🟢 Usando sua chave pessoal desta sessão")
        elif key_origin in ("ambiente", "secrets"):
            st.caption("🟡 Usando chave do ambiente/servidor (cole a sua acima para usar sua própria cota)")
        else:
            st.caption("⚪ Modo Offline Técnico Guiado ativo")

        with st.expander("🔑 Como pegar e inserir sua chave", expanded=False):
            st.markdown(
                "1. Acesse o **Google AI Studio** ([aistudio.google.com](https://aistudio.google.com)) com sua conta Google e clique em **Get API key** / **Criar chave de API**.\n"
                "2. Copie a chave gerada e cole no campo **Sua GEMINI_API_KEY (opcional)** acima.\n"
                "3. Use o botão de explicação por IA nas questões — a chave fica ativa apenas nesta sessão do navegador e não usa a cota de outros usuários."
            )

    if is_locked:
        st.warning(
            f"🔒 O perfil **{active_user['nome']}** está protegido por PIN. "
            "Digite o PIN na barra lateral esquerda para acessar seu progresso, anotações e histórico individual, "
            "ou troque para outro perfil."
        )
        st.stop()

    return active_user
