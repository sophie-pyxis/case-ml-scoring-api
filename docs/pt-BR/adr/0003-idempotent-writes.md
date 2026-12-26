[English](../../adr/0003-idempotent-writes.md) | **Português**

# 0003: Uma repetição devolve o primeiro escore

**Situação:** aceita; detalhes substituídos pela [0006](0006-keys-belong-to-a-client.md) | **Arquitetura:** Sophie Pyxis

## Contexto

Um cliente que estoura o tempo tenta de novo, e criaria um segundo escore.

## Decisão

Aceitar uma `idempotency-key`. O id vem da chave, e o DynamoDB só insere se ela for nova. A mesma chave com outras entradas recebe 409.

## Opções recusadas

- **Nenhuma proteção.** Decisões duplicadas na auditoria.

## Consequências

- Repetições seguras.
- As chaves precisam ser únicas entre clientes. Com vários clientes, acrescente a identidade de quem chama. A 0006 faz isso.

## Hora de mudar quando

Já chegou: testes encontraram três lacunas, descritas na 0006.

## Fontes

- Helland, P. (2012). Idempotence is not a medical condition. *Communications of the ACM*, 55(5). [Link](https://doi.org/10.1145/2160718.2160734)
