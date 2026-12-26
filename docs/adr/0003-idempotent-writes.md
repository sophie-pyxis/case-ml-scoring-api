**English** | [Português](../pt-BR/adr/0003-idempotent-writes.md)

# 0003: A retry returns the first score

**Status:** accepted; details replaced by [0006](0006-keys-belong-to-a-client.md) | **Architect:** Sophie Pyxis

## Context

A client that times out will try again, and would create a second score.

## Decision

Accept an `idempotency-key`. The id comes from the key, and DynamoDB inserts only if it is new. The same key with other inputs gets a 409.

## Options refused

- No protection: duplicate decisions in the audit.

## Consequences

- Safe retries.
- Keys must be unique across clients. With several clients, add the caller identity to the key. 0006 does this.

## Time to change when

It has come: tests found three gaps, described in 0006.

## Sources

- Helland, P. (2012). Idempotence is not a medical condition. *Communications of the ACM*, 55(5). [Link](https://doi.org/10.1145/2160718.2160734)
