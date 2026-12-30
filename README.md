**English** | [Português](README.pt-BR.md)

![Three identical letters fly into a glowing dial and a single seal comes out](docs/img/hero.svg)

# A credit score that is safe to ask twice

A small credit-risk API. It answers a retry with the first score, keeps little personal data, and runs on your computer with one command.

<!-- portfolio:top -->
[![Interactive page](https://raw.githubusercontent.com/sophie-pyxis/sophie-pyxis/main/assets/house/interactive-page.svg)](https://sophie-pyxis.github.io/case-ml-scoring-api/)
[![Em português](https://raw.githubusercontent.com/sophie-pyxis/sophie-pyxis/main/assets/house/em-portugues.svg)](https://sophie-pyxis.github.io/case-ml-scoring-api/pt/)
[![Tests](https://img.shields.io/github/actions/workflow/status/sophie-pyxis/case-ml-scoring-api/ci.yml?branch=main&style=for-the-badge&label=tests&labelColor=0b0a09)](https://github.com/sophie-pyxis/case-ml-scoring-api/actions/workflows/ci.yml)
[![MIT licence](https://raw.githubusercontent.com/sophie-pyxis/sophie-pyxis/main/assets/house/mit-licence.svg)](LICENSE)

<img src="https://raw.githubusercontent.com/sophie-pyxis/sophie-pyxis/main/assets/house/divider.svg" width="100%" alt="">
<!-- /portfolio:top -->

> **Mentoring case study.** Inspired by hiring challenges I have taken and by processes I have run, in the banking sector. Rewritten from scratch with synthetic data and not affiliated with any company. I have 12+ years in data, including research, and have led and hired data teams.

> **Why this repository was rebuilt.** It replaces an earlier version of mine. In 2026 I rebuilt the architecture, code, tests and documentation with the standards I learned in practice and now teach as a mentor. The result is a case to study, present and discuss.

**[Open the interactive page](https://sophie-pyxis.github.io/case-ml-scoring-api/)**, in English and in Portuguese: every figure, a simulator, and the code explained line by line.

## In one minute

A client asks for a score and the network fails. Did the API do the work or not? The client cannot know, so it asks again. A careless API now makes a second decision about the same person.

This one does not. The client sends a key with each decision, and the same key always leads to the same score. The rest of the repository is about the difficult cases behind that sentence: two clients with the same key, a retry after 90 days, a retry after an erase, 32 requests with one key, and a thief who steals the store.

## Run it

You need Python 3.12 or newer. The first run downloads the locked packages from PyPI; after that no network is needed. There is no account, no card and no secret.

```sh
make up       # starts the API and prints the address of the console
make test     # all tests
make demo     # measures every number on this page
make clean    # removes everything that was created
```

Without `make`, for example on Windows, the same tasks are `python tasks.py up`, `test`, `demo` and `clean`.

The first run creates two client keys in `var/`, outside Git. To call the API from another terminal, make one key for one decision:

```sh
KEY=$(uuidgen)
```

```sh
curl http://127.0.0.1:8000/scores -H "x-api-key: $(cat var/shop.key)" -H "idempotency-key: $KEY" -d '{"features": {"income_monthly": 5000, "debt_ratio": 0.3, "months_as_customer": 24, "late_payments_12m": 1}}'
```

Send the second command twice. The answer has the same body, and the log of the server shows two requests for one score. With `curl -i` you also see the header `idempotency-replayed: true`.

## How it works

![The same rules serve FastAPI with SQLite and Lambda with DynamoDB](docs/img/parts.svg)

![The answer to the first request is lost and the retry gets the same score](docs/img/retry.svg)

## Results

Measured by `make demo`, which writes [docs/results.json](docs/results.json). A test compares this table with that file.

| Measure | Value |
|---|---|
| Scores created by 32 requests with one key | 1 |
| Incomes that fit one stored score, version 1 | 1 |
| Incomes that fit one stored score, now | 1732 |
| AUC as served, with 2 decimals | 0.7215 |
| AUC of the exact score | 0.7221 |
| AUC of the true probabilities, the ceiling of this data | 0.7222 |
| Brier score as served | 0.1213 |
| Brier score of always answering the average | 0.1343 |

AUC says how well the score puts customers in order: 0.5 is a coin, 1 is perfect. The Brier score is the average squared error of the probability, so lower is better.

![With six decimals one income fits the score, with two decimals 1,732 fit](docs/img/leak.svg)

## What was wrong in version 1

![Nine faults of version 1 and the behaviour now](docs/img/defects.svg)

## Decisions

| ADR | Decision | Why |
|---|---|---|
| [0001](docs/adr/0001-model-as-json.md) | Ship the model as JSON | It cannot run code and a person can review it |
| [0002](docs/adr/0002-named-features.md) | Inputs have names and limits | A list in the wrong order would score with no error |
| [0003](docs/adr/0003-idempotent-writes.md) | A retry returns the first score | Networks fail after the work is done |
| [0004](docs/adr/0004-little-personal-data.md) | Store the score, not the person | Data that is not kept cannot leak |
| [0005](docs/adr/0005-rules-apart-from-adapters.md) | Keep the rules apart from the adapters | The laptop and the cloud run the same code |
| [0006](docs/adr/0006-keys-belong-to-a-client.md) | A key belongs to one client, and an erase leaves a mark | Repairs three gaps of 0003 |
| [0007](docs/adr/0007-round-and-sign.md) | Round the score and sign the inputs | Both gave the income away |
| [0008](docs/adr/0008-reasons-with-every-score.md) | Answer with reasons | A person must be able to contest a refusal |

## Limits

- The customers are invented. The numbers show that the pipeline works, not that the model is good.
- There is no fairness study. A real credit model needs one, and a person who can review a refusal.
- DynamoDB and KMS were tested with the [moto](https://docs.getmoto.org) emulator. It does not check permissions, limits, speed or cost.
- The OpenTofu code in `infra/` was validated and never applied to a real account.
- Two decimals make the attack weaker, not impossible. Many different questions about one person still add up.
- In the cloud version an erased score stays in the backup for up to seven days.

## Read the code in this order

1. [service.py](src/scoring_api/service.py): the rules, without web or database.
2. [model.py](src/scoring_api/model.py): checks, scores and explains.
3. [store_sqlite.py](src/scoring_api/store_sqlite.py): how a database decides a race between two requests.
4. [http_rules.py](src/scoring_api/http_rules.py): from errors to status codes.
5. [test_service.py](tests/test_service.py): the difficult cases, each with its reason.

Every line of code has an explanation, in English in the file and in both languages on the page. `make lint` fails when one is missing.

## Study it

| Document | For |
|---|---|
| [Architecture](docs/architecture.md) | Views by reader, quality attributes with evidence, and the path to a real cloud |
| [Decisions](docs/adr) | Context, options refused, and the sign that it is time to change |
| [Mentoring guide](docs/mentoring.md) | Questions for senior engineers, principal engineers and principal architects, and the same ideas in other repositories |
| [Sources](docs/references.md) | Papers, a thesis, standards and official documentation |

<!-- portfolio:bottom -->
<img src="https://raw.githubusercontent.com/sophie-pyxis/sophie-pyxis/main/assets/house/divider.svg" width="100%" alt="">

## More from this portfolio

<table><tr>
<td width="33%" valign="top"><a href="https://github.com/sophie-pyxis/case-promotion-experiment"><img src="https://raw.githubusercontent.com/sophie-pyxis/case-promotion-experiment/main/docs/img/hero.svg" width="100%" alt="Two market stalls at dusk; the busy one loses coins through a hole while a curtain hides the scales"></a><br><b><a href="https://github.com/sophie-pyxis/case-promotion-experiment">Which discount pays?</a></b></td>
<td width="33%" valign="top"><a href="https://github.com/sophie-pyxis/case-review-rating-nlp"><img src="https://raw.githubusercontent.com/sophie-pyxis/case-review-rating-nlp/main/docs/img/hero.svg" width="100%" alt="Paper lanterns rise from a night market into five constellations, from one star to five"></a><br><b><a href="https://github.com/sophie-pyxis/case-review-rating-nlp">Star rating from review text</a></b></td>
<td width="33%" valign="top"><a href="https://github.com/sophie-pyxis/case-beverage-sales-lakehouse"><img src="https://raw.githubusercontent.com/sophie-pyxis/case-beverage-sales-lakehouse/main/docs/img/hero.svg" width="100%" alt="Bottles pass a lit gate and leave on three lanes beside a lake"></a><br><b><a href="https://github.com/sophie-pyxis/case-beverage-sales-lakehouse">Beverage sales lakehouse</a></b></td>
</tr></table>

[All projects](https://github.com/sophie-pyxis#featured-projects) · [Website](https://sophie-pyxis.github.io/) · [LinkedIn](https://www.linkedin.com/in/sophie-pyxis/) · [Articles](https://dev.to/sophie-pyxis)
<!-- /portfolio:bottom -->

## Licence and credits

[MIT](LICENSE). Written by Sophie Pyxis. Work goes straight to `main` in small commits, and CI checks each one.
