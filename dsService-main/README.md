# dsService — Offline Financial SMS Extraction Service

Python 3.11 / Flask NLP microservice running a two-tier offline extraction pipeline (**Modular Regex** fast path + **local `spaCy` NER** fallback with PII masking and OTP rejection) and publishing parsed expense events keyed by `user_id` to Kafka topic `expense_service`.

## Local Setup & Tests

```bash
cd dsService-main
python -m venv dsenv
# Windows Git Bash: source dsenv/Scripts/activate | Linux/macOS: source dsenv/bin/activate
pip install -r requirements.txt
python -m spacy download en_core_web_sm
```

Run parser unit regression tests (`8` tests):

```bash
python -m unittest eval/test_parser_regression.py -v
```

Run the public multi-corpus evaluation suite (`TARizvi`, `FinEE`, `gandharvbakshi`, `UCI Spam`):

```bash
python eval/evaluate_public.py
```

Run the Flask service locally on port `8010`:

```bash
python src/app/main.py
```
