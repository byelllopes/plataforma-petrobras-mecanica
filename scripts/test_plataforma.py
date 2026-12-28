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
    set_aula_progresso,
    add_custom_pdf_aula,
    get_concurso_progress_summary,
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
    print("1) Validando Migração Multi-Concurso, Petrobras (sem perda) e SEFAZ-BA...")
    init_db()
    edital_pet = load_edital("petrobras_mecanica")
    discs_pet = get_all_disciplinas(edital_pet, "petrobras_mecanica")
    assert len(discs_pet) == 20, f"Esperado 20 disciplinas Petrobras, achado {len(discs_pet)}"

    edital_sf = load_edital("sefaz_ba")
    discs_sf = get_all_disciplinas(edital_sf, "sefaz_ba")
    assert len(discs_sf) == 13, f"Esperado 13 disciplinas SEFAZ-BA, achado {len(discs_sf)}"

    blocos_sf = set(d["bloco"] for d in discs_sf)
    expected_blocos = {
        "Básicos & Exatas",
        "Direito & Legislação",
        "Núcleo Fiscal",
        "Contabilidade, Gestão & TI",
        "Bônus (Opcional)",
    }
    assert blocos_sf == expected_blocos, f"Blocos SEFAZ-BA inesperados: {blocos_sf}"

    with get_conn() as conn:
        # Preservação 100% Petrobras
        n_provas = conn.execute("SELECT COUNT(*) FROM provas WHERE concurso_id = 'petrobras_mecanica'").fetchone()[0]
        n_q = conn.execute("SELECT COUNT(*) FROM questoes WHERE concurso_id = 'petrobras_mecanica'").fetchone()[0]
        n_gab = conn.execute("SELECT COUNT(*) FROM questoes WHERE concurso_id = 'petrobras_mecanica' AND gabarito IS NOT NULL").fetchone()[0]
        n_sub_pet = conn.execute("SELECT COUNT(*) FROM progresso_subtopicos WHERE user_id = 1 AND concurso_id = 'petrobras_mecanica'").fetchone()[0]
        n_vid = conn.execute("SELECT COUNT(*) FROM videoaulas WHERE concurso_id = 'petrobras_mecanica'").fetchone()[0]
        assert n_provas == 7, f"Esperado 7 provas, achado {n_provas}"
        assert n_q >= 450, f"Esperado >= 450 questoes, achado {n_q}"
        assert n_q == n_gab, f"Questoes sem gabarito: {n_q - n_gab}"
        expected_sub_pet = sum(len(d.get("subtopicos", [])) for d in discs_pet)
        assert n_sub_pet == expected_sub_pet, f"Esperado {expected_sub_pet} subtopicos Petrobras, achado {n_sub_pet}"
        assert n_vid == 60, f"Esperado 60 videoaulas Petrobras (3x20), achado {n_vid}"

        # Validação SEFAZ-BA + trilha_aulas
        n_sub_sf = conn.execute("SELECT COUNT(*) FROM progresso_subtopicos WHERE user_id = 1 AND concurso_id = 'sefaz_ba'").fetchone()[0]
        expected_sub_sf = sum(len(d.get("subtopicos", [])) for d in discs_sf)
        assert n_sub_sf == expected_sub_sf, f"Esperado {expected_sub_sf} tópicos SEFAZ-BA, achado {n_sub_sf}"

        sf_ativas = conn.execute("SELECT COUNT(*) FROM trilha_aulas WHERE concurso_id = 'sefaz_ba' AND ativa = 1").fetchone()[0]
        sf_inativas = conn.execute("SELECT COUNT(*) FROM trilha_aulas WHERE concurso_id = 'sefaz_ba' AND ativa = 0").fetchone()[0]
        pet_trilha_v = conn.execute("SELECT COUNT(*) FROM trilha_aulas WHERE concurso_id = 'petrobras_mecanica' AND formato = 'video'").fetchone()[0]
        pet_trilha_p = conn.execute("SELECT COUNT(*) FROM trilha_aulas WHERE concurso_id = 'petrobras_mecanica' AND formato = 'pdf'").fetchone()[0]
        mat_fin_aulas = conn.execute("SELECT COUNT(*) FROM trilha_aulas WHERE concurso_id = 'sefaz_ba' AND disciplina_id = 'sefaz_matematica_financeira' AND ativa = 1").fetchone()[0]

        assert sf_ativas > 1400, f"Esperado >1400 aulas ativas SEFAZ-BA, achado {sf_ativas}"
        assert sf_inativas >= 10, f"Esperado aulas inativas/em produção filtradas, achado {sf_inativas}"
        assert pet_trilha_v == 60 and pet_trilha_p == 20, f"Esperado 60 vídeos + 20 PDFs Petrobras, achado {pet_trilha_v}/{pet_trilha_p}"
        assert mat_fin_aulas == 0, "Matemática Financeira deve iniciar sem aulas para controle manual"

    for d in discs_pet:
        t = load_teoria(d["id"])
        assert t is not None and len(t.get("secoes", [])) >= 1, f"Teoria ausente para {d['id']}"
        assert len(d.get("videoaulas", [])) == 3, f"JSON sem 3 videoaulas em {d['id']}"
    print(
        f"   [OK] Petrobras intacta ({n_q} questões, {n_sub_pet} subtópicos, 60 vídeos + 20 PDFs) | "
        f"SEFAZ-BA ({len(discs_sf)} disciplinas, {n_sub_sf} tópicos, {sf_ativas} aulas ativas / {sf_inativas} inativas)"
    )


