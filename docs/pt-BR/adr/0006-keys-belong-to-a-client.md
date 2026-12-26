[English](../../adr/0006-keys-belong-to-a-client.md) | **Português**

# 0006: Uma chave pertence a um cliente, e apagar deixa uma marca

**Situação:** aceita, substitui os detalhes da [0003](0003-idempotent-writes.md) | **Arquitetura:** Sophie Pyxis

## Contexto

Testes contra a versão 1 encontraram três lacunas.

- Dois clientes com a mesma chave recebiam o mesmo escore, e cada um podia lê-lo e apagá-lo.
- Depois de 90 dias, uma repetição recebia 201 com um escore morto. A leitura dava 404.
- Depois de apagar, uma repetição atrasada gravava a pessoa de novo.

## Decisão

- O id é uma assinatura do cliente e da chave. Cliente e id juntos são a chave de armazenamento.
- A chave é obrigatória e precisa ser um UUID, porque um contador se repete cedo ou tarde.
- "Livre ou vencido" é uma só condição dentro da gravação, então o banco decide a disputa.
- Apagar esvazia o registro e mantém ids e datas até o dia 90. Uma repetição tardia recebe 410.
- Uma repetição recebe o status da primeira resposta, 201, e o cabeçalho `idempotency-replayed: true`.

## Opções recusadas

- **Ler primeiro, gravar depois.** Dois pedidos podem ler "não há nada".
- **Uma trava.** Ela precisa do próprio vencimento, e uma queda a deixa para trás.
- **Uma tabela separada de chaves.** Duas gravações podem falhar no meio.
- **Remover a linha ao apagar.** Simples, e a causa da terceira lacuna.

## Consequências

- Um registro apagado ainda diz que um cliente pediu algo em uma data. É o preço do bloqueio.
- Um cliente que perde a chave não reconhece o próprio pedido antigo.
- Apagar um id desconhecido recebe 204, então a resposta não revela nada.

## Hora de mudar quando

Os clientes precisarem alterar uma decisão no lugar. Aí o registro precisa de versão, não só de chave.

## Fontes

- Helland, P. (2012). Idempotence is not a medical condition. *Communications of the ACM*, 55(5). [Link](https://doi.org/10.1145/2160718.2160734)
- Ramalingam, G. e Vaswani, K. (2013). Fault tolerance via idempotence. *POPL 2013*, 249-262. [Link](https://doi.org/10.1145/2429069.2429100)
- Grupo HTTPAPI do IETF. *The Idempotency-Key HTTP Header Field*, Internet-Draft, ainda não é norma. [Link](https://datatracker.ietf.org/doc/draft-ietf-httpapi-idempotency-key-header/)
