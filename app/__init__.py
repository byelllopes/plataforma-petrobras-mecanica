import importlib
import sys


def ensure_fresh_modules():
    """
    Garante que, em hot-reloads do Streamlit Cloud (onde o processo Python
    reaproveita sys.modules de um commit anterior), `app.db` e `app.utils.ui_theme`
    sejam recarregados caso faltem símbolos novos da versão multi-concurso.
    """
    db_mod = sys.modules.get("app.db")
    if db_mod is not None and (
        not hasattr(db_mod, "get_concurso_info")
        or not hasattr(db_mod, "get_aulas_for_concurso")
        or not hasattr(db_mod, "format_hours_short")
    ):
        importlib.reload(db_mod)

    theme_mod = sys.modules.get("app.utils.ui_theme")
    if theme_mod is not None and not hasattr(theme_mod, "get_active_concurso_id"):
        importlib.reload(theme_mod)
