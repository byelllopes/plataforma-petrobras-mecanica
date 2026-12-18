# Relatório de Auditoria do Banco de Questões (pos_saneamento)

- **Total de questões auditadas:** 465
- **Questões 100% válidas:** 453 (97.4%)
- **Questões sinalizadas (`revisao_pendente = 1`):** 12

## Comparativo Antes vs. Depois do Saneamento

| Métrica | Antes | Depois |
| :--- | :---: | :---: |
| Total de Questões | 463 | 465 |
| Questões Válidas (OK) | 433 | 453 |
| Com Problemas / Revisão Pendente | 30 | 12 |

## Resumo por Tipo de Problema

| Tipo de Problema | Ocorrências |
| :--- | :---: |
| `figura_citada_sem_imagem` | 6 |
| `alternativa_E_engoliu_A,B,C,D` | 3 |
| `alternativas_incompletas` | 3 |
| `alternativa_A_engoliu_B` | 2 |
| `alternativa_C_engoliu_D` | 2 |
| `alternativa_E_muito_longa` | 1 |
| `alternativa_B_engoliu_C` | 1 |

## Resumo por Prova

| Prova | Total | OK | Revisão Pendente |
| :--- | :---: | :---: | :---: |
| `transpetro_2026_cesgranrio` | 69 | 65 | 4 |
| `transpetro_2023_cesgranrio` | 70 | 70 | 0 |
| `petrobras_2022_cebraspe_basicos` | 50 | 50 | 0 |
| `petrobras_2022_cebraspe_especifica` | 69 | 67 | 2 |
| `petrobras_2018_cesgranrio` | 70 | 69 | 1 |
| `transpetro_2018_cesgranrio` | 68 | 66 | 2 |
| `petrobras_2012_cesgranrio` | 69 | 66 | 3 |

## Lista de Questões Sinalizadas (`revisao_pendente = 1`)

| Prova | Q# | Disciplina | Problemas Detectados |
| :--- | :---: | :--- | :--- |
| `transpetro_2026_cesgranrio` | 6 | Língua Portuguesa | alternativa_E_engoliu_A,B,C,D |
| `transpetro_2026_cesgranrio` | 33 | Termodinâmica | figura_citada_sem_imagem |
| `transpetro_2026_cesgranrio` | 41 | Motores de Combustão Interna | figura_citada_sem_imagem |
| `transpetro_2026_cesgranrio` | 43 | Resistência dos Materiais | figura_citada_sem_imagem |
| `petrobras_2022_cebraspe_especifica` | 61 | Mecânica dos Fluidos | figura_citada_sem_imagem |
| `petrobras_2022_cebraspe_especifica` | 85 | Ciclos de Geração de Potência e Refrigeração | figura_citada_sem_imagem |
| `petrobras_2018_cesgranrio` | 21 | Elementos de Máquinas, END e Normas (Complementar Cesgranrio/Transpetro) | figura_citada_sem_imagem |
| `transpetro_2018_cesgranrio` | 16 | Língua Inglesa | alternativa_E_engoliu_A,B,C,D, alternativa_E_muito_longa (584 chars) |
| `transpetro_2018_cesgranrio` | 68 | Soldagem e Oxicorte | alternativa_E_engoliu_A,B,C,D |
| `petrobras_2012_cesgranrio` | 38 | Resistência dos Materiais | alternativas_incompletas (faltam: C), alternativa_B_engoliu_C |
| `petrobras_2012_cesgranrio` | 45 | Elementos de Máquinas, END e Normas (Complementar Cesgranrio/Transpetro) | alternativas_incompletas (faltam: B,D,E), alternativa_A_engoliu_B, alternativa_C_engoliu_D |
| `petrobras_2012_cesgranrio` | 47 | Elementos de Máquinas, END e Normas (Complementar Cesgranrio/Transpetro) | alternativas_incompletas (faltam: B,D,E), alternativa_A_engoliu_B, alternativa_C_engoliu_D |