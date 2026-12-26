[English](../../adr/0004-little-personal-data.md) | **Português**

# 0004: Guardar o escore, não a pessoa

**Situação:** aceita; hash e escore completados pela [0007](0007-round-and-sign.md) | **Arquitetura:** Sophie Pyxis

## Contexto

As entradas são dados financeiros de pessoas. Logs são mantidos e copiados mais do que tabelas.

## Decisão

Guardar um hash das entradas, o escore, a versão do modelo e as datas. Vencer após 90 dias. Nunca pôr entradas no log. Não oferecer rota que liste todos os escores.

## Opções recusadas

- **Guardar as entradas para monitorar.** Útil, mas exige base legal e regras de acesso próprias.

## Consequências

- Risco de privacidade menor.
- Monitorar desvios exige um conjunto de dados separado e aprovado.
- Um hash de poucos valores pode ser adivinhado, então trate-o como dado pessoal.

## Hora de mudar quando

Uma auditoria exigir respostas depois do dia 90. Aí a retenção é decisão de quem responde pelo risco, não do código.

## Fontes

- ISO/IEC 42001:2023. *Artificial intelligence: management system*. [Link](https://www.iso.org/standard/42001)
- Mitchell, M. et al. (2019). Model cards for model reporting. *FAT\* 2019*. [Link](https://doi.org/10.1145/3287560.3287596)
