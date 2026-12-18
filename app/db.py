import os
import json
import hashlib
import sqlite3
from datetime import datetime, timedelta
from contextlib import contextmanager

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "data", "banco_estudos.db")
EDITAL_PATH = os.path.join(BASE_DIR, "edital_petrobras_mecanica.json")

MOTIVOS_ERRO = [
    "Não classificado",
    "Falta de Teoria",
    "Cálculo / Unidade",
    "Norma Técnica",
    "Interpretação",
    "Pegadinha da Banca",
]

TIPOS_REPORTE_EXTRACAO = [
    "Figura cortada, duplicada ou ausente",
    "Alternativas (A)–(E) incompletas ou embaralhadas",
    "Enunciado quebrado ou com texto faltando",
    "Gabarito oficial divergente",
    "Disciplina classificada incorretamente",
    "Outro erro de extração",
]


def hash_pin(pin: str) -> str:
    clean = (pin or "").strip()
    if not clean:
        return ""
    return hashlib.sha256(f"petrobras_equip_mec_v2:{clean}".encode("utf-8")).hexdigest()


@contextmanager
def get_conn():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH, check_same_thread=False, timeout=15.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA busy_timeout=5000;")
    conn.execute("PRAGMA foreign_keys=ON;")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def load_edital() -> dict:
    with open(EDITAL_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def get_all_disciplinas(edital: dict = None) -> list:
    if edital is None:
        edital = load_edital()
    return edital.get("conhecimentos_basicos", []) + edital.get("conhecimentos_especificos", [])


def _table_exists(conn, name: str) -> bool:
    row = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name=?", (name,)
    ).fetchone()
    return row is not None


def _table_has_column(conn, table: str, column: str) -> bool:
    cols = [r["name"] for r in conn.execute(f"PRAGMA table_info({table})").fetchall()]
    return column in cols


def _migrate_v1_to_v2(conn, default_user_id: int):
    """Migra bancos criados na v1 (single-user) para v2 (multi-user) preservando todo o conteúdo."""
    # 1. progresso_subtopicos -> PK composta (user_id, subtopico_id)
    if _table_exists(conn, "progresso_subtopicos") and not _table_has_column(conn, "progresso_subtopicos", "user_id"):
        conn.execute("ALTER TABLE progresso_subtopicos RENAME TO progresso_subtopicos_v1")
        conn.execute(
            """
            CREATE TABLE progresso_subtopicos (
                user_id INTEGER NOT NULL,
                subtopico_id TEXT NOT NULL,
                disciplina_id TEXT NOT NULL,
                bloco TEXT NOT NULL,
                codigo TEXT NOT NULL,
                titulo TEXT NOT NULL,
                teoria_ok INTEGER DEFAULT 0,
                rev_24h_ok INTEGER DEFAULT 0,
                rev_7d_ok INTEGER DEFAULT 0,
                rev_30d_ok INTEGER DEFAULT 0,
                questoes_ok INTEGER DEFAULT 0,
                data_teoria TEXT,
                proxima_revisao TEXT,
                notas_pessoais TEXT DEFAULT '',
                PRIMARY KEY (user_id, subtopico_id),
                FOREIGN KEY (user_id) REFERENCES usuarios(id) ON DELETE CASCADE
            )
            """
        )
        conn.execute(
            """
            INSERT INTO progresso_subtopicos
            (user_id, subtopico_id, disciplina_id, bloco, codigo, titulo,
             teoria_ok, rev_24h_ok, rev_7d_ok, rev_30d_ok, questoes_ok,
             data_teoria, proxima_revisao, notas_pessoais)
            SELECT ?, subtopico_id, disciplina_id, bloco, codigo, titulo,
                   teoria_ok, rev_24h_ok, rev_7d_ok, rev_30d_ok, questoes_ok,
                   data_teoria, proxima_revisao, notas_pessoais
            FROM progresso_subtopicos_v1
            """,
            (default_user_id,),
        )
        conn.execute("DROP TABLE progresso_subtopicos_v1")

    # 2. anotacoes_disciplina -> PK composta (user_id, disciplina_id)
    if _table_exists(conn, "anotacoes_disciplina") and not _table_has_column(conn, "anotacoes_disciplina", "user_id"):
        conn.execute("ALTER TABLE anotacoes_disciplina RENAME TO anotacoes_disciplina_v1")
        conn.execute(
            """
            CREATE TABLE anotacoes_disciplina (
                user_id INTEGER NOT NULL,
                disciplina_id TEXT NOT NULL,
                conteudo TEXT DEFAULT '',
                atualizado_em TEXT,
                PRIMARY KEY (user_id, disciplina_id),
                FOREIGN KEY (user_id) REFERENCES usuarios(id) ON DELETE CASCADE
            )
            """
        )
        conn.execute(
            """
            INSERT INTO anotacoes_disciplina (user_id, disciplina_id, conteudo, atualizado_em)
            SELECT ?, disciplina_id, conteudo, atualizado_em
            FROM anotacoes_disciplina_v1
            """,
            (default_user_id,),
        )
        conn.execute("DROP TABLE anotacoes_disciplina_v1")

    # 3. simulados -> adicionar user_id
    if _table_exists(conn, "simulados") and not _table_has_column(conn, "simulados", "user_id"):
        conn.execute(f"ALTER TABLE simulados ADD COLUMN user_id INTEGER NOT NULL DEFAULT {default_user_id}")

    # 4. respostas_usuario -> adicionar user_id
    if _table_exists(conn, "respostas_usuario") and not _table_has_column(conn, "respostas_usuario", "user_id"):
        conn.execute(f"ALTER TABLE respostas_usuario ADD COLUMN user_id INTEGER NOT NULL DEFAULT {default_user_id}")


