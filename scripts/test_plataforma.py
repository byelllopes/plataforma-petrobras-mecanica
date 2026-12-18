import os
import sys
import json
import pymupdf

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)

from app.db import (
    init_db,
    get_conn,
    load_edital,
    get_all_disciplinas,
    create_usuario,
    verify_usuario_pin,
    update_subtopico_progresso,
    save_resposta,
    update_caderno_erro,
    save_anotacao_disciplina,
    get_anotacao_disciplina,
    save_reporte_extracao,
    get_reportes_questao,
    checkpoint_db,
)
from app.utils.pdf_generator import gerar_apostila_pdf, load_teoria
from app.utils.explainer import gerar_explicacao_offline, resolve_gemini_api_key, resolve_gemini_model
from streamlit.testing.v1 import AppTest


def test_data_integrity():
    print("1) Validando JSON, SQLite, Teoria e Videoaulas...")
    init_db()
    edital = load_edital()
    discs = get_all_disciplinas(edital)
    assert len(discs) == 20, f"Esperado 20 disciplinas, achado {len(discs)}"

    with get_conn() as conn:
        n_provas = conn.execute("SELECT COUNT(*) FROM provas").fetchone()[0]
        n_q = conn.execute("SELECT COUNT(*) FROM questoes").fetchone()[0]
        n_gab = conn.execute("SELECT COUNT(*) FROM questoes WHERE gabarito IS NOT NULL").fetchone()[0]
        n_sub = conn.execute("SELECT COUNT(*) FROM progresso_subtopicos WHERE user_id = 1").fetchone()[0]
        n_vid = conn.execute("SELECT COUNT(*) FROM videoaulas").fetchone()[0]
        assert n_provas == 7, f"Esperado 7 provas, achado {n_provas}"
        assert n_q >= 450, f"Esperado >= 450 questoes, achado {n_q}"
        assert n_q == n_gab, f"Questoes sem gabarito: {n_q - n_gab}"
        expected_sub = sum(len(d.get("subtopicos", [])) for d in discs)
        assert n_sub == expected_sub, f"Esperado {expected_sub} subtopicos, achado {n_sub}"
        assert n_vid == 60, f"Esperado 60 videoaulas (3x20), achado {n_vid}"

    for d in discs:
        t = load_teoria(d["id"])
        assert t is not None and len(t.get("secoes", [])) >= 1, f"Teoria ausente para {d['id']}"
        assert len(d.get("videoaulas", [])) == 3, f"JSON sem 3 videoaulas em {d['id']}"
    print(f"   [OK] 7 provas | {n_q} questões (100% gabarito) | {n_sub} subtópicos | 60 videoaulas | 20 módulos teóricos")


