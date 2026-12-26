![Customer files enter a gate, a dial shows the risk and a lock keeps the result](docs/img/hero.svg)

# Serverless scoring API

A credit-risk model served from AWS Lambda, with no model server and no pickle.

> **Mentoring case study.** Inspired by hiring challenges I have taken and by processes I have run, in the banking sector. Rewritten from scratch with synthetic data and not affiliated with any company. I have 12+ years in data, including research, and have led and hired data teams.

## In one minute

A small model needs an API that is cheap when idle, safe to retry and easy to audit. The usual answer is a container with scikit-learn and a pickle file. This one exports the model to **JSON and scores it with the standard library**, so the function is a small zip and the model can be read in a code review.

### The service on one page

![One small function does the whole job](docs/img/containers.svg)

## Decisions

| ADR | Decision | Why |
|---|---|---|
| [0001](docs/adr/0001-model-as-json.md) | Ship the model as JSON | No pickle to trust and no heavy runtime |
| [0002](docs/adr/0002-named-features.md) | Features have names and limits | A list in the wrong order would score with no error |
| [0003](docs/adr/0003-idempotent-writes.md) | A retry returns the first score | Networks fail after the work is done |
| [0004](docs/adr/0004-little-personal-data.md) | Store the score, not the person | Data that is not kept cannot leak |

### What happens when a client retries

![A retry returns the first score, not a second one](docs/img/retry.svg)

## Results

Synthetic data, 20,000 customers, 25% held out:

| Measure | Value |
|---|---|
| AUC | 0.722 |
| Brier score | 0.121 |
| Share of late payers | 16.0% |

The data is simulated, so these numbers show that the pipeline works, not that the model is good.

## Run it

```sh
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest
python training/train.py      # trains and writes model.json
cd infra && terraform init && terraform plan
```

## Limits

- The Terraform code was parsed but never applied. Read the plan before using it.
- No fairness study. A real credit model needs one, plus reason codes and human review.

## Study it

| Document | For |
|---|---|
| [Architecture](docs/architecture.md) | Views by reader, C4 levels and quality attributes |
| [Decisions](docs/adr) | Context, decision, options refused and consequences |
| [Mentoring guide](docs/mentoring.md) | Questions for engineers and architects |
| [Sources](docs/references.md) | Papers, theses, books and standards behind the choices |

## Licence and credits

[MIT](LICENSE). Written by Sophie Pyxis. Work goes straight to `main` in small commits, and CI checks each one.