def test_multiuser_and_caderno_erros():
    print("2) Validando Isolamento Multiusuário (PIN + Progresso) e Caderno de Erros Automático...")
    ok, msg, tmp_uid = create_usuario("__TesteAmigoQA__", "1234")
    assert ok and tmp_uid is not None, f"Falha ao criar usuário teste: {msg}"
    try:
        assert verify_usuario_pin(tmp_uid, "1234") is True
        assert verify_usuario_pin(tmp_uid, "9999") is False

        update_subtopico_progresso(tmp_uid, "termo_1_1", 1, 0, 0, 0, 0)
        save_anotacao_disciplina(tmp_uid, "termodinamica", "Nota privada do amigo", concurso_id="petrobras_mecanica")

        with get_conn() as conn:
            u2_teoria = conn.execute(
                "SELECT teoria_ok FROM progresso_subtopicos WHERE user_id = ? AND subtopico_id = 'termo_1_1'",
                (tmp_uid,),
            ).fetchone()["teoria_ok"]
            q_sample = conn.execute("SELECT id, gabarito FROM questoes WHERE anulada = 0 LIMIT 1").fetchone()
        assert u2_teoria == 1, "Progresso não salvo para usuário 2"
        assert get_anotacao_disciplina(tmp_uid, "termodinamica") == "Nota privada do amigo"
        assert get_anotacao_disciplina(1, "termodinamica") != "Nota privada do amigo"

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

        update_caderno_erro(tmp_uid, qid, "Cálculo / Unidade", "Esqueci conversão para Kelvin")
        with get_conn() as conn:
            e_row2 = conn.execute(
                "SELECT motivo_erro, observacao FROM caderno_erros WHERE user_id = ? AND questao_id = ?", (tmp_uid, qid)
            ).fetchone()
        assert e_row2["motivo_erro"] == "Cálculo / Unidade"

        save_resposta(tmp_uid, qid, q_sample["gabarito"], acertou=1, anulada=0)
        with get_conn() as conn:
            e_row3 = conn.execute(
                "SELECT resolvido FROM caderno_erros WHERE user_id = ? AND questao_id = ?", (tmp_uid, qid)
            ).fetchone()
        assert e_row3["resolvido"] == 1, "Caderno de Erros não marcou questão como superada ao acertar!"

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
            conn.execute(
                "UPDATE questoes SET revisao_pendente = ?, motivo_revisao = ? WHERE id = ?",
                (orig_rev["revisao_pendente"], orig_rev["motivo_revisao"], qid),
            )
            conn.execute("DELETE FROM reportes_extracao WHERE id = ?", (rep_id,))

        print("   [OK] Isolamento multiusuário, PIN, Caderno de Erros e Reporte de Extração validados!")
    finally:
        with get_conn() as conn:
            conn.execute("DELETE FROM usuarios WHERE id = ?", (tmp_uid,))
        checkpoint_db()


