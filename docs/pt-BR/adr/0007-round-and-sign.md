[English](../../adr/0007-round-and-sign.md) | **Português**

# 0007: Arredondar o escore e assinar as entradas

**Situação:** aceita, completa a [0004](0004-little-personal-data.md) | **Arquitetura:** Sophie Pyxis

## Contexto

A versão 1 não gravava as entradas, e mesmo assim as entregava de duas formas. Usamos um cliente inventado com renda de 4.321 e supusemos que o ladrão conhece as outras três entradas.

- O SHA-256 simples das entradas devolvia a renda após 4.322 tentativas, bem menos de um segundo em um notebook.
- O escore tinha seis casas e o arquivo do modelo é público. Só uma renda inteira serve para um escore assim.

## Decisão

- A assinatura das entradas é um HMAC, um hash com chave secreta. Sem a chave, ninguém testa um palpite.
- O escore é arredondado a duas casas antes de ser gravado e antes de ser respondido.
- A assinatura inclui o cliente, então entradas iguais de dois clientes parecem diferentes.

## Opções recusadas

- **Um hash simples com o sal ao lado.** O ladrão leva o sal também.
- **Três casas.** Servem 174 rendas; duas casas deixam 1.732 por um preço quase tão pequeno.
- **Cifrar o escore exato.** Protege o banco, não a resposta que o cliente vê.
- **Privacidade diferencial.** O ruído daria a uma pessoa dois escores para as mesmas entradas.

## Consequências

- A AUC cai de 0,7221 para 0,7215 e o escore de Brier sobe de 0,1212 para 0,1213.
- Perder a chave de assinatura significa não reconhecer repetições antigas.
- Isto não é anonimato. Muitas perguntas sobre uma pessoa ainda estreitam a faixa, então o banco continua sendo dado pessoal.

## Hora de mudar quando

Uma decisão precisar de escores mais finos perto de um limite, ou um cliente puder enviar muitas variações de uma pessoa. Aí limite os pedidos por pessoa.

## Fontes

- Fredrikson, M., Jha, S. e Ristenpart, T. (2015). Model inversion attacks that exploit confidence information and basic countermeasures. *ACM CCS 2015*. [Link](https://doi.org/10.1145/2810103.2813677)
- Tramèr, F. et al. (2016). Stealing machine learning models via prediction APIs. *USENIX Security 2016*. [Link](https://www.usenix.org/conference/usenixsecurity16/technical-sessions/presentation/tramer)
- Krawczyk, H., Bellare, M. e Canetti, R. (1997). *HMAC: Keyed-hashing for message authentication*. RFC 2104. [Link](https://doi.org/10.17487/RFC2104)
