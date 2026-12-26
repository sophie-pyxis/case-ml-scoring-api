[English](../../adr/0001-model-as-json.md) | **Português**

# 0001: Entregar o modelo em JSON

**Situação:** aceita | **Arquitetura:** Sophie Pyxis

## Contexto

Carregar um pickle pode executar código que vem no arquivo, e o scikit-learn deixa o pacote grande.

## Decisão

Exportar médias, escalas e pesos para `model.json`. Um teste prova que o escore é igual ao do scikit-learn.

## Opções recusadas

- **Pickle em um contêiner.** Inseguro quando a origem não é confiável, e preso às versões das bibliotecas.
- **ONNX.** O passo certo para árvores ou redes.

## Consequências

- Pacote pequeno e um modelo que se lê em uma revisão.
- Serve só para modelos lineares.

## Hora de mudar quando

O modelo deixar de ser uma soma ponderada.

## Fontes

- Python Software Foundation. *pickle: Python object serialization* (veja o aviso de segurança). [Link](https://docs.python.org/3/library/pickle.html)
- Sculley, D. et al. (2015). Hidden technical debt in machine learning systems. *NeurIPS 28*. [Link](https://papers.nips.cc/paper/5656-hidden-technical-debt-in-machine-learning-systems)
