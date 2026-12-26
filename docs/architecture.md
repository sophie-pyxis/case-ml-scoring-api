**English** | [Português](pt-BR/architecture.md)

# Architecture

## Who reads what

ISO/IEC/IEEE 42010 suggests to start with the readers and their concerns, and then to choose a view for each.

| Reader | Concern | View |
|---|---|---|
| Risk manager | Can we explain and repeat a score? | Data flow, [0008](adr/0008-reasons-with-every-score.md) |
| Privacy officer | What is kept, and for how long? | Data model, state |
| Client developer | Can I retry? | Sequence in the [README](../README.md) |
| Software engineer | What do I run and change? | Containers in the [README](../README.md) |
| Principal architect | When does this design stop working? | Decision, below |

### What is kept

![Inputs stay in memory; only the rounded score, reason names and a signature are stored](img/privacy.svg)

![The eight fields of the stored record](img/record.svg)

### The life of a score

![A score is stored, may be erased, and is free again after 90 days](img/life.svg)

An erase removes the content and keeps the ids and dates until day 90. Without that mark a delayed retry would store the person again.

### When to choose another design

![JSON for weighted sums, ONNX for models that fit in the function, a server for the rest](img/choose.svg)

## Quality attributes

Names from ISO/IEC 25010. An attribute without evidence is a wish.

| Attribute | How the design gives it | Evidence |
|---|---|---|
| Reliability | The database checks and writes in one step | `test_simultaneous_retries_create_one_score`, `test_the_loser_of_a_race_gets_the_record_of_the_winner` |
| Functional suitability | The JSON model equals scikit-learn | `test_the_json_model_equals_scikit_learn`; equal to 9 decimals for 5,000 customers |
| Confidentiality | Client and id form the key; inputs are never stored or logged | `test_a_client_cannot_read_the_score_of_another`, `test_the_log_holds_no_personal_data` |
| Resistance to a stolen store | HMAC signature, score with 2 decimals | 1,732 incomes fit one score, 1 in version 1 |
| Maintainability | One port with two adapters | Each test in `test_service.py` runs on both databases |
| Interoperability | OpenAPI document made from the model, errors as in RFC 9457 | `test_the_contract_names_every_input` |

Speed is missing on purpose. A time measured on a laptop says nothing about Lambda.

## What the emulation does not show

| Topic | In the tests | In a real account |
|---|---|---|
| Permissions | moto accepts every call | IAM refuses what the policy does not name |
| Races | Eight threads against one process, and one forced race | Many machines; the promise comes from conditional writes in the DynamoDB documentation |
| Expired rows | Removed only when the code replaces them | DynamoDB removes them within a few days, so the code checks the date itself |
| Signature | Computed in this process | A network call to KMS, which adds time, cost and a possible failure |
| Cost and speed | Not measured | Must be measured before a promise is made |

## Optional: the path to a real cloud

`infra/main.tf` describes API Gateway, Lambda, DynamoDB and KMS. It was checked with `tofu validate` and never applied. Before using it: read the plan, choose a region that your law accepts, call the API with IAM signatures, repeat the tests of `test_http.py` against it, and measure time and cost.

KMS signs in the cloud because its key cannot be copied, neither by the code nor by a person. On the laptop the key is a file with owner-only access, which protects much less.

## Where it sits in an enterprise method

| Document | TOGAF ADM phase |
|---|---|
| README, *In one minute* | A, Architecture Vision |
| Views above | B, C and D: Business, Information Systems and Technology |
| Decision records | E, Opportunities and Solutions |
| CI and tests | G, Implementation Governance |

## Where it sits in a bank

In the [BIAN](https://bian.org/semantic-apis/customer-credit-rating/) service landscape this API supports the domain **Customer Credit Rating**, which keeps the credit rating of each customer. Building the model belongs to another domain. Keeping them apart lets the model change without changing who owns the rating.
