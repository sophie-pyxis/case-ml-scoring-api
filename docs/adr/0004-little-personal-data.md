**English** | [Português](../pt-BR/adr/0004-little-personal-data.md)

# 0004: Store the score, not the person

**Status:** accepted; hash and score completed by [0007](0007-round-and-sign.md) | **Architect:** Sophie Pyxis

## Context

Inputs are financial data about people. Logs are kept and copied more than tables.

## Decision

Store a hash of the inputs, the score, the model version and dates. Expire after 90 days. Never log inputs. Offer no endpoint that lists every score.

## Options refused

- Store inputs for monitoring: useful, but it needs a legal basis and its own access rules.

## Consequences

- Smaller privacy risk.
- Drift monitoring needs a separate, approved dataset.
- A hash of few values can be guessed, so treat it as personal data.

## Time to change when

An audit needs answers after day 90. Then the retention is a decision of the risk owner, not of the code.

## Sources

- ISO/IEC 42001:2023. *Artificial intelligence: management system*. [Link](https://www.iso.org/standard/42001)
- Mitchell, M. et al. (2019). Model cards for model reporting. *FAT\* 2019*. [Link](https://doi.org/10.1145/3287560.3287596)
