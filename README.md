# ⚙️ Plataforma de Estudos — Petrobras & Transpetro (Engenheiro de Equipamentos Júnior – Mecânica)

Plataforma web colaborativa e multiusuário construída em **Python + Streamlit + SQLite + Plotly + PyMuPDF + fpdf2 + yt-dlp** para preparação de alto desempenho voltada ao cargo de **Profissional Petrobras de Nível Superior Júnior — Ênfase 14: Engenharia de Equipamentos – Mecânica** (e provas equivalentes da **Transpetro**).

---

## ✨ Principais Funcionalidades

- **👤 Suporte a Múltiplos Usuários (Perfis Individuais):**
  - Seletor e cadastro rápido de perfis na barra lateral (com PIN numérico opcional).
  - Progresso no edital, revisões espaçadas, histórico de respostas, simulados, **Caderno de Erros** e anotações pessoais são 100% separados por usuário, enquanto o edital, as questões oficiais e as videoaulas são compartilhados.
- **📊 Dashboard Executivo & Radar Técnico:**
  - KPIs de progresso global, teoria concluída, revisões pendentes hoje, erros no Caderno de Erros e taxa de acerto.
  - Gráfico de barras por disciplina/bloco, **Radar Técnico dos 8 pilares da Engenharia Mecânica** e Central de Revisões Espaçadas (**24h / 7d / 30d**).
- **📋 Edital Verticalizado Oficial (`edital_petrobras_mecanica.json`):**
  - Estruturado a partir do **Edital nº 1 – PETROBRAS/PSP RH 2021.1 (Ênfase 14)** (Blocos I, II e III + Básicos) + bloco complementar de cobranças Cesgranrio/Transpetro (**97 subtópicos** em **20 disciplinas**).
- **🎓 Sala de Aula por Tópico & Apostila PDF (`fpdf2`):**
  - Resumos técnicos rigorosos de Engenharia Mecânica com **equações LaTeX**, pegadinhas clássicas Cebraspe vs Cesgranrio e exemplos numéricos resolvidos.
  - **60 videoaulas gratuitas do YouTube** (3 por disciplina) curadas via `yt-dlp` com player embutido.
  - Botão **Gerar Apostila PDF**: compila capa personalizada com o perfil ativo, checklist, teoria, fórmulas LaTeX em 220 DPI, exemplos resolvidos, links das videoaulas e anotações pessoais.
- **🎯 Banco de Questões Oficiais, Caderno de Erros & Simulados:**
  - **463 questões reais de Nível Superior** extraídas de 7 provas públicas (Petrobras 2022 Cebraspe; Transpetro 2026/2023/2018 Cesgranrio; Petrobras 2018/2012 Cesgranrio), **100% com gabarito definitivo** e **59 figuras/diagramas recortados em PNG**.
  - **Caderno de Erros Automático:** toda questão errada vai automaticamente para a fila individual de erros, permitindo classificar o motivo (*Falta de Teoria, Cálculo/Unidade, Norma Técnica, Interpretação, Pegadinha da Banca*), registrar lições aprendidas e refazer até acertar.
  - **Simulados Cronometrados:** correção oficial com fator **Cebraspe (`Acertos − Erros`)** ou **Cesgranrio (`%`)**, além de **Explicação Passo a Passo Híbrida** (offline guiada + suporte opcional à `GEMINI_API_KEY`).
- **📐 Guia Rápido de Normas & Fórmulas:**
  - Resumo objetivo das normas campeãs de prova (**NR-13, ASME VIII Div. 1 & 2, API 650, API 610 e AWS D1.1**), formulário geral pesquisável em LaTeX e tabela de conversões SI / Oil & Gas.

---

## 🧭 Como usar em 3 passos (Fluxo Recomendado)

O painel inicia zerado por design para cada perfil. Para começar do jeito mais eficiente no Dia 1:

1. **Crie seu perfil (e configure IA se quiser):** na barra lateral, selecione ou crie seu perfil com PIN opcional. O **modo técnico offline funciona normalmente sem nenhuma chave**; se desejar explicações algébricas geradas por IA, cole sua própria `GEMINI_API_KEY` gratuita do Google AI Studio — ela permanece **somente na sessão atual do navegador** (nunca é gravada no SQLite nem compartilhada com outros usuários).
2. **Faça 10–15 questões de diagnóstico ou abra 1 módulo base:** inicie por uma disciplina âncora do Bloco I (**Termodinâmica, Resistência dos Materiais ou Mecânica dos Fluidos**) no **Banco de Questões** ou na **Sala de Aula** (onde também é possível compilar sua Apostila PDF).
3. **Feche o ciclo com Caderno de Erros e Revisões Espaçadas:** classifique cada erro no **Caderno de Erros** (*Falta de Teoria, Cálculo/Unidade, Norma Técnica, Interpretação*), refaça até acertar e marque os subtópicos concluídos no **Edital Verticalizado** para acionar automaticamente o ciclo **24h / 7d / 30d**.

> **⚖️ Regra prática de alto rendimento:** distribua sua carga horária em aproximadamente **30–40% para teoria e fórmulas** e **60–70% para resolução de questões oficiais + revisão ativa do Caderno de Erros**.

---

## 💻 Como Clonar, Instalar e Rodar Localmente

O repositório já inclui o banco inicial (`data/banco_estudos.db`), o edital (`edital_petrobras_mecanica.json`), os 20 módulos teóricos (`data/teoria/`) e as imagens das questões (`data/questoes_imgs/`), pronto para uso imediato após o clone.

### 1. Clonar o repositório
```bash
git clone https://github.com/SEU-USUARIO/SEU-REPOSITORIO.git
cd SEU-REPOSITORIO
```

### 2. Criar ambiente virtual e instalar dependências

**Windows (PowerShell):**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

**Linux / macOS:**
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 3. Executar a plataforma
```bash
streamlit run app/Home.py
```
*(No Windows, você também pode executar diretamente `.\iniciar_plataforma.ps1`.)*

Acesse no navegador: **http://localhost:8501**