def test_multiuser_and_caderno_erros():
    print("2) Validando Isolamento Multiusuário (PIN + Progresso) e Caderno de Erros Automático...")
    ok, msg, tmp_uid = create_usuario("__TesteAmigoQA__", "1234")
    assert ok and tmp_uid is not None, f"Falha ao criar usuário teste: {msg}"
    try:
        assert verify_usuario_pin(tmp_uid, "1234") is True
        assert verify_usuario_pin(tmp_uid, "9999") is False

        # Marcar teoria e anotação somente para o usuário temporário
        update_subtopico_progresso(tmp_uid, "termo_1_1", 1, 0, 0, 0, 0)
        save_anotacao_disciplina(tmp_uid, "termodinamica", "Nota privada do amigo")

        # Verificar que usuário 1 (João) NÃO foi afetado
        with get_conn() as conn:
            u1_teoria = conn.execute(
                "SELECT teoria_ok FROM progresso_subtopicos WHERE user_id = 1 AND subtopico_id = 'termo_1_1'"
            ).fetchone()["teoria_ok"]
            u2_teoria = conn.execute(
                "SELECT teoria_ok FROM progresso_subtopicos WHERE user_id = ? AND subtopico_id = 'termo_1_1'",
                (tmp_uid,),
            ).fetchone()["teoria_ok"]
            q_sample = conn.execute("SELECT id, gabarito FROM questoes WHERE anulada = 0 LIMIT 1").fetchone()
        assert u2_teoria == 1, "Progresso não salvo para usuário 2"
        assert get_anotacao_disciplina(tmp_uid, "termodinamica") == "Nota privada do amigo"
        assert get_anotacao_disciplina(1, "termodinamica") != "Nota privada do amigo"

        # Testar Caderno de Erros Automático:
        qid = q_sample["id"]
        save_resposta(tmp_uid, qid, "Z", acertou=0, anulada=0)
        with get_conn() as conn:
            e_row = conn.execute(
                "SELECT * FROM caderno_erros WHERE user_id = ? AND questao_id = ?", (tmp_uid, qid)
            ).fetchone()
            u1_err = conn.execute(
                "SELECT COUNT(*) FROM caderno_erros WHERE user_id = 1 AND questao_id = ?", (qid,)
            ).fetchone()[0]
        assert e_row is not None and e_row["resolvido"] == 0 and e_row["vezes_errou"] == 1
        assert u1_err == 0, "Erro do amigo vazou para usuário 1!"

        # Classificar motivo do erro
        update_caderno_erro(tmp_uid, qid, "Cálculo / Unidade", "Esqueci conversão para Kelvin")
        with get_conn() as conn:
            e_row2 = conn.execute(
                "SELECT motivo_erro, observacao FROM caderno_erros WHERE user_id = ? AND questao_id = ?", (tmp_uid, qid)
            ).fetchone()
        assert e_row2["motivo_erro"] == "Cálculo / Unidade"

        # Acertar na nova tentativa -> deve marcar resolvido = 1 automaticamente!
        save_resposta(tmp_uid, qid, q_sample["gabarito"], acertou=1, anulada=0)
        with get_conn() as conn:
            e_row3 = conn.execute(
                "SELECT resolvido FROM caderno_erros WHERE user_id = ? AND questao_id = ?", (tmp_uid, qid)
            ).fetchone()
        assert e_row3["resolvido"] == 1, "Caderno de Erros não marcou questão como superada ao acertar!"
        # Testar reporte de erro de extração (sem poluir o banco permanente)
        with get_conn() as conn:
            orig_rev = conn.execute(
                "SELECT revisao_pendente, motivo_revisao FROM questoes WHERE id = ?", (qid,)
            ).fetchone()
        rep_id = save_reporte_extracao(tmp_uid, qid, "Figura cortada, duplicada ou ausente", "Teste QA")
        reps = get_reportes_questao(qid)
        assert any(r["id"] == rep_id for r in reps), "Reporte não salvo corretamente"
        with get_conn() as conn:
            after_rev = conn.execute("SELECT revisao_pendente FROM questoes WHERE id = ?", (qid,)).fetchone()["revisao_pendente"]
            assert after_rev == 1, "Reporte não marcou revisao_pendente = 1"
            # Restaurar estado original da questão
            conn.execute(
                "UPDATE questoes SET revisao_pendente = ?, motivo_revisao = ? WHERE id = ?",
                (orig_rev["revisao_pendente"], orig_rev["motivo_revisao"], qid),
            )
            conn.execute("DELETE FROM reportes_extracao WHERE id = ?", (rep_id,))

        print("   [OK] Isolamento multiusuário, PIN, Caderno de Erros e Reporte de Extração validados!")
    finally:
        # Limpar usuário temporário (ON DELETE CASCADE limpa tudo dele!)
        with get_conn() as conn:
            conn.execute("DELETE FROM usuarios WHERE id = ?", (tmp_uid,))
        checkpoint_db()


def test_pdf_generation():
    print("3) Validando Geração de Apostilas PDF (fpdf2 + LaTeX + Perfil)...")
    edital = load_edital()
    discs = {d["id"]: d for d in get_all_disciplinas(edital)}
    pdf_bytes, out_path = gerar_apostila_pdf(
        discs["termodinamica"],
        videoaulas=discs["termodinamica"]["videoaulas"],
        notas_pessoais="Teste QA multiusuário.",
        nome_usuario="João",
    )
    assert len(pdf_bytes) > 15000
    doc = pymupdf.open(out_path)
    assert len(doc) >= 2
    doc.close()
    print(f"   [OK] {os.path.basename(out_path)} ({len(pdf_bytes)//1024} KB)")


