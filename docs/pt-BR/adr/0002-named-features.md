[English](../../adr/0002-named-features.md) | **Português**

# 0002: As entradas têm nome e limites

**Situação:** aceita | **Arquitetura:** Sophie Pyxis

## Contexto

Um cliente que troca dois valores de uma lista recebe um escore errado e um código de sucesso.

## Decisão

Aceitar um objeto com nomes exatos, tipos numéricos e uma faixa válida. Recusar todo o resto com 400.

## Opções recusadas

- **Lista por posição.** Mais curta e perigosa.

## Consequências

- O cliente recebe um erro claro.
- Uma entrada nova é uma nova versão do modelo e uma mudança de contrato.

## Hora de mudar quando

Os clientes precisarem de entradas opcionais. Aí o modelo precisa dizer o que significa um valor ausente.

## Fontes

- Breck, E., Cai, S., Nielsen, E., Salib, M. e Sculley, D. (2017). The ML test score: a rubric for ML production readiness and technical debt reduction. *IEEE Big Data*. [Link](https://doi.org/10.1109/BigData.2017.8258038)
- Fielding, R. T. (2000). *Architectural styles and the design of network-based software architectures*. Tese de doutorado, University of California, Irvine. [Link](https://ics.uci.edu/~fielding/pubs/dissertation/top.htm)
