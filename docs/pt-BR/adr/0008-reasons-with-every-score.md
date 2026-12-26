[English](../../adr/0008-reasons-with-every-score.md) | **Português**

# 0008: Responder com motivos

**Situação:** aceita | **Arquitetura:** Sophie Pyxis

## Contexto

Um número sozinho não ajuda quem foi recusado. A LGPD dá à pessoa o direito de pedir a revisão de decisões automatizadas, inclusive as que definem perfil de crédito, e de receber informações claras sobre os critérios.

## Decisão

Cada resposta lista as entradas que elevaram o risco acima do cliente médio, da mais forte à mais fraca, como nomes e como frases. O banco guarda só os nomes. As frases ficam no arquivo do modelo, então a revisão do modelo as inclui.

## Opções recusadas

- **A contribuição de cada entrada em número.** Entregaria as entradas de novo, veja a [0007](0007-round-and-sign.md).
- **Valores SHAP.** Para uma soma ponderada eles dizem o mesmo, com uma biblioteca a mais.
- **Motivos calculados depois.** As entradas já não existem.

## Consequências

- Um escore dentro dos 90 dias ainda pode ser explicado, mas não recalculado.
- "Cliente médio" é a média dos dados de treino. Uma pessoa pode perguntar se essa é a comparação certa.
- Os motivos descrevem o modelo. Não provam uma causa.

## Hora de mudar quando

O modelo deixar de ser uma soma ponderada. Aí a ordem dos motivos precisa de um método feito para o novo modelo.

## Fontes

- Brasil. *Lei 13.709, de 14 de agosto de 2018 (LGPD)*, artigo 20, texto publicado. A redação foi alterada em 2019. [Link](https://www2.camara.leg.br/legin/fed/lei/2018/lei-13709-14-agosto-2018-787077-publicacaooriginal-156212-pl.html)
- Mitchell, M. et al. (2019). Model cards for model reporting. *FAT\* 2019*, 220-229. [Link](https://doi.org/10.1145/3287560.3287596)
