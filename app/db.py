import os
import json
import hashlib
import sqlite3
from datetime import datetime, timedelta
from contextlib import contextmanager

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "data", "banco_estudos.db")
EDITAL_PATH = os.path.join(BASE_DIR, "edital_petrobras_mecanica.json")

CONCURSO_DEFAULT = "petrobras_mecanica"

CONCURSOS = {
    "petrobras_mecanica": {
        "id": "petrobras_mecanica",
        "nome": "Petrobras / Transpetro — Mecânica",
        "sigla": "PETROBRAS • ÊNF. 14",
        "titulo_sidebar": "Eng. Equipamentos Jr.",
        "subtitulo_sidebar": "Mecânica",
        "cor_destaque": "#4ADE80",
        "edital_file": "edital_petrobras_mecanica.json",
        "bloco_bonus": None,
    },
    "sefaz_ba": {
        "id": "sefaz_ba",
        "nome": "SEFAZ-BA",
        "sigla": "SEFAZ-BA • ÁREA FISCAL",
        "titulo_sidebar": "Auditor / Agente Fiscal",
        "subtitulo_sidebar": "SEFAZ-BA",
        "cor_destaque": "#38BDF8",
        "edital_file": "edital_sefaz_ba.json",
        "bloco_bonus": "Bônus (Opcional)",
    },
}

TAG_TIPO_LABELS = {
    "teoria": "Teoria",
    "exercicios": "Exercícios",
    "simulado": "Simulado",
    "atualizacao": "Atualização",
}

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


def format_duration_hms(seconds: int) -> str:
    sec = max(0, int(seconds or 0))
    if sec == 0:
        return "—"
    h, rem = divmod(sec, 3600)
    m, s = divmod(rem, 60)
    return f"{h:02d}:{m:02d}:{s:02d}"


def format_hours_short(seconds: int) -> str:
    sec = max(0, int(seconds or 0))
    total_min = sec // 60
    h, m = divmod(total_min, 60)
    if h == 0:
        return f"{m}min"
    return f"{h}h {m:02d}m"


def get_concurso_info(concurso_id: str) -> dict:
    return CONCURSOS.get(concurso_id, CONCURSOS[CONCURSO_DEFAULT])


def get_edital_path(concurso_id: str = CONCURSO_DEFAULT) -> str:
    info = get_concurso_info(concurso_id)
    return os.path.join(BASE_DIR, info["edital_file"])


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