def test_multiconcurso_trilha_aulas():
    print("2b) Validando Trilha de Aulas Multi-Concurso (Horas, Exclusão de Bônus e Controle Manual)...")
    ok, msg, tmp_uid = create_usuario("__TesteMultiConcursoQA__", "")
    assert ok and tmp_uid is not None, f"Falha ao criar usuário teste multi-concurso: {msg}"
    custom_pdf_id = None
    try:
        # 1. Estado inicial zerado na SEFAZ-BA
        s0 = get_concurso_progress_summary(tmp_uid, "sefaz_ba")
        assert s0["pct_geral"] == 0.0 and s0["horas_estudadas_seg"] == 0
        assert s0["horas_totais_seg"] > 700 * 3600, f"Carga horária meta esperada >700h, achado {s0['horas_totais_seg']}"

        # 2. Marcar todas as aulas do bloco Bônus -> NÃO pode alterar pct_geral nem horas meta!
        with get_conn() as conn:
            bonus_aulas = conn.execute(
                "SELECT id FROM trilha_aulas WHERE concurso_id = 'sefaz_ba' AND bloco = 'Bônus (Opcional)' AND ativa = 1"
            ).fetchall()
        assert len(bonus_aulas) > 0
        for a in bonus_aulas:
            set_aula_progresso(tmp_uid, a["id"], 1, "Aula bônus concluída")

        s_bonus = get_concurso_progress_summary(tmp_uid, "sefaz_ba")
        assert s_bonus["pct_geral"] == 0.0, f"Bloco Bônus vazou para % do Edital: {s_bonus['pct_geral']}"
        assert s_bonus["horas_estudadas_seg"] == 0, "Bloco Bônus vazou para horas meta!"
        assert s_bonus["bonus_stats"]["pct"] == 100.0, "Bloco Bônus deveria estar 100% em bonus_stats"

        # 3. Marcar aulas de Direito Constitucional Tópico 1 -> calcula progresso do tópico e horas automaticamente
        with get_conn() as conn:
            dc_t1 = conn.execute(
                """
                SELECT id, duracao_seg FROM trilha_aulas
                WHERE concurso_id = 'sefaz_ba' AND disciplina_id = 'sefaz_direito_constitucional'
                  AND topico_numero = 1 AND ativa = 1
                """
            ).fetchall()
        assert len(dc_t1) >= 3
        for a in dc_t1:
            set_aula_progresso(tmp_uid, a["id"], 1, "OK QA")
        expected_dur = sum(int(a["duracao_seg"] or 0) for a in dc_t1)

        s_dc = get_concurso_progress_summary(tmp_uid, "sefaz_ba")
        assert s_dc["horas_estudadas_seg"] == expected_dur, "Horas estudadas não bateram"
        assert s_dc["pct_geral"] > 0.0 and s_dc["aulas_concluidas"] == len(dc_t1)

        # 4. Controle manual em Matemática Financeira (sem aulas) -> 100% quando os 5 checkboxes marcados
        update_subtopico_progresso(tmp_uid, "sefaz_matematica_financeira_t1", 1, 1, 1, 1, 1, "Estudado via livro")
        s_mf = get_concurso_progress_summary(tmp_uid, "sefaz_ba")
        mf_disc = next(d for d in s_mf["disciplinas"] if d["disciplina_id"] == "sefaz_matematica_financeira")
        assert mf_disc["progresso_pct"] == 100.0, f"Controle manual falhou: {mf_disc['progresso_pct']}"

        # 5. Cadastro de Aula em PDF customizada
        custom_pdf_id = add_custom_pdf_aula(
            concurso_id="sefaz_ba",
            bloco="Direito & Legislação",
            disciplina="Direito Constitucional",
            disciplina_id="sefaz_direito_constitucional",
            topico_numero=1,
            topico_ementa="Princípios fundamentais",
            titulo="PDF QA Temporário",
            professor="Prof. QA",
            tag_tipo="teoria",
        )
        assert custom_pdf_id > 0

        # 6. Marcar 1 vídeo da Petrobras -> incrementa horas estudadas da Petrobras sem mexer na SEFAZ-BA
        with get_conn() as conn:
            pet_vid = conn.execute(
                "SELECT id, duracao_seg FROM trilha_aulas WHERE concurso_id = 'petrobras_mecanica' AND formato = 'video' AND duracao_seg > 0 LIMIT 1"
            ).fetchone()
        set_aula_progresso(tmp_uid, pet_vid["id"], 1, "Assistido")
        s_pet = get_concurso_progress_summary(tmp_uid, "petrobras_mecanica")
        assert s_pet["horas_estudadas_seg"] == int(pet_vid["duracao_seg"])
        assert s_pet["aulas_concluidas"] == 1

        print("   [OK] Trilha de aulas, horas estudadas, exclusão do Bônus, PDF custom e controle manual validados!")
    finally:
        with get_conn() as conn:
            if custom_pdf_id:
                conn.execute("DELETE FROM trilha_aulas WHERE id = ?", (custom_pdf_id,))
            conn.execute("DELETE FROM usuarios WHERE id = ?", (tmp_uid,))
        checkpoint_db()


