import os
import json
import base64
import unicodedata
import requests

from app.utils.pdf_generator import load_teoria

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def _norm(s: str) -> str:
    return unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode("ascii").lower()


def gerar_explicacao_offline(questao: dict, disciplina_nome: str) -> str:
    """
    Gera uma explicação técnica passo a passo 100% offline baseada na teoria da disciplina,
    nas equações LaTeX mais aderentes ao enunciado, no perfil da banca e no gabarito oficial.
    """
    did = questao["disciplina_id"]
    teoria = load_teoria(did) or {}
    gabarito = questao.get("gabarito") or "Não informado"
    anulada = bool(questao.get("anulada"))
    banca = questao.get("banca", "")
    formato = questao.get("formato", "")
    enunciado = questao.get("enunciado") or ""
    alternativas = questao.get("alternativas") or {}
    texto_busca = _norm(enunciado + " " + " ".join(alternativas.values()))

    linhas = []
    linhas.append(f"### Resolução Técnica Guiada — {disciplina_nome}")
    linhas.append(f"**Banca:** {banca} | **Órgão/Ano:** {questao.get('orgao', '')} ({questao.get('ano', '')}) | **Questão nº {questao.get('numero', '')}**\n")

    if anulada or gabarito == "X":
        linhas.append("> **Atenção:** Esta questão foi **ANULADA** no gabarito oficial definitivo da banca (geralmente por ambiguidade de enunciado, erro de unidade/cálculo ou mais de uma resposta correta).\n")
    else:
        if formato == "certo_errado":
            rotulo = "CERTO (C)" if gabarito == "C" else "ERRADO (E)"
            linhas.append(f"**Gabarito Oficial Definitivo:** `{rotulo}`\n")
        else:
            alt_txt = alternativas.get(gabarito, "")
            linhas.append(f"**Gabarito Oficial:** Alternativa **`({gabarito})`** — {alt_txt}\n")

    # 1. Selecionar seções e equações mais relevantes da base teórica
    secoes = teoria.get("secoes", [])
    ranked_secoes = []
    for sec in secoes:
        sec_text = _norm(sec.get("titulo", "") + " " + sec.get("conteudo", ""))
        # Calcular sobreposição de termos com >= 5 caracteres
        palavras_q = set(w for w in texto_busca.split() if len(w) >= 5)
        hits = sum(1 for w in palavras_q if w in sec_text)
        ranked_secoes.append((hits, sec))
    ranked_secoes.sort(key=lambda x: -x[0])

    top_sec = ranked_secoes[0][1] if ranked_secoes else None

    linhas.append("#### Passo 1 — Identificação do Conceito & Base Teórica")
    if top_sec:
        linhas.append(f"**Tópico mais aderente:** *{top_sec['titulo']}*\n")
        linhas.append(top_sec.get("conteudo", ""))
    elif teoria.get("visao_geral"):
        linhas.append(teoria["visao_geral"])

    # 2. Equações aplicáveis
    eqs_encontradas = []
    for _, sec in ranked_secoes[:2]:
        for eq in sec.get("equacoes", []):
            eqs_encontradas.append(eq)

    if eqs_encontradas:
        linhas.append("\n#### Passo 2 — Equações & Relações Fundamentais Aplicáveis")
        for eq in eqs_encontradas[:3]:
            linhas.append(f"- **{eq['nome']}:**")
            linhas.append(f"$$\n{eq['latex']}\n$$")
            if eq.get("descricao"):
                linhas.append(f"  *{eq['descricao']}*")

    # 3. Estratégia de conferência do gabarito
    linhas.append("\n#### Passo 3 — Verificação Direta do Gabarito")
    if formato == "certo_errado":
        if gabarito == "C":
            linhas.append(
                "- No estilo **Cebraspe**, o item foi julgado **CERTO**: valide que cada condição de contorno, unidade do SI e relação física/normativa descrita no enunciado está alinhada com o conceito acima."
            )
        elif gabarito == "E":
            linhas.append(
                "- No estilo **Cebraspe**, o item foi julgado **ERRADO**: procure a inversão clássica da banca — troca de sinal/convenção, inversão de causa e efeito, generalização indevida (*'sempre'*, *'nunca'*, *'exclusivamente'*) ou erro de ordem de grandeza/unidade."
            )
    else:
        linhas.append(
            f"- Na **Cesgranrio**, confirme a alternativa **({gabarito})** substituindo os dados do enunciado nas equações do Passo 2 (atenção às conversões: °C → K, rpm → rad/s, mm → m, kPa → Pa, L → m³)."
        )

    # 4. Alertas / pegadinhas da banca
    pegadinhas = teoria.get("pegadinhas_banca", [])
    if pegadinhas:
        linhas.append("\n#### Passo 4 — Pegadinhas Recorrentes nesta Disciplina")
        for p in pegadinhas[:3]:
            linhas.append(f"- {p}")

    linhas.append(
        "\n---\n*Dica: Para obter uma resolução algébrica/numérica customizada especificamente para os números exatos desta questão, informe sua `GEMINI_API_KEY` opcional na barra lateral.*"
    )
    return "\n".join(linhas)


