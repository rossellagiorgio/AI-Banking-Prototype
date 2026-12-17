# AI Banking Document Prototype

A prototype that reads a payslip and a bank statement (digital PDFs), extracts structured data with an LLM (Gemini, constrained JSON output validated with Pydantic), runs deterministic checks across the two documents and produces a report for a human operator. The system flags discrepancies; it does not take
any credit decision.

> All documents in this project are **synthetic**. No real personal or banking data is used.
IBANs have no valid check digits; tax amounts are simplified and do not reproduce Austrian payroll law.

## How it works

```
PDF ──► text (PyMuPDF) ──► LLM extraction (Gemini + Pydantic schema)
    ──► deterministic checks (Python rules) ──► report for the operator
```

1. **Reading**: text is extracted from each PDF page with PyMuPDF.
2. **Extraction**: Gemini returns JSON that must match a Pydantic schema
   (`PayslipData`, `StatementData`). Missing values are returned as null,
   never calculated or inferred.
3. **Checks**: 9 deterministic rules compare the two documents (required fields,
   payslip arithmetic, balances, period, name, IBAN, salary credit, payer, net pay).
4. **Report**: an overall status, the discrepancies with their evidence, and
   info notes (e.g. a legitimate 13th/14th salary).


## Repository structure

```
├── AI-banking-project.ipynb   # main notebook: extraction, checks, reports, evaluation
├── generate_dataset.py        # generator of the synthetic dataset
├── data/
│   ├── dataset_dev/           # development set (seed 42)
│   ├── dataset_test/          # test set (seed 23), used once for the final evaluation
│   └── external/              # Bankstatemently benchmark (download separately)
└── results/                   # cached LLM extractions (JSON), one folder per model
```

## Setup

```bash
conda create -n banking python=3.12
conda activate banking
pip install pymupdf pandas google-genai python-dotenv pydantic reportlab
```

Create a `.env` file in the project folder with your Gemini API key (free tier available on Google AI Studio):

```
GEMINI_API_KEY=your_key_here
```

The `.env` stays on the computer: it is excluded by `.gitignore` and must not be shared.

## Usage

1. Generate the datasets (already included in `data/`):
   ```bash
   python generate_dataset.py --n 40 --seed 42 --out data/dataset_dev
   python generate_dataset.py --n 40 --seed 23 --out data/dataset_test
   ```
   Same seed → same dataset, so results are reproducible. Run `--help` to see all options.
2. Open `AI-banking-project.ipynb` in VS Code or Jupyter with the `banking` kernel
   and run all cells. Extractions are cached in `results/`, so re-running the
   notebook does not call the API again.

## Synthetic dataset

Fictional Austrian payslips and bank statements in English, one pair per person. Two number/date formats (`1,850.00 EUR` / `1.850,00 €`) and four statement layouts, two of them with separate Debit/Credit columns.

```
data/dataset_dev/
  labels.csv              one row per case: anomaly type, edge case, styles, layout
  cases/case_001/
    payslip.pdf
    bank_statement.pdf
    ground_truth.json     true values of both documents + injected anomaly
```

The ground truth and labels are used only for evaluation, never by the system itself.

## Results

| Metric | Dev (40) | Test (40) |
|---|---|---|
| Field accuracy | 100% | 100% |
| Anomaly detection: precision / recall | 100% / 100% | 100% / 100% |
| Correct anomaly type | 14 of 14 | 11 of 11 |
| False alarms on 13th/14th months | 0 of 3 | 0 of 3 |

On 5 statements of the external **Bankstatemently Open Benchmark**, 3 are extracted correctly; the other two show limits on credit cards and multi-currency statements.

## Limitations

Synthetic documents from one generator, small samples, a schema designed for one current account, and the rate limits of the Gemini free tier. Details are in the notebook.

Bankstatemently Open Benchmark: MIT licence, [GitHub](https://github.com/bankstatemently/bank-statement-parsing-benchmark).