> **Opcional — Explicação por IA com sua própria `GEMINI_API_KEY` (isolada por sessão):**
> Sem nenhuma chave configurada, a plataforma já oferece explicação técnica guiada 100% offline. Se você (ou cada amigo) quiser gerar resoluções algébricas sob demanda usando sua própria cota gratuita do Gemini:
> 1. Acesse o **Google AI Studio** ([aistudio.google.com](https://aistudio.google.com)) com sua conta Google e clique em **Get API key** / **Criar chave de API**.
> 2. Copie a chave gerada e cole no campo **"Sua GEMINI_API_KEY (opcional)"** na barra lateral da plataforma.
> 3. Clique no botão de explicação por IA nas questões — a chave fica armazenada **apenas na memória da sua sessão atual do navegador** (nunca é gravada no SQLite, em logs ou no Git) e não consome a cota de outros usuários.
>
> **Ordem de prioridade aplicada automaticamente:** (1) chave informada na sessão atual → (2) variável de ambiente local `.env` / `GEMINI_API_KEY` ou `st.secrets` (apenas se o campo da sessão estiver vazio) → (3) modo técnico offline.

---

## ☁️ Como Publicar no GitHub e Conectar no Streamlit Community Cloud (Acesso Remoto Gratuito)

Para que seus amigos acessem a plataforma pelo navegador sem instalar nada:

1. **Crie um repositório no GitHub** (público ou privado — ex.: `plataforma-petrobras-mecanica`) **sem** inicializar README ou `.gitignore` (já existem localmente).
2. **Conecte o repositório local e faça o push inicial:**
   ```bash
   git remote add origin https://github.com/SEU-USUARIO/plataforma-petrobras-mecanica.git
   git branch -M main
   git push -u origin main
   ```
3. **Publique gratuitamente no Streamlit Community Cloud:**
   - Acesse [share.streamlit.io](https://share.streamlit.io/) e entre com sua conta do GitHub.
   - Clique em **Create app** → **Yup, I have an app**.
   - Selecione o repositório `plataforma-petrobras-mecanica`, branch `main` e **Main file path**: `app/Home.py`.
   - *(Opcional)* Em **Advanced settings → Secrets**, adicione:
     ```toml
     GEMINI_API_KEY = "sua-chave-opcional-aqui"
     ```
   - Clique em **Deploy!** Em poucos minutos você terá um link `https://seu-app.streamlit.app` para compartilhar com seus amigos.

> **Nota sobre persistência no Streamlit Community Cloud:** O plano gratuito do Streamlit Cloud usa sistema de arquivos local efêmero (se o app hibernar ou for reimplantado, alterações gravadas no `data/banco_estudos.db` dentro do container podem voltar ao estado do repositório). Para uso intenso em grupo com persistência permanente na nuvem, recomenda-se futuramente hospedar em um VPS/Render/Railway com volume persistente ou migrar `app/db.py` para um banco gratuito remoto (ex.: **Turso/libSQL** ou **Supabase Postgres**).

---

## 🤝 Regras de Colaboração via Git (Para o Grupo de Estudos)

Para evoluir a plataforma com seus amigos (novos resumos, novas provas/questões, melhorias visuais) sem sobrescrever o trabalho uns dos outros:

1. **Nunca faça commit direto na `main`.** Sempre crie uma branch a partir da `main` atualizada:
   ```bash
   git checkout main
   git pull origin main
   git checkout -b feat/resumo-asme-b31-3
   ```
   - Use prefixos claros: `feat/` (novo recurso/conteúdo), `fix/` (correção de bug), `docs/` (resumos/documentação).
2. **Não versione seu progresso pessoal no banco:** se você usou o app localmente antes de commitar código, evite incluir `data/banco_estudos.db` no commit (`git checkout -- data/banco_estudos.db`), a menos que esteja propositalmente importando novas provas oficiais compartilhadas.
3. **Rode os testes antes de abrir o Pull Request:**
   ```bash
   python scripts/test_plataforma.py
   ```
4. **Abra um Pull Request (PR) no GitHub** descrevendo o que foi adicionado/corrigido e peça revisão de outro membro do grupo antes de clicar em **Merge**.

---

## 🗂️ Estrutura do Projeto

```text
├── edital_petrobras_mecanica.json     # Edital verticalizado + links das 60 videoaulas
├── requirements.txt                   # Dependências Python (Local & Streamlit Cloud)
├── iniciar_plataforma.ps1             # Atalho de inicialização (Windows)
├── .streamlit/config.toml             # Tema visual e configurações do servidor
├── app/
│   ├── Home.py                        # Dashboard Executivo, Radar Técnico & Revisões
│   ├── db.py                          # Camada SQLite multiusuário + Caderno de Erros
│   ├── pages/
│   │   ├── 1_Edital_Verticalizado.py  # Checklist interativo (Teoria / 24h / 7d / 30d)
│   │   ├── 2_Sala_de_Aula.py          # Teoria LaTeX, Exemplos, YouTube & Apostila PDF
│   │   ├── 3_Banco_de_Questoes.py     # Questões, Caderno de Erros & Simulados
│   │   └── 4_Guia_Normas_e_Formulas.py# NR-13, ASME VIII, API 650/610, AWS D1.1 & Fórmulas
│   └── utils/
│       ├── ui_theme.py                # CSS, Sidebar Multiusuário e KPIs
│       ├── pdf_generator.py           # Compilador de Apostilas PDF (fpdf2 + mathtext)
│       └── explainer.py               # Explicação Passo a Passo Híbrida (Offline + Gemini)
├── data/
│   ├── banco_estudos.db               # SQLite pré-populado (463 questões, 7 provas, 60 vídeos)
│   ├── teoria/                        # 20 módulos teóricos em JSON com equações LaTeX
│   ├── questoes_imgs/                 # 59 figuras/diagramas recortados dos PDFs oficiais
│   └── editais/                       # Editais oficiais (Petrobras 2021, Transpetro 2023/2026)
├── provas_anteriores/                 # PDFs oficiais de provas e gabaritos (Cebraspe/Cesgranrio)
└── scripts/                           # Pipeline ETL (download, PyMuPDF, yt-dlp, testes)
```