def load_edital(concurso_id: str = CONCURSO_DEFAULT) -> dict:
    path = get_edital_path(concurso_id)
    if not os.path.exists(path):
        return {
            "concurso_id": concurso_id,
            "concurso": get_concurso_info(concurso_id)["nome"],
            "disciplinas": [],
            "conhecimentos_basicos": [],
            "conhecimentos_especificos": [],
        }
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def get_all_disciplinas(edital: dict = None, concurso_id: str = CONCURSO_DEFAULT) -> list:
    if edital is None:
        edital = load_edital(concurso_id)
    if "disciplinas" in edital and isinstance(edital["disciplinas"], list):
        return edital["disciplinas"]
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
    if _table_exists(conn, "progresso_subtopicos") and not _table_has_column(conn, "progresso_subtopicos", "user_id"):
        conn.execute("ALTER TABLE progresso_subtopicos RENAME TO progresso_subtopicos_v1")
        conn.execute(
            """
            CREATE TABLE progresso_subtopicos (
                user_id INTEGER NOT NULL,
                concurso_id TEXT NOT NULL DEFAULT 'petrobras_mecanica',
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
            (user_id, concurso_id, subtopico_id, disciplina_id, bloco, codigo, titulo,
             teoria_ok, rev_24h_ok, rev_7d_ok, rev_30d_ok, questoes_ok,
             data_teoria, proxima_revisao, notas_pessoais)
            SELECT ?, 'petrobras_mecanica', subtopico_id, disciplina_id, bloco, codigo, titulo,
                   teoria_ok, rev_24h_ok, rev_7d_ok, rev_30d_ok, questoes_ok,
                   data_teoria, proxima_revisao, notas_pessoais
            FROM progresso_subtopicos_v1
            """,
            (default_user_id,),
        )
        conn.execute("DROP TABLE progresso_subtopicos_v1")

    if _table_exists(conn, "anotacoes_disciplina") and not _table_has_column(conn, "anotacoes_disciplina", "user_id"):
        conn.execute("ALTER TABLE anotacoes_disciplina RENAME TO anotacoes_disciplina_v1")
        conn.execute(
            """
            CREATE TABLE anotacoes_disciplina (
                user_id INTEGER NOT NULL,
                concurso_id TEXT NOT NULL DEFAULT 'petrobras_mecanica',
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
            INSERT INTO anotacoes_disciplina (user_id, concurso_id, disciplina_id, conteudo, atualizado_em)
            SELECT ?, 'petrobras_mecanica', disciplina_id, conteudo, atualizado_em
            FROM anotacoes_disciplina_v1
            """,
            (default_user_id,),
        )
        conn.execute("DROP TABLE anotacoes_disciplina_v1")

    if _table_exists(conn, "simulados") and not _table_has_column(conn, "simulados", "user_id"):
        conn.execute(f"ALTER TABLE simulados ADD COLUMN user_id INTEGER NOT NULL DEFAULT {default_user_id}")

    if _table_exists(conn, "respostas_usuario") and not _table_has_column(conn, "respostas_usuario", "user_id"):
        conn.execute(f"ALTER TABLE respostas_usuario ADD COLUMN user_id INTEGER NOT NULL DEFAULT {default_user_id}")


