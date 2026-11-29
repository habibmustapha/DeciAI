# DeciAI — AHP Decision Support System with a Local LLM

A desktop application that helps you make complex decisions using the **Analytic Hierarchy Process (AHP)**, with a local LLM (Mistral via Ollama) that suggests criteria and explains the results in plain language.

🌐 Landing page: [DeciAi-website](https://github.com/habibmustapha/DeciAi-website)

## Features

| Feature | Description |
|---|---|
| 🎯 Goal & alternatives | Define the decision and the options to compare |
| 📋 Criteria | Enter manually or generate them with Mistral |
| ⚖️ Pairwise matrices | Saaty 1–9 scale with automatic reciprocals |
| 📊 AHP engine | Column normalization and priority vectors |
| 🔍 Consistency check | CI / CR with Saaty's Random Index table |
| 🤖 AI explanation | Streaming, token-by-token explanation of the results |
| 💾 Export | CSV matrices and optional PDF report |

## Tech Stack

- **Language:** Python 3
- **GUI:** CustomTkinter
- **Math:** NumPy
- **LLM:** Mistral running locally through [Ollama](https://ollama.com) (no API key, data stays on your machine)
- **Reports:** ReportLab
- **Architecture:** MVVM (Model – View – ViewModel)

## Getting Started

```bash
git clone https://github.com/habibmustapha/DeciAI.git
cd DeciAI
pip install -r requirements.txt
```

Set up the local model (optional — the AHP part works without it):

```bash
# install Ollama from https://ollama.com, then:
ollama pull mistral
ollama serve
```

Run the app:

```bash
python main.py
```

## Architecture

```text
DeciAI/
├── main.py                 # Entry point
├── view/                   # CustomTkinter screens
│   ├── main_window.py      # App shell & navigation
│   ├── goal_view.py        # Step 1: goal & alternatives
│   ├── criteria_view.py    # Step 2: criteria (manual / AI)
│   ├── matrix_view.py      # Step 3: pairwise comparisons
│   └── result_view.py      # Step 4: results & AI explanation
├── viewmodel/
│   └── ahp_viewmodel.py    # State and orchestration
├── model/
│   ├── ahp_model.py        # Decision data model
│   └── matrix_model.py     # Matrix helpers
├── services/
│   ├── ahp_engine.py       # AHP calculations
│   ├── consistency.py      # CI / CR
│   ├── llm_service.py      # Ollama client (streaming)
│   └── pdf_parser.py
└── utils/
    └── helpers.py          # CSV / PDF export
```

## How AHP Works Here

1. **Pairwise comparison:** rate each pair of criteria (and alternatives) on Saaty's 1–9 scale.
2. **Normalization:** divide each value by its column sum.
3. **Priority vector:** average each row of the normalized matrix.
4. **Consistency:** λmax → CI = (λmax − n) / (n − 1) → CR = CI / RI. A CR ≤ 0.10 is acceptable.
5. **Final score:** weighted sum of alternative priorities × criterion weights.

## Author

**Habib Mustapha** — [GitHub](https://github.com/habibmustapha)
