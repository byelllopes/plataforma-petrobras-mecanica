import os
import json

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEORIA_DIR = os.path.join(BASE_DIR, "data", "teoria")
os.makedirs(TEORIA_DIR, exist_ok=True)

TEORIA_PARTE_1 = {
    "termodinamica": {
        "disciplina_id": "termodinamica",
        "titulo": "Termodinâmica Clássica e Aplicada",
        "bloco": "Bloco I",
        "visao_geral": (
            "Pilar fundamental da prova de Engenheiro de Equipamentos Júnior – Mecânica. "
            "Concentra questões conceituais rigorosas no Cebraspe (propriedades intensivas/extensivas, "
            "exergia, entropia e irreversibilidade) e cálculos diretos na Cesgranrio (1ª Lei em sistemas "
            "fechados e volumes de controle, processos politrópicos de gases ideais e eficiência de Carnot)."
        ),
        "secoes": [
            {
                "titulo": "1.1 Estado Termodinâmico, Propriedades e Gases Ideais",
                "conteudo": (
                    "O estado de uma substância simples compressível é completamente definido por duas "
                    "propriedades intensivas independentes (Postulado de Estado). Propriedades são funções "
                    "de ponto (diferenciais exatas: T, P, v, u, h, s) e NÃO dependem do caminho. "
                    "Calor (Q) e Trabalho (W) são funções de trajetória (diferenciais inexatas). "
                    "Para misturas bifásicas líquido-vapor, o título x representa a fração mássica de vapor."
                ),
                "equacoes": [
                    {"nome": "Equação de Estado do Gás Ideal", "latex": r"P V = m R T \quad \Longleftrightarrow \quad P v = R T", "descricao": "R = R_u / M (para o ar: R ≈ 0,287 kJ/(kg·K)). Sempre use T em Kelvin e P absoluta."},
                    {"nome": "Relação de Mayer e Razão de Calores Específicos", "latex": r"c_p - c_v = R \quad ; \quad k = \frac{c_p}{c_v}", "descricao": "Para gás ideal diatômico (ar): k ≈ 1,4; c_p = kR/(k-1); c_v = R/(k-1)."},
                    {"nome": "Propriedade com Título (Região Bifásica)", "latex": r"h = h_l + x (h_v - h_l) = h_l + x h_{lv}", "descricao": "Análogo para volume específico v, energia interna u e entropia s."}
                ]
            },
            {
                "titulo": "1.2 Primeira Lei da Termodinâmica (Sistemas Fechados e Volumes de Controle)",
                "conteudo": (
                    "A Primeira Lei expressa a conservação da energia. Em sistemas fechados (massa fixa), "
                    "a convenção clássica adota calor entrando positivo (Q > 0) e trabalho saindo positivo (W > 0). "
                    "Em volumes de controle em regime permanente (turbinas, compressores, bombas, trocadores e bocais), "
                    "utiliza-se a entalpia h = u + Pv para contabilizar o trabalho de escoamento."
                ),
                "equacoes": [
                    {"nome": "1ª Lei — Sistema Fechado", "latex": r"\Delta E = \Delta U + \Delta E_c + \Delta E_p = Q - W", "descricao": "Para sistema estacionário: ΔU = Q - W. Em um ciclo completo: ∮δQ = ∮δW."},
                    {"nome": "1ª Lei — Volume de Controle em Regime Permanente", "latex": r"\dot{Q}_{vc} - \dot{W}_{vc} = \dot{m} \left[ (h_2 - h_1) + \frac{V_2^2 - V_1^2}{2} + g (z_2 - z_1) \right]", "descricao": "Em turbinas/compressores adiabáticos (ΔEc ≈ ΔEp ≈ 0): w = h1 - h2 (turbina) ou w_c = h2 - h1 (compressor)."},
                    {"nome": "Trabalho de Fronteira Móvel (Quase-estático)", "latex": r"W_b = \int_{V_1}^{V_2} P \, dV", "descricao": "Isobárico: P(V2-V1); Isotérmico (gás ideal): mRT ln(V2/V1); Politrópico (n≠1): (P2V2-P1V1)/(1-n)."}
                ]
            },
            {
                "titulo": "1.3 Segunda Lei, Entropia, Exergia e Processos Isentrópicos",
                "conteudo": (
                    "Enunciado de Kelvin-Planck: impossível construir máquina térmica em ciclo com rendimento de 100%. "
                    "Enunciado de Clausius: calor não flui espontaneamente do frio para o quente sem trabalho externo. "
                    "A geração de entropia S_ger é sempre ≥ 0 (zero para processos reversíveis, positiva para irreversíveis). "
                    "A irreversibilidade (exergia destruída) é diretamente proporcional à entropia gerada pelo Teorema de Gouy-Stodola."
                ),
                "equacoes": [
                    {"nome": "Rendimento de Carnot e COP Máximo", "latex": r"\eta_{\mathrm{Carnot}} = 1 - \frac{T_F}{T_Q} \quad ; \quad \mathrm{COP}_R = \frac{T_F}{T_Q - T_F}", "descricao": "Temperaturas obrigatoriamente em Kelvin (K). Para bomba de calor: COP_BC = COP_R + 1."},
                    {"nome": "Variação de Entropia de Gás Ideal (calores constantes)", "latex": r"\Delta s = c_p \ln\left(\frac{T_2}{T_1}\right) - R \ln\left(\frac{P_2}{P_1}\right)", "descricao": "Em processo isentrópico (Δs = 0): T2/T1 = (P2/P1)^((k-1)/k) = (V1/V2)^(k-1)."},
                    {"nome": "Teorema de Gouy-Stodola (Irreversibilidade / Exergia Destruída)", "latex": r"\dot{I} = \dot{X}_{\mathrm{dest}} = T_0 \dot{S}_{\mathrm{ger}} \ge 0", "descricao": "T_0 é a temperatura do estado morto (ambiente de referência) em Kelvin."}
                ]
            },
            {
                "titulo": "1.4 Relações Termodinâmicas (Maxwell e Clapeyron)",
                "conteudo": (
                    "As quatro relações de Maxwell conectam derivadas parciais de propriedades mensuráveis (P, v, T) "
                    "com a entropia s, obtidas a partir das equações de Gibbs (du, dh, da, dg). A equação de Clapeyron "
                    "permite calcular a entalpia de vaporização h_lv a partir da inclinação da curva de saturação dP/dT."
                ),
                "equacoes": [
                    {"nome": "Equações Fundamentais de Gibbs", "latex": r"T \, ds = du + P \, dv = dh - v \, dP", "descricao": "Válidas para qualquer processo reversível ou irreversível entre dois estados de equilíbrio."},
                    {"nome": "Equação de Clapeyron", "latex": r"\left(\frac{dP}{dT}\right)_{\mathrm{sat}} = \frac{h_{lv}}{T (v_v - v_l)}", "descricao": "Permite determinar calor latente a partir de dados P-v-T de saturação."}
                ]
            }
        ],
        "pegadinhas_banca": [
            "CEBRASPE: Propriedades termodinâmicas dependem APENAS do estado atual, jamais do caminho ou histórico do processo (item clássico Petrobras 2022!).",
            "CEBRASPE: Um processo adiabático NÃO é necessariamente isentrópico — só é isentrópico se for adiabático E reversível (sem atrito/irreversibilidades).",
            "CESGRANRIO: Atenção às unidades de calor (1 kcal = 4,184 kJ) e ao sinal do trabalho no misturador/eixo (trabalho entrando no sistema é NEGATIVO na convenção ΔU = Q - W, portanto aumenta U!).",
            "CESGRANRIO: Em expansões livres adiabáticas de gás ideal no vácuo (Q=0, W=0), ΔU = 0 → T2 = T1, mas Δs = R ln(V2/V1) > 0 (irreversível!)."
        ],
        "exemplos_resolvidos": [
            {
                "titulo": "Exemplo 1 — Balanço de Energia em Tanque Agitado (Estilo Petrobras 2022)",
                "enunciado": "Um tanque rígido contendo fluido perde 418,4 kJ de calor para o ambiente enquanto um misturador realiza 1.400 kcal de trabalho de eixo sobre o fluido. Determine a variação de energia interna ΔU em kcal (considere 1 kcal = 4,184 kJ).",
                "passos": [
                    "1. Converter o calor transferido do tanque para kcal: como sai calor do sistema, Q = -418,4 kJ / 4,184 = -100 kcal.",
                    "2. Identificar o sinal do trabalho: trabalho realizado SOBRE o sistema pelo misturador tem sinal negativo na convenção clássica → W = -1.400 kcal.",
                    "3. Aplicar a 1ª Lei para sistema fechado: ΔU = Q - W = (-100) - (-1.400) = +1.300 kcal."
                ],
                "equacao_chave": r"\Delta U = Q - W = -100 - (-1400) = +1300\ \mathrm{kcal}",
                "resposta_final": "ΔU = +1.300 kcal (aumento de energia interna do fluido)."
            },
            {
                "titulo": "Exemplo 2 — Compressão Adiabática Reversível de Gás Ideal (Estilo Transpetro/Cesgranrio)",
                "enunciado": "Um gás perfeito (k = 1,4) é comprimido isentropicamente de P1 = 100 kPa e T1 = 300 K até P2 = 800 kPa. Calcule a temperatura final T2 (considere 8^(0,2857) ≈ 1,811).",
                "passos": [
                    "1. Como o processo é adiabático e reversível, é isentrópico: T2/T1 = (P2/P1)^((k-1)/k).",
                    "2. Expoente: (k - 1)/k = (1,4 - 1)/1,4 = 0,4 / 1,4 = 2/7 ≈ 0,2857.",
                    "3. Razão de pressões: P2/P1 = 800 / 100 = 8.",
                    "4. T2 = 300 × 8^(0,2857) = 300 × 1,811 = 543,3 K."
                ],
                "equacao_chave": r"T_2 = T_1 \left(\frac{P_2}{P_1}\right)^{\frac{k-1}{k}} = 300 \cdot 8^{2/7} \approx 543{,}3\ \mathrm{K}",
                "resposta_final": "T2 ≈ 543,3 K (ou 270,15 °C)."
            }
        ]
    },

    "mecanica_fluidos": {
        "disciplina_id": "mecanica_fluidos",
        "titulo": "Mecânica dos Fluidos e Escoamentos Industriais",
        "bloco": "Bloco I",
        "visao_geral": (
            "Segunda matéria mais cobrada do Bloco I na Petrobras e Transpetro (dutos, bombeamento e escoamento interno). "
            "Domine equação da continuidade, Bernoulli com perdas, número de Reynolds, diâmetro hidráulico, "
            "fórmula de Darcy-Weisbach, Teorema Pi de Buckingham e escoamento compressível em bocais."
        ),
        "secoes": [
            {
                "titulo": "2.1 Propriedades dos Fluidos e Hidrostática",
                "conteudo": (
                    "Fluidos newtonianos obedecem à Lei da Viscosidade de Newton (tensão de cisalhamento proporcional "
                    "à taxa de deformação angular). Nos líquidos, a viscosidade diminui com o aumento da temperatura; "
                    "nos gases, a viscosidade AUMENTA com a temperatura. Na hidrostática, a pressão varia linearmente "
                    "com a profundidade em fluidos incompressíveis (Lei de Stevin) e o empuxo iguala o peso do fluido deslocado."
                ),
                "equacoes": [
                    {"nome": "Lei da Viscosidade de Newton e Viscosidade Cinemática", "latex": r"\tau = \mu \frac{du}{dy} \quad ; \quad \nu = \frac{\mu}{\rho}", "descricao": "μ em Pa·s (N·s/m²); ν em m²/s. 1 cP = 10⁻³ Pa·s."},
                    {"nome": "Pressão Hidrostática e Força em Superfície Plana Submersa", "latex": r"P = P_0 + \rho g h \quad ; \quad F_R = \rho g h_{CG} A", "descricao": "O centro de pressão y_CP fica sempre abaixo do centroide y_CG: y_CP = y_CG + I_xx/(y_CG·A)."}
                ]
            },
            {
                "titulo": "2.2 Equações Fundamentais: Continuidade, Bernoulli e Quantidade de Movimento",
                "conteudo": (
                    "A equação de Bernoulli na forma clássica vale apenas para escoamento em regime permanente, "
                    "incompressível, sem atrito (invíscido) e ao longo de uma linha de corrente. Em problemas reais "
                    "de engenharia de tubulações, aplica-se a Equação da Energia com altura manométrica de bomba (H_B), "
                    "turbina (H_T) e perda de carga total (h_L)."
                ),
                "equacoes": [
                    {"nome": "Equação da Continuidade (Incompressível)", "latex": r"Q = A_1 V_1 = A_2 V_2 = \mathrm{cte}", "descricao": "Para escoamento compressível: ρ1·A1·V1 = ρ2·A2·V2."},
                    {"nome": "Equação da Energia Estendida (Tubulações)", "latex": r"\frac{P_1}{\gamma} + \frac{V_1^2}{2g} + z_1 + H_B = \frac{P_2}{\gamma} + \frac{V_2^2}{2g} + z_2 + H_T + h_L", "descricao": "γ = ρg é o peso específico (N/m³). Cada termo tem dimensão de comprimento (m.c.f.)."},
                    {"nome": "Equação da Quantidade de Movimento (Regime Permanente)", "latex": r"\sum \vec{F} = \dot{m} (\vec{V}_{\mathrm{sai}} - \vec{V}_{\mathrm{entra}})", "descricao": "Usada para calcular forças de ancoragem em curvas, reduções e bocais."}
                ]
            },
            {
                "titulo": "2.3 Escoamento em Tubulações, Perda de Carga e Análise Dimensional",
                "conteudo": (
                    "Em dutos circulares, escoamento é laminar para Re < 2300 e turbulento para Re > 4000. "
                    "Para dutos não circulares, usa-se o diâmetro hidráulico Dh = 4A / P_molhado. "
                    "No regime laminar plenamente desenvolvido (Hagen-Poiseuille), o fator de atrito de Darcy depende "
                    "exclusivamente de Re (f = 64/Re), sendo INDEPENDENTE da rugosidade relativa ε/D! "
                    "Na zona completamente turbulenta do Diagrama de Moody, f depende apenas de ε/D."
                ),
                "equacoes": [
                    {"nome": "Número de Reynolds e Diâmetro Hidráulico", "latex": r"\mathrm{Re} = \frac{\rho V D_h}{\mu} = \frac{V D_h}{\nu} \quad ; \quad D_h = \frac{4 A}{P_m}", "descricao": "Duto quadrado de lado a: Dh = a. Triângulo equilátero de lado L: Dh = L·√3/3."},
                    {"nome": "Equação de Darcy-Weisbach (Perda Distribuída e Localizada)", "latex": r"h_L = f \frac{L}{D} \frac{V^2}{2g} + \sum K \frac{V^2}{2g}", "descricao": "Laminar: f = 64/Re. Note que h_L cresce com V² no turbulento e linearmente com V no laminar."},
                    {"nome": "Força de Arrasto e Sustentação / Teorema Pi de Buckingham", "latex": r"F_D = \frac{1}{2} C_D \rho V^2 A \quad ; \quad \Pi = n - k", "descricao": "n = nº de variáveis físicas; k = nº de dimensões fundamentais independentes (geralmente M, L, T → k = 3)."}
                ]
            },
            {
                "titulo": "2.4 Escoamento Compressível em Bocais",
                "conteudo": (
                    "O número de Mach Ma = V / c (onde c = √(kRT) é a velocidade do som) governa efeitos de "
                    "compressibilidade (significativos para Ma > 0,3). Em um bocal convergente-divergente (de Laval) "
                    "isentrópico: para acelerar um escoamento subsônico (Ma < 1) a área deve DIMINUIR; na garganta "
                    "atinge-se Ma = 1 (escoamento blocado/choked); para acelerar além de Ma > 1 a área deve AUMENTAR."
                ),
                "equacoes": [
                    {"nome": "Número de Mach e Relação Área-Velocidade", "latex": r"\mathrm{Ma} = \frac{V}{\sqrt{k R T}} \quad ; \quad \frac{dA}{A} = (\mathrm{Ma}^2 - 1) \frac{dV}{V}", "descricao": "Se Ma < 1, dA e dV têm sinais opostos; se Ma > 1, dA e dV têm o mesmo sinal."}
                ]
            }
        ],
        "pegadinhas_banca": [
            "CEBRASPE & CESGRANRIO: No escoamento LAMINAR em dutos, o fator de atrito f = 64/Re NÃO depende da rugosidade da parede do tubo!",
            "CESGRANRIO: O diâmetro hidráulico de um triângulo equilátero de lado L é Dh = 4·(L²√3/4)/(3L) = L√3/3 (caiu literalmente na Transpetro 2026!).",
            "CEBRASPE: Em um bocal apenas convergente, o escoamento jamais ultrapassa Ma = 1 na saída — o máximo atingível é a condição sônica (escoamento blocado).",
            "CESGRANRIO: Cuidado com o fator de atrito de Darcy (f = 64/Re) versus fator de Fanning (f_F = 16/Re = f/4)."
        ],
        "exemplos_resolvidos": [
            {
                "titulo": "Exemplo 1 — Diâmetro Hidráulico de Duto Triangular (Estilo Transpetro 2026)",
                "enunciado": "Um duto de seção transversal triangular equilátera de lado L opera totalmente preenchido por um fluido newtoniano em regime turbulento. Determine o diâmetro hidráulico Dh em função de L.",
                "passos": [
                    "1. Área da seção triangular equilátera: A = (L² √3) / 4.",
                    "2. Perímetro molhado (seção cheia): Pm = 3L.",
                    "3. Aplicar Dh = 4A / Pm = 4 · (L² √3 / 4) / (3L) = (L² √3) / (3L) = L√3 / 3."
                ],
                "equacao_chave": r"D_h = \frac{4A}{P_m} = \frac{4 \cdot (\frac{L^2\sqrt{3}}{4})}{3L} = \frac{L\sqrt{3}}{3}",
                "resposta_final": "Dh = L√3 / 3 (ou L / √3)."
            },
            {
                "titulo": "Exemplo 2 — Perda de Carga em Regime Laminar",
                "enunciado": "Óleo escoa em regime laminar (Re = 1.600) por uma tubulação horizontal de diâmetro D = 0,1 m, comprimento L = 50 m e velocidade média V = 1,0 m/s. Calcule a perda de carga distribuída h_L (use g = 10 m/s²).",
                "passos": [
                    "1. Em regime laminar (Re < 2300), f = 64 / Re = 64 / 1600 = 0,04.",
                    "2. Aplicar Darcy-Weisbach: h_L = f · (L/D) · (V² / 2g).",
                    "3. h_L = 0,04 × (50 / 0,1) × (1² / 20) = 0,04 × 500 × 0,05 = 1,0 m."
                ],
                "equacao_chave": r"h_L = \frac{64}{1600} \cdot \frac{50}{0{,}1} \cdot \frac{1^2}{2 \cdot 10} = 1{,}0\ \mathrm{m}",
                "resposta_final": "h_L = 1,0 m de coluna de óleo."
            }
        ]
    },

    "resistencia_materiais": {
        "disciplina_id": "resistencia_materiais",
        "titulo": "Resistência dos Materiais (Mecânica dos Sólidos)",
        "bloco": "Bloco I",
        "visao_geral": (
            "Uma das matérias mais decisivas tanto no Cebraspe quanto na Cesgranrio. "
            "Os campeões de cobrança são: Estado Plano de Tensões e Círculo de Mohr, Torção em eixos, "
            "Flexão em vigas e Momento de Inércia, Vasos de Pressão de Parede Fina, Flambagem de Euler, "
            "Critérios de Escoamento (Tresca e von Mises) e Teorema de Castigliano."
        ),
        "secoes": [
            {
                "titulo": "3.1 Tração, Compressão, Lei de Hooke e Vasos de Pressão de Parede Fina",
                "conteudo": (
                    "Dentro do regime elástico linear, materiais isotrópicos obedecem à Lei de Hooke. "
                    "O coeficiente de Poisson ν relaciona deformação transversal e longitudinal. "
                    "Em vasos cilíndricos de parede fina (r/t ≥ 10), a tensão circunferencial (hoop) é o DOBRO "
                    "da tensão longitudinal — por isso trincas longitudinais são críticas em tubulações pressurizadas."
                ),
                "equacoes": [
                    {"nome": "Alongamento Axial e Relação entre Constantes Elásticas", "latex": r"\delta = \frac{P L}{E A} \quad ; \quad G = \frac{E}{2(1 + \nu)}", "descricao": "Para materiais metálicos usuais, ν ≈ 0,30 e G ≈ 0,385 E."},
                    {"nome": "Vaso Cilíndrico e Esférico de Parede Fina", "latex": r"\sigma_{\theta} = \frac{p r}{t} \quad ; \quad \sigma_L = \frac{p r}{2 t} \quad ; \quad \sigma_{\mathrm{esf}} = \frac{p r}{2 t}", "descricao": "p = pressão manométrica interna; r = raio interno; t = espessura da parede."}
                ]
            },
            {
                "titulo": "3.2 Flexão, Cisalhamento em Vigas e Torção em Eixos",
                "conteudo": (
                    "Na flexão pura, a tensão normal varia linearmente com a distância y à linha neutra, sendo máxima "
                    "nas fibras externas e nula na linha neutra. Já a tensão de cisalhamento transversal (fórmula de Jourawski) "
                    "é MÁXIMA na linha neutra (para seção retangular: τ_máx = 1,5 V/A) e nula nas bordas livres. "
                    "Na torção de eixos circulares, a tensão cisalhante cresce linearmente do centro (zero) até a superfície externa."
                ),
                "equacoes": [
                    {"nome": "Fórmula da Flexão e Cisalhamento Transversal", "latex": r"\sigma = -\frac{M y}{I} \quad ; \quad \tau = \frac{V Q}{I t}", "descricao": "Seção retangular (b×h): I = bh³/12. Seção circular (diâmetro d): I = πd⁴/64."},
                    {"nome": "Torção em Eixos Circulares (Tensão e Ângulo de Torção)", "latex": r"\tau_{\max} = \frac{T c}{J} = \frac{16 T}{\pi d^3} \quad ; \quad \phi = \frac{T L}{G J}", "descricao": "Momento polar de inércia de eixo maciço: J = πd⁴/32. Potência transmitida: P = T·ω."}
                ]
            },
            {
                "titulo": "3.3 Estado Plano de Tensões, Círculo de Mohr e Critérios de Escoamento",
                "conteudo": (
                    "A partir das componentes (σ_x, σ_y, τ_xy), determinam-se as tensões principais (planos com cisalhamento nulo) "
                    "e a tensão cisalhante máxima no plano (raio do Círculo de Mohr). "
                    "Para materiais dúcteis sob carregamento estático, o escoamento é previsto por Tresca (mais conservador) "
                    "ou von Mises (mais preciso para metais dúcteis)."
                ),
                "equacoes": [
                    {"nome": "Tensões Principais e Raio do Círculo de Mohr", "latex": r"\sigma_{1,2} = \frac{\sigma_x + \sigma_y}{2} \pm \sqrt{\left(\frac{\sigma_x - \sigma_y}{2}\right)^2 + \tau_{xy}^2}", "descricao": "O raio R corresponde a τ_máx no plano. Em torção pura (σx=σy=0): σ1 = +τ, σ2 = -τ."},
                    {"nome": "Critério de Tresca (Máxima Tensão de Cisalhamento)", "latex": r"\max(|\sigma_1 - \sigma_2|, |\sigma_2 - \sigma_3|, |\sigma_3 - \sigma_1|) \le S_y", "descricao": "Em cisalhamento puro, Tresca prevê escoamento quando τ = 0,50·Sy."},
                    {"nome": "Critério de von Mises (Máxima Energia de Distorção)", "latex": r"\sigma' = \sqrt{\sigma_1^2 - \sigma_1 \sigma_2 + \sigma_2^2} \le S_y", "descricao": "Em cisalhamento puro, von Mises prevê escoamento quando τ = Sy / √3 ≈ 0,577·Sy."}
                ]
            },
            {
                "titulo": "3.4 Flambagem de Euler e Métodos de Energia (Castigliano)",
                "conteudo": (
                    "Colunas esbeltas sob compressão falham por instabilidade elástica (flambagem) antes de atingir o escoamento. "
                    "O Segundo Teorema de Castigliano estabelece que a derivada parcial da energia de deformação elástica U "
                    "em relação a uma carga P fornece o deslocamento no ponto e na direção dessa carga."
                ),
                "equacoes": [
                    {"nome": "Carga Crítica de Flambagem de Euler", "latex": r"P_{cr} = \frac{\pi^2 E I}{(K L)^2}", "descricao": "Fator de comprimento efetivo K: biarticulada K=1; biengastada K=0,5; engastada-livre K=2; engastada-articulada K=0,7."},
                    {"nome": "Energia de Deformação e Teorema de Castigliano", "latex": r"\delta_i = \frac{\partial U}{\partial P_i} \quad ; \quad U_{\mathrm{flex}} = \int_0^L \frac{M(x)^2}{2 E I} dx", "descricao": "Se não houver carga no ponto desejado, aplica-se carga fictícia Q e faz-se Q → 0 após derivar."}
                ]
            }
        ],
        "pegadinhas_banca": [
            "CESGRANRIO: O critério de Tresca é SEMPRE mais conservador que von Mises (diferença máxima de 15,5% ocorre no cisalhamento puro: 0,50 vs 0,577).",
            "CEBRASPE: Em estado plano onde σ1 e σ2 têm o MESMO sinal (ex: vaso de pressão σ1=pr/t, σ2=pr/2t, σ3=0), a tensão cisalhante máxima ABSOLUTA é σ1/2 (usando σ3=0!), e NÃO (σ1-σ2)/2!",
            "CESGRANRIO: Na flambagem de Euler, dobrar o comprimento L reduz a carga crítica para 1/4; engastar ambas as extremidades (K=0,5) QUADRUPLICA a carga crítica em relação à biarticulada.",
            "CEBRASPE: Materiais com mesmo módulo de elasticidade E (ex: aço carbono 1020 e aço liga 4340) têm praticamente a MESMA rigidez e carga crítica de Euler, apesar de terem limites de escoamento bem diferentes!"
        ],
        "exemplos_resolvidos": [
            {
                "titulo": "Exemplo 1 — Torção Pura e Critério de von Mises vs Tresca (Estilo Petrobras 2018)",
                "enunciado": "Um eixo de aço dúctil com limite de escoamento Sy = 300 MPa está submetido exclusivamente a torção pura com τ_xy = 140 MPa. Verifique se há escoamento segundo Tresca e segundo von Mises.",
                "passos": [
                    "1. Em torção pura (σx = σy = 0, τxy = 140 MPa), as tensões principais são σ1 = +140 MPa, σ2 = -140 MPa e σ3 = 0.",
                    "2. Tresca: |σ1 - σ2| = |140 - (-140)| = 280 MPa ≤ 300 MPa (NÃO escoa; FS = 300/280 = 1,07).",
                    "3. von Mises: σ' = √(140² - (140)(-140) + (-140)²) = √(3 × 140²) = 140√3 ≈ 242,5 MPa ≤ 300 MPa (NÃO escoa; FS = 300/242,5 = 1,24)."
                ],
                "equacao_chave": r"\sigma'_{\mathrm{VM}} = \sqrt{3}\,\tau = 140\sqrt{3} \approx 242{,}5\ \mathrm{MPa} < 300\ \mathrm{MPa}",
                "resposta_final": "Não há escoamento em nenhum dos critérios (FS_Tresca = 1,07; FS_vonMises = 1,24)."
            }
        ]
    },

    "dinamica_mecanismos": {
        "disciplina_id": "dinamica_mecanismos",
        "titulo": "Fundamentos da Dinâmica e Cinemática de Mecanismos",
        "bloco": "Bloco I",
        "visao_geral": (
            "Cobra cinemática e cinética plana de corpos rígidos (rolamento sem deslizamento, aceleração de Coriolis, "
            "Princípio de D'Alembert), momento de inércia de massa, efeito giroscópico e cinemática de mecanismos de barras "
            "(Critério de Grashof, graus de liberdade de Kutzbach) e trens de engrenagens."
        ),
        "secoes": [
            {
                "titulo": "4.1 Dinâmica do Corpo Rígido e Rolamento sem Deslizamento",
                "conteudo": (
                    "No movimento plano geral de um corpo rígido, as equações de Newton-Euler acoplam translação do "
                    "centro de massa G e rotação em torno de G. No rolamento sem deslizamento de um disco/cilindro "
                    "de raio r sobre superfície fixa, o ponto de contato tem velocidade instantânea nula (Centro Instantâneo "
                    "de Rotação), implicando v_G = ω·r e a_G = α·r."
                ),
                "equacoes": [
                    {"nome": "Equações de Newton-Euler (Movimento Plano)", "latex": r"\sum \vec{F} = m \vec{a}_G \quad ; \quad \sum M_G = I_G \alpha", "descricao": "Para disco/cilindro maciço: I_G = (1/2)mr²; anel fino: mr²; barra delgada: (1/12)mL²."},
                    {"nome": "Teorema dos Eixos Paralelos (Steiner) e Energia Cinética", "latex": r"I_O = I_G + m d^2 \quad ; \quad T = \frac{1}{2} m v_G^2 + \frac{1}{2} I_G \omega^2", "descricao": "No rolamento sem deslizamento, a força de atrito estático NÃO realiza trabalho!"}
                ]
            },
            {
                "titulo": "4.2 Princípio de D'Alembert, Coriolis e Efeito Giroscópico",
                "conteudo": (
                    "O Princípio de D'Alembert transforma um problema dinâmico em equilíbrio estático equivalente "
                    "introduzindo forças de inércia (-m·a_G) e conjugados de inércia (-I_G·α). Em referenciais rotativos, "
                    "surge a aceleração de Coriolis (2ω × v_rel). Em rotores girando em alta rotação ω_s sujeitos a "
                    "precessão Ω (ex: turbinas em navios/FPSOs), surge um momento giroscópico perpendicular a ambos."
                ),
                "equacoes": [
                    {"nome": "Aceleração de Coriolis e Momento Giroscópico", "latex": r"\vec{a}_{\mathrm{Cor}} = 2 \vec{\omega} \times \vec{v}_{\mathrm{rel}} \quad ; \quad \vec{M}_g = \vec{\Omega} \times (I_s \vec{\omega}_s)", "descricao": "Crítico em equipamentos rotativos embarcados em plataformas offshore."}
                ]
            },
            {
                "titulo": "4.3 Mecanismos de Barras e Trens de Engrenagens",
                "conteudo": (
                    "A mobilidade (graus de liberdade M) de um mecanismo plano é dada pelo critério de Grübler-Kutzbach. "
                    "Em mecanismos de 4 barras, a Lei de Grashof (S + L ≤ P + Q) garante que pelo menos um elo consegue "
                    "dar rotação completa (360°). Em engrenagens conjugadas, o passo circular e o módulo m = d/z devem ser iguais."
                ),
                "equacoes": [
                    {"nome": "Critério de Kutzbach (Mobilidade Plana)", "latex": r"M = 3(n - 1) - 2 j_1 - j_2", "descricao": "n = nº de elos (incluindo terra); j1 = juntas de 1 GDL (pino/prismática); j2 = juntas de 2 GDL (came/engrenagem)."},
                    {"nome": "Relação de Transmissão em Engrenagens", "latex": r"i = \frac{\omega_1}{\omega_2} = \frac{z_2}{z_1} = \frac{d_2}{d_1} = \frac{T_2}{T_1} \quad ; \quad m = \frac{d}{z}", "descricao": "Distância entre centros de engrenagens externas: C = m(z1 + z2)/2."}
                ]
            }
        ],
        "pegadinhas_banca": [
            "CEBRASPE: No rolamento puro sem deslizamento de um cilindro em plano inclinado, a força de atrito estático é essencial para gerar o torque de rotação, mas seu TRABALHO é nulo porque o ponto de aplicação tem velocidade zero!",
            "CESGRANRIO: Um cilindro maciço (I = 0,5mr²) desce um plano inclinado mais rápido que um aro/tubo fino (I = mr²) de mesma massa e raio, pois aloca menos energia cinética na rotação."
        ],
        "exemplos_resolvidos": [
            {
                "titulo": "Exemplo 1 — Aceleração de Cilindro Maciço em Plano Inclinado",
                "enunciado": "Um cilindro maciço homogêneo rola sem deslizar a partir do repouso descendo uma rampa inclinada de θ = 30° (sen 30° = 0,5). Determine sua aceleração linear a_G (use g = 10 m/s²).",
                "passos": [
                    "1. Equação de translação paralela à rampa: m·g·senθ - f_at = m·a_G.",
                    "2. Equação de rotação em torno de G: f_at · r = I_G · α = (0,5 m r²) · (a_G / r) → f_at = 0,5 m a_G.",
                    "3. Substituindo: m·g·senθ = 1,5 m·a_G → a_G = (2/3) g senθ = (2/3) × 10 × 0,5 = 3,33 m/s²."
                ],
                "equacao_chave": r"a_G = \frac{g \sin\theta}{1 + \frac{I_G}{m r^2}} = \frac{2}{3} g \sin 30^\circ = 3{,}33\ \mathrm{m/s^2}",
                "resposta_final": "a_G = 3,33 m/s² (independente da massa e do raio do cilindro!)."
            }
        ]
    },

    "metalurgia_materiais": {
        "disciplina_id": "metalurgia_materiais",
        "titulo": "Metalurgia Física, Diagrama Fe-C e Tratamentos Térmicos",
        "bloco": "Bloco II",
        "visao_geral": (
            "Coração do Bloco II na Petrobras! A banca cobra com profundidade: estruturas cristalinas (CCC, CFC, HC), "
            "Diagrama Ferro-Carbono (reações eutetoide, eutética e peritética; regra da alavanca), curvas TTT/CCT, "
            "tratamentos térmicos (recozimento, normalização, têmpera, revenimento) e termoquímicos (cementação, nitretação), "
            "além de ensaios mecânicos (tração, dureza e impacto Charpy / temperatura de transição dúctil-frágil)."
        ),
        "secoes": [
            {
                "titulo": "5.1 Estruturas Cristalinas e Mecanismos de Endurecimento",
                "conteudo": (
                    "Metais CFC (Al, Cu, Ni, Fe-γ/austenita) possuem 4 átomos/célula, fator de empacotamento 0,74 e "
                    "NÃO apresentam transição dúctil-frágil severa a baixas temperaturas (excelentes para serviço criogênico). "
                    "Metais CCC (Fe-α/ferrita, Cr, Mo) possuem 2 átomos/célula, FEA = 0,68 e sofrem transição dúctil-frágil "
                    "(DBTT). Os 4 mecanismos clássicos de aumento de resistência bloqueiam o movimento de discordâncias: "
                    "solução sólida, encruamento, refino de grão (Hall-Petch) e endurecimento por precipitação."
                ),
                "equacoes": [
                    {"nome": "Equação de Hall-Petch (Refino de Grão)", "latex": r"\sigma_y = \sigma_0 + k_y \, d^{-1/2}", "descricao": "ÚNICO mecanismo que aumenta simultaneamente a resistência mecânica E a tenacidade!"},
                    {"nome": "Regra da Alavanca em Diagramas de Fases", "latex": r"W_\alpha = \frac{C_\beta - C_0}{C_\beta - C_\alpha} \quad ; \quad W_\beta = \frac{C_0 - C_\alpha}{C_\beta - C_\alpha}", "descricao": "Calcula frações mássicas de fases em equilíbrio isotérmico."}
                ]
            },
            {
                "titulo": "5.2 Diagrama Ferro-Carbono e Microestruturas",
                "conteudo": (
                    "Pontos invariantes fundamentais do sistema Fe-Fe3C: "
                    "• Eutetoide (727 °C, 0,77% C): Austenita (γ) → Ferrita (α, 0,022% C) + Cementita (Fe3C, 6,7% C) = Perlita. "
                    "• Eutético (1147 °C, 4,3% C): Líquido → Austenita (2,11% C) + Cementita = Ledeburita (ferros fundidos). "
                    "• Aços hipoeutetoides (< 0,77% C): Ferrita proeutetoide + Perlita. "
                    "• Aços hipereutetoides (0,77% a 2,11% C): Cementita proeutetoide + Perlita."
                ),
                "equacoes": [
                    {"nome": "Fração de Perlita em Aço Hipoeutetoide (C0 < 0,77%)", "latex": r"W_{\mathrm{perlita}} = \frac{C_0 - 0{,}022}{0{,}77 - 0{,}022}", "descricao": "Para aço SAE 1040 (0,40% C): W_perlita ≈ 50,5% e W_ferrita_proeut ≈ 49,5%."}
                ]
            },
            {
                "titulo": "5.3 Tratamentos Térmicos, Termoquímicos e Ensaios Mecânicos",
                "conteudo": (
                    "• Recozimento pleno: resfriamento lento no forno → máxima ductilidade, perlita grosseira, baixa dureza. "
                    "• Normalização: resfriamento ao ar calmo → refino de grão, perlita fina, mais resistente que recozido. "
                    "• Têmpera: resfriamento brusco acima da taxa crítica (curva TTT) → forma MARTENSITA (estrutura TCC supersaturada, "
                    "transformação adifusional/cisalhante, altíssima dureza e fragilidade). "
                    "• Revenimento (obrigatório após têmpera): reaquecimento abaixo de A1 (727 °C) para aliviar tensões e recuperar tenacidade. "
                    "• Termoquímicos: Cementação (difusão de C em fase austenítica, 850–950 °C) e Nitretação (difusão de N em fase ferrítica, 500–570 °C, dispensa têmpera posterior e causa mínima distorção!)."
                ),
                "equacoes": [
                    {"nome": "Tensão Verdadeira e Deformação Verdadeira (Tração)", "latex": r"\sigma_v = \sigma_e (1 + \varepsilon_e) \quad ; \quad \varepsilon_v = \ln(1 + \varepsilon_e)", "descricao": "Válidas até o início da estricção (tensão máxima / limite de resistência)."}
                ]
            }
        ],
        "pegadinhas_banca": [
            "CEBRASPE: A martensita NÃO aparece no diagrama de equilíbrio Fe-C porque é uma fase metaestável obtida fora do equilíbrio (resfriamento rápido sem difusão)!",
            "CEBRASPE: Aços inoxidáveis AUSTENÍTICOS (série 300, ex: AISI 304/316 — estrutura CFC) NÃO são endurecíveis por têmpera e são não-magnéticos no estado recozido.",
            "CESGRANRIO: A nitretação ocorre abaixo da temperatura eutetoide (~520 °C), gerando altíssima dureza superficial SEM necessidade de têmpera e com distorção dimensional quase nula.",
            "CEBRASPE: Em ensaios de impacto Charpy, a temperatura de transição dúctil-frágil (DBTT) é característica de ligas CCC (como aços carbono), sendo ausente em ligas CFC."
        ],
        "exemplos_resolvidos": [
            {
                "titulo": "Exemplo 1 — Regra da Alavanca no Diagrama Fe-C (Estilo Petrobras/Cesgranrio)",
                "enunciado": "Um aço carbono SAE 1020 (0,20% C) é resfriado lentamente desde a zona austenítica até logo abaixo de 727 °C. Calcule as frações mássicas de ferrita proeutetoide e de perlita (considere C_α = 0,02% e C_eut = 0,77%).",
                "passos": [
                    "1. Como 0,20% < 0,77%, o aço é hipoeutetoide (ferrita proeutetoide + perlita).",
                    "2. Fração de perlita (equivalente à austenita remanescente a 727 °C): W_p = (0,20 - 0,02) / (0,77 - 0,02) = 0,18 / 0,75 = 0,24 (24%).",
                    "3. Fração de ferrita proeutetoide: W_α_pro = 1 - 0,24 = 0,76 (76%)."
                ],
                "equacao_chave": r"W_{\mathrm{perlita}} = \frac{0{,}20 - 0{,}02}{0{,}77 - 0{,}02} = 24\% \quad ; \quad W_{\alpha\mathrm{,pro}} = 76\%",
                "resposta_final": "76% de ferrita proeutetoide e 24% de perlita."
            }
        ]
    },

    "vibracoes_mecanicas": {
        "disciplina_id": "vibracoes_mecanicas",
        "titulo": "Vibrações Mecânicas e Rotodinâmica",
        "bloco": "Bloco II",
        "visao_geral": (
            "Altíssima relevância prática para Engenheiros de Equipamentos da Petrobras (monitoramento preditivo de "
            "turbomáquinas, bombas e compressores). Foco em sistemas de 1 GDL (livre e forçado), fator de amortecimento ζ, "
            "decremento logarítmico, transmissibilidade e isolamento de vibrações (r > √2), velocidade crítica de rotores "
            "e modos naturais de sistemas de 2+ GDL."
        ),
        "secoes": [
            {
                "titulo": "6.1 Sistemas de 1 GDL: Vibração Livre (Não Amortecida e Amortecida)",
                "conteudo": (
                    "A equação do movimento m·x'' + c·x' + k·x = 0 define a frequência natural não amortecida ω_n e o "
                    "fator de amortecimento ζ = c / c_c. Para 0 < ζ < 1 (subamortecido), o sistema oscila com amplitude "
                    "decaindo exponencialmente na frequência amortecida ω_d < ω_n. Para ζ = 1 (criticamente amortecido) "
                    "ou ζ > 1 (superamortecido), NÃO há oscilação."
                ),
                "equacoes": [
                    {"nome": "Frequência Natural, Amortecimento Crítico e Frequência Amortecida", "latex": r"\omega_n = \sqrt{\frac{k}{m}} \quad ; \quad c_c = 2\sqrt{k m} \quad ; \quad \omega_d = \omega_n \sqrt{1 - \zeta^2}", "descricao": "f_n = ω_n / (2π) em Hz. Note que molas em paralelo somam (k_eq = k1+k2); em série: 1/k_eq = 1/k1 + 1/k2."},
                    {"nome": "Decremento Logarítmico (Identificação Experimental de ζ)", "latex": r"\delta = \ln\left(\frac{x_1}{x_2}\right) = \frac{2\pi\zeta}{\sqrt{1 - \zeta^2}}", "descricao": "Para amortecimento pequeno (ζ < 0,1): δ ≈ 2πζ."}
                ]
            },
            {
                "titulo": "6.2 Excitação Harmônica, Ressonância, FRF e Isolamento de Vibrações",
                "conteudo": (
                    "Sob força harmônica F0·cos(ωt), a razão de frequências r = ω / ω_n controla o fator de amplificação "
                    "dinâmica. Em r = 1 (ressonância sem amortecimento), a amplitude tende ao infinito e o ângulo de fase φ = 90°. "
                    "No isolamento de máquinas rotativas, a transmissibilidade TR só é menor que 1 (efetivo isolamento) "
                    "quando r > √2 ≈ 1,414!"
                ),
                "equacoes": [
                    {"nome": "Fator de Amplificação Dinâmica (FRF)", "latex": r"\frac{X}{F_0 / k} = \frac{1}{\sqrt{(1 - r^2)^2 + (2 \zeta r)^2}} \quad ; \quad r = \frac{\omega}{\omega_n}", "descricao": "Na ressonância (r = 1): fator de amplificação Q = 1 / (2ζ)."},
                    {"nome": "Transmissibilidade (Isolamento de Vibração)", "latex": r"\mathrm{TR} = \frac{F_T}{F_0} = \sqrt{\frac{1 + (2\zeta r)^2}{(1 - r^2)^2 + (2\zeta r)^2}}", "descricao": "CRÍTICO: Para r > √2, AUMENTAR o amortecimento ζ PIORA (aumenta) a transmissibilidade!"}
                ]
            },
            {
                "titulo": "6.3 Rotodinâmica e Sistemas de Múltiplos Graus de Liberdade",
                "conteudo": (
                    "Um rotor com excentricidade e gera força centrífuga de desbalanceamento F_d = m·e·ω² (cresce com o "
                    "quadrado da rotação — frequência 1X na análise espectral FFT). A velocidade crítica ocorre quando a "
                    "rotação coincide com a frequência natural lateral do eixo (ω_cr = √(k/m)). Em sistemas de n GDL, "
                    "as frequências naturais e modos de vibrar são obtidos pelo problema de autovalor det([K] - ω²[M]) = 0."
                ),
                "equacoes": [
                    {"nome": "Problema de Autovalor (n GDL)", "latex": r"\det\left([K] - \omega^2 [M]\right) = 0", "descricao": "Cada autovalor ω_i² corresponde a uma frequência natural e seu autovetor {φ_i} ao modo de vibrar."}
                ]
            }
        ],
        "pegadinhas_banca": [
            "CEBRASPE & CESGRANRIO: A região de isolamento de vibração (TR < 1) exige r = ω/ω_n > √2 (1,414). Acima de √2, adicionar amortecimento AUMENTA a força transmitida à fundação!",
            "CEBRASPE: Em análise de vibrações (manutenção preditiva), desbalanceamento aparece predominantemente em 1× RPM (radial); desalinhamento aparece em 1× e 2× RPM (com forte componente axial!).",
            "CESGRANRIO: O pico de ressonância de um sistema amortecido ocorre ligeiramente ABAIXO de ω_n (em r = √(1 - 2ζ²)), e não exatamente em r = 1."
        ],
        "exemplos_resolvidos": [
            {
                "titulo": "Exemplo 1 — Isolamento de Bomba Centrífuga (Estilo Petrobras/Cesgranrio)",
                "enunciado": "Uma bomba de massa m = 200 kg opera a 1.800 rpm. Determine a rigidez máxima k dos isoladores (sem amortecimento) para que a transmissibilidade de força à base seja no máximo 25% (TR ≤ 0,25).",
                "passos": [
                    "1. Converter rotação para rad/s: ω = 1800 × 2π / 60 = 60π ≈ 188,5 rad/s.",
                    "2. Sem amortecimento (ζ = 0) e na região de isolamento (r > √2): TR = 1 / (r² - 1) = 0,25 → r² - 1 = 4 → r² = 5.",
                    "3. Como r² = ω² / ω_n² = m·ω² / k → k = m·ω² / r² = 200 × (188,5)² / 5 ≈ 1,42 × 10⁶ N/m = 1.421 kN/m."
                ],
                "equacao_chave": r"k = \frac{m \omega^2}{r^2} = \frac{200 \cdot (60\pi)^2}{5} \approx 1{,}42\ \mathrm{MN/m}",
                "resposta_final": "Rigidez equivalente máxima k ≈ 1,42 MN/m (ou 1.421 kN/m)."
            }
        ]
    },

    "maquinas_fluxo": {
        "disciplina_id": "maquinas_fluxo",
        "titulo": "Máquinas de Fluxo: Bombas, Compressores e Turbinas",
        "bloco": "Bloco II",
        "visao_geral": (
            "Disciplina assinatura do Engenheiro de Equipamentos da Petrobras! Abrange bombas centrífugas "
            "(NPSH, cavitação, curvas H×Q, leis de afinidade, associação série/paralelo), compressores alternativos "
            "(rendimento volumétrico, espaço morto, inter-resfriamento) e dinâmicos (surge e stonewall), "
            "além de turbinas a vapor (ação/impulso vs reação) e turbinas a gás."
        ),
        "secoes": [
            {
                "titulo": "7.1 Bombas Centrífugas: Altura Manométrica, NPSH, Cavitação e Afinidade",
                "conteudo": (
                    "A cavitação ocorre quando a pressão estática na sucção cai abaixo da pressão de vapor P_v do líquido, "
                    "formando bolhas que implodem em regiões de alta pressão no impelidor (erosão, ruído, vibração e queda de H). "
                    "Condição obrigatória anti-cavitação: NPSH_disponível > NPSH_requerido. "
                    "Na associação de bombas idênticas: em SÉRIE somam-se as alturas (2H) para a mesma vazão Q; "
                    "em PARALELO somam-se as vazões (2Q) para a mesma altura H."
                ),
                "equacoes": [
                    {"nome": "Potência Hidráulica e Potência de Eixo (Bomba)", "latex": r"\dot{W}_h = \rho g Q H \quad ; \quad \dot{W}_{\mathrm{eixo}} = \frac{\rho g Q H}{\eta_b}", "descricao": "Para água (ρ=1000 kg/m³, g=9,81): H em metros, Q em m³/s → W em Watts."},
                    {"nome": "NPSH Disponível (Sucção Positiva)", "latex": r"\mathrm{NPSH}_d = \frac{P_{\mathrm{atm}} - P_v}{\rho g} \pm z_s - h_{f,s}", "descricao": "+z_s para sucção afogada (reservatório acima da bomba); -z_s para sucção negativa."},
                    {"nome": "Leis de Afinidade (Variação de Rotação N em mesma bomba)", "latex": r"\frac{Q_2}{Q_1} = \frac{N_2}{N_1} \quad ; \quad \frac{H_2}{H_1} = \left(\frac{N_2}{N_1}\right)^2 \quad ; \quad \frac{\dot{W}_2}{\dot{W}_1} = \left(\frac{N_2}{N_1}\right)^3", "descricao": "Reduzir rotação em 20% reduz o consumo de potência para (0,8)³ = 51,2% (quase metade!)."}
                ]
            },
            {
                "titulo": "7.2 Compressores Alternativos, Centrífugos e Axiais",
                "conteudo": (
                    "Compressores alternativos (deslocamento positivo) operam em altas razões de pressão e menores vazões; "
                    "seu rendimento volumétrico cai quando o espaço morto c ou a razão de pressão r_p aumenta. "
                    "Para minimizar o trabalho em múltiplos estágios com inter-resfriamento até T1, a razão ótima por estágio "
                    "é igual em todos os estágios: r_estágio = (P_final / P_inicial)^(1/N). "
                    "Compressores centrífugos/axiais (dinâmicos) operam com grandes vazões e sofrem dois limites operacionais: "
                    "SURGE (baixa vazão → reversão violenta de fluxo e vibração) e STONEWALL/CHOKE (alta vazão → bloqueio sônico)."
                ),
                "equacoes": [
                    {"nome": "Rendimento Volumétrico de Compressor Alternativo", "latex": r"\eta_v = 1 + c - c \left(\frac{P_2}{P_1}\right)^{1/n}", "descricao": "c = V_morto / V_deslocado (fração de espaço morto); n = expoente politrópico de expansão."},
                    {"nome": "Pressão Intermediária Ótima (2 Estágios com Intercooler)", "latex": r"P_{\mathrm{int}} = \sqrt{P_1 \cdot P_2}", "descricao": "Minimiza o trabalho total de compressão igualando o trabalho de cada estágio."}
                ]
            },
            {
                "titulo": "7.3 Turbinas a Vapor e a Gás",
                "conteudo": (
                    "Nas turbinas de AÇÃO (impulso — ex: de Laval, Curtis, Rateau), toda a queda de pressão ocorre nos "
                    "bocais fixos (estator), permanecendo constante ao atravessar as pás móveis. "
                    "Nas turbinas de REAÇÃO (ex: Parsons, grau de reação R = 0,5), a pressão cai tanto no estator quanto "
                    "no rotor. O rendimento isentrópico relaciona o trabalho real ao ideal (isentrópico)."
                ),
                "equacoes": [
                    {"nome": "Rendimento Isentrópico de Turbina e Compressor", "latex": r"\eta_T = \frac{h_1 - h_{2r}}{h_1 - h_{2s}} \quad ; \quad \eta_C = \frac{h_{2s} - h_1}{h_{2r} - h_1}", "descricao": "Atenção à inversão! Na turbina real/ideal < 1; no compressor ideal/real < 1."}
                ]
            }
        ],
        "pegadinhas_banca": [
            "CEBRASPE: NUNCA estrangule a válvula na SUCÇÃO de uma bomba centrífuga (aumenta hf_s e causa cavitação!). O controle de vazão por válvula deve ser feito sempre na DESCARGA!",
            "CESGRANRIO: Aumentar a temperatura do líquido bombeado ELEVA sua pressão de vapor P_v, REDUZINDO o NPSH disponível e facilitando a cavitação.",
            "CEBRASPE: Em compressores centrífugos, o fenômeno de SURGE ocorre em BAIXAS vazões (limite esquerdo da curva), enquanto STONEWALL (choke) ocorre em ALTAS vazões (limite direito).",
            "CESGRANRIO: O controle de capacidade em bombas de deslocamento positivo (engrenagens, pistão) NÃO deve ser feito por estrangulamento na descarga (gera sobrepressão perigosa), mas por bypass ou variação de rotação."
        ],
        "exemplos_resolvidos": [
            {
                "titulo": "Exemplo 1 — Leis de Afinidade em Bomba Centrífuga",
                "enunciado": "Uma bomba centrífuga operando a 1.200 rpm fornece Q1 = 100 m³/h, H1 = 40 m e consome 16 kW. Se a rotação for elevada para 1.800 rpm, determine Q2, H2 e a nova potência consumida W2.",
                "passos": [
                    "1. Razão de rotações: N2 / N1 = 1800 / 1200 = 1,5.",
                    "2. Nova vazão: Q2 = Q1 × (1,5) = 100 × 1,5 = 150 m³/h.",
                    "3. Nova altura manométrica: H2 = H1 × (1,5)² = 40 × 2,25 = 90 m.",
                    "4. Nova potência: W2 = W1 × (1,5)³ = 16 × 3,375 = 54 kW."
                ],
                "equacao_chave": r"Q_2 = 150\ \mathrm{m^3/h} \quad ; \quad H_2 = 90\ \mathrm{m} \quad ; \quad \dot{W}_2 = 54\ \mathrm{kW}",
                "resposta_final": "Q2 = 150 m³/h, H2 = 90 m e W2 = 54 kW."
            }
        ]
    },

    "ciclos_potencia_refrigeracao": {
        "disciplina_id": "ciclos_potencia_refrigeracao",
        "titulo": "Ciclos de Geração de Potência, Cogeração e Refrigeração",
        "bloco": "Bloco II",
        "visao_geral": (
            "Altamente aplicável às refinarias, termelétricas e plataformas da Petrobras (cogeração vapor + energia elétrica). "
            "Abrange ciclos Rankine (superaquecimento, reaquecimento, regeneração com desaerador), Brayton (razão de pressões, "
            "regeneração, ciclo combinado Brayton-Rankine) e ciclos de refrigeração (compressão a vapor e absorção de amônia)."
        ),
        "secoes": [
            {
                "titulo": "8.1 Ciclo Rankine (Vapor) e Melhorias de Eficiência",
                "conteudo": (
                    "Compõe-se de 4 equipamentos: Bomba (1→2, compressão isentrópica de líquido), Caldeira (2→3, adição de "
                    "calor isobárica), Turbina (3→4, expansão isentrópica) e Condensador (4→1, rejeição isobárica). "
                    "Formas de aumentar o rendimento térmico: (1) reduzir a pressão do condensador, (2) superaquecer o vapor "
                    "(também aumenta o título na saída da turbina evitando erosão nas pás!), (3) elevar a pressão da caldeira, "
                    "(4) reaquecimento intermediário e (5) regeneração (extração de vapor para aquecedores de água de alimentação)."
                ),
                "equacoes": [
                    {"nome": "Rendimento Térmico e Trabalho da Bomba (Rankine)", "latex": r"\eta_{\mathrm{Rank}} = \frac{w_T - w_B}{q_H} = 1 - \frac{h_4 - h_1}{h_3 - h_2} \quad ; \quad w_B \approx v_1 (P_2 - P_1)", "descricao": "O trabalho da bomba é muito pequeno (< 2% do trabalho da turbina) devido ao baixo volume específico do líquido."},
                    {"nome": "Fator de Utilização em Cogeração", "latex": r"\epsilon_u = \frac{\dot{W}_{\mathrm{liq}} + \dot{Q}_p}{\dot{Q}_{\mathrm{comb}}}", "descricao": "Aproveita o calor rejeitado para aquecimento de processo industrial (ε_u pode superar 75–85%)."}
                ]
            },
            {
                "titulo": "8.2 Ciclo Brayton (Turbinas a Gás) e Ciclos Combinados",
                "conteudo": (
                    "Ciclo padrão a ar de turbinas a gás: compressão isentrópica (1→2), combustão isobárica (2→3), "
                    "expansão isentrópica (3→4) e rejeição isobárica (4→1). Diferente do Rankine, o compressor consome "
                    "grande fração do trabalho da turbina (razão de trabalho reverso de 40% a 60%). "
                    "No Ciclo Combinado, os gases quentes de exaustão da turbina a gás (Brayton, ciclo superior) alimentam "
                    "uma caldeira de recuperação (HRSG) que gera vapor para um ciclo Rankine (ciclo inferior), elevando η global acima de 55–60%!"
                ),
                "equacoes": [
                    {"nome": "Rendimento Térmico do Ciclo Brayton Padrão a Ar", "latex": r"\eta_{\mathrm{Brayton}} = 1 - \frac{1}{r_p^{(k-1)/k}} \quad ; \quad r_p = \frac{P_2}{P_1}", "descricao": "Em ciclo Brayton ideal, T2/T1 = T3/T4 = r_p^((k-1)/k) → T1·T3 = T2·T4!"},
                    {"nome": "Eficiência do Ciclo Combinado (Sem Queima Suplementar)", "latex": r"\eta_{\mathrm{comb}} = \eta_B + \eta_R - \eta_B \eta_R", "descricao": "Ex: se η_Brayton = 35% e η_Rankine = 35%, η_comb = 0,35 + 0,35 - 0,1225 = 57,75%."}
                ]
            },
            {
                "titulo": "8.3 Ciclos de Refrigeração: Compressão de Vapor e Absorção de Amônia",
                "conteudo": (
                    "No ciclo por compressão de vapor: Compressor (1→2), Condensador (2→3), Válvula de Expansão (3→4, "
                    "estrangulamento ISOENTÁLPICO: h3 = h4, irreversível!) e Evaporador (4→1). "
                    "No ciclo por absorção de amônia (NH3 = refrigerante; água = absorvente), substitui-se o compressor "
                    "mecânico por absorvedor + bomba de líquido + gerador (fonte de calor residual/vapor), reduzindo drasticamente "
                    "o consumo de trabalho elétrico."
                ),
                "equacoes": [
                    {"nome": "Coeficiente de Eficácia (COP) — Compressão de Vapor", "latex": r"\mathrm{COP}_R = \frac{q_L}{w_c} = \frac{h_1 - h_4}{h_2 - h_1}", "descricao": "Capacidade frigorífica em TR: 1 TR = 3,517 kW = 12.000 BTU/h."}
                ]
            }
        ],
        "pegadinhas_banca": [
            "CESGRANRIO: Em um ciclo Brayton ideal (calores específicos constantes), SEMPRE vale T2/T1 = T3/T4, logo T3 = (T2 · T4) / T1 (caiu na prova da Transpetro 2026!).",
            "CEBRASPE: Na válvula de expansão do ciclo de refrigeração, a ENTALPIA permanece constante (h3 = h4), mas a ENTROPIA AUMENTA (processo irreversível, NÃO isentrópico!).",
            "CEBRASPE: O ciclo de absorção de amônia possui COP inferior ao de compressão de vapor, porém é economicamente vantajoso quando há calor residual/vapor barato disponível na refinaria."
        ],
        "exemplos_resolvidos": [
            {
                "titulo": "Exemplo 1 — Temperatura de Entrada da Turbina no Ciclo Brayton (Transpetro 2026)",
                "enunciado": "Em um ciclo Brayton ideal com gás perfeito (cp constante), têm-se T1 = 300 K (entrada do compressor), T2 = 600 K (saída do compressor) e T4 = 850 K (saída da turbina). Calcule a temperatura T3 na entrada da turbina.",
                "passos": [
                    "1. Nos processos isentrópicos (1→2 e 3→4) entre as mesmas pressões P1 e P2: T2/T1 = r_p^((k-1)/k) = T3/T4.",
                    "2. Razão de temperaturas no compressor: T2 / T1 = 600 / 300 = 2.",
                    "3. Logo, T3 / T4 = 2 → T3 = 2 × 850 = 1.700 K."
                ],
                "equacao_chave": r"T_3 = T_4 \left(\frac{T_2}{T_1}\right) = 850 \cdot \frac{600}{300} = 1700\ \mathrm{K}",
                "resposta_final": "T3 = 1.700 K."
            }
        ]
    },

    "portugues": {
        "disciplina_id": "portugues",
        "titulo": "Língua Portuguesa para Cebraspe e Cesgranrio",
        "bloco": "Conhecimentos Básicos",
        "visao_geral": (
            "Responsável por grande parte da nota de Conhecimentos Básicos (30–35 itens no Cebraspe; 10 questões na Cesgranrio). "
            "O Cebraspe privilegia reescrita de períodos, coesão referencial, pontuação (vírgula com orações adjetivas e adjuntos "
            "deslocados) e concordância; a Cesgranrio foca em interpretação, conectivos, regência/crase e colocação pronominal."
        ),
        "secoes": [
            {
                "titulo": "P.1 Coesão, Pontuação, Crase e Concordância — Regras de Ouro",
                "conteudo": (
                    "• Oração Adjetiva Explicativa (COM vírgula) generaliza o antecedente; Restritiva (SEM vírgula) limita. "
                    "A retirada/inserção de vírgulas em adjetivas mantém a correção gramatical, mas ALTERA o sentido! "
                    "• Crase proibida: antes de verbo, palavra masculina (salvo 'à moda de'), pronomes pessoais/indefinidos e 'a' no singular antes de plural. "
                    "• Verbos impessoais (HAVER no sentido de existir/tempo decorrido e FAZER indicando tempo/clima) ficam SEMPRE na 3ª pessoa do singular, inclusive na locução verbal ('Deve haver soluções')."
                ),
                "equacoes": []
            },
            {
                "titulo": "P.2 Colocação Pronominal e Reescrita de Períodos",
                "conteudo": (
                    "• Próclise obrigatória com palavras atrativas: negação (não, nunca), advérbios sem vírgula, pronomes relativos (que, onde), "
                    "conjunções subordinativas (embora, se, quando) e frases exclamativas/optativas. "
                    "• Jamais iniciar frase com pronome oblíquo átono (Me diga → Diga-me). "
                    "• Mesóclise apenas com futuro do presente ou futuro do pretérito SEM palavra atrativa ('Far-se-á a inspeção')."
                ),
                "equacoes": []
            }
        ],
        "pegadinhas_banca": [
            "CEBRASPE: 'Sem prejuízo da correção gramatical E dos sentidos originais' — se trocar 'mas' por 'portanto' ou tirar vírgula de oração adjetiva, o sentido MUDA (item ERRADO!).",
            "CESGRANRIO: Atenção ao verbo 'assistir' (ver = VTI com 'a' → 'assistir ao filme'; ajudar = VTD) e 'visar' (objetivar = VTI com 'a').",
            "CEBRASPE: Sujeito posposto oracional ou preposicionado ('Trata-se de equipamentos' — índice de indeterminação do sujeito → verbo SEMPRE no singular!)."
        ],
        "exemplos_resolvidos": [
            {
                "titulo": "Exemplo 1 — Concordância com Partícula 'SE' (Clássico Cebraspe/Cesgranrio)",
                "enunciado": "Compare a concordância correta em: (I) 'Inspecionaram-se os vasos de pressão' e (II) 'Necessita-se de engenheiros mecânicos'.",
                "passos": [
                    "1. Em (I), 'inspecionar' é VTD → 'se' é partícula apassivadora → 'os vasos de pressão' é sujeito paciente plural → verbo no PLURAL (Inspecionaram-se).",
                    "2. Em (II), 'necessitar' é VTI (exige preposição 'de') → 'se' é índice de indeterminação do sujeito → verbo obrigatoriamente na 3ª pessoa do SINGULAR (Necessita-se)."
                ],
                "equacao_chave": "",
                "resposta_final": "Ambas as construções estão gramaticalmente corretas."
            }
        ]
    },

    "ingles": {
        "disciplina_id": "ingles",
        "titulo": "Língua Inglesa Técnica (Oil & Gas / Engineering)",
        "bloco": "Conhecimentos Básicos",
        "visao_geral": (
            "As provas da Petrobras e Transpetro trazem textos autênticos sobre transição energética, petróleo & gás, "
            "indústria 4.0 e sustentabilidade. O foco é 85% interpretação e coesão (referentes de 'it/which/their', "
            "conectivos lógicos e falsos cognatos) e 15% gramática contextual (modais e tempos verbais)."
        ),
        "secoes": [
            {
                "titulo": "I.1 Conectivos (Linking Words) e Falsos Cognatos Críticos",
                "conteudo": (
                    "• Contraste/Concessão: however, nevertheless, although, even though, despite, in spite of, whereas, yet. "
                    "• Causa/Consequência: therefore, thus, hence, consequently, due to, owing to, since, as a result. "
                    "• Adição: furthermore, moreover, besides, in addition. "
                    "• Falsos cognatos frequentes em provas: actually (na verdade), eventually (finalmente), pretend (fingir), "
                    "intend (pretender), resume (retomar), push (empurrar), comprehensive (abrangente), data (dados)."
                ),
                "equacoes": []
            },
            {
                "titulo": "I.2 Verbos Modais e Referenciação Textual",
                "conteudo": (
                    "• Must / Have to = obrigação forte ou dedução lógica; Should / Ought to = recomendação/conselho; "
                    "May / Might / Could = possibilidade/incerteza (muito cobrado quando o texto diz 'might reduce' e a banca "
                    "afirma 'will certainly reduce' → ERRADO!). "
                    "• Estratégia de prova: leia o enunciado antes do texto (scanning), localize palavras-chave/datas/números "
                    "e confira o parágrafo exato citado."
                ),
                "equacoes": []
            }
        ],
        "pegadinhas_banca": [
            "CEBRASPE: Troca de intensidade modal ('may/could' = possibilidade vs 'must/will' = certeza/obrigatoriedade) é a pegadinha nº 1 em itens de inglês!",
            "CESGRANRIO: Questões de 'in the text, the word X can be replaced without change in meaning by...' exigem checar o contexto exato, não apenas o primeiro sentido do dicionário."
        ],
        "exemplos_resolvidos": [
            {
                "titulo": "Exemplo 1 — Conectivos de Contraste (Estilo Cesgranrio)",
                "enunciado": "Na frase 'Although offshore wind costs dropped sharply, fossil fuels still supply most of the global energy demand', por qual expressão 'Although' pode ser substituído mantendo sentido e correção?",
                "passos": [
                    "1. 'Although' introduz uma oração concessiva (possui sujeito 'offshore wind costs' + verbo 'dropped').",
                    "2. Sinônimos diretos que aceitam oração: 'Even though' ou 'Though'.",
                    "3. Atenção: 'Despite' e 'In spite of' exigem substantivo ou gerúndio (-ing), não oração direta (seria 'Despite the sharp drop...')."
                ],
                "equacao_chave": "",
                "resposta_final": "Even though / Though."
            }
        ]
    }
}

for did, payload in TEORIA_PARTE_1.items():
    out = os.path.join(TEORIA_DIR, f"{did}.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
print(f"Gerados {len(TEORIA_PARTE_1)} módulos teóricos (Parte 1) em {TEORIA_DIR}")
