[English](../../adr/0005-rules-apart-from-adapters.md) | **Português**

# 0005: Separar as regras dos adaptadores

**Situação:** aceita | **Arquitetura:** Sophie Pyxis

## Contexto

A versão 1 misturava as regras com o formato de evento da AWS. Ninguém a rodava sem um emulador, e era preciso conhecer o Lambda para entender uma repetição.

## Decisão

As regras ficam em `service.py` e não conhecem HTTP nem banco. Elas chamam uma porta pequena com três métodos: `put_if_free`, `get` e `erase`. SQLite e DynamoDB a implementam. FastAPI e Lambda dividem `http_rules.py`, então os códigos de status são escritos uma vez.

## Opções recusadas

- **Só a versão de nuvem com um emulador.** O leitor aprenderia primeiro o emulador.
- **Uma cópia da API para o notebook.** Duas cópias se afastam, e os testes provariam só uma.
- **Um ORM para os dois bancos.** Ele esconde a gravação condicional, que é a lição principal aqui.
- **LocalStack ou DynamoDB Local.** O primeiro precisa de Docker, o segundo de Java. O moto roda dentro dos testes.

## Consequências

- Cada regra é testada nos dois bancos com o mesmo teste.
- O leitor encontra um arquivo a mais do que em um script único.
- Para um só banco e uma só entrada, esta separação não compensaria.

## Hora de mudar quando

A porta precisar de um método que só um banco oferece, por exemplo uma consulta sobre todos os escores.

## Fontes

- Cockburn, A. (2005). *Hexagonal architecture*. [Link](https://alistair.cockburn.us/hexagonal-architecture/)