def test_offline_explainer():
    print("4) Validando Explicação Passo a Passo Offline (Cebraspe e Cesgranrio)...")
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT q.*, p.orgao, p.ano, p.banca, p.formato
            FROM questoes q JOIN provas p ON p.id = q.prova_id
            WHERE q.disciplina_id IN ('termodinamica', 'mecanica_fluidos')
            LIMIT 4
            """
        ).fetchall()
    for r in rows:
        qd = dict(r)
        qd["alternativas"] = json.loads(qd["alternativas_json"] or "{}")
        exp = gerar_explicacao_offline(qd, qd["disciplina_id"])
        assert "Passo 1" in exp and "Passo 3" in exp
    print(f"   [OK] {len(rows)} explicações técnicas validadas sem erro")


def test_gemini_key_priority():
    print("4b) Validando prioridade isolada da GEMINI_API_KEY e ausência de persistência no DB...")
    prev_env = os.environ.get("GEMINI_API_KEY")
    try:
        # 1. Sessão sobrescreve ambiente
        os.environ["GEMINI_API_KEY"] = "ENV_KEY_TEST_ONLY"
        k, src = resolve_gemini_api_key(session_key="SESSION_KEY_TEST_ONLY")
        assert k == "SESSION_KEY_TEST_ONLY" and src == "sessao", f"Prioridade falhou: {k}, {src}"

        # 2. Sessão vazia cai para ambiente
        k, src = resolve_gemini_api_key(session_key="")
        assert k == "ENV_KEY_TEST_ONLY" and src == "ambiente", f"Fallback ambiente falhou: {k}, {src}"

        # 3. Sem sessão e sem ambiente cai para offline
        os.environ.pop("GEMINI_API_KEY", None)
        k, src = resolve_gemini_api_key(session_key="")
        assert k == "" and src == "offline", f"Fallback offline falhou: {k}, {src}"

        # 4. Validar modelo padrão e override via GEMINI_MODEL
        prev_model = os.environ.get("GEMINI_MODEL")
        try:
            os.environ.pop("GEMINI_MODEL", None)
            assert resolve_gemini_model() == "gemini-3.5-flash-lite", f"Modelo padrão inesperado: {resolve_gemini_model()}"
            os.environ["GEMINI_MODEL"] = "models/gemini-3.5-pro"
            assert resolve_gemini_model() == "gemini-3.5-pro", f"Override GEMINI_MODEL falhou: {resolve_gemini_model()}"
        finally:
            if prev_model is not None:
                os.environ["GEMINI_MODEL"] = prev_model
            else:
                os.environ.pop("GEMINI_MODEL", None)

        # 5. Garantir que nenhuma chave de teste foi gravada no SQLite
        with get_conn() as conn:
            tables = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
            for t in tables:
                rows = conn.execute(f"SELECT * FROM {t}").fetchall()
                blob = str([tuple(r) for r in rows])
                assert "SESSION_KEY_TEST_ONLY" not in blob and "ENV_KEY_TEST_ONLY" not in blob, f"Vazamento em {t}"
        print("   [OK] Prioridade (sessão > ambiente > offline) e zero persistência no SQLite validadas!")
    finally:
        if prev_env is not None:
            os.environ["GEMINI_API_KEY"] = prev_env
        else:
            os.environ.pop("GEMINI_API_KEY", None)


def test_streamlit_pages():
    print("5) Validando renderização de TODAS as 5 páginas Streamlit via AppTest...")
    pages = [
        "app/Home.py",
        "app/pages/1_Edital_Verticalizado.py",
        "app/pages/2_Sala_de_Aula.py",
        "app/pages/3_Banco_de_Questoes.py",
        "app/pages/4_Guia_Normas_e_Formulas.py",
    ]
    for p in pages:
        at = AppTest.from_file(os.path.join(BASE_DIR, p), default_timeout=30)
        at.run()
        assert not at.exception, f"Erro em {p}: {at.exception}"
        print(f"   [OK] {p} renderizou sem exceções!")


if __name__ == "__main__":
    test_data_integrity()
    test_multiuser_and_caderno_erros()
    test_pdf_generation()
    test_offline_explainer()
    test_gemini_key_priority()
    test_streamlit_pages()
    checkpoint_db()
    print("\n=== TODOS OS TESTES PASSARAM COM SUCESSO! ===")
