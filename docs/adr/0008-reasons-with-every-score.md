**English** | [Português](../pt-BR/adr/0008-reasons-with-every-score.md)

# 0008: Answer with reasons

**Status:** accepted | **Architect:** Sophie Pyxis

## Context

A number alone does not help a refused person. The Brazilian data protection law gives people the right to ask for a review of automated decisions, credit profiles included, and for clear information about the criteria.

## Decision

Each answer lists the inputs that raised the risk above the average customer, strongest first, as names and as sentences. The store keeps only the names. The sentences live in the model file, so a review of the model includes them.

## Options refused

- **The contribution of each input as a number.** It would give the inputs away again, see [0007](0007-round-and-sign.md).
- **SHAP values.** For a weighted sum they say the same with one more library.
- **Reasons computed later.** The inputs are gone by then.

## Consequences

- A score within its 90 days can still be explained, but not computed again.
- "Average customer" is the average of the training data. A person may ask whether that is the right comparison.
- Reasons describe the model. They do not prove a cause.

## Time to change when

The model is no longer a weighted sum. Then the order of the reasons needs a method made for that model.

## Sources

- Brazil. *Law 13,709 of 14 August 2018 (LGPD)*, article 20, as published. Its wording was amended in 2019. [Link](https://www2.camara.leg.br/legin/fed/lei/2018/lei-13709-14-agosto-2018-787077-publicacaooriginal-156212-pl.html)
- Mitchell, M. et al. (2019). Model cards for model reporting. *FAT\* 2019*, 220-229. [Link](https://doi.org/10.1145/3287560.3287596)