def test_pdf_generation():
    print("3) Validando Geração de Apostilas PDF (fpdf2 + LaTeX + Perfil)...")
    edital = load_edital("petrobras_mecanica")
    discs = {d["id"]: d for d in get_all_disciplinas(edital, "petrobras_mecanica")}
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
        os.environ["GEMINI_API_KEY"] = "ENV_KEY_TEST_ONLY"
        k, src = resolve_gemini_api_key(session_key="SESSION_KEY_TEST_ONLY")
        assert k == "SESSION_KEY_TEST_ONLY" and src == "sessao", f"Prioridade falhou: {k}, {src}"

        k, src = resolve_gemini_api_key(session_key="")
        assert k == "ENV_KEY_TEST_ONLY" and src == "ambiente", f"Fallback ambiente falhou: {k}, {src}"

        os.environ.pop("GEMINI_API_KEY", None)
        k, src = resolve_gemini_api_key(session_key="")
        assert k == "" and src == "offline", f"Fallback offline falhou: {k}, {src}"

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
    import py_compile
    print("5) Validando compilação Python e renderização de TODAS as 5 páginas nos DOIS concursos (Petrobras + SEFAZ-BA) via AppTest...")
    pages = [
        "app/Home.py",
        "app/pages/1_Edital_Verticalizado.py",
        "app/pages/2_Sala_de_Aula.py",
        "app/pages/3_Banco_de_Questoes.py",
        "app/pages/4_Guia_Normas_e_Formulas.py",
    ]
    for p in pages + ["app/db.py", "app/utils/ui_theme.py", "scripts/importar_trilha.py"]:
        py_compile.compile(os.path.join(BASE_DIR, p), doraise=True)

    for cid in ("petrobras_mecanica", "sefaz_ba"):
        for p in pages:
            at = AppTest.from_file(os.path.join(BASE_DIR, p), default_timeout=40)
            at.session_state["concurso_id"] = cid
            at.run()
            assert not at.exception, f"Erro em {p} ({cid}): {at.exception}"
            assert not at.error, f"st.error inesperado em {p} ({cid}): {[e.value for e in at.error]}"
            assert len(at.markdown) > 0, f"Página {p} ({cid}) renderizou vazia!"
            print(f"   [OK] [{cid}] {p} renderizou sem exceções nem erros!")

    # Validar alternância via selectbox da sidebar em Home.py
    at_sw = AppTest.from_file(os.path.join(BASE_DIR, "app/Home.py"), default_timeout=40)
    at_sw.run()
    assert not at_sw.exception
    sb_conc = next(s for s in at_sw.sidebar.selectbox if s.key == "sidebar_concurso_select")
    sb_conc.select("sefaz_ba").run()
    assert not at_sw.exception, f"Erro ao alternar concurso na sidebar: {at_sw.exception}"
    assert at_sw.session_state["concurso_id"] == "sefaz_ba"
    print("   [OK] Alternância dinâmica Petrobras -> SEFAZ-BA na sidebar validada!")

    # Validar checkbox de Língua Portuguesa compartilhada em 3_Banco_de_Questoes.py (SEFAZ-BA)
    at_q = AppTest.from_file(os.path.join(BASE_DIR, "app/pages/3_Banco_de_Questoes.py"), default_timeout=40)
    at_q.session_state["concurso_id"] = "sefaz_ba"
    at_q.run()
    assert not at_q.exception
    md_text_on = "\n".join(m.value for m in at_q.markdown)
    assert "79 questões encontradas" in md_text_on, "Esperado 79 questões compartilhadas de Português com checkbox marcado"
    cb_port = next(c for c in at_q.checkbox if c.key == "q_incluir_port_comp_sefaz_ba")
    cb_port.set_value(False).run()
    assert not at_q.exception
    md_text_off = "\n".join(m.value for m in at_q.markdown)
    assert "0 questões encontradas" in md_text_off, "Esperado 0 questões na SEFAZ-BA sem Português compartilhado"
    print("   [OK] Filtro de questões por concurso + checkbox de Português compartilhado validado!")


if __name__ == "__main__":
    test_data_integrity()
    test_multiuser_and_caderno_erros()
    test_multiconcurso_trilha_aulas()
    test_pdf_generation()
    test_offline_explainer()
    test_gemini_key_priority()
    test_streamlit_pages()
    checkpoint_db()
    print("\n=== TODOS OS TESTES PASSARAM COM SUCESSO! ===")
