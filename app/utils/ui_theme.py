import os
from datetime import date
import streamlit as st
from app.db import (
    get_conn,
    init_db,
    list_usuarios,
    get_usuario_by_id,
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


def get_quick_stats(user_id: int) -> dict:
    hoje = date.today().isoformat()
    with get_conn() as conn:
        prog = conn.execute(
            """
            SELECT
                COUNT(*) AS total_sub,
                SUM(teoria_ok) AS teoria_ok,
                SUM(rev_24h_ok) AS rev24_ok,
                SUM(rev_7d_ok) AS rev7_ok,
                SUM(rev_30d_ok) AS rev30_ok,
                SUM(questoes_ok) AS q_ok,
                SUM(CASE WHEN proxima_revisao IS NOT NULL AND proxima_revisao != 'CONCLUIDO' AND proxima_revisao <= ? THEN 1 ELSE 0 END) AS rev_vencidas
            FROM progresso_subtopicos
            WHERE user_id = ?
            """,
            (hoje, user_id),
        ).fetchone()

        q_stats = conn.execute(
            """
            SELECT
                (SELECT COUNT(*) FROM questoes) AS total_questoes,
                COUNT(*) AS total_respostas,
                SUM(acertou) AS total_acertos
            FROM respostas_usuario
            WHERE user_id = ?
            """,
            (user_id,),
        ).fetchone()

        erros_pend = conn.execute(
            "SELECT COUNT(*) FROM caderno_erros WHERE user_id = ? AND resolvido = 0",
            (user_id,),
        ).fetchone()[0]

    total_sub = prog["total_sub"] or 1
    pontos_max = total_sub * 5
    pontos_atuais = (
        (prog["teoria_ok"] or 0)
        + (prog["rev24_ok"] or 0)
        + (prog["rev7_ok"] or 0)
        + (prog["rev30_ok"] or 0)
        + (prog["q_ok"] or 0)
    )
    pct_geral = round(100.0 * pontos_atuais / pontos_max, 1)
    pct_teoria = round(100.0 * (prog["teoria_ok"] or 0) / total_sub, 1)
    tot_resp = q_stats["total_respostas"] or 0
    tot_acert = q_stats["total_acertos"] or 0
    taxa_acerto = round(100.0 * tot_acert / tot_resp, 1) if tot_resp else 0.0

    return {
        "total_subtopicos": total_sub,
        "teoria_ok": prog["teoria_ok"] or 0,
        "pct_teoria": pct_teoria,
        "pct_geral": pct_geral,
        "rev_vencidas": prog["rev_vencidas"] or 0,
        "erros_pendentes": erros_pend or 0,
        "total_questoes_banco": q_stats["total_questoes"] or 0,
        "total_respostas": tot_resp,
        "total_acertos": tot_acert,
        "taxa_acerto": taxa_acerto,
    }


def render_sidebar() -> dict:
    """
    Renderiza a barra lateral com seletor/cadastro multiusuário (com PIN opcional),
    indicadores individuais de progresso e configuração opcional de Gemini API.
    Retorna o dicionário do usuário ativo (`id`, `nome`, `tem_pin`).
    """
    usuarios = list_usuarios()
    user_ids = [u["id"] for u in usuarios]
    user_map = {u["id"]: u for u in usuarios}

    if "usuario_ativo_id" not in st.session_state or st.session_state["usuario_ativo_id"] not in user_map:
        st.session_state["usuario_ativo_id"] = user_ids[0]
    if "unlocked_users" not in st.session_state:
        st.session_state["unlocked_users"] = set()

    with st.sidebar:
        st.markdown(
            """
            <div style="padding: 0.3rem 0 0.7rem 0; border-bottom: 1px solid #334155; margin-bottom: 0.75rem;">
                <div style="color:#FDC82F; font-size:0.72rem; font-weight:700; letter-spacing:0.08em;">PETROBRAS • ÊNF. 14</div>
                <div style="color:#FFFFFF; font-size:1.10rem; font-weight:800; line-height:1.25; margin-top:2px;">
                    Eng. Equipamentos Jr.<br/><span style="color:#4ADE80;">Mecânica</span>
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

        st.divider()

        # Estatísticas individuais do perfil ativo
        stats = get_quick_stats(active_user["id"])
        st.markdown(f"**Progresso ({active_user['nome']}):** `{stats['pct_geral']}%`")
        st.progress(min(1.0, stats["pct_geral"] / 100.0))

        if stats["rev_vencidas"] > 0:
            st.warning(f"⏰ **{stats['rev_vencidas']} revisões** pendentes hoje!")
        else:
            st.success("✅ Sem revisões atrasadas hoje.")

        if stats["erros_pendentes"] > 0:
            st.error(f"📕 **{stats['erros_pendentes']} erros** no Caderno de Erros")

        st.markdown(
            f"<div style='font-size:0.82rem; color:#94A3B8; margin-top:0.4rem;'>"
            f"📚 Banco compartilhado: <b>{stats['total_questoes_banco']}</b> questões<br/>"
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