def _migrate_v2_to_v3_multiconcurso(conn):
    """Migração idempotente para suporte Multi-Concurso preservando 100% dos dados existentes da Petrobras."""
    tables_need_concurso = [
        "provas",
        "questoes",
        "progresso_subtopicos",
        "videoaulas",
        "simulados",
        "anotacoes_disciplina",
    ]
    for tbl in tables_need_concurso:
        if _table_exists(conn, tbl) and not _table_has_column(conn, tbl, "concurso_id"):
            conn.execute(
                f"ALTER TABLE {tbl} ADD COLUMN concurso_id TEXT NOT NULL DEFAULT 'petrobras_mecanica'"
            )

    # Coluna opcional topico_numero em progresso_subtopicos para ligação direta com trilha_aulas
    if _table_exists(conn, "progresso_subtopicos") and not _table_has_column(conn, "progresso_subtopicos", "topico_numero"):
        conn.execute("ALTER TABLE progresso_subtopicos ADD COLUMN topico_numero INTEGER DEFAULT NULL")

    # Garantir tabelas novas de trilha de aulas e progresso individual por aula
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS trilha_aulas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            concurso_id TEXT NOT NULL DEFAULT 'petrobras_mecanica',
            bloco TEXT NOT NULL,
            disciplina TEXT NOT NULL,
            disciplina_id TEXT NOT NULL DEFAULT '',
            topico_numero INTEGER NOT NULL DEFAULT 1,
            topico_ementa TEXT DEFAULT '',
            aula_numero INTEGER NOT NULL DEFAULT 1,
            titulo TEXT NOT NULL,
            duracao_seg INTEGER DEFAULT 0,
            professor TEXT DEFAULT '',
            formato TEXT NOT NULL DEFAULT 'video',
            tag_tipo TEXT NOT NULL DEFAULT 'teoria',
            ativa INTEGER NOT NULL DEFAULT 1,
            url TEXT DEFAULT '',
            UNIQUE(concurso_id, disciplina, topico_numero, formato, aula_numero)
        );

        CREATE TABLE IF NOT EXISTS progresso_aulas (
            user_id INTEGER NOT NULL,
            aula_id INTEGER NOT NULL,
            concluida INTEGER NOT NULL DEFAULT 0,
            anotacao TEXT DEFAULT '',
            updated_at TEXT NOT NULL,
            PRIMARY KEY (user_id, aula_id),
            UNIQUE (user_id, aula_id),
            FOREIGN KEY (user_id) REFERENCES usuarios(id) ON DELETE CASCADE,
            FOREIGN KEY (aula_id) REFERENCES trilha_aulas(id) ON DELETE CASCADE
        );
        """
    )

    if _table_exists(conn, "trilha_aulas"):
        if not _table_has_column(conn, "trilha_aulas", "disciplina_id"):
            conn.execute("ALTER TABLE trilha_aulas ADD COLUMN disciplina_id TEXT NOT NULL DEFAULT ''")
        if not _table_has_column(conn, "trilha_aulas", "url"):
            conn.execute("ALTER TABLE trilha_aulas ADD COLUMN url TEXT DEFAULT ''")


def init_db():
    with get_conn() as conn:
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
                concurso_id TEXT NOT NULL DEFAULT 'petrobras_mecanica',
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
                concurso_id TEXT NOT NULL DEFAULT 'petrobras_mecanica',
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
                concurso_id TEXT NOT NULL DEFAULT 'petrobras_mecanica',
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

        _migrate_v1_to_v2(conn, default_uid)

        if _table_exists(conn, "questoes"):
            if not _table_has_column(conn, "questoes", "revisao_pendente"):
                conn.execute("ALTER TABLE questoes ADD COLUMN revisao_pendente INTEGER DEFAULT 0")
            if not _table_has_column(conn, "questoes", "motivo_revisao"):
                conn.execute("ALTER TABLE questoes ADD COLUMN motivo_revisao TEXT DEFAULT ''")

        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS progresso_subtopicos (
                user_id INTEGER NOT NULL,
                concurso_id TEXT NOT NULL DEFAULT 'petrobras_mecanica',
                subtopico_id TEXT NOT NULL,
                disciplina_id TEXT NOT NULL,
                bloco TEXT NOT NULL,
                codigo TEXT NOT NULL,
                titulo TEXT NOT NULL,
                topico_numero INTEGER DEFAULT NULL,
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
                concurso_id TEXT NOT NULL DEFAULT 'petrobras_mecanica',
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
                concurso_id TEXT NOT NULL DEFAULT 'petrobras_mecanica',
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
            """
        )

        # Aplicar migração v2 -> v3 Multi-Concurso (idempotente)
        _migrate_v2_to_v3_multiconcurso(conn)

        # Índices (criados após migração para garantir que todas as colunas existam)
        conn.executescript(
            """
            CREATE INDEX IF NOT EXISTS idx_questoes_disciplina ON questoes(disciplina_id);
            CREATE INDEX IF NOT EXISTS idx_questoes_concurso ON questoes(concurso_id, disciplina_id);
            CREATE INDEX IF NOT EXISTS idx_questoes_prova ON questoes(prova_id);
            CREATE INDEX IF NOT EXISTS idx_questoes_revisao ON questoes(revisao_pendente);
            CREATE INDEX IF NOT EXISTS idx_prog_user ON progresso_subtopicos(user_id, disciplina_id);
            CREATE INDEX IF NOT EXISTS idx_prog_user_concurso ON progresso_subtopicos(user_id, concurso_id, disciplina_id);
            CREATE INDEX IF NOT EXISTS idx_resp_user_questao ON respostas_usuario(user_id, questao_id);
            CREATE INDEX IF NOT EXISTS idx_sim_user ON simulados(user_id, concurso_id);
            CREATE INDEX IF NOT EXISTS idx_erros_user ON caderno_erros(user_id, resolvido);
            CREATE INDEX IF NOT EXISTS idx_reportes_questao ON reportes_extracao(questao_id);
            CREATE INDEX IF NOT EXISTS idx_trilha_concurso ON trilha_aulas(concurso_id, disciplina, topico_numero, ativa);
            CREATE INDEX IF NOT EXISTS idx_trilha_disc_id ON trilha_aulas(concurso_id, disciplina_id, topico_numero, ativa);
            CREATE INDEX IF NOT EXISTS idx_progresso_aulas_user ON progresso_aulas(user_id, concluida);
            """
        )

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
# PROGRESSO DO EDITAL & REVISÕES (POR USER_ID E CONCURSO_ID)
# =====================================================================

