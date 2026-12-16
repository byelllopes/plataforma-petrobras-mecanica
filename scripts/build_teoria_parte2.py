import os
import json

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEORIA_DIR = os.path.join(BASE_DIR, "data", "teoria")
os.makedirs(TEORIA_DIR, exist_ok=True)

TEORIA_PARTE_2 = {
    "transmissao_calor": {
        "disciplina_id": "transmissao_calor",
        "titulo": "Transmissão do Calor e Trocadores de Calor",
        "bloco": "Bloco III",
        "visao_geral": (
            "Essencial em refinarias e plantas de processo da Petrobras (fornos, caldeiras, trocadores casco e tubo, "
            "isolamento térmico de tubulações). Cobre Condução (Fourier, resistências térmicas, raio crítico de isolamento, "
            "aletas), Convecção (Newton, Nusselt, Prandtl, Grashof), Radiação (Stefan-Boltzmann, emissividade) e "
            "Trocadores de Calor (LMTD/DTLM e método ε-NUT)."
        ),
        "secoes": [
            {
                "titulo": "9.1 Condução, Convecção e Radiação — Leis Fundamentais",
                "conteudo": (
                    "• Condução (Lei de Fourier): transferência de calor através de meio estacionário por gradiente de temperatura. "
                    "• Convecção (Lei de Resfriamento de Newton): acoplamento de condução + movimento macroscópico do fluido. "
                    "• Radiação (Stefan-Boltzmann): única forma que ocorre no vácuo; cresce com a 4ª potência da temperatura absoluta (K)!"
                ),
                "equacoes": [
                    {"nome": "Leis de Fourier, Newton e Stefan-Boltzmann", "latex": r"q''_{\mathrm{cond}} = -k \frac{dT}{dx} \quad ; \quad q''_{\mathrm{conv}} = h (T_s - T_\infty) \quad ; \quad q''_{\mathrm{rad}} = \varepsilon \sigma T_s^4", "descricao": "σ = 5,67 × 10⁻⁸ W/(m²·K⁴). Emissividade ε ∈ [0, 1] (corpo negro: ε = 1)."},
                    {"nome": "Resistência Térmica (Parede Plana e Cilindro) e Raio Crítico", "latex": r"R_{\mathrm{plana}} = \frac{L}{k A} \quad ; \quad R_{\mathrm{cil}} = \frac{\ln(r_2 / r_1)}{2\pi k L} \quad ; \quad r_{\mathrm{cr}} = \frac{k_{\mathrm{isol}}}{h}", "descricao": "Se r_externo < r_cr, adicionar isolamento AUMENTA a perda de calor em tubos finos!"}
                ]
            },
            {
                "titulo": "9.2 Adimensionais e Trocadores de Calor (DTLM / LMTD e ε-NUT)",
                "conteudo": (
                    "O número de Biot Bi = h·L_c / k determina se a resistência interna à condução é desprezível (método da "
                    "capacitância global válido para Bi < 0,1). O número de Nusselt Nu = h·L / k_fluido adimensionaliza h. "
                    "Nos trocadores de calor, o arranjo CONTRACORRENTE é sempre mais eficiente que o paralelo (maior DTLM "
                    "e permite que a temperatura de saída do fluido frio supere a de saída do fluido quente)."
                ),
                "equacoes": [
                    {"nome": "Equação de Projeto de Trocadores de Calor e DTLM", "latex": r"\dot{Q} = U A F \, \Delta T_{\mathrm{ml}} \quad ; \quad \Delta T_{\mathrm{ml}} = \frac{\Delta T_1 - \Delta T_2}{\ln(\Delta T_1 / \Delta T_2)}", "descricao": "Para trocador duplo-tubo contracorrente puro, fator de correção F = 1. Incrustação (fouling) aumenta 1/U."},
                    {"nome": "Efetividade e Número de Unidades de Transferência (ε-NUT)", "latex": r"\varepsilon = \frac{\dot{Q}}{\dot{Q}_{\max}} = \frac{\dot{Q}}{C_{\min} (T_{q,\mathrm{ent}} - T_{f,\mathrm{ent}})} \quad ; \quad \mathrm{NUT} = \frac{U A}{C_{\min}}", "descricao": "C = m_ponto · c_p (taxa de capacidade calorífica)."}
                ]
            }
        ],
        "pegadinhas_banca": [
            "CEBRASPE: NUNCA confunda Número de Biot (usa k do SÓLIDO!) com Número de Nusselt (usa k do FLUIDO!).",
            "CESGRANRIO: Se ΔT1 = ΔT2 em um trocador contracorrente balanceado (C_q = C_f), a expressão da DTLM gera 0/0 e seu limite é simplesmente ΔT_ml = ΔT1 = ΔT2!",
            "CEBRASPE: Em radiação térmica, dobrar a temperatura absoluta (em Kelvin!) multiplica a energia emitida por 2⁴ = 16 vezes."
        ],
        "exemplos_resolvidos": [
            {
                "titulo": "Exemplo 1 — Trocador de Calor Contracorrente (DTLM)",
                "enunciado": "Um óleo quente entra em um trocador duplo-tubo contracorrente a 150 °C e sai a 90 °C, aquecendo água de 30 °C até 70 °C. Sendo Q = 120 kW e U = 500 W/(m²·K), determine a área de troca térmica A (use ln 1,333 ≈ 0,288).",
                "passos": [
                    "1. Extremidades no contracorrente: ΔT1 = T_q,ent - T_f,sai = 150 - 70 = 80 °C; ΔT2 = T_q,sai - T_f,ent = 90 - 30 = 60 °C.",
                    "2. DTLM = (80 - 60) / ln(80/60) = 20 / ln(1,333) = 20 / 0,288 ≈ 69,44 K.",
                    "3. Área A = Q / (U · DTLM) = 120.000 / (500 × 69,44) ≈ 3,46 m²."
                ],
                "equacao_chave": r"A = \frac{\dot{Q}}{U \, \Delta T_{\mathrm{ml}}} = \frac{120000}{500 \cdot 69{,}44} \approx 3{,}46\ \mathrm{m^2}",
                "resposta_final": "Área de troca térmica A ≈ 3,46 m²."
            }
        ]
    },

    "motores_combustao_interna": {
        "disciplina_id": "motores_combustao_interna",
        "titulo": "Motores de Combustão Interna (Ciclos Otto, Diesel e 2T/4T)",
        "bloco": "Bloco III",
        "visao_geral": (
            "Tema recorrente nas provas da Petrobras e Transpetro (geradores de emergência, motobombas e propulsão). "
            "Cobra relações geométricas (cilindrada, volume morto, razão de compressão r_v), ciclos padrão a ar Otto "
            "(combustão a volume constante) e Diesel (combustão a pressão constante, razão de corte r_c), além de "
            "diferenças construtivas entre motores 2 tempos e 4 tempos."
        ),
        "secoes": [
            {
                "titulo": "10.1 Geometria do Cilindro e Ciclos Padrão a Ar Otto e Diesel",
                "conteudo": (
                    "A cilindrada unitária V_d = V_PMI - V_PMS = (π D² / 4) · S. A cilindrada total multiplica V_d pelo "
                    "número de cilindros N_cil. A razão de compressão é r_v = (V_d + V_morto) / V_morto. "
                    "Para uma MESMA razão de compressão r_v, o rendimento térmico do ciclo Otto é MAIOR que o do ciclo Diesel "
                    "(pois r_c > 1 penaliza o termo entre colchetes do Diesel); porém, na prática, motores Diesel operam com "
                    "r_v bem maiores (14 a 22 vs 8 a 12 do Otto, limitado pela detonação/autoignição), atingindo maior eficiência real!"
                ),
                "equacoes": [
                    {"nome": "Razão de Compressão e Volume Morto (PMS)", "latex": r"r_v = \frac{V_d + V_m}{V_m} = 1 + \frac{V_d}{V_m} \quad \Longrightarrow \quad V_m = \frac{V_d}{r_v - 1}", "descricao": "V_d = volume deslocado unitário; V_m = volume morto (câmara de combustão no PMS)."},
                    {"nome": "Rendimento Térmico — Ciclo Otto Padrão a Ar", "latex": r"\eta_{\mathrm{Otto}} = 1 - \frac{1}{r_v^{k - 1}}", "descricao": "Combustão isocórica (volume constante). Depende apenas de r_v e k."},
                    {"nome": "Rendimento Térmico — Ciclo Diesel Padrão a Ar", "latex": r"\eta_{\mathrm{Diesel}} = 1 - \frac{1}{r_v^{k - 1}} \left[ \frac{r_c^k - 1}{k (r_c - 1)} \right] \quad ; \quad r_c = \frac{V_3}{V_2}", "descricao": "r_c = razão de corte (cut-off ratio). Combustão isobárica (pressão constante)."}
                ]
            },
            {
                "titulo": "10.2 Motores 2 Tempos vs 4 Tempos e Parâmetros de Desempenho",
                "conteudo": (
                    "• Motor 4 tempos: 1 ciclo termodinâmico completo (admissão, compressão, expansão, exaustão) a cada "
                    "2 voltas do virabrequim (720°). Melhor lavagem, menor consumo e emissões. "
                    "• Motor 2 tempos: 1 ciclo completo a cada 1 volta do virabrequim (360°). Maior relação potência/peso, "
                    "usa janelas no cilindro (ou válvulas de escape + soprador em grandes motores Diesel marítimos). "
                    "• Combustíveis: Octanagem mede resistência à AUTOIGNIÇÃO (detonação) na gasolina (Otto); "
                    "Número de Cetano mede facilidade de AUTOIGNIÇÃO (menor atraso de ignição) no óleo Diesel!"
                ),
                "equacoes": [
                    {"nome": "Pressão Média Efetiva (PME) e Potência Efetiva", "latex": r"\dot{W}_e = \frac{\mathrm{PME} \cdot V_{d,\mathrm{tot}} \cdot N}{60 \cdot n_R}", "descricao": "n_R = 2 para motores 4 tempos; n_R = 1 para motores 2 tempos (N em rpm)."}
                ]
            }
        ],
        "pegadinhas_banca": [
            "CESGRANRIO (Transpetro 2026!): Em um motor de 6 cilindros com cilindrada TOTAL de 2,4 L e r_v = 8:1, divida primeiro por 6 (V_d,unit = 400 cm³) e depois aplique V_m = V_d / (r_v - 1) = 400 / 7 ≈ 57,1 cm³!",
            "CEBRASPE: Para a MESMA razão de compressão, η_Otto > η_Diesel. Para a MESMA pressão máxima e mesmo calor fornecido, η_Diesel > η_Otto!",
            "CEBRASPE: Octanagem alta (Otto) = difícil autoignição; Cetanagem alta (Diesel) = fácil autoignição (propriedades opostas!)."
        ],
        "exemplos_resolvidos": [
            {
                "titulo": "Exemplo 1 — Volume Morto de Motor 6 Cilindros (Transpetro 2026)",
                "enunciado": "Um motor de 6 cilindros possui cilindrada total de 2,4 litros e razão de compressão de 8:1. Determine o volume morto (no ponto morto superior) de cada cilindro, em cm³.",
                "passos": [
                    "1. Cilindrada unitária (por cilindro): V_d = 2.400 cm³ / 6 = 400 cm³.",
                    "2. Pela definição da razão de compressão: r_v = (V_d + V_m) / V_m = 8 → V_d / V_m = 7.",
                    "3. V_m = 400 / 7 ≈ 57,14 cm³ (≈ 57 cm³)."
                ],
                "equacao_chave": r"V_m = \frac{V_{d,\mathrm{unit}}}{r_v - 1} = \frac{400}{8 - 1} \approx 57{,}1\ \mathrm{cm^3}",
                "resposta_final": "Volume morto ≈ 57 cm³ por cilindro."
            }
        ]
    },

    "corrosao": {
        "disciplina_id": "corrosao",
        "titulo": "Corrosão Eletroquímica, Alta Temperatura e Proteção Anticorrosiva",
        "bloco": "Bloco III",
        "visao_geral": (
            "Tema vital na Petrobras e Transpetro (integridade de dutos, cascos de FPSO, tanques e vasos). "
            "Foco nos mecanismos eletroquímicos (ânodo oxida/corrói, cátodo reduz/protegido), formas de corrosão "
            "(pite, fresta, galvânica, intergranular/sensitização em aços inox, sob tensão/CST, H2S/fragilização por H2) "
            "e proteção catódica (ânodo galvânico vs corrente impressa)."
        ),
        "secoes": [
            {
                "titulo": "11.1 Pilha Eletroquímica e Formas Críticas de Corrosão Industrial",
                "conteudo": (
                    "Na corrosão eletroquímica há 4 elementos indispensáveis: ânodo (sofre oxidação: M → Mⁿ⁺ + ne⁻), "
                    "cátodo (sofre redução: ex. O2 + 2H2O + 4e⁻ → 4OH⁻), eletrólito (condutor iônico) e ligação metálica "
                    "(condutor eletrônico). "
                    "• Corrosão Galvânica: acoplamento de metais distintos — o menos nobre (menor potencial) vira ânodo; "
                    "é MUITO mais severa quando a área catódica é grande e a área anódica é pequena! "
                    "• Pite (pitting) e Fresta: corrosão localizada perigosíssima em aços inoxidáveis na presença de íons CLORETO (Cl⁻, água do mar). "
                    "• Intergranular (Sensitização): aquecimento de aços inox austeníticos entre 450–850 °C precipita carbonetos de cromo (Cr23C6) nos contornos de grão, empobrecendo o Cr adjacente! Solução: aços baixo carbono (304L/316L) ou estabilizados com Ti/Nb (321/347)."
                ),
                "equacoes": [
                    {"nome": "Equação de Nernst e Lei de Faraday (Perda de Massa)", "latex": r"E = E^0 + \frac{R T}{n F} \ln\left(\frac{[\mathrm{Ox}]}{[\mathrm{Red}]}\right) \quad ; \quad m = \frac{M \cdot I \cdot t}{n F}", "descricao": "F = 96.485 C/mol (Constante de Faraday); I = corrente de corrosão (A); t = tempo (s)."},
                    {"nome": "Índice PREN (Resistência à Corrosão por Pites em Inox)", "latex": r"\mathrm{PREN} = \% \mathrm{Cr} + 3{,}3(\% \mathrm{Mo}) + 16(\% \mathrm{N})", "descricao": "Superduplex (PREN > 40) são amplamente usados em água do mar na Petrobras."}
                ]
            },
            {
                "titulo": "11.2 Métodos de Proteção Anticorrosiva e Proteção Catódica",
                "conteudo": (
                    "• Proteção Catódica Galvânica (Ânodos de Sacrifício): conecta-se metal mais ativo (Zn, Mg ou Al) à estrutura "
                    "de aço (que se torna o cátodo). Não requer fonte externa; ideal para resistividades baixas (água do mar/plataformas). "
                    "• Proteção Catódica por Corrente Impressa: usa fonte DC (retificador) com polo NEGATIVO na estrutura protegida "
                    "e polo POSITIVO em ânodos inertes (grafite, Fe-Si-Cr, Ti revestido com MMO). Ideal para longos dutos enterrados (Transpetro!). "
                    "• Inibidores de corrosão, revestimentos (epóxi, poliuretano, FBE, galvanização) e controle de pH/desaeração."
                ),
                "equacoes": []
            }
        ],
        "pegadinhas_banca": [
            "CEBRASPE: Na proteção catódica por corrente impressa, a tubulação/estrutura a ser protegida é ligada ao polo NEGATIVO do retificador (recebe elétrons → cátodo)!",
            "CESGRANRIO: O revestimento com ESTANHO (folha de flandres) protege o aço APENAS por barreira; se riscar, o aço (menos nobre) corrói acelerado! Já o ZINCO (galvanização) oferece proteção por barreira E catódica (ânodo de sacrifício)!",
            "CEBRASPE: Em corrosão galvânica, a pior situação geométrica é CÁTODO GRANDE + ÂNODO PEQUENO (ex: parafuso de aço carbono em chapa de aço inox)."
        ],
        "exemplos_resolvidos": [
            {
                "titulo": "Exemplo 1 — Seleção de Aço Inox contra Sensitização em Solda",
                "enunciado": "Uma tubulação de aço inoxidável AISI 304 sofreu corrosão intergranular na ZTA logo após a soldagem. Explique o mecanismo metalúrgico e indique duas soluções de engenharia.",
                "passos": [
                    "1. Mecanismo: durante a soldagem, a ZTA permanece na faixa crítica de 450–850 °C, promovendo precipitação de carbonetos de cromo (Cr23C6) nos contornos de grão (sensitização), deixando a vizinhança com menos de 11% de Cr (perda da passivação).",
                    "2. Solução 1: Substituir por aço de extra-baixo carbono (AISI 304L ou 316L, com C ≤ 0,03%).",
                    "3. Solução 2: Utilizar aços estabilizados com titânio (AISI 321) ou nióbio (AISI 347), ou aplicar tratamento térmico de solubilização (~1050 °C + resfriamento rápido)."
                ],
                "equacao_chave": r"23\,\mathrm{Cr} + 6\,\mathrm{C} \longrightarrow \mathrm{Cr}_{23}\mathrm{C}_6 \quad (450\text{--}850\,^\circ\mathrm{C})",
                "resposta_final": "Sensitização por precipitação de Cr23C6; evitar usando AISI 304L/316L, 321/347 ou solubilização."
            }
        ]
    },

    "selecao_materiais": {
        "disciplina_id": "selecao_materiais",
        "titulo": "Seleção de Materiais Industriais (Metálicos e Não Metálicos)",
        "bloco": "Bloco III",
        "visao_geral": (
            "Relaciona propriedades mecânicas, químicas, térmicas e custo com a aplicação em equipamentos de óleo & gás: "
            "aços carbono (ASTM A106/A516), aços baixa liga Cr-Mo (fluência e ataque por H2 em alta temperatura — curvas de Nelson), "
            "inoxidáveis (austeníticos, ferríticos, martensíticos e duplex), superligas de Ni (Inconel/Monel) e polímeros/compósitos."
        ),
        "secoes": [
            {
                "titulo": "12.1 Principais Famílias de Materiais em Óleo & Gás e Índice de Ashby",
                "conteudo": (
                    "• Aços Carbono (ex: ASTM A516 Gr. 70 para vasos; API 5L para dutos): excelente custo-benefício para T moderadas (-29 °C a ~400 °C). "
                    "• Aços Liga Cr-Mo (ex: 1,25Cr-0,5Mo / 2,25Cr-1Mo): usados em alta temperatura (acima de 425 °C) por resistência à FLUÊNCIA (creep) e ao ataque por hidrogênio (HTHA). "
                    "• Aços Inox Austeníticos (304L/316L): excelente tenacidade criogênica (GNL a -162 °C) e soldabilidade, porém suscetíveis a CST por cloretos acima de 60 °C. "
                    "• Aços Inox Duplex/Superduplex (50% ferrita + 50% austenita): limite de escoamento ~2× maior que austeníticos e altíssima resistência a pites e CST; porém limitados a T < 250–300 °C (fragilização a 475 °C / fase sigma!). "
                    "• Superligas de Níquel (Inconel 625, Monel 400): serviço extremo corrosivo (H2S/CO2/cloretos) e altíssimas temperaturas (turbinas a gás)."
                ),
                "equacoes": [
                    {"nome": "Índice de Desempenho de Ashby (Barra Tracionada Leve / Viga Rígida Leve)", "latex": r"M_{\mathrm{trac}} = \frac{\sigma_y}{\rho} \quad ; \quad M_{\mathrm{viga}} = \frac{E^{1/2}}{\rho}", "descricao": "Maximizar M minimiza a massa do componente para uma dada restrição estrutural."}
                ]
            }
        ],
        "pegadinhas_banca": [
            "CEBRASPE: Aços inoxidáveis DUPLEX NÃO devem ser usados continuamente acima de ~300 °C devido à fragilização a 475 °C (fase α') e formação de fase sigma (σ) entre 600–900 °C!",
            "CESGRANRIO: Para serviço criogênico (ex: tanques de GNL a -162 °C), utilizam-se ligas CFC (aço inox austenítico 304L, ligas de alumínio ou aço 9% Ni) pois NÃO sofrem fratura frágil por transição dúctil-frágil."
        ],
        "exemplos_resolvidos": [
            {
                "titulo": "Exemplo 1 — Seleção de Material por Serviço Industrial",
                "enunciado": "Qual família de aços é mais indicada para um vaso de pressão operando a 480 °C em atmosfera rica em hidrogênio na refinaria?",
                "passos": [
                    "1. Aço carbono comum sofre grafitização (> 425 °C) e descarbonetação/ataque por hidrogênio a quente (HTHA).",
                    "2. Aço inox duplex fragiliza acima de 300 °C.",
                    "3. Aços baixa liga Cromo-Molibdênio (ex: ASTM A387 Gr. 11 ou Gr. 22 — Cr-Mo) formam carbonetos estáveis resistentes à fluência e ao HTHA (Curvas de Nelson / API RP 941)."
                ],
                "equacao_chave": "",
                "resposta_final": "Aço baixa liga Cromo-Molibdênio (Cr-Mo)."
            }
        ]
    },

    "soldagem": {
        "disciplina_id": "soldagem",
        "titulo": "Metalurgia da Soldagem, Processos Industriais e Oxicorte",
        "bloco": "Bloco III",
        "visao_geral": (
            "Um dos tópicos mais amados pela Petrobras! Cobre ciclo térmico e ZTA, Carbono Equivalente (CE), "
            "trincas a frio (induzidas por hidrogênio), trincas a quente (solidificação/enxofre) e decoesão lamelar, "
            "pré/pós-aquecimento e PWHT, além dos processos SMAW, GTAW (TIG), GMAW (MIG/MAG), SAW (Arco Submerso) e Oxicorte."
        ),
        "secoes": [
            {
                "titulo": "13.1 Metalurgia da Soldagem, Carbono Equivalente e Trincas",
                "conteudo": (
                    "• Trinca a Frio (Induzida por Hidrogênio / Sob Cordão): ocorre na ZTA abaixo de 200 °C (horas após soldar!) "
                    "e exige 3 fatores simultâneos: (1) microestrutura suscetível (martensita dura), (2) hidrogênio difusível "
                    "(umidade no revestimento/fluxo) e (3) tensões residuais trativas. Prevenção: PRÉ-AQUECIMENTO (reduz taxa "
                    "de resfriamento evitando martensita), eletrodos básicos baixo hidrogênio (E7018) secos em estufa e pós-aquecimento! "
                    "• Trinca a Quente (Solidificação): ocorre no centro da zona fundida durante a solidificação devido a "
                    "filmes líquidos de baixo ponto de fusão (impurezas de Enxofre S e Fósforo P → FeS). Controlada por Mn/S alto. "
                    "• Decoesão Lamelar: trincamento em degraus no metal de base sob a ZTA em chapas grossas com inclusões "
                    "não metálicas (MnS) laminadas, quando submetidas a tensões na direção da ESPESSURA (juntas em T ou canto)."
                ),
                "equacoes": [
                    {"nome": "Aporte Térmico (Heat Input)", "latex": r"H = \eta \frac{V \cdot I}{v}", "descricao": "V = tensão (V); I = corrente (A); v = velocidade de soldagem (mm/s ou cm/min); η = eficiência térmica."},
                    {"nome": "Carbono Equivalente (Fórmula IIW)", "latex": r"\mathrm{CE}_{\mathrm{IIW}} = \mathrm{C} + \frac{\mathrm{Mn}}{6} + \frac{\mathrm{Cr} + \mathrm{Mo} + \mathrm{V}}{5} + \frac{\mathrm{Ni} + \mathrm{Cu}}{15}", "descricao": "CE < 0,40%: boa soldabilidade; CE > 0,45%: exige pré-aquecimento e controle de hidrogênio."}
                ]
            },
            {
                "titulo": "13.2 Processos de Soldagem a Arco e Oxicorte",
                "conteudo": (
                    "• SMAW (Eletrodo Revestido): versátil, campo/altura, eletrodo consumível revestido (ex: E7018 = 70 ksi, "
                    "todas posições, revestimento básico com pó de ferro e baixo H2). "
                    "• GTAW (TIG): eletrodo NÃO consumível de tungstênio, gás inerte (Ar/He), altíssima qualidade (passe de raiz em tubulações), baixa taxa de deposição. "
                    "• GMAW (MIG/MAG): arame-eletrodo contínuo consumível; MIG usa gás inerte (Ar/He — não ferrosos/inox); MAG usa gás ativo (CO2 ou Ar+CO2 — aços carbono). Alta produtividade. "
                    "• SAW (Arco Submerso / Unionmelt): arco protegido sob manta de fluxo granular; altíssima taxa de deposição e penetração, restrito às posições PLANA e HORIZONTAL em filete! "
                    "• Oxicorte: corte por OXIDAÇÃO exotérmica do ferro aquecido ao rubro por chama oxiacetilênica + jato de O2 puro. NÃO funciona bem em aços inoxidáveis nem alumínio (óxidos refratários de Cr2O3 e Al2O3 impedem a reação!)."
                ),
                "equacoes": []
            }
        ],
        "pegadinhas_banca": [
            "CEBRASPE: O PRÉ-AQUECIMENTO reduz a taxa de resfriamento (Δt8/5 maior), evitando formação de martensita dura na ZTA e permitindo a difusão/escape do hidrogênio → principal medida contra TRINCA A FRIO!",
            "CESGRANRIO: O processo de Arco Submerso (SAW) tem a MAIOR taxa de deposição e eficiência térmica (~95%), mas SÓ pode ser executado nas posições plana e horizontal (o fluxo granular cairia na sobrecabeça/vertical)!",
            "CEBRASPE: O oxicorte convencional NÃO corta aços inoxidáveis nem alumínio porque o ponto de fusão dos seus óxidos (Cr2O3, Al2O3) é MAIOR que o do metal base — para esses materiais usa-se corte a plasma ou laser."
        ],
        "exemplos_resolvidos": [
            {
                "titulo": "Exemplo 1 — Cálculo de Aporte Térmico e Carbono Equivalente",
                "enunciado": "Uma solda SMAW (η = 0,80) é executada com V = 25 V, I = 150 A e velocidade de avanço v = 5 mm/s. Calcule o aporte térmico H em kJ/mm.",
                "passos": [
                    "1. Aplicar H = η · (V · I) / v.",
                    "2. Potência elétrica: V · I = 25 × 150 = 3.750 W = 3,75 kJ/s.",
                    "3. Aporte térmico: H = 0,80 × 3,75 / 5 = 0,60 kJ/mm."
                ],
                "equacao_chave": r"H = 0{,}80 \cdot \frac{25 \cdot 150}{5} = 600\ \mathrm{J/mm} = 0{,}60\ \mathrm{kJ/mm}",
                "resposta_final": "H = 0,60 kJ/mm."
            }
        ]
    },

    "instrumentacao_controle": {
        "disciplina_id": "instrumentacao_controle",
        "titulo": "Instrumentação Industrial, Controle PID e Simbologia ISA",
        "bloco": "Bloco III",
        "visao_geral": (
            "Cobra medição das 4 variáveis clássicas de processo (pressão, temperatura, nível e vazão), simbologia ISA-5.1 "
            "(tags P&ID), válvulas de controle (ar-abre/ar-fecha — falha segura) e ação de controladores PID (P, I e D)."
        ),
        "secoes": [
            {
                "titulo": "14.1 Medição das 4 Variáveis de Processo e Simbologia ISA-5.1",
                "conteudo": (
                    "• Pressão: Tubo de Bourdon, diafragma, fole, sensores piezoelétricos/capacitivos (transmissor de ΔP). "
                    "• Temperatura: Termopar (Efeito Seebeck — junção de 2 metais distintos, ampla faixa até > 1200 °C, ex: Tipo K = Cromel/Alumel), "
                    "Termorresistência RTD (Pt100 — platina 100 Ω a 0 °C, altíssima precisão/linearidade até ~600 °C), Termistor (NTC/PTC) e Pirômetro óptico. "
                    "• Vazão: Placa de orifício / Venturi / Bocal (vazão proporcional à RAIZ QUADRADA do ΔP!), Rotâmetro (área variável), "
                    "Turbina, Magnético (exige fluido condutor!), Ultrassônico e Coriolis (mede VAZÃO MÁSSICA direta e densidade!). "
                    "• Nível: Pressão diferencial (coluna hidrostática), flutuador/deslocador (empuxo), radar, ultrassom e capacitivo. "
                    "• ISA-5.1 (1ª letra = variável medida; letras seguintes = função): PT (Transmissor de Pressão), FIC (Controlador Indicador de Vazão), "
                    "LT (Transmissor de Nível), TCV (Válvula Controladora de Temperatura), PSV (Válvula de Segurança de Pressão)."
                ),
                "equacoes": [
                    {"nome": "Relação Vazão × Pressão Diferencial (Placa de Orifício / Venturi)", "latex": r"Q = C_d A_o \sqrt{\frac{2 \Delta P}{\rho (1 - \beta^4)}} \quad \Longrightarrow \quad Q \propto \sqrt{\Delta P}", "descricao": "Para dobrar a vazão Q, a pressão diferencial ΔP aumenta 4 vezes!"}
                ]
            },
            {
                "titulo": "14.2 Controle de Processos Industriais (Controlador PID)",
                "conteudo": (
                    "• Ação Proporcional (P): resposta instantânea proporcional ao erro e(t); reduz tempo de subida, MAS deixa "
                    "erro em regime permanente (offset) em sistemas sem integrador! "
                    "• Ação Integral (I): integra o erro no tempo → ELIMINA completamente o erro em regime permanente (offset = 0), "
                    "porém pode aumentar sobressinal (overshoot) e tornar a resposta mais oscilatória. "
                    "• Ação Derivativa (D): antecipa a tendência pela taxa de variação de(t)/dt → amortece oscilações e aumenta "
                    "estabilidade, mas amplifica ruídos de alta frequência (evitada em malhas ruidosas de vazão!)."
                ),
                "equacoes": [
                    {"nome": "Lei de Controle PID Ideal", "latex": r"u(t) = K_p \left[ e(t) + \frac{1}{T_i} \int_0^t e(\tau)\,d\tau + T_d \frac{de(t)}{dt} \right]", "descricao": "K_p = ganho proporcional; T_i = tempo integral (reset); T_d = tempo derivativo."}
                ]
            }
        ],
        "pegadinhas_banca": [
            "CEBRASPE: A ação INTEGRAL (I) é a responsável por ZERAR o erro em regime permanente (offset); a ação proporcional (P) sozinha não elimina o offset em processos autorreguláveis!",
            "CESGRANRIO: O medidor tipo CORIOLIS mede diretamente a VAZÃO MÁSSICA (independente de variações de pressão, temperatura ou viscosidade), enquanto o magnético exige condutividade elétrica mínima do fluido (não mede hidrocarbonetos puros!).",
            "CEBRASPE: Em placas de orifício, a perda de carga permanente é ALTA (comparada ao tubo de Venturi), mas o custo de instalação é bem menor."
        ],
        "exemplos_resolvidos": [
            {
                "titulo": "Exemplo 1 — Leitura de Transmissor de Vazão por Placa de Orifício",
                "enunciado": "Uma placa de orifício apresenta ΔP = 100 kPa quando a vazão é Q = 200 m³/h. Qual será a vazão quando o transmissor medir ΔP = 25 kPa?",
                "passos": [
                    "1. Pela equação de pressão diferencial, Q2 / Q1 = √(ΔP2 / ΔP1).",
                    "2. Q2 / 200 = √(25 / 100) = √0,25 = 0,5.",
                    "3. Q2 = 200 × 0,5 = 100 m³/h."
                ],
                "equacao_chave": r"Q_2 = Q_1 \sqrt{\frac{\Delta P_2}{\Delta P_1}} = 200 \sqrt{\frac{25}{100}} = 100\ \mathrm{m^3/h}",
                "resposta_final": "Q2 = 100 m³/h (reduzir ΔP a 1/4 reduz a vazão à metade)."
            }
        ]
    },

    "fabricacao_mecanica": {
        "disciplina_id": "fabricacao_mecanica",
        "titulo": "Tecnologia de Fabricação Mecânica (Usinagem, Conformação e Fundição)",
        "bloco": "Bloco III",
        "visao_geral": (
            "Cobre os 3 grandes grupos de fabricação: Fundição (solidificação, regra de Chvorinov, massalotes, defeitos), "
            "Conformação Plástica (trabalho a frio vs a quente — temperatura de recristalização, laminação, forjamento, "
            "extrusão e trefilação) e Usinagem (parâmetros de corte, equação de vida de ferramenta de Taylor e fresamento)."
        ),
        "secoes": [
            {
                "titulo": "15.1 Fundição, Conformação Plástica e Usinagem",
                "conteudo": (
                    "• Fundição: o massalote serve como reservatório de metal líquido para compensar a contração de solidificação "
                    "(evitar rechupes); por isso o módulo de solidificação (V/A) do massalote deve ser MAIOR que o da peça! "
                    "• Conformação a Quente (T > T_recristalização ≈ 0,4–0,5 T_f em Kelvin): menores esforços, sem encruamento "
                    "permanente, refina grãos, mas gera carepa/oxidação e pior acabamento dimensional. "
                    "• Conformação a Frio (T < T_recristalização): promove encruamento (aumenta dureza/resistência), excelente "
                    "acabamento superficial e precisão dimensional, porém exige maiores forças e reduz ductilidade. "
                    "• Usinagem: velocidade de corte V_c (m/min) = π·D·n / 1000. Na Equação de Taylor (V·Tⁿ = C), o parâmetro "
                    "que MAIS reduz a vida T da ferramenta é o aumento da VELOCIDADE DE CORTE V!"
                ),
                "equacoes": [
                    {"nome": "Regra de Chvorinov (Solidificação) e Equação de Taylor (Usinagem)", "latex": r"t_s = B \left(\frac{V}{A}\right)^2 \quad ; \quad V \cdot T^n = C", "descricao": "Na usinagem, n ≈ 0,1–0,15 (aço rápido), 0,2–0,3 (metal duro), 0,5–0,7 (cerâmica)."},
                    {"nome": "Velocidade de Corte no Torneamento / Furação", "latex": r"V_c = \frac{\pi D n}{1000}\ \left[\mathrm{m/min}\right]", "descricao": "D = diâmetro da peça ou broca (mm); n = rotação (rpm)."}
                ]
            }
        ],
        "pegadinhas_banca": [
            "CEBRASPE: O forjamento a quente alinha as fibras de escoamento metálico seguindo o contorno da peça, conferindo resistência à fadiga e ao impacto SUPERIOR à de peças usinadas ou fundidas!",
            "CESGRANRIO: No fresamento concordante (down milling), o cavaco começa grosso e termina fino (melhor acabamento, mas exige máquina sem folga no fuso); no discordante (up milling), começa fino e termina grosso."
        ],
        "exemplos_resolvidos": [
            {
                "titulo": "Exemplo 1 — Rotação no Torneamento Cilíndrico",
                "enunciado": "Um eixo de diâmetro D = 100 mm deve ser torneado com velocidade de corte V_c = 157 m/min. Determine a rotação n do torno em rpm (use π = 3,14).",
                "passos": [
                    "1. Isolar n na fórmula V_c = π·D·n / 1000 → n = (1000 · V_c) / (π · D).",
                    "2. n = (1000 × 157) / (3,14 × 100) = 157.000 / 314 = 500 rpm."
                ],
                "equacao_chave": r"n = \frac{1000 \, V_c}{\pi D} = \frac{1000 \cdot 157}{3{,}14 \cdot 100} = 500\ \mathrm{rpm}",
                "resposta_final": "n = 500 rpm."
            }
        ]
    },

    "ciencia_dados_digital": {
        "disciplina_id": "ciencia_dados_digital",
        "titulo": "Ciência de Dados, Estatística, IA e Programação Orientada a Objetos",
        "bloco": "Bloco III",
        "visao_geral": (
            "Novidade consolidada nos editais Petrobras 2021/2022 e Transpetro 2023/2026! Cobre os 4 pilares de POO, "
            "estatística descritiva e regressão linear (muito cobrada pela Cesgranrio!), aprendizado supervisionado vs "
            "não supervisionado, métricas de classificação e sobreajuste (overfitting)."
        ),
        "secoes": [
            {
                "titulo": "16.1 Programação Orientada a Objetos (POO) e Estatística / ML",
                "conteudo": (
                    "• 4 Pilares da POO: (1) Abstração (modelar entidades essenciais), (2) Encapsulamento (ocultar estado interno "
                    "expondo interface controlada), (3) Herança (subclasse reutiliza e especializa atributos/métodos da superclasse) "
                    "e (4) Polimorfismo (objetos de classes distintas respondem de forma própria à mesma mensagem/método). "
                    "• Machine Learning: Supervisionado (possui rótulos y → Regressão para valor contínuo; Classificação para categorias) "
                    "vs Não Supervisionado (sem rótulos → Clusterização/K-Means, redução de dimensionalidade/PCA). "
                    "• Overfitting (sobreajuste): modelo decora ruído do treino (erro baixo no treino, erro ALTO no teste!). "
                    "Combate-se com validação cruzada, regularização (L1/L2), mais dados ou redução de complexidade."
                ),
                "equacoes": [
                    {"nome": "Regressão Linear Simples e Variância Amostral", "latex": r"\hat{y} = \beta_0 + \beta_1 x \quad ; \quad s^2 = \frac{1}{n - 1} \sum_{i=1}^{n} (x_i - \bar{x})^2", "descricao": "β1 é o incremento em y para cada unidade de aumento em x (caiu na Transpetro 2023!)."}
                ]
            }
        ],
        "pegadinhas_banca": [
            "CESGRANRIO (Transpetro 2023!): Em uma equação de regressão y = 2x - 22, o incremento unitário de y por unidade de x é o coeficiente angular (2), e NÃO o intercepto (-22)!",
            "CEBRASPE: Em datasets desbalanceados (ex: 1% de falhas de bomba), a ACURÁCIA isolada é enganosa — deve-se avaliar Precisão, Recall (Revocação) e F1-Score."
        ],
        "exemplos_resolvidos": [
            {
                "titulo": "Exemplo 1 — Interpretação de Regressão Linear (Estilo Transpetro 2023)",
                "enunciado": "Um modelo linear ajusta o consumo energético (kW) de uma estação de bombeamento pela vazão Q (m³/h): P = 0,45·Q + 18. Qual o acréscimo de potência ao elevar Q em 10 m³/h?",
                "passos": [
                    "1. O coeficiente angular β1 = 0,45 kW/(m³/h) representa a variação de P por unidade de Q.",
                    "2. Para ΔQ = +10 m³/h: ΔP = 0,45 × 10 = +4,5 kW (o intercepto 18 kW cancela na diferença!)."
                ],
                "equacao_chave": r"\Delta P = \beta_1 \, \Delta Q = 0{,}45 \cdot 10 = 4{,}5\ \mathrm{kW}",
                "resposta_final": "Acréscimo de 4,5 kW."
            }
        ]
    },

    "eletrotecnica": {
        "disciplina_id": "eletrotecnica",
        "titulo": "Eletrotécnica Aplicada: Motores Elétricos e Geradores",
        "bloco": "Bloco III",
        "visao_geral": (
            "Foco nos acionadores elétricos de bombas, compressores e ventiladores industriais: motores de indução "
            "trifásicos (MIT), velocidade síncrona, escorregamento s, potência trifásica, fator de potência e inversores de frequência."
        ),
        "secoes": [
            {
                "titulo": "17.1 Motor de Indução Trifásico (MIT), Escorregamento e Potência",
                "conteudo": (
                    "O motor de indução trifásico (gaiola de esquilo) é o mais usado na indústria pela robustez e baixo custo. "
                    "Seu estator cria um campo magnético girante na velocidade síncrona n_s (rpm); o rotor gira SEMPRE ligeiramente "
                    "abaixo de n_s para que haja variação de fluxo (Lei de Faraday) e corrente induzida → diferença chamada escorregamento s. "
                    "O inversor de frequência controla a rotação variando a frequência f (mantendo V/f constante para preservar o torque)."
                ),
                "equacoes": [
                    {"nome": "Velocidade Síncrona e Escorregamento (MIT)", "latex": r"n_s = \frac{120 f}{p} \quad ; \quad s = \frac{n_s - n}{n_s}", "descricao": "f = frequência da rede (60 Hz no Brasil); p = nº de polos (2, 4, 6, 8...)."},
                    {"nome": "Potência Ativa Trifásica e Potência no Eixo", "latex": r"P_{\mathrm{el}} = \sqrt{3} \, V_L I_L \cos\varphi \quad ; \quad P_{\mathrm{eixo}} = \eta \, P_{\mathrm{el}}", "descricao": "cos φ = fator de potência (corrigido com bancos de capacitores para evitar multas e perdas)."}
                ]
            }
        ],
        "pegadinhas_banca": [
            "CEBRASPE: Um motor de indução (assíncrono) NUNCA gira exatamente na velocidade síncrona n_s sob carga — se n = n_s, a velocidade relativa entre rotor e campo é zero, não há corrente induzida e o torque cai a zero!",
            "CESGRANRIO: No Brasil (60 Hz), um motor de 4 polos tem velocidade síncrona n_s = 120×60/4 = 1.800 rpm (e rotação nominal típica de ~1.740–1.760 rpm)."
        ],
        "exemplos_resolvidos": [
            {
                "titulo": "Exemplo 1 — Escorregamento de Motor de Indução Trifásico",
                "enunciado": "Um motor de indução trifásico de 4 polos opera em rede de 60 Hz com rotação nominal de 1.746 rpm. Calcule o escorregamento percentual.",
                "passos": [
                    "1. Velocidade síncrona: n_s = 120 × 60 / 4 = 1.800 rpm.",
                    "2. Escorregamento: s = (1800 - 1746) / 1800 = 54 / 1800 = 0,03 (3%)."
                ],
                "equacao_chave": r"s = \frac{1800 - 1746}{1800} = 0{,}03 = 3\%",
                "resposta_final": "Escorregamento s = 3%."
            }
        ]
    },

    "elementos_maquinas_normas": {
        "disciplina_id": "elementos_maquinas_normas",
        "titulo": "Elementos de Máquinas, Fadiga, END, Normas (NR-13/ASME/API) e Manutenção",
        "bloco": "Complementar Cesgranrio / Normas",
        "visao_geral": (
            "Bloco estratégico que concentra dezenas de questões nas provas da Cesgranrio (Petrobras e Transpetro) "
            "e itens interdisciplinares no Cebraspe: fadiga (curva S-N, Goodman/Soderberg/Gerber), rolamentos (vida L10), "
            "parafusos, selos mecânicos, Ensaios Não Destrutivos (LP, PM, US, RX), NR-13 (caldeiras, vasos de pressão e tubulações) "
            "e Engenharia de Manutenção/Confiabilidade (MTBF, MTTR, Disponibilidade, RCM e FMEA)."
        ),
        "secoes": [
            {
                "titulo": "C.1 Fadiga de Materiais e Vida Útil de Rolamentos",
                "conteudo": (
                    "A fadiga é responsável por ~80% das falhas mecânicas em serviço, ocorrendo sob tensões cíclicas ABAIXO do "
                    "limite de escoamento! Aços apresentam limite de resistência à fadiga (patamar horizontal S_e em ~10⁶ ciclos); "
                    "ligas de alumínio NÃO têm patamar bem definido. Para tensões alternadas (σ_a) com tensão média (σ_m > 0), "
                    "usam-se os critérios de Soderberg (mais conservador, usa S_y), Goodman Modificado (usa S_ut, mais usado) e Gerber (parabólico)."
                ),
                "equacoes": [
                    {"nome": "Critério de Goodman Modificado e Soderberg (Fadiga)", "latex": r"\frac{\sigma_a}{S_e} + \frac{\sigma_m}{S_{ut}} = \frac{1}{n} \quad (\mathrm{Goodman}) \quad ; \quad \frac{\sigma_a}{S_e} + \frac{\sigma_m}{S_y} = \frac{1}{n} \quad (\mathrm{Soderberg})", "descricao": "Ordem de conservadorismo: Soderberg (mais conservador) > Goodman > Gerber."},
                    {"nome": "Vida Nominal de Rolamentos (L10 em milhões de revoluções)", "latex": r"L_{10} = \left(\frac{C}{P}\right)^p", "descricao": "C = capacidade de carga dinâmica; P = carga equivalente; p = 3 (rolamentos de esferas) ou p = 10/3 (rolos)."}
                ]
            },
            {
                "titulo": "C.2 Ensaios Não Destrutivos (END) e NR-13 / Normas API-ASME",
                "conteudo": (
                    "• Líquido Penetrante (LP): detecta APENAS descontinuidades ABERTAS à superfície em materiais não porosos (ferromagnéticos ou não!). "
                    "• Partículas Magnéticas (PM): detecta descontinuidades superficiais e SUBSUPERFICIAIS (até ~3 mm), EXCLUSIVO para materiais FERROMAGNÉTICOS (não funciona em aço inox austenítico 304/316!). "
                    "• Ultrassom (US) e Radiografia (RX/Gamagrafia): ensaios VOLUMÉTRICOS (internos). US é excelente para trincas planares e medição de espessura; RX detecta porosidade/inclusões de escória com registro permanente em filme. "
                    "• NR-13: regula segurança em Caldeiras (Cat. A: P ≥ 1.960 kPa ou volume > 100 L e P > 588 kPa conforme revisão vigente; Cat. B: demais), Vasos de Pressão (classificados por Classe de Fluido A–D × Grupo de Potencial de Risco P·V → Categorias I a V), Tubulações e Tanques Metálicos de Armazenamento. "
                    "• Normas clássicas Petrobras: ASME VIII Div. 1/2 (Vasos de Pressão), ASME B31.3 (Tubulações de Processo), API 610 (Bombas Centrífugas), API 617 (Compressores Centrífugos), API 650 (Tanques Atmosféricos)."
                ),
                "equacoes": []
            },
            {
                "titulo": "C.3 Engenharia de Manutenção e Confiabilidade (MTBF, MTTR e Disponibilidade)",
                "conteudo": (
                    "• Manutenção Corretiva (após falha), Preventiva (baseada em tempo/ciclo fixo), Preditiva (baseada em condição "
                    "— análise de vibração, termografia, análise de óleo, ultrassom) e Detectiva (busca de falhas ocultas em sistemas de proteção/PSVs). "
                    "• Disponibilidade Inerente depende de MTBF (tempo médio entre falhas — confiabilidade) e MTTR (tempo médio para reparo — mantenabilidade)."
                ),
                "equacoes": [
                    {"nome": "Confiabilidade Exponencial e Disponibilidade Inerente", "latex": r"R(t) = e^{-\lambda t} = e^{-t / \mathrm{MTBF}} \quad ; \quad D_i = \frac{\mathrm{MTBF}}{\mathrm{MTBF} + \mathrm{MTTR}}", "descricao": "λ = 1/MTBF é a taxa de falhas constante (região plana da Curva da Banheira)."}
                ]
            }
        ],
        "pegadinhas_banca": [
            "CESGRANRIO & CEBRASPE: Partículas Magnéticas (PM) NÃO podem ser aplicadas em aço inoxidável AUSTENÍTICO (304/316) ou alumínio porque NÃO são ferromagnéticos — nesses casos usa-se Líquido Penetrante (LP)!",
            "CESGRANRIO: Em rolamentos de esferas (p = 3), REDUZIR a carga P pela metade MULTIPLICA a vida útil L10 por 2³ = 8 vezes!",
            "CEBRASPE: Segundo a NR-13, a constituição de SPIE (Serviço Próprio de Inspeção de Equipamentos) permite ampliar os prazos máximos entre inspeções de segurança periódicas de caldeiras e vasos de pressão."
        ],
        "exemplos_resolvidos": [
            {
                "titulo": "Exemplo 1 — Vida Útil de Rolamento de Esferas e Disponibilidade",
                "enunciado": "Um rolamento rígido de esferas tem capacidade dinâmica C = 40 kN e opera sob carga radial equivalente P = 10 kN a 1.000 rpm. Calcule a vida útil L10 em horas.",
                "passos": [
                    "1. Para rolamento de esferas, o expoente é p = 3.",
                    "2. L10 (milhões de ciclos) = (C / P)³ = (40 / 10)³ = 4³ = 64 milhões de revoluções.",
                    "3. Converter para horas: L10h = (64 × 10⁶) / (60 × 1000) = 64.000 / 60 ≈ 1.066,7 horas."
                ],
                "equacao_chave": r"L_{10h} = \frac{10^6}{60 \, n} \left(\frac{C}{P}\right)^3 = \frac{64 \times 10^6}{60000} \approx 1067\ \mathrm{h}",
                "resposta_final": "L10h ≈ 1.067 horas."
            }
        ]
    }
}

for did, payload in TEORIA_PARTE_2.items():
    out = os.path.join(TEORIA_DIR, f"{did}.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
print(f"Gerados {len(TEORIA_PARTE_2)} módulos teóricos (Parte 2) em {TEORIA_DIR}")
