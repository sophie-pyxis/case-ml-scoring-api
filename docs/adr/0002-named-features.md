**English** | [Português](../pt-BR/adr/0002-named-features.md)

# 0002: Features have names and limits

**Status:** accepted | **Architect:** Sophie Pyxis

## Context

A client that swaps two values in a list gets a wrong score and a success code.

## Decision

Take an object with exact names, numeric types and a valid range. Refuse anything else with a 400.

## Options refused

- Positional list: shorter and dangerous.

## Consequences

- Clients get a clear error.
- A new feature is a new model version and a contract change.

## Time to change when

Clients need optional inputs. Then the model has to say what a missing value means.

## Sources

- Breck, E., Cai, S., Nielsen, E., Salib, M. and Sculley, D. (2017). The ML test score: a rubric for ML production readiness and technical debt reduction. *IEEE Big Data*. [Link](https://doi.org/10.1109/BigData.2017.8258038)
- Fielding, R. T. (2000). *Architectural styles and the design of network-based software architectures*. PhD thesis, University of California, Irvine. [Link](https://ics.uci.edu/~fielding/pubs/dissertation/top.htm)