def gerar_explicacao_gemini(questao: dict, disciplina_nome: str, api_key: str) -> str:
    """
    Gera resolução detalhada passo a passo de Engenharia Mecânica via Gemini API (com suporte multimodal
    para figuras recortadas do PDF).
    """
    gabarito = questao.get("gabarito") or "Não informado"
    formato = questao.get("formato", "")
    alternativas = questao.get("alternativas") or {}
    alt_str = "\n".join(f"({k}) {v}" for k, v in sorted(alternativas.items())) if formato != "certo_errado" else "Item Certo (C) ou Errado (E)"

    prompt = (
        f"Você é um Professor Especialista em Engenharia Mecânica preparando um candidato para o concurso "
        f"da Petrobras (Engenheiro de Equipamentos Júnior - Mecânica).\n"
        f"Resolva PASSO A PASSO, com máximo rigor técnico e equações em LaTeX ($...$ e $$...$$), a questão oficial abaixo.\n\n"
        f"- Órgão/Banca/Ano: {questao.get('orgao')} / {questao.get('banca')} / {questao.get('ano')}\n"
        f"- Disciplina: {disciplina_nome}\n"
        f"- Gabarito Oficial: {gabarito} ({'ANULADA' if questao.get('anulada') else 'Válida'})\n\n"
    )
    if questao.get("texto_base"):
        prompt += f"TEXTO-BASE:\n{questao['texto_base']}\n\n"
    prompt += f"ENUNCIADO (Q{questao.get('numero')}):\n{questao.get('enunciado')}\n\n"
    prompt += f"ALTERNATIVAS:\n{alt_str}\n\n"
    prompt += (
        "Estruture a resposta em:\n"
        "1. **Dados e Conceito Central**\n"
        "2. **Desenvolvimento Passo a Passo** (com equações LaTeX e checagem dimensional/unidades)\n"
        "3. **Conclusão e Justificativa do Gabarito Oficial** (explicando por que as demais alternativas ou a inversão do Cebraspe estão erradas)."
    )

    parts = [{"text": prompt}]

    # Anexar imagem recortada da questao se existir (cross-platform)
    for rel_img in (questao.get("imagens") or [])[:2]:
        abs_img = os.path.join(BASE_DIR, *rel_img.replace("\\", "/").split("/"))
        if os.path.exists(abs_img):
            with open(abs_img, "rb") as f:
                b64 = base64.b64encode(f.read()).decode("ascii")
            parts.append({"inline_data": {"mime_type": "image/png", "data": b64}})

    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={api_key.strip()}"
    payload = {
        "contents": [{"parts": parts}],
        "generationConfig": {"temperature": 0.2, "maxOutputTokens": 2048},
    }
    r = requests.post(url, json=payload, timeout=45)
    if r.status_code != 200:
        raise RuntimeError(f"Erro Gemini API ({r.status_code}): {r.text[:250]}")
    data = r.json()
    text = data["candidates"][0]["content"]["parts"][0]["text"]
    return text
