**English** | [Português](../pt-BR/adr/0007-round-and-sign.md)

# 0007: Round the score and sign the inputs

**Status:** accepted, completes [0004](0004-little-personal-data.md) | **Architect:** Sophie Pyxis

## Context

Version 1 did not store the inputs, and still gave them away in two ways. We took one invented customer with an income of 4,321 and assumed that the thief knows the other three inputs.

- The plain SHA-256 of the inputs gave the income after 4,322 tries, far less than a second on a laptop.
- The score had six decimals and the model file is public. Only one whole income fits such a score.

## Decision

- The fingerprint is an HMAC, a hash with a secret key. Without the key nobody can test a guess.
- The score is rounded to two decimals before it is stored and before it is answered.
- The fingerprint includes the client, so equal inputs of two clients look different.

## Options refused

- **A plain hash with a salt next to it.** The thief gets the salt as well.
- **Three decimals.** 174 incomes fit; two decimals leave 1,732 at a price that is almost as small.
- **Encrypt the exact score.** It protects the store, not the answer that the client sees.
- **Differential privacy.** Noise would give one person two scores for the same inputs.

## Consequences

- AUC falls from 0.7221 to 0.7215 and the Brier score rises from 0.1212 to 0.1213.
- A lost signing key means that old retries are no longer recognised.
- This is not anonymity. Many questions about one person still narrow the range, so the store stays personal data.

## Time to change when

A decision needs finer scores near a limit, or one client may send many variations of one person. Then limit the requests per person.

## Sources

- Fredrikson, M., Jha, S. and Ristenpart, T. (2015). Model inversion attacks that exploit confidence information and basic countermeasures. *ACM CCS 2015*. [Link](https://doi.org/10.1145/2810103.2813677)
- Tramèr, F. et al. (2016). Stealing machine learning models via prediction APIs. *USENIX Security 2016*. [Link](https://www.usenix.org/conference/usenixsecurity16/technical-sessions/presentation/tramer)
- Krawczyk, H., Bellare, M. and Canetti, R. (1997). *HMAC: Keyed-hashing for message authentication*. RFC 2104. [Link](https://doi.org/10.17487/RFC2104)