def init_db():
    with get_conn() as conn:
        # Tabelas compartilhadas + usuarios
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS usuarios (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nome TEXT UNIQUE NOT NULL,
                pin_hash TEXT NOT NULL DEFAULT '',
                criado_em TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS provas (
                id TEXT PRIMARY KEY,
                orgao TEXT NOT NULL,
                ano INTEGER NOT NULL,
                banca TEXT NOT NULL,
                cargo TEXT NOT NULL,
                formato TEXT NOT NULL,
                arquivo_prova TEXT,
                arquivo_gabarito TEXT,
                total_questoes INTEGER DEFAULT 0,
                importado_em TEXT
            );

            CREATE TABLE IF NOT EXISTS questoes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                prova_id TEXT NOT NULL,
                numero INTEGER NOT NULL,
                disciplina_id TEXT NOT NULL,
                bloco TEXT,
                texto_base TEXT,
                enunciado TEXT NOT NULL,
                alternativas_json TEXT,
                gabarito TEXT,
                anulada INTEGER DEFAULT 0,
                imagens_json TEXT,
                pagina_pdf INTEGER,
                explicacao_tecnica TEXT,
                revisao_pendente INTEGER DEFAULT 0,
                motivo_revisao TEXT DEFAULT '',
                UNIQUE(prova_id, numero),
                FOREIGN KEY (prova_id) REFERENCES provas(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS videoaulas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                disciplina_id TEXT NOT NULL,
                titulo TEXT NOT NULL,
                canal TEXT,
                duracao_seg INTEGER DEFAULT 0,
                url TEXT NOT NULL,
                tipo TEXT DEFAULT 'video',
                ordem INTEGER DEFAULT 1,
                curado_em TEXT,
                UNIQUE(disciplina_id, url)
            );
            """
        )

        # Garantir usuario padrao "João"
        row_u = conn.execute("SELECT id FROM usuarios ORDER BY id ASC LIMIT 1").fetchone()
        if row_u is None:
            now = datetime.now().isoformat(timespec="seconds")
            cur = conn.execute(
                "INSERT INTO usuarios (nome, pin_hash, criado_em) VALUES (?, ?, ?)",
                ("João", "", now),
            )
            default_uid = cur.lastrowid
        else:
            default_uid = row_u["id"]

        # Migrar v1 -> v2 se necessario
        _migrate_v1_to_v2(conn, default_uid)

        # Garantir colunas de curadoria/saneamento em questoes (bancos ja existentes)
        if _table_exists(conn, "questoes"):
            if not _table_has_column(conn, "questoes", "revisao_pendente"):
                conn.execute("ALTER TABLE questoes ADD COLUMN revisao_pendente INTEGER DEFAULT 0")
            if not _table_has_column(conn, "questoes", "motivo_revisao"):
                conn.execute("ALTER TABLE questoes ADD COLUMN motivo_revisao TEXT DEFAULT ''")

        # Criar tabelas individuais por usuario (se ainda nao existirem)
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS progresso_subtopicos (
                user_id INTEGER NOT NULL,
                subtopico_id TEXT NOT NULL,
                disciplina_id TEXT NOT NULL,
                bloco TEXT NOT NULL,
                codigo TEXT NOT NULL,
                titulo TEXT NOT NULL,
                teoria_ok INTEGER DEFAULT 0,
                rev_24h_ok INTEGER DEFAULT 0,
                rev_7d_ok INTEGER DEFAULT 0,
                rev_30d_ok INTEGER DEFAULT 0,
                questoes_ok INTEGER DEFAULT 0,
                data_teoria TEXT,
                proxima_revisao TEXT,
                notas_pessoais TEXT DEFAULT '',
                PRIMARY KEY (user_id, subtopico_id),
                FOREIGN KEY (user_id) REFERENCES usuarios(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS simulados (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL DEFAULT 1,
                nome TEXT NOT NULL,
                modo_banca TEXT NOT NULL,
                filtros_json TEXT,
                total_questoes INTEGER DEFAULT 0,
                acertos INTEGER DEFAULT 0,
                erros INTEGER DEFAULT 0,
                em_branco INTEGER DEFAULT 0,
                nota_liquida REAL DEFAULT 0.0,
                tempo_total_seg INTEGER DEFAULT 0,
                criado_em TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES usuarios(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS respostas_usuario (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL DEFAULT 1,
                questao_id INTEGER NOT NULL,
                simulado_id INTEGER,
                resposta_usuario TEXT,
                acertou INTEGER DEFAULT 0,
                tempo_seg INTEGER DEFAULT 0,
                respondido_em TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES usuarios(id) ON DELETE CASCADE,
                FOREIGN KEY (questao_id) REFERENCES questoes(id) ON DELETE CASCADE,
                FOREIGN KEY (simulado_id) REFERENCES simulados(id) ON DELETE SET NULL
            );

            CREATE TABLE IF NOT EXISTS anotacoes_disciplina (
                user_id INTEGER NOT NULL,
                disciplina_id TEXT NOT NULL,
                conteudo TEXT DEFAULT '',
                atualizado_em TEXT,
                PRIMARY KEY (user_id, disciplina_id),
                FOREIGN KEY (user_id) REFERENCES usuarios(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS caderno_erros (
                user_id INTEGER NOT NULL,
                questao_id INTEGER NOT NULL,
                motivo_erro TEXT DEFAULT 'Não classificado',
                observacao TEXT DEFAULT '',
                vezes_errou INTEGER DEFAULT 1,
                resolvido INTEGER DEFAULT 0,
                ultimo_erro_em TEXT NOT NULL,
                resolvido_em TEXT,
                PRIMARY KEY (user_id, questao_id),
                FOREIGN KEY (user_id) REFERENCES usuarios(id) ON DELETE CASCADE,
                FOREIGN KEY (questao_id) REFERENCES questoes(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS reportes_extracao (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                questao_id INTEGER NOT NULL,
                tipo_problema TEXT NOT NULL,
                comentario TEXT DEFAULT '',
                criado_em TEXT NOT NULL,
                resolvido INTEGER DEFAULT 0,
                FOREIGN KEY (user_id) REFERENCES usuarios(id) ON DELETE CASCADE,
                FOREIGN KEY (questao_id) REFERENCES questoes(id) ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS idx_questoes_disciplina ON questoes(disciplina_id);
            CREATE INDEX IF NOT EXISTS idx_questoes_prova ON questoes(prova_id);
            CREATE INDEX IF NOT EXISTS idx_questoes_revisao ON questoes(revisao_pendente);
            CREATE INDEX IF NOT EXISTS idx_prog_user ON progresso_subtopicos(user_id, disciplina_id);
            CREATE INDEX IF NOT EXISTS idx_resp_user_questao ON respostas_usuario(user_id, questao_id);
            CREATE INDEX IF NOT EXISTS idx_sim_user ON simulados(user_id);
            CREATE INDEX IF NOT EXISTS idx_erros_user ON caderno_erros(user_id, resolvido);
            CREATE INDEX IF NOT EXISTS idx_reportes_questao ON reportes_extracao(questao_id);
            """
        )

    # Garantir progresso inicializado para todos os usuarios cadastrados
    for u in list_usuarios():
        seed_progresso_for_user(u["id"])


