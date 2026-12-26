**English** | [Português](../pt-BR/adr/0001-model-as-json.md)

# 0001: Ship the model as JSON

**Status:** accepted | **Architect:** Sophie Pyxis

## Context

Loading a pickle can run code from the file, and scikit-learn makes the package large.

## Decision

Export means, scales and weights to `model.json`. A test proves that it scores like scikit-learn.

## Options refused

- Pickle in a container: unsafe to load from an untrusted source, and tied to library versions.
- ONNX: the right step for tree models or networks.

## Consequences

- Small package and a model that can be read in review.
- Works for linear models only.

## Time to change when

The model is no longer a weighted sum.

## Sources

- Python Software Foundation. *pickle: Python object serialization* (see the security warning). [Link](https://docs.python.org/3/library/pickle.html)
- Sculley, D. et al. (2015). Hidden technical debt in machine learning systems. *NeurIPS 28*. [Link](https://papers.nips.cc/paper/5656-hidden-technical-debt-in-machine-learning-systems)
