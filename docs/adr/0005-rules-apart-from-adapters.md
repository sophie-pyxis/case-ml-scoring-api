**English** | [Português](../pt-BR/adr/0005-rules-apart-from-adapters.md)

# 0005: Keep the rules apart from the adapters

**Status:** accepted | **Architect:** Sophie Pyxis

## Context

Version 1 mixed the rules with the event format of AWS. Nobody could run it without an emulator, and a reader had to know Lambda to understand a retry.

## Decision

The rules live in `service.py` and know neither HTTP nor a database. They call a small port with three methods: `put_if_free`, `get` and `erase`. SQLite and DynamoDB implement it. FastAPI and Lambda share `http_rules.py`, so status codes are written once.

## Options refused

- **Only the cloud version with an emulator.** The reader would learn the emulator first.
- **A copy of the API for the laptop.** Two copies drift apart, and tests would prove only one of them.
- **An ORM for both databases.** It hides the conditional write, which is the main lesson here.
- **LocalStack or DynamoDB Local.** The first needs Docker, the second Java. moto runs inside the tests.

## Consequences

- Every rule is tested on both databases with the same test.
- A reader meets one more file than in a single script.
- For one database and one entrance this split would not pay off.

## Time to change when

The port needs a method that only one database can offer, for example a query over all scores.

## Sources

- Cockburn, A. (2005). *Hexagonal architecture*. [Link](https://alistair.cockburn.us/hexagonal-architecture/)
