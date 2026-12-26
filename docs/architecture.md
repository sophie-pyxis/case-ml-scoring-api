# Architecture: Serverless scoring API

## Who reads what

Organised as ISO/IEC/IEEE 42010 suggests: a reader, their concern and the view that answers it.

| Reader | Concern | View |
|---|---|---|
| Risk manager | Can we explain and repeat a score? | Life of a score |
| Software engineer | What do I deploy? | The service on one page |
| Client developer | Can I retry? | What happens when a client retries |
| Principal architect | When does this design stop working? | How to ship a model |

### How to ship a model

![JSON wins for a linear model and loses for anything larger](img/formats.svg)

### Life of a score

![A score lives for 90 days and then stops being visible](img/life.svg)

## Quality attributes

Names from ISO/IEC 25010. An attribute without evidence is a wish.

| Attribute | How the design gives it | Evidence |
|---|---|---|
| Security | IAM on every route, least privilege, no pickle | `infra/main.tf`, never applied |
| Reliability | Conditional insert | `test_a_retry_returns_the_first_score` |
| Functional correctness | JSON equals scikit-learn within 1e-6 | `test_json_model_equals_scikit_learn` |
| Confidentiality | Inputs are not stored or logged | `test_logs_hold_no_feature_values` |

## Where it sits in an enterprise method

| Document | TOGAF ADM phase |
|---|---|
| README, *In one minute* | A, Architecture Vision |
| Views above | B, C and D, Business, Information Systems and Technology |
| Decision records | E, Opportunities and Solutions |
| CI and tests | G, Implementation Governance |

## Where it sits in a bank

In the [BIAN](https://bian.org) service landscape, this API would support the service domain **Customer Credit Rating**, which derives and maintains the credit rating of each customer. The model itself belongs to the domain that develops credit risk models. Keeping them apart lets the model change without changing who owns the rating.