# =====================================================================
# GESTÃO DE USUÁRIOS (MULTIUSUÁRIO)
# =====================================================================

def list_usuarios() -> list:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT id, nome, (CASE WHEN pin_hash != '' THEN 1 ELSE 0 END) AS tem_pin, criado_em FROM usuarios ORDER BY id ASC"
        ).fetchall()
        return [dict(r) for r in rows]


def get_usuario_by_id(user_id: int) -> dict:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT id, nome, (CASE WHEN pin_hash != '' THEN 1 ELSE 0 END) AS tem_pin, criado_em FROM usuarios WHERE id = ?",
            (user_id,),
        ).fetchone()
        return dict(row) if row else None


def create_usuario(nome: str, pin: str = "") -> tuple:
    clean_name = (nome or "").strip()
    if len(clean_name) < 2 or len(clean_name) > 30:
        return False, "Informe um nome entre 2 e 30 caracteres.", None
    clean_pin = (pin or "").strip()
    if clean_pin and (not clean_pin.isdigit() or not (4 <= len(clean_pin) <= 6)):
        return False, "O PIN opcional deve ter de 4 a 6 dígitos numéricos.", None

    with get_conn() as conn:
        exists = conn.execute(
            "SELECT id FROM usuarios WHERE LOWER(nome) = LOWER(?)", (clean_name,)
        ).fetchone()
        if exists:
            return False, f"Já existe um perfil chamado '{clean_name}'.", None

        now = datetime.now().isoformat(timespec="seconds")
        cur = conn.execute(
            "INSERT INTO usuarios (nome, pin_hash, criado_em) VALUES (?, ?, ?)",
            (clean_name, hash_pin(clean_pin), now),
        )
        new_id = cur.lastrowid

    seed_progresso_for_user(new_id)
    return True, f"Perfil '{clean_name}' criado com sucesso!", new_id


