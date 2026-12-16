import os
import sys
import pandas as pd
import streamlit as st

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from app.db import load_edital, get_all_disciplinas
from app.utils.ui_theme import inject_theme, render_sidebar
from app.utils.pdf_generator import load_teoria

st.set_page_config(
    page_title="Guia Rápido de Normas & Fórmulas • Petrobras Mecânica",
    page_icon="📐",
    layout="wide",
)

inject_theme()
active_user = render_sidebar()

edital = load_edital()
disciplinas = get_all_disciplinas(edital)

st.markdown(
    """
    <div class="hero-banner">
        <div class="hero-badge">CONSULTA RÁPIDA DE ENGENHARIA • NORMAS PETROBRAS / TRANSPETRO & FORMULÁRIO LATEX</div>
        <h1>📐 Guia Rápido de Normas Técnicas & Fórmulas de Prova</h1>
        <p>Resumo prático das normas mais cobradas em provas de Engenharia de Equipamentos (NR-13, ASME VIII, API 650, API 610 e AWS D1.1), banco pesquisável de equações em LaTeX e tabela de conversões Oil & Gas.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

tab_normas, tab_formulas, tab_conv = st.tabs(
    [
        "📚 Normas Técnicas (NR-13, ASME VIII, API 650, API 610, AWS D1.1)",
        "🧮 Formulário Geral Pesquisável (LaTeX)",
        "🔄 Conversões & Constantes de Prova (SI / Oil & Gas)",
    ]
)

# =====================================================================
# ABA 1: RESUMO PRÁTICO DAS 5 GRANDES NORMAS
# =====================================================================
with tab_normas:
    n_tabs = st.tabs(["NR-13", "ASME VIII (Div. 1 & 2)", "API 650", "API 610", "AWS D1.1"])

    # ---------------- NR-13 ----------------
    with n_tabs[0]:
        st.markdown(
            """
            <div class="norm-header">
                <h3>NR-13 — Caldeiras, Vasos de Pressão, Tubulações e Tanques Metálicos de Armazenamento</h3>
                <span>Norma Regulamentadora Brasileira (MTE) • Cobrança recorrente em Petrobras e Transpetro (Cebraspe e Cesgranrio)</span>
            </div>
            """,
            unsafe_allow_html=True,
        )

        col1, col2 = st.columns(2)
        with col1:
            st.markdown("#### 🔥 Classificação de Caldeiras (NR-13)")
            st.markdown(
                """
                - **Categoria A:** Pressão de operação **igual ou superior a 1.960 kPa (19,98 kgf/cm²)**, com volume superior a **100 L**.
                - **Categoria B:** Todas as caldeiras não enquadradas na Categoria A (pressão > 60 kPa e < 1.960 kPa, ou volume ≤ 100 L).
                - **Enquadramento:** Equipamentos destinados a produzir e acumular vapor sob pressão superior à atmosférica, utilizando qualquer fonte de energia (exceto refervedores/trocadores de processo).
                - **Dispositivos obrigatórios:** Válvula de segurança (PSV) ajustada ≤ PMTA, indicador de pressão (manômetro), injetor/sistema de alimentação de água independente, sistema de drenagem rápida e indicação de nível d'água.
                """
            )
            st.markdown("#### 🛡️ Condições de Risco Grave e Iminente (RGI)")
            st.markdown(
                """
                - Ausência ou bloqueio indevido de dispositivo de segurança (PSV / disco de ruptura).
                - Atraso na inspeção de segurança periódica (ISP) de caldeiras.
                - Operação de caldeira por operador sem treinamento/habilitação NR-13.
                - Ausência de controle/indicação de nível de água em caldeira.
                """
            )

        with col2:
            st.markdown("#### 🛢️ Classificação de Vasos de Pressão (Fluido × P·V)")
            df_nr13_cat = pd.DataFrame(
                [
                    {"Classe de Fluido": "Classe A (Inflamáveis, tóxicos ≤ 20 ppm, H₂, acetileno)", "Grupo 1 (PV ≥ 100)": "Cat. I", "Grupo 2 (30 ≤ PV < 100)": "Cat. I", "Grupo 3 (2,5 ≤ PV < 30)": "Cat. II", "Grupo 4 (1 ≤ PV < 2,5)": "Cat. III", "Grupo 5 (PV < 1)": "Cat. III"},
                    {"Classe de Fluido": "Classe B (Combustíveis T ≥ 200 °C, tóxicos > 20 ppm)", "Grupo 1 (PV ≥ 100)": "Cat. I", "Grupo 2 (30 ≤ PV < 100)": "Cat. II", "Grupo 3 (2,5 ≤ PV < 30)": "Cat. III", "Grupo 4 (1 ≤ PV < 2,5)": "Cat. IV", "Grupo 5 (PV < 1)": "Cat. IV"},
                    {"Classe de Fluido": "Classe C (Vapor d'água, gases asfixiantes, ar comprimido)", "Grupo 1 (PV ≥ 100)": "Cat. I", "Grupo 2 (30 ≤ PV < 100)": "Cat. II", "Grupo 3 (2,5 ≤ PV < 30)": "Cat. III", "Grupo 4 (1 ≤ PV < 2,5)": "Cat. IV", "Grupo 5 (PV < 1)": "Cat. V"},
                    {"Classe de Fluido": "Classe D (Água e outros fluidos não enquadrados acima)", "Grupo 1 (PV ≥ 100)": "Cat. II", "Grupo 2 (30 ≤ PV < 100)": "Cat. III", "Grupo 3 (2,5 ≤ PV < 30)": "Cat. IV", "Grupo 4 (1 ≤ PV < 2,5)": "Cat. V", "Grupo 5 (PV < 1)": "Cat. V"},
                ]
            )
            st.dataframe(df_nr13_cat, width="stretch", hide_index=True)
            st.caption("P em MPa (pressão máxima de operação) e V em m³ (volume interno). Enquadra vasos com P·V > 8 (kPa·m³) ou fluidos Classe A independentemente de P·V.")

            st.markdown("#### 📅 Prazos Máximos de Inspeção Periódica (Vasos — Externo / Interno)")
            df_prazos = pd.DataFrame(
                [
                    {"Categoria": "I", "Sem SPIE (Ext / Int)": "1 ano / 3 anos", "Com SPIE (Ext / Int)": "3 anos / 6 anos"},
                    {"Categoria": "II", "Sem SPIE (Ext / Int)": "2 anos / 4 anos", "Com SPIE (Ext / Int)": "4 anos / 8 anos"},
                    {"Categoria": "III", "Sem SPIE (Ext / Int)": "3 anos / 6 anos", "Com SPIE (Ext / Int)": "5 anos / 10 anos"},
                    {"Categoria": "IV", "Sem SPIE (Ext / Int)": "4 anos / 8 anos", "Com SPIE (Ext / Int)": "6 anos / 12 anos"},
                    {"Categoria": "V", "Sem SPIE (Ext / Int)": "5 anos / 10 anos", "Com SPIE (Ext / Int)": "7 anos / a critério"},
                ]
            )
            st.dataframe(df_prazos, width="stretch", hide_index=True)

        st.markdown(
            "<div class='trap-box'>⚠️ <b>Pegadinha Petrobras/NR-13:</b> Empresas com <b>SPIE</b> (Serviço Próprio de Inspeção de Equipamentos, certificado por organismo acreditado — padrão nas refinarias e plataformas da Petrobras!) possuem <b>prazos máximos de inspeção ampliados</b> e podem aplicar Inspeção Baseada em Risco (IBR). A responsabilidade técnica das inspeções é sempre do <b>Profissional Legalmente Habilitado (PLH)</b> — Engenheiro Mecânico com registro ativo no CREA.</div>",
            unsafe_allow_html=True,
        )

    # ---------------- ASME VIII ----------------
    with n_tabs[1]:
        st.markdown(
            """
            <div class="norm-header">
                <h3>ASME BPVC Seção VIII — Regras para Construção de Vasos de Pressão (Divisão 1 e Divisão 2)</h3>
                <span>Código internacional de referência para projeto, fabricação, inspeção e ensaios de vasos pressurizados</span>
            </div>
            """,
            unsafe_allow_html=True,
        )

        a1, a2 = st.columns(2)
        with a1:
            st.markdown("#### ⚖️ Divisão 1 vs Divisão 2 (Comparativo de Prova)")
            df_asme = pd.DataFrame(
                [
                    {"Critério": "Filosofia de Projeto", "ASME VIII Div. 1": "Design by Rule (fórmulas fechadas)", "ASME VIII Div. 2": "Design by Analysis (análise detalhada de tensões / MEF)"},
                    {"Critério": "Fator de Segurança sobre Su", "ASME VIII Div. 1": "3,5 (mais conservador, parede mais espessa)", "ASME VIII Div. 2": "2,4 (permite paredes mais finas / maior tensão admissível)"},
                    {"Critério": "Critério de Falha", "ASME VIII Div. 1": "Máxima Tensão Principal", "ASME VIII Div. 2": "Máxima Tensão de Cisalhamento (Tresca) / von Mises"},
                    {"Critério": "Exigência de END / Controle", "ASME VIII Div. 1": "Moderada (Total, Spot ou Sem RX via fator E)", "ASME VIII Div. 2": "Altamente rigorosa (END extensivo + análise de fadiga)"},
                    {"Critério": "Aplicação Típica", "ASME VIII Div. 1": "Maioria dos vasos industriais (15 a 3.000 psi)", "ASME VIII Div. 2": "Reatores de alta pressão, grandes espessuras, serviços cíclicos"},
                ]
            )
            st.dataframe(df_asme, width="stretch", hide_index=True)

        with a2:
            st.markdown("#### 📐 Equações Clássicas — ASME VIII Div. 1 (UG-27 & UG-32)")
            st.markdown("**1. Costado Cilíndrico — Tensão Circunferencial (Junta Longitudinal — governa o projeto!):**")
            st.latex(r"t = \frac{P R}{S E - 0{,}6 P} + C_A \qquad \left(t \le 0{,}5 R \ \text{ou}\ P \le 0{,}385 S E\right)")
            st.markdown("**2. Costado Cilíndrico — Tensão Longitudinal (Junta Circunferencial):**")
            st.latex(r"t = \frac{P R}{2 S E + 0{,}4 P} + C_A")
            st.markdown("**3. Casco Esférico / Tampo Hemisférico e Tampo Elíptico 2:1:**")
            st.latex(r"t_{\mathrm{esf}} = \frac{P R}{2 S E - 0{,}2 P} + C_A \qquad ; \qquad t_{\mathrm{elip\,2:1}} = \frac{P D}{2 S E - 0{,}2 P} + C_A")
            st.markdown("**4. Pressão de Teste Hidrostático Padrão (UG-99):**")
            st.latex(r"P_{\mathrm{TH}} = 1{,}3 \times \mathrm{MAWP} \times \frac{S_{\mathrm{teste}}}{S_{\mathrm{projeto}}}")
            st.caption("P = pressão interna de projeto; R = raio interno (D/2); S = tensão admissível na temperatura de projeto; E = eficiência de junta soldada (1,00 = RX total; 0,85 = RX por pontos/spot; 0,70 = sem RX em junta topo dupla); C_A = margem de corrosão.")

        st.markdown(
            "<div class='trap-box'>⚠️ <b>Pegadinha ASME VIII:</b> A eficiência de junta <b>E</b> depende da extensão do exame radiográfico (UW-12) e do tipo de junta! E lembre: a tensão circunferencial é ~2× a longitudinal, portanto a <b>solda longitudinal</b> sofre o dobro do esforço da solda circunferencial!</div>",
            unsafe_allow_html=True,
        )

    # ---------------- API 650 ----------------
    with n_tabs[2]:
        st.markdown(
            """
            <div class="norm-header">
                <h3>API 650 — Tanques Soldados de Aço para Armazenamento de Petróleo (Atmosféricos)</h3>
                <span>Norma central na Transpetro (Terminais e Oleodutos) e Parques de Tanques da Petrobras</span>
            </div>
            """,
            unsafe_allow_html=True,
        )

        p1, p2 = st.columns(2)
        with p1:
            st.markdown("#### 🛢️ Escopo, Pressão Limite e Tipos de Teto")
            st.markdown(
                """
                - **Escopo de Pressão:** Pressão interna próxima à atmosférica — **≤ 2,5 psig (17,2 kPa man.)** no espaço vapor (acima disso até 15 psig usa-se **API 620**; acima de 15 psig usa-se **ASME VIII**). Temperatura máxima usual: **93 °C** (até 260 °C com Anexo M).
                - **Teto Fixo (Cônico ou Domo):** Para produtos de baixa pressão de vapor (óleo diesel, óleo combustível, água). Em tanques de teto fixo cônico, projeta-se a **junta frangível teto-costado** (*frangible roof-to-shell joint*) para que, em caso de sobrepressão interna emergencial, o teto rompa antes do costado ou fundo, evitando vazamento catastrófico!
                - **Teto Flutuante Externo (EFR) ou Interno (IFR):** O teto apoia-se diretamente sobre o líquido (com selo periférico), **eliminando o espaço vapor** → reduz drasticamente perdas por evaporação, emissão de VOCs e risco de incêndio/explosão (padrão para petróleo cru, gasolina e nafta!).
                - **Anéis de Contraventamento (*Wind Girders*):** Essenciais no topo de tanques abertos (teto flutuante externo) para evitar flambagem do costado por ação do vento.
                - **Normas irmãs:** **API 653** regula inspeção, reparo, alteração e reconstrução de tanques em serviço; **API 2000** regula dimensionamento de válvulas de alívio/respiro (P/V).
                """
            )
        with p2:
            st.markdown("#### 📐 Método de 1 Pé (*One-Foot Method* — Espessura do Costado)")
            st.markdown("Calcula a espessura requerida de cada anel do costado a **0,3 m (1 pé)** acima da junta inferior do anel (válido para tanques com $D \\le 61\\ \\mathrm{m}$):")
            st.latex(r"t_d = \frac{4{,}9 \, D \, (H - 0{,}3) \, G}{S_d} + C_A")
            st.latex(r"t_t = \frac{4{,}9 \, D \, (H - 0{,}3)}{S_t}")
            st.caption(
                "t_d = espessura de projeto (mm); t_t = espessura para teste hidrostático com água (G = 1,0); "
                "D = diâmetro nominal (m); H = altura da coluna líquida acima da borda inferior do anel (m); "
                "G = densidade relativa do produto (≥ 1,0 se mais denso que água); S_d, S_t = tensões admissíveis (MPa); C_A = margem de corrosão (mm). "
                "Adota-se sempre o MAIOR valor entre t_d, t_t e a espessura nominal mínima construtiva!"
            )
            st.markdown("#### 🧪 Teste Hidrostático (API 650)")
            st.markdown(
                "Realizado com **água limpa** até o nível máximo de projeto, monitorando o **recalque diferencial** da fundação e verificando estanqueidade das chapas de fundo (caixa de vácuo / *vacuum box*)."
            )

    # ---------------- API 610 ----------------
    with n_tabs[3]:
        st.markdown(
            """
            <div class="norm-header">
                <h3>API 610 (ISO 13709) — Bombas Centrífugas para Indústrias de Petróleo, Petroquímica e Gás Natural</h3>
                <span>Especificação obrigatória para bombas de processo críticas na Petrobras e Transpetro</span>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.markdown("#### ⚙️ Classificação Construtiva das Bombas API 610")
        df_api610 = pd.DataFrame(
            [
                {"Família": "OH (Overhung — Rotor em Balanço)", "Tipos": "OH1, OH2, OH3, OH4, OH5, OH6", "Características Principais": "Impulsor montado na extremidade do eixo. OH2 (suporte na linha de centro / centerline mounted) é a mais usada em refinarias por suportar expansão térmica sem desalinhar! OH3 é vertical in-line com caixa de mancais própria."},
                {"Família": "BB (Between Bearings — Entre Mancais)", "Tipos": "BB1, BB2, BB3, BB4, BB5", "Características Principais": "Eixo apoiado em mancais nas duas extremidades → maior rigidez rotodinâmica para altas pressões/vazões. BB1/BB2 (1–2 estágios, bipartida axial/radial); BB3 (multiestágio axialmente bipartida); BB5 (multiestágio tipo BARREL / duplo casco para altíssima pressão e fluidos inflamáveis/H₂!)."},
                {"Família": "VS (Vertically Suspended — Vertical Suspensa)", "Tipos": "VS1 a VS7", "Características Principais": "Bomba submersa ou em poço/barril (can pump — VS6/VS7). Excelente quando o NPSH disponível na planta é baixíssimo (o 1º estágio fica abaixo do nível do solo aumentando a carga estática de sucção!)."},
            ]
        )
        st.dataframe(df_api610, width="stretch", hide_index=True)

        k1, k2 = st.columns(2)
        with k1:
            st.markdown("#### 📋 Requisitos Chave da API 610")
            st.markdown(
                """
                - **Vida útil de projeto:** Mínimo de **20 anos** de serviço e operação ininterrupta de pelo menos **3 anos** sem parada para manutenção.
                - **Curva Característica Estável:** A curva Altura × Vazão ($H \\times Q$) deve ser **continuamente ascendente até o ponto de shut-off** ($Q = 0$), com elevação mínima de **10%** do ponto nominal até o *shut-off* (essencial para operação estável em paralelo!).
                - **Região Preferencial de Operação (POR):** Entre **70% e 120% do BEP** (*Best Efficiency Point*). O ponto nominal deve estar entre **80% e 110% do BEP**.
                - **Selagem Mecânica:** Obrigatoriamente conforme **API 682** (selos cartucho padronizados — Planos API de lavagem/resfriamento, ex.: Plano 11, Plano 21, Plano 52/53A).
                """
            )
        with k2:
            st.markdown("#### 📐 Critérios Hidráulicos e Mecânicos")
            st.latex(r"\mathrm{NPSH}_A > \mathrm{NPSH}_{R\,(3\%)} \quad (\text{margem típica } \ge 0{,}6\text{ a }1{,}0\ \mathrm{m})")
            st.latex(r"N_s = \frac{N \sqrt{Q}}{H^{3/4}} \qquad ; \qquad N_{ss} = \frac{N \sqrt{Q}}{\mathrm{NPSH}_R^{3/4}}")
            st.caption("N_s = velocidade específica (define geometria do rotor: radial/baixo Ns → misto → axial/alto Ns). N_ss = velocidade específica de sucção (API recomenda manter abaixo de ~11.000 US / 213 SI para evitar recirculação na sucção!).")
            st.markdown(
                "<div class='trap-box'>⚠️ <b>Pegadinha API 610:</b> Para bombeamento de hidrocarbonetos quentes (> 175 °C) ou alta pressão, bombas <b>OH2 (apoio na linha de centro)</b> e <b>BB2/BB5 (carcaça radialmente bipartida)</b> são obrigatórias para evitar vazamentos em flanges axiais e desalinhamento térmico!</div>",
                unsafe_allow_html=True,
            )

    # ---------------- AWS D1.1 ----------------
    with n_tabs[4]:
        st.markdown(
            """
            <div class="norm-header">
                <h3>AWS D1.1 — Structural Welding Code — Steel (Soldagem Estrutural em Aço)</h3>
                <span>Referência em estruturas metálicas, jaquetas offshore, módulos de FPSO e suportação industrial</span>
            </div>
            """,
            unsafe_allow_html=True,
        )

        w1, w2 = st.columns(2)
        with w1:
            st.markdown("#### 🏗️ Escopo, Qualificação e Pré-Qualificação")
            st.markdown(
                """
                - **Escopo:** Estruturas soldadas de aços carbono e baixa liga com espessura **≥ 3 mm (1/8")** e limite de escoamento mínimo especificado até **690 MPa (100 ksi)**.
                - **Documentação de Soldagem:**
                  - **WPS (EPS):** Especificação do Procedimento de Soldagem (instrução para o soldador).
                  - **PQR (RQPS):** Registro de Qualificação do Procedimento (resultados dos ensaios mecânicos — tração, dobramento, impacto).
                  - **WPQ (RQS):** Qualificação de Desempenho do Soldador (comprova habilidade manual).
                - **WPS Pré-Qualificada (Dispensa ensaios PQR!):** Permitida **APENAS** para os processos **SMAW, SAW, FCAW e GMAW (exceto transferência por curto-circuito GMAW-S!)**, usando geometrias de junta, metais de base, consumíveis e pré-aquecimentos estritamente listados no código!
                """
            )
        with w2:
            st.markdown("#### 🔍 Inspeção, Critérios de Aceitação & Comparativo ASME IX")
            st.markdown(
                """
                - **Trincas e Falta de Fusão:** **TOLERÂNCIA ZERO** (inaceitáveis de qualquer tamanho na inspeção visual ou END!).
                - **Pré-aquecimento mínimo:** Controlado em função da espessura da chapa mais grossa, grupo do aço e tipo de consumível (baixo hidrogênio exige menos pré-aquecimento que eletrodos celulósicos/rutílicos).
                - **Controle de Eletrodos Baixo Hidrogênio (ex.: E7018):** Ressecagem obrigatória em estufa (ex.: 370–430 °C) e limite rigoroso de tempo máximo de exposição atmosférica (ex.: 4 horas para E70XX) para prevenir **trinca a frio (H₂)**!
                - **AWS D1.1 vs ASME Seção IX:**
                  - **AWS D1.1** = código completo (projeto + fabricação + qualificação + inspeção) focado em **estruturas de aço**; aceita procedimentos pré-qualificados.
                  - **ASME Seção IX** = código exclusivo de **qualificação** de procedimentos e soldadores para **vasos de pressão (ASME VIII) e tubulações (ASME B31.3)**; **NÃO existe procedimento pré-qualificado** no ASME IX (toda EPS exige PQR qualificada por ensaios!).
                """
            )

        st.markdown(
            "<div class='trap-box'>⚠️ <b>Pegadinha Clássica AWS D1.1:</b> O processo <b>GMAW por transferência em curto-circuito (GMAW-S)</b> e o processo <b>GTAW (TIG)</b> NÃO são processos pré-qualificados pela AWS D1.1 (exigem qualificação obrigatória via PQR!).</div>",
            unsafe_allow_html=True,
        )

# =====================================================================
# ABA 2: FORMULÁRIO GERAL PESQUISÁVEL EM LATEX
# =====================================================================
with tab_formulas:
    st.subheader("🧮 Formulário Geral Pesquisável de Engenharia Mecânica")
    ff1, ff2 = st.columns([1.4, 2.2])
    disc_f_opts = ["TODAS"] + [d["id"] for d in disciplinas if d["id"] not in ("portugues", "ingles")]
    disc_name_map = {d["id"]: d["nome"] for d in disciplinas}
    f_disc_sel = ff1.selectbox(
        "Filtrar por Disciplina",
        options=disc_f_opts,
        format_func=lambda x: "Todas as Disciplinas Técnicas" if x == "TODAS" else disc_name_map.get(x, x),
    )
    f_search = ff2.text_input("🔎 Pesquisar fórmula ou conceito", placeholder="Ex: Carnot, Reynolds, Mohr, Euler, NPSH, Rankine, Fourier, Goodman, Taylor...")

    todas_eqs = []
    # Coletar todas as equações de data/teoria/*.json
    for d in disciplinas:
        if d["id"] in ("portugues", "ingles"):
            continue
        if f_disc_sel != "TODAS" and d["id"] != f_disc_sel:
            continue
        teo = load_teoria(d["id"])
        if not teo:
            continue
        for sec in teo.get("secoes", []):
            for eq in sec.get("equacoes", []):
                todas_eqs.append({
                    "disciplina": d["nome"],
                    "secao": sec["titulo"],
                    "nome": eq.get("nome", ""),
                    "latex": eq.get("latex", ""),
                    "descricao": eq.get("descricao", ""),
                })

    # Adicionar fórmulas das normas (ASME VIII, API 650, API 610) quando aplicável
    if f_disc_sel in ("TODAS", "elementos_maquinas_normas"):
        norm_eqs = [
            {"disciplina": "Normas Técnicas (ASME VIII Div. 1)", "secao": "UG-27 — Vasos Cilíndricos", "nome": "Espessura Mínima Cilíndrica (Circunferencial)", "latex": r"t = \frac{P R}{S E - 0{,}6 P} + C_A", "descricao": "Válido para t ≤ 0,5R ou P ≤ 0,385 SE."},
            {"disciplina": "Normas Técnicas (ASME VIII Div. 1)", "secao": "UG-99 — Ensaio de Pressão", "nome": "Pressão de Teste Hidrostático", "latex": r"P_{\mathrm{TH}} = 1{,}3 \times \mathrm{MAWP} \times \frac{S_{\mathrm{teste}}}{S_{\mathrm{projeto}}}", "descricao": "Fator 1,30 na Div. 1 moderna (historicamente 1,50 em edições anteriores a 1999)."},
            {"disciplina": "Normas Técnicas (API 650)", "secao": "Seção 5.6.3 — One-Foot Method", "nome": "Espessura de Costado de Tanque Atmosférico", "latex": r"t_d = \frac{4{,}9 \, D (H - 0{,}3) G}{S_d} + C_A \quad ; \quad t_t = \frac{4{,}9 \, D (H - 0{,}3)}{S_t}", "descricao": "D e H em metros; S_d e S_t em MPa; t em mm."},
            {"disciplina": "Normas Técnicas (API 610)", "secao": "Hidráulica de Bombas", "nome": "Velocidade Específica e de Sucção", "latex": r"N_s = \frac{N \sqrt{Q}}{H^{3/4}} \quad ; \quad N_{ss} = \frac{N \sqrt{Q}}{\mathrm{NPSH}_R^{3/4}}", "descricao": "Controla geometria do impelidor e risco de recirculação na sucção."},
        ]
        todas_eqs.extend(norm_eqs)

    if f_search.strip():
        q = f_search.strip().lower()
        todas_eqs = [
            e for e in todas_eqs
            if q in (e["disciplina"] + " " + e["secao"] + " " + e["nome"] + " " + e["descricao"] + " " + e["latex"]).lower()
        ]

    st.caption(f"Exibindo **{len(todas_eqs)} equações** fundamentais.")

    cols_grid = st.columns(2)
    for idx, eq in enumerate(todas_eqs):
        with cols_grid[idx % 2]:
            with st.container(border=True):
                st.markdown(f"**{eq['nome']}**")
                st.caption(f"📌 {eq['disciplina']} • *{eq['secao']}*")
                st.latex(eq["latex"])
                if eq["descricao"]:
                    st.caption(f"💡 {eq['descricao']}")

# =====================================================================
# ABA 3: TABELA DE CONVERSÕES & CONSTANTES DE PROVA
# =====================================================================
with tab_conv:
    st.subheader("🔄 Conversões de Unidades & Constantes Físicas (SI ↔ Oil & Gas)")
    cc1, cc2 = st.columns(2)

    with cc1:
        st.markdown("#### ⚡ Conversões Mais Cobradas")
        df_conv = pd.DataFrame(
            [
                {"Grandeza": "Pressão", "Relação de Conversão": "1 bar = 100 kPa = 0,1 MPa ≈ 14,504 psi ≈ 1,0197 kgf/cm²"},
                {"Grandeza": "Pressão (Atm/mca)", "Relação de Conversão": "1 atm = 101,325 kPa = 14,696 psi = 760 mmHg ≈ 10,33 m.c.a."},
                {"Grandeza": "Energia / Calor", "Relação de Conversão": "1 kcal = 4,184 kJ  |  1 BTU = 1,055 kJ  |  1 kWh = 3.600 kJ"},
                {"Grandeza": "Potência", "Relação de Conversão": "1 HP = 745,7 W  |  1 CV = 735,5 W  |  1 TR = 3,517 kW = 12.000 BTU/h"},
                {"Grandeza": "Rotação", "Relação de Conversão": "ω (rad/s) = (2π · N_rpm) / 60 ≈ N_rpm / 9,5493"},
                {"Grandeza": "Viscosidade Dinâmica", "Relação de Conversão": "1 Poise (P) = 0,1 Pa·s  |  1 cP = 10⁻³ Pa·s = 1 mPa·s (água a 20 °C ≈ 1 cP)"},
                {"Grandeza": "Viscosidade Cinemática", "Relação de Conversão": "1 Stokes (St) = 10⁻⁴ m²/s  |  1 cSt = 10⁻⁶ m²/s = 1 mm²/s"},
                {"Grandeza": "Volume (Petróleo)", "Relação de Conversão": "1 barril (bbl) = 42 US gal = 158,987 litros ≈ 0,159 m³"},
                {"Grandeza": "Temperatura", "Relação de Conversão": "T(K) = T(°C) + 273,15  |  T(°F) = 1,8·T(°C) + 32  |  T(°R) = T(°F) + 459,67"},
            ]
        )
        st.dataframe(df_conv, width="stretch", hide_index=True)

    with cc2:
        st.markdown("#### 🔬 Constantes & Propriedades Típicas de Prova")
        df_const = pd.DataFrame(
            [
                {"Constante / Propriedade": "Constante Universal dos Gases (Ru)", "Valor Padrão": "8,314 kJ/(kmol·K) = 8,314 J/(mol·K)"},
                {"Constante / Propriedade": "Constante do Ar (R_ar, cp, cv, k)", "Valor Padrão": "R = 0,287 kJ/(kg·K) | cp ≈ 1,005 | cv ≈ 0,718 | k = 1,4"},
                {"Constante / Propriedade": "Constante de Stefan-Boltzmann (σ)", "Valor Padrão": "5,67 × 10⁻⁸ W/(m²·K⁴)"},
                {"Constante / Propriedade": "Constante de Faraday (F — Corrosão)", "Valor Padrão": "96.485 C/mol"},
                {"Constante / Propriedade": "Aço Carbono (E, G, ν, ρ)", "Valor Padrão": "E ≈ 200–210 GPa | G ≈ 80 GPa | ν ≈ 0,30 | ρ ≈ 7.850 kg/m³"},
                {"Constante / Propriedade": "Água Líquida (ρ, cp)", "Valor Padrão": "ρ = 1.000 kg/m³ | cp = 4,186 kJ/(kg·K) ≈ 1 kcal/(kg·°C)"},
                {"Constante / Propriedade": "Gravidade Padrão (g)", "Valor Padrão": "9,80665 m/s² (ou 9,81 / 10 m/s² conforme enunciado)"},
                {"Constante / Propriedade": "Grau API (Petróleo)", "Valor Padrão": "°API = (141,5 / d_60°F) - 131,5  (Água = 10 °API; Leve > 31,1 °API)"},
            ]
        )
        st.dataframe(df_const, width="stretch", hide_index=True)
