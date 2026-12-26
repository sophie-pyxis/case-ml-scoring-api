**English** | [Português](../pt-BR/adr/0006-keys-belong-to-a-client.md)

# 0006: A key belongs to one client, and an erase leaves a mark

**Status:** accepted, replaces the details of [0003](0003-idempotent-writes.md) | **Architect:** Sophie Pyxis

## Context

Tests against version 1 found three gaps.

- Two clients with the same key got the same score, and each could read and delete it.
- After 90 days a retry got a 201 with a dead score. Reading it gave a 404.
- After a delete, a delayed retry stored the person again.

## Decision

- The id is a signature of client and key. Client and id together are the storage key.
- The key is required and must be a UUID, because a counter repeats sooner or later.
- "Free or expired" is one condition inside the write, so the database decides a race.
- An erase empties the record and keeps ids and dates until day 90. A late retry gets a 410.
- A retry gets the status of the first answer, 201, and the header `idempotency-replayed: true`.

## Options refused

- **Read first, then write.** Two requests can both read "nothing there".
- **A lock.** It needs its own expiry, and a crash leaves it behind.
- **A separate table of keys.** Two writes can fail half way.
- **Delete the row on erase.** Simple, and the reason for the third gap.

## Consequences

- An erased record still says that a client asked for something on a date. That is the price of the block.
- A client that loses its key cannot recognise its own old request.
- An erase of an unknown id gets a 204, so the answer reveals nothing.

## Time to change when

Clients need to change a decision in place. Then a record needs a version, not only a key.

## Sources

- Helland, P. (2012). Idempotence is not a medical condition. *Communications of the ACM*, 55(5). [Link](https://doi.org/10.1145/2160718.2160734)
- Ramalingam, G. and Vaswani, K. (2013). Fault tolerance via idempotence. *POPL 2013*, 249-262. [Link](https://doi.org/10.1145/2429069.2429100)
- IETF HTTPAPI working group. *The Idempotency-Key HTTP Header Field*, Internet-Draft, not yet a standard. [Link](https://datatracker.ietf.org/doc/draft-ietf-httpapi-idempotency-key-header/)
