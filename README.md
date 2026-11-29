# DeciAI — AHP Decision Support System with a Local LLM

[![CI](https://github.com/habibmustapha/DeciAI/actions/workflows/ci.yml/badge.svg)](https://github.com/habibmustapha/DeciAI/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![Tests](https://img.shields.io/badge/tests-31%20passing-brightgreen)

A desktop application that helps you make complex decisions using the **Analytic Hierarchy Process (AHP)**, with a local LLM (Mistral via Ollama) that suggests criteria and explains the results in plain language.

🌐 Landing page: [DeciAi-website](https://github.com/habibmustapha/DeciAi-website) · ⬇️ [Download for Windows](https://github.com/habibmustapha/DeciAI/releases/latest)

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

## Download

Get `DeciAI.exe` from the [latest release](https://github.com/habibmustapha/DeciAI/releases/latest). It's built automatically by GitHub Actions from the tagged source.

## Run From Source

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

## Tests

```bash
pip install pytest
pytest -v
```

31 unit tests cover the AHP math and the LLM integration:

- **Priority vectors:** recovers the exact weights from a perfectly consistent matrix
- **Consistency:** CR = 0 for consistent judgements, CR > 0.10 for circular preferences (A > B > C > A), Saaty's Random Index table
- **End to end:** a full job-choice decision ranks the expected alternative
- **LLM safety:** model replies are parsed with `ast.literal_eval` and never executed. A test checks that an injected payload doesn't run
- **Offline behaviour:** clear errors when Ollama isn't running (network calls are mocked)

CI runs the tests and a linter on every push, and imports every GUI module on Windows.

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
├── utils/
│   └── helpers.py          # CSV / PDF export
└── tests/                  # pytest suite
```

## How AHP Works Here

1. **Pairwise comparison:** rate each pair of criteria (and alternatives) on Saaty's 1–9 scale.
2. **Normalization:** divide each value by its column sum.
3. **Priority vector:** average each row of the normalized matrix.
4. **Consistency:** λmax → CI = (λmax − n) / (n − 1) → CR = CI / RI. A CR ≤ 0.10 is acceptable.
5. **Final score:** weighted sum of alternative priorities × criterion weights.

## Author

**Habib Mustapha** — [GitHub](https://github.com/habibmustapha)