def seed_progresso_for_user(user_id: int, concurso_id: str = None):
    target_concursos = [concurso_id] if concurso_id else list(CONCURSOS.keys())
    with get_conn() as conn:
        for cid in target_concursos:
            path = get_edital_path(cid)
            if not os.path.exists(path):
                continue
            edital = load_edital(cid)
            disciplinas = get_all_disciplinas(edital, cid)
            for disc in disciplinas:
                for sub in disc.get("subtopicos", []):
                    top_num = sub.get("topico_numero")
                    conn.execute(
                        """
                        INSERT OR IGNORE INTO progresso_subtopicos
                        (user_id, concurso_id, subtopico_id, disciplina_id, bloco, codigo, titulo, topico_numero)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            user_id,
                            cid,
                            sub["id"],
                            disc["id"],
                            disc["bloco"],
                            sub["codigo"],
                            sub["titulo"],
                            top_num,
                        ),
                    )
                    # Garantir concurso_id e topico_numero atualizados em registros ja existentes sem alterar flags
                    if top_num is not None:
                        conn.execute(
                            """
                            UPDATE progresso_subtopicos
                            SET concurso_id = ?, bloco = ?, topico_numero = ?
                            WHERE user_id = ? AND subtopico_id = ?
                            """,
                            (cid, disc["bloco"], top_num, user_id, sub["id"]),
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
# TRILHA DE AULAS (VIDEOAULAS & PDFs) + PROGRESSO INDIVIDUAL POR AULA
# =====================================================================

def upsert_trilha_aula(
    concurso_id: str,
    bloco: str,
    disciplina: str,
    disciplina_id: str,
    topico_numero: int,
    topico_ementa: str,
    aula_numero: int,
    titulo: str,
    duracao_seg: int = 0,
    professor: str = "",
    formato: str = "video",
    tag_tipo: str = "teoria",
    ativa: int = 1,
    url: str = "",
    conn=None,
) -> int:
    sql = """
        INSERT INTO trilha_aulas (
            concurso_id, bloco, disciplina, disciplina_id, topico_numero,
            topico_ementa, aula_numero, titulo, duracao_seg, professor,
            formato, tag_tipo, ativa, url
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(concurso_id, disciplina, topico_numero, formato, aula_numero) DO UPDATE SET
            bloco = excluded.bloco,
            disciplina_id = excluded.disciplina_id,
            topico_ementa = excluded.topico_ementa,
            titulo = excluded.titulo,
            duracao_seg = excluded.duracao_seg,
            professor = excluded.professor,
            tag_tipo = excluded.tag_tipo,
            ativa = excluded.ativa,
            url = excluded.url
    """
    params = (
        concurso_id,
        bloco,
        disciplina,
        disciplina_id,
        int(topico_numero),
        topico_ementa or "",
        int(aula_numero),
        titulo,
        int(duracao_seg or 0),
        professor or "",
        formato,
        tag_tipo,
        int(ativa),
        url or "",
    )
    if conn is not None:
        conn.execute(sql, params)
        row = conn.execute(
            """
            SELECT id FROM trilha_aulas
            WHERE concurso_id = ? AND disciplina = ? AND topico_numero = ? AND formato = ? AND aula_numero = ?
            """,
            (concurso_id, disciplina, int(topico_numero), formato, int(aula_numero)),
        ).fetchone()
        return int(row["id"])

    with get_conn() as c:
        c.execute(sql, params)
        row = c.execute(
            """
            SELECT id FROM trilha_aulas
            WHERE concurso_id = ? AND disciplina = ? AND topico_numero = ? AND formato = ? AND aula_numero = ?
            """,
            (concurso_id, disciplina, int(topico_numero), formato, int(aula_numero)),
        ).fetchone()
        return int(row["id"])


def add_custom_pdf_aula(
    concurso_id: str,
    bloco: str,
    disciplina: str,
    disciplina_id: str,
    topico_numero: int,
    topico_ementa: str,
    titulo: str,
    professor: str = "",
    tag_tipo: str = "teoria",
    duracao_seg: int = 0,
) -> int:
    clean_title = (titulo or "").strip()
    if not clean_title:
        raise ValueError("Informe um título para a aula em PDF.")
    with get_conn() as conn:
        row = conn.execute(
            """
            SELECT COALESCE(MAX(aula_numero), 0) AS max_num
            FROM trilha_aulas
            WHERE concurso_id = ? AND disciplina = ? AND topico_numero = ? AND formato = 'pdf'
            """,
            (concurso_id, disciplina, int(topico_numero)),
        ).fetchone()
        next_num = int(row["max_num"] or 0) + 1
        return upsert_trilha_aula(
            concurso_id=concurso_id,
            bloco=bloco,
            disciplina=disciplina,
            disciplina_id=disciplina_id,
            topico_numero=topico_numero,
            topico_ementa=topico_ementa,
            aula_numero=next_num,
            titulo=clean_title,
            duracao_seg=duracao_seg,
            professor=(professor or "").strip(),
            formato="pdf",
            tag_tipo=tag_tipo,
            ativa=1,
            url="",
            conn=conn,
        )


def set_aula_progresso(user_id: int, aula_id: int, concluida: int, anotacao: str = None):
    now = datetime.now().isoformat(timespec="seconds")
    with get_conn() as conn:
        if anotacao is None:
            old = conn.execute(
                "SELECT anotacao FROM progresso_aulas WHERE user_id = ? AND aula_id = ?",
                (user_id, aula_id),
            ).fetchone()
            nota_val = old["anotacao"] if old else ""
        else:
            nota_val = anotacao

        conn.execute(
            """
            INSERT INTO progresso_aulas (user_id, aula_id, concluida, anotacao, updated_at)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(user_id, aula_id) DO UPDATE SET
                concluida = excluded.concluida,
                anotacao = excluded.anotacao,
                updated_at = excluded.updated_at
            """,
            (user_id, int(aula_id), int(bool(concluida)), nota_val, now),
        )


def bulk_set_aulas_progresso(user_id: int, updates: list):
    """Atualiza em lote [(aula_id, concluida, anotacao), ...] para um usuário."""
    now = datetime.now().isoformat(timespec="seconds")
    with get_conn() as conn:
        for item in updates:
            aula_id, concluida, anotacao = item[0], int(bool(item[1])), (item[2] if len(item) > 2 else None)
            if anotacao is None:
                old = conn.execute(
                    "SELECT anotacao FROM progresso_aulas WHERE user_id = ? AND aula_id = ?",
                    (user_id, int(aula_id)),
                ).fetchone()
                nota_val = old["anotacao"] if old else ""
            else:
                nota_val = str(anotacao)
            conn.execute(
                """
                INSERT INTO progresso_aulas (user_id, aula_id, concluida, anotacao, updated_at)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(user_id, aula_id) DO UPDATE SET
                    concluida = excluded.concluida,
                    anotacao = excluded.anotacao,
                    updated_at = excluded.updated_at
                """,
                (user_id, int(aula_id), concluida, nota_val, now),
            )


def get_aulas_for_concurso(user_id: int, concurso_id: str, include_inactive: bool = False) -> list:
    where_ativa = "" if include_inactive else "AND ta.ativa = 1"
    with get_conn() as conn:
        rows = conn.execute(
            f"""
            SELECT ta.id, ta.concurso_id, ta.bloco, ta.disciplina, ta.disciplina_id,
                   ta.topico_numero, ta.topico_ementa, ta.aula_numero, ta.titulo,
                   ta.duracao_seg, ta.professor, ta.formato, ta.tag_tipo, ta.ativa, ta.url,
                   COALESCE(pa.concluida, 0) AS concluida,
                   COALESCE(pa.anotacao, '') AS anotacao,
                   pa.updated_at
            FROM trilha_aulas ta
            LEFT JOIN progresso_aulas pa
                ON pa.aula_id = ta.id AND pa.user_id = ?
            WHERE ta.concurso_id = ? {where_ativa}
            ORDER BY ta.bloco, ta.disciplina, ta.topico_numero, ta.formato, ta.aula_numero
            """,
            (user_id, concurso_id),
        ).fetchall()
        return [dict(r) for r in rows]


def get_concurso_progress_summary(user_id: int, concurso_id: str = CONCURSO_DEFAULT) -> dict:
    """
    Calcula métricas unificadas por tópico, disciplina, bloco e geral para o concurso ativo.
    Regras:
    - Quando um tópico possui aulas ativas em `trilha_aulas` vinculadas ao seu `(disciplina_id, topico_numero)`,
      o percentual do tópico é calculado automaticamente pelas aulas marcadas em `progresso_aulas`.
    - Quando o tópico não possui aulas ativas vinculadas (ex.: subtópicos granulares da Petrobras ou
      Matemática Financeira na SEFAZ-BA), mantém o cálculo pelos checkboxes diretos em `progresso_subtopicos`.
    - O bloco bônus (`Bônus (Opcional)` na SEFAZ-BA) é rastreado separadamente e excluído da meta principal `% do Edital`.
    """
    info = get_concurso_info(concurso_id)
    bloco_bonus = info.get("bloco_bonus")
    edital = load_edital(concurso_id)
    disciplinas = get_all_disciplinas(edital, concurso_id)
    hoje = datetime.now().strftime("%Y-%m-%d")

    with get_conn() as conn:
        prog_rows = conn.execute(
            "SELECT * FROM progresso_subtopicos WHERE user_id = ? AND concurso_id = ?",
            (user_id, concurso_id),
        ).fetchall()
        prog_by_sub = {r["subtopico_id"]: dict(r) for r in prog_rows}

        aulas_rows = conn.execute(
            """
            SELECT ta.id, ta.bloco, ta.disciplina, ta.disciplina_id, ta.topico_numero,
                   ta.duracao_seg, ta.formato, ta.tag_tipo, ta.ativa,
                   COALESCE(pa.concluida, 0) AS concluida
            FROM trilha_aulas ta
            LEFT JOIN progresso_aulas pa ON pa.aula_id = ta.id AND pa.user_id = ?
            WHERE ta.concurso_id = ? AND ta.ativa = 1
            """,
            (user_id, concurso_id),
        ).fetchall()

        q_count_rows = conn.execute(
            "SELECT disciplina_id, COUNT(*) AS cnt FROM questoes WHERE concurso_id = ? GROUP BY disciplina_id",
            (concurso_id,),
        ).fetchall()
        q_count_map = {r["disciplina_id"]: int(r["cnt"]) for r in q_count_rows}

        perf_rows = conn.execute(
            """
            SELECT q.disciplina_id, COUNT(r.id) AS respondidas, SUM(r.acertou) AS acertos
            FROM respostas_usuario r
            JOIN questoes q ON q.id = r.questao_id
            WHERE r.user_id = ? AND q.concurso_id = ?
            GROUP BY q.disciplina_id
            """,
            (user_id, concurso_id),
        ).fetchall()
        perf_map = {
            r["disciplina_id"]: (int(r["respondidas"] or 0), int(r["acertos"] or 0))
            for r in perf_rows
        }

        total_questoes_concurso = conn.execute(
            "SELECT COUNT(*) FROM questoes WHERE concurso_id = ?", (concurso_id,)
        ).fetchone()[0]

        q_user_tot = conn.execute(
            """
            SELECT COUNT(r.id) AS resp, COALESCE(SUM(r.acertou), 0) AS acertos
            FROM respostas_usuario r
            JOIN questoes q ON q.id = r.questao_id
            WHERE r.user_id = ? AND q.concurso_id = ?
            """,
            (user_id, concurso_id),
        ).fetchone()

        erros_pend = conn.execute(
            """
            SELECT COUNT(*)
            FROM caderno_erros ce
            JOIN questoes q ON q.id = ce.questao_id
            WHERE ce.user_id = ? AND ce.resolvido = 0 AND q.concurso_id = ?
            """,
            (user_id, concurso_id),
        ).fetchone()[0]

    # Indexar aulas por (disciplina_id, topico_numero) e por disciplina_id
    aulas_by_topic = {}
    aulas_by_disc = {}
    for a in aulas_rows:
        ad = dict(a)
        key_t = (ad["disciplina_id"], int(ad["topico_numero"]))
        aulas_by_topic.setdefault(key_t, []).append(ad)
        aulas_by_disc.setdefault(ad["disciplina_id"], []).append(ad)

    disc_summaries = []
    topic_pcts_meta = []
    teoria_done_meta = 0
    total_sub_meta = 0
    rev_vencidas = 0

    horas_totais_meta = 0
    horas_estudadas_meta = 0
    aulas_totais_meta = 0
    aulas_concluidas_meta = 0

    bonus_stats = {
        "aulas_totais": 0,
        "aulas_concluidas": 0,
        "horas_totais_seg": 0,
        "horas_estudadas_seg": 0,
        "pct": 0.0,
    }

    for disc in disciplinas:
        did = disc["id"]
        bloco = disc["bloco"]
        is_bonus = bool(bloco_bonus and bloco == bloco_bonus)
        subs = disc.get("subtopicos", [])
        disc_aulas = aulas_by_disc.get(did, [])

        disc_horas_tot = sum(int(a["duracao_seg"] or 0) for a in disc_aulas)
        disc_horas_est = sum(int(a["duracao_seg"] or 0) for a in disc_aulas if a["concluida"])
        disc_aulas_tot = len(disc_aulas)
        disc_aulas_ok = sum(1 for a in disc_aulas if a["concluida"])

        if is_bonus:
            bonus_stats["aulas_totais"] += disc_aulas_tot
            bonus_stats["aulas_concluidas"] += disc_aulas_ok
            bonus_stats["horas_totais_seg"] += disc_horas_tot
            bonus_stats["horas_estudadas_seg"] += disc_horas_est
        else:
            horas_totais_meta += disc_horas_tot
            horas_estudadas_meta += disc_horas_est
            aulas_totais_meta += disc_aulas_tot
            aulas_concluidas_meta += disc_aulas_ok

        sub_pcts = []
        sub_teoria_ok = 0
        for sub in subs:
            sid = sub["id"]
            p = prog_by_sub.get(sid, {})
            top_num = sub.get("topico_numero")
            t_aulas = aulas_by_topic.get((did, int(top_num)), []) if top_num is not None else []

            if t_aulas:
                ok_c = sum(1 for a in t_aulas if a["concluida"])
                t_pct = 100.0 * ok_c / len(t_aulas)
                t_done = 1 if ok_c == len(t_aulas) else 0
            else:
                pts = (
                    int(p.get("teoria_ok", 0))
                    + int(p.get("rev_24h_ok", 0))
                    + int(p.get("rev_7d_ok", 0))
                    + int(p.get("rev_30d_ok", 0))
                    + int(p.get("questoes_ok", 0))
                )
                t_pct = 100.0 * pts / 5.0
                t_done = int(p.get("teoria_ok", 0))

            prox_rev = p.get("proxima_revisao")
            if not is_bonus and prox_rev and prox_rev != "CONCLUIDO" and prox_rev <= hoje:
                rev_vencidas += 1

            sub_pcts.append(t_pct)
            sub_teoria_ok += t_done
            if not is_bonus:
                topic_pcts_meta.append(t_pct)
                teoria_done_meta += t_done
                total_sub_meta += 1

        disc_pct = round(sum(sub_pcts) / len(sub_pcts), 1) if sub_pcts else 0.0
        resp_d, acert_d = perf_map.get(did, (0, 0))
        taxa_d = round(100.0 * acert_d / resp_d, 1) if resp_d > 0 else 0.0

        disc_summaries.append(
            {
                "disciplina_id": did,
                "nome": disc["nome"],
                "nome_curto": disc["nome"].split("(")[0].strip()[:34],
                "bloco": bloco,
                "is_bonus": is_bonus,
                "peso": disc.get("peso_estrategico", "Alto"),
                "total_sub": len(subs),
                "teoria_ok": sub_teoria_ok,
                "progresso_pct": disc_pct,
                "aulas_totais": disc_aulas_tot,
                "aulas_concluidas": disc_aulas_ok,
                "horas_totais_seg": disc_horas_tot,
                "horas_estudadas_seg": disc_horas_est,
                "qtd_banco": q_count_map.get(did, 0),
                "respondidas": resp_d,
                "acertos": acert_d,
                "taxa_acerto": taxa_d,
            }
        )

    if bonus_stats["aulas_totais"] > 0:
        bonus_stats["pct"] = round(100.0 * bonus_stats["aulas_concluidas"] / bonus_stats["aulas_totais"], 1)

    pct_geral = round(sum(topic_pcts_meta) / len(topic_pcts_meta), 1) if topic_pcts_meta else 0.0
    pct_teoria = round(100.0 * teoria_done_meta / max(1, total_sub_meta), 1)
    pct_horas = round(100.0 * horas_estudadas_meta / horas_totais_meta, 1) if horas_totais_meta > 0 else 0.0
    pct_aulas = round(100.0 * aulas_concluidas_meta / aulas_totais_meta, 1) if aulas_totais_meta > 0 else 0.0

    tot_resp = int(q_user_tot["resp"] or 0)
    tot_acert = int(q_user_tot["acertos"] or 0)
    taxa_acerto = round(100.0 * tot_acert / tot_resp, 1) if tot_resp > 0 else 0.0

    return {
        "concurso_id": concurso_id,
        "total_subtopicos": total_sub_meta,
        "teoria_ok": teoria_done_meta,
        "pct_teoria": pct_teoria,
        "pct_geral": pct_geral,
        "rev_vencidas": rev_vencidas,
        "erros_pendentes": int(erros_pend or 0),
        "total_questoes_banco": int(total_questoes_concurso or 0),
        "total_respostas": tot_resp,
        "total_acertos": tot_acert,
        "taxa_acerto": taxa_acerto,
        "aulas_totais": aulas_totais_meta,
        "aulas_concluidas": aulas_concluidas_meta,
        "pct_aulas": pct_aulas,
        "horas_totais_seg": horas_totais_meta,
        "horas_estudadas_seg": horas_estudadas_meta,
        "pct_horas": pct_horas,
        "bonus_stats": bonus_stats,
        "disciplinas": disc_summaries,
    }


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


def save_anotacao_disciplina(user_id: int, disciplina_id: str, conteudo: str, concurso_id: str = CONCURSO_DEFAULT):
    now = datetime.now().isoformat(timespec="seconds")
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO anotacoes_disciplina (user_id, concurso_id, disciplina_id, conteudo, atualizado_em)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(user_id, disciplina_id) DO UPDATE SET
                concurso_id = excluded.concurso_id,
                conteudo = excluded.conteudo,
                atualizado_em = excluded.atualizado_em
            """,
            (user_id, concurso_id, disciplina_id, conteudo, now),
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
    print(f"Banco multiusuário e multi-concurso inicializado/migrado com sucesso em: {DB_PATH}")