def verify_usuario_pin(user_id: int, pin: str) -> bool:
    with get_conn() as conn:
        row = conn.execute("SELECT pin_hash FROM usuarios WHERE id = ?", (user_id,)).fetchone()
        if not row:
            return False
        if not row["pin_hash"]:
            return True
        return row["pin_hash"] == hash_pin(pin)


# =====================================================================
# PROGRESSO DO EDITAL & REVISÕES (SEPARADO POR USER_ID)
# =====================================================================

def seed_progresso_for_user(user_id: int):
    edital = load_edital()
    disciplinas = get_all_disciplinas(edital)
    with get_conn() as conn:
        for disc in disciplinas:
            for sub in disc.get("subtopicos", []):
                conn.execute(
                    """
                    INSERT OR IGNORE INTO progresso_subtopicos
                    (user_id, subtopico_id, disciplina_id, bloco, codigo, titulo)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (user_id, sub["id"], disc["id"], disc["bloco"], sub["codigo"], sub["titulo"]),
                )


def compute_next_review(teoria_ok: int, rev_24h: int, rev_7d: int, rev_30d: int, data_teoria: str) -> str:
    if not teoria_ok:
        return None
    if not data_teoria:
        base = datetime.now()
    else:
        try:
            base = datetime.fromisoformat(data_teoria)
        except Exception:
            base = datetime.now()
    if not rev_24h:
        return (base + timedelta(days=1)).strftime("%Y-%m-%d")
    if not rev_7d:
        return (base + timedelta(days=7)).strftime("%Y-%m-%d")
    if not rev_30d:
        return (base + timedelta(days=30)).strftime("%Y-%m-%d")
    return "CONCLUIDO"


def update_subtopico_progresso(
    user_id: int,
    subtopico_id: str,
    teoria_ok: int,
    rev_24h_ok: int,
    rev_7d_ok: int,
    rev_30d_ok: int,
    questoes_ok: int,
    notas_pessoais: str = None,
):
    with get_conn() as conn:
        row = conn.execute(
            "SELECT data_teoria, notas_pessoais FROM progresso_subtopicos WHERE user_id = ? AND subtopico_id = ?",
            (user_id, subtopico_id),
        ).fetchone()
        old_data = row["data_teoria"] if row else None
        old_notas = row["notas_pessoais"] if row else ""

        if teoria_ok and not old_data:
            data_teoria = datetime.now().strftime("%Y-%m-%d")
        elif not teoria_ok:
            data_teoria = None
        else:
            data_teoria = old_data

        prox = compute_next_review(teoria_ok, rev_24h_ok, rev_7d_ok, rev_30d_ok, data_teoria)
        notas = old_notas if notas_pessoais is None else notas_pessoais

        conn.execute(
            """
            UPDATE progresso_subtopicos
            SET teoria_ok = ?, rev_24h_ok = ?, rev_7d_ok = ?, rev_30d_ok = ?,
                questoes_ok = ?, data_teoria = ?, proxima_revisao = ?, notas_pessoais = ?
            WHERE user_id = ? AND subtopico_id = ?
            """,
            (teoria_ok, rev_24h_ok, rev_7d_ok, rev_30d_ok, questoes_ok, data_teoria, prox, notas, user_id, subtopico_id),
        )


# =====================================================================
# RESPOSTAS, CADERNO DE ERROS AUTOMÁTICO E ANOTAÇÕES (POR USER_ID)
# =====================================================================

def save_resposta(
    user_id: int,
    questao_id: int,
    resposta_usuario: str,
    acertou: int,
    anulada: int = 0,
    simulado_id: int = None,
    tempo_seg: int = 0,
):
    now = datetime.now().isoformat(timespec="seconds")
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO respostas_usuario
            (user_id, questao_id, simulado_id, resposta_usuario, acertou, tempo_seg, respondido_em)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (user_id, questao_id, simulado_id, resposta_usuario, acertou, tempo_seg, now),
        )

        # Caderno de Erros Automático (ignora questões anuladas pela banca)
        if not anulada:
            if acertou == 0:
                conn.execute(
                    """
                    INSERT INTO caderno_erros
                    (user_id, questao_id, motivo_erro, observacao, vezes_errou, resolvido, ultimo_erro_em, resolvido_em)
                    VALUES (?, ?, 'Não classificado', '', 1, 0, ?, NULL)
                    ON CONFLICT(user_id, questao_id) DO UPDATE SET
                        vezes_errou = caderno_erros.vezes_errou + 1,
                        resolvido = 0,
                        ultimo_erro_em = excluded.ultimo_erro_em,
                        resolvido_em = NULL
                    """,
                    (user_id, questao_id, now),
                )
            elif acertou == 1:
                conn.execute(
                    """
                    UPDATE caderno_erros
                    SET resolvido = 1, resolvido_em = ?
                    WHERE user_id = ? AND questao_id = ? AND resolvido = 0
                    """,
                    (now, user_id, questao_id),
                )


def update_caderno_erro(user_id: int, questao_id: int, motivo_erro: str, observacao: str):
    with get_conn() as conn:
        conn.execute(
            """
            UPDATE caderno_erros
            SET motivo_erro = ?, observacao = ?
            WHERE user_id = ? AND questao_id = ?
            """,
            (motivo_erro, observacao or "", user_id, questao_id),
        )


def toggle_erro_resolvido(user_id: int, questao_id: int, resolvido: int):
    now = datetime.now().isoformat(timespec="seconds") if resolvido else None
    with get_conn() as conn:
        conn.execute(
            """
            UPDATE caderno_erros
            SET resolvido = ?, resolvido_em = ?
            WHERE user_id = ? AND questao_id = ?
            """,
            (int(resolvido), now, user_id, questao_id),
        )


def save_explicacao_questao(questao_id: int, explicacao: str):
    with get_conn() as conn:
        conn.execute("UPDATE questoes SET explicacao_tecnica = ? WHERE id = ?", (explicacao, questao_id))


def save_reporte_extracao(user_id: int, questao_id: int, tipo_problema: str, comentario: str = "") -> int:
    """Registra um reporte de erro de extração vinculado ao usuário/questão e marca revisao_pendente = 1."""
    now = datetime.now().isoformat(timespec="seconds")
    clean_comment = (comentario or "").strip()
    with get_conn() as conn:
        cur = conn.execute(
            """
            INSERT INTO reportes_extracao (user_id, questao_id, tipo_problema, comentario, criado_em, resolvido)
            VALUES (?, ?, ?, ?, ?, 0)
            """,
            (user_id, questao_id, tipo_problema, clean_comment, now),
        )
        rep_id = cur.lastrowid
        row = conn.execute("SELECT motivo_revisao FROM questoes WHERE id = ?", (questao_id,)).fetchone()
        motivo_atual = (row["motivo_revisao"] or "").strip() if row else ""
        tag_rep = f"Reportado por usuário: {tipo_problema}"
        if tag_rep not in motivo_atual:
            novo_motivo = f"{motivo_atual}; {tag_rep}" if motivo_atual else tag_rep
        else:
            novo_motivo = motivo_atual
        conn.execute(
            "UPDATE questoes SET revisao_pendente = 1, motivo_revisao = ? WHERE id = ?",
            (novo_motivo, questao_id),
        )
        return rep_id


def get_reportes_questao(questao_id: int) -> list:
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT r.id, r.tipo_problema, r.comentario, r.criado_em, r.resolvido, u.nome AS usuario_nome
            FROM reportes_extracao r
            JOIN usuarios u ON u.id = r.user_id
            WHERE r.questao_id = ?
            ORDER BY r.id DESC
            """,
            (questao_id,),
        ).fetchall()
        return [dict(r) for r in rows]


def save_anotacao_disciplina(user_id: int, disciplina_id: str, conteudo: str):
    now = datetime.now().isoformat(timespec="seconds")
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO anotacoes_disciplina (user_id, disciplina_id, conteudo, atualizado_em)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(user_id, disciplina_id) DO UPDATE SET
                conteudo = excluded.conteudo,
                atualizado_em = excluded.atualizado_em
            """,
            (user_id, disciplina_id, conteudo, now),
        )


def get_anotacao_disciplina(user_id: int, disciplina_id: str) -> str:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT conteudo FROM anotacoes_disciplina WHERE user_id = ? AND disciplina_id = ?",
            (user_id, disciplina_id),
        ).fetchone()
        return row["conteudo"] if row else ""


def checkpoint_db():
    """Consolida o journal WAL dentro de banco_estudos.db para versionamento limpo no Git."""
    with get_conn() as conn:
        conn.execute("PRAGMA wal_checkpoint(TRUNCATE);")


if __name__ == "__main__":
    init_db()
    checkpoint_db()
    print(f"Banco multiusuário inicializado/migrado com sucesso em: {DB_PATH}")
