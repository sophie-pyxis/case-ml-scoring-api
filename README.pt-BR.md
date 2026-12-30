[English](README.md) | **Português**

![Três cartas iguais voam até um mostrador aceso e sai um único selo](docs/img/pt/hero.svg)

# Um escore de crédito que dá para pedir duas vezes

Uma API pequena de risco de crédito. Ela responde a uma repetição com o primeiro escore, guarda poucos dados pessoais e roda no seu computador com um comando.

<!-- portfolio:top -->
[![Página interativa](https://raw.githubusercontent.com/sophie-pyxis/sophie-pyxis/main/assets/house/pagina-interativa.svg)](https://sophie-pyxis.github.io/case-ml-scoring-api/pt/)
[![In English](https://raw.githubusercontent.com/sophie-pyxis/sophie-pyxis/main/assets/house/in-english.svg)](https://sophie-pyxis.github.io/case-ml-scoring-api/)
[![Testes](https://img.shields.io/github/actions/workflow/status/sophie-pyxis/case-ml-scoring-api/ci.yml?branch=main&style=for-the-badge&label=testes&labelColor=0b0a09)](https://github.com/sophie-pyxis/case-ml-scoring-api/actions/workflows/ci.yml)
[![Licença MIT](https://raw.githubusercontent.com/sophie-pyxis/sophie-pyxis/main/assets/house/licenca-mit.svg)](LICENSE)

<img src="https://raw.githubusercontent.com/sophie-pyxis/sophie-pyxis/main/assets/house/divider.svg" width="100%" alt="">
<!-- /portfolio:top -->

> **Estudo de caso para mentoria.** Inspirado em desafios de contratação que fiz e em processos que conduzi, no setor bancário. Reescrito do zero com dados sintéticos e sem vínculo com nenhuma empresa. Tenho mais de 12 anos em dados, incluindo pesquisa, e já liderei e contratei times de dados.

> **Por que este repositório foi refeito.** Ele substitui uma versão anterior minha. Em 2026, refiz a arquitetura, o código, os testes e a documentação com os padrões que aprendi na prática e que hoje ensino em mentorias. O resultado é um case para estudar, apresentar e discutir.

**[Abra a página interativa](https://sophie-pyxis.github.io/case-ml-scoring-api/pt/)**: todas as figuras, um simulador e o código explicado linha por linha.

## Em um minuto

Um cliente pede um escore e a rede falha. A API fez o trabalho ou não? O cliente não tem como saber, então pede de novo. Uma API descuidada toma agora uma segunda decisão sobre a mesma pessoa.

Esta não toma. O cliente envia uma chave com cada decisão, e a mesma chave sempre leva ao mesmo escore. O resto do repositório trata dos casos difíceis por trás dessa frase: dois clientes com a mesma chave, uma repetição depois de 90 dias, uma repetição depois de apagar, 32 pedidos com uma chave e um ladrão que leva o banco.

## Como rodar

Você precisa do Python 3.12 ou mais novo. A primeira execução baixa do PyPI os pacotes travados; depois disso não é preciso rede. Não há conta, cartão nem segredo.

```sh
make up       # inicia a API e mostra o endereço do console
make test     # todos os testes
make demo     # mede todos os números desta página
make clean    # remove tudo o que foi criado
```

Sem `make`, por exemplo no Windows, as mesmas tarefas são `python tasks.py up`, `test`, `demo` e `clean`.

A primeira execução cria duas chaves de cliente em `var/`, fora do Git. Para chamar a API de outro terminal, gere uma chave para uma decisão:

```sh
KEY=$(uuidgen)
```

```sh
curl http://127.0.0.1:8000/scores -H "x-api-key: $(cat var/shop.key)" -H "idempotency-key: $KEY" -d '{"features": {"income_monthly": 5000, "debt_ratio": 0.3, "months_as_customer": 24, "late_payments_12m": 1}}'
```

Envie o segundo comando duas vezes. A resposta traz o mesmo corpo, e o log do servidor mostra dois pedidos para um escore. Com `curl -i` você também vê o cabeçalho `idempotency-replayed: true`.

## Como funciona

![As mesmas regras atendem FastAPI com SQLite e Lambda com DynamoDB](docs/img/pt/parts.svg)

![A resposta do primeiro pedido se perde e a repetição recebe o mesmo escore](docs/img/pt/retry.svg)

## Resultados

Medidos por `make demo`, que grava [docs/results.json](docs/results.json). Um teste compara a tabela em inglês com esse arquivo, e esta tabela com a inglesa.

| Medida | Valor |
|---|---|
| Escores criados por 32 pedidos com uma chave | 1 |
| Rendas que servem para um escore gravado, versão 1 | 1 |
| Rendas que servem para um escore gravado, agora | 1732 |
| AUC como servida, com 2 casas | 0,7215 |
| AUC do escore exato | 0,7221 |
| AUC das probabilidades verdadeiras, o teto destes dados | 0,7222 |
| Escore de Brier como servido | 0,1213 |
| Escore de Brier de responder sempre a média | 0,1343 |

A AUC diz quão bem o escore ordena os clientes: 0,5 é uma moeda, 1 é perfeito. O escore de Brier é o erro quadrático médio da probabilidade, então menor é melhor.

![Com seis casas uma renda serve para o escore, com duas casas servem 1.732](docs/img/pt/leak.svg)

## O que estava errado na versão 1

![Nove falhas da versão 1 e o comportamento atual](docs/img/pt/defects.svg)

## Decisões

| ADR | Decisão | Por quê |
|---|---|---|
| [0001](docs/pt-BR/adr/0001-model-as-json.md) | Entregar o modelo em JSON | Não executa código e uma pessoa consegue revisá-lo |
| [0002](docs/pt-BR/adr/0002-named-features.md) | As entradas têm nome e limites | Uma lista na ordem errada daria um escore sem erro |
| [0003](docs/pt-BR/adr/0003-idempotent-writes.md) | Uma repetição devolve o primeiro escore | A rede falha depois que o trabalho foi feito |
| [0004](docs/pt-BR/adr/0004-little-personal-data.md) | Guardar o escore, não a pessoa | O que não é guardado não vaza |
| [0005](docs/pt-BR/adr/0005-rules-apart-from-adapters.md) | Separar as regras dos adaptadores | O notebook e a nuvem rodam o mesmo código |
| [0006](docs/pt-BR/adr/0006-keys-belong-to-a-client.md) | Uma chave pertence a um cliente, e apagar deixa uma marca | Conserta três lacunas da 0003 |
| [0007](docs/pt-BR/adr/0007-round-and-sign.md) | Arredondar o escore e assinar as entradas | Os dois entregavam a renda |
| [0008](docs/pt-BR/adr/0008-reasons-with-every-score.md) | Responder com motivos | A pessoa precisa poder contestar uma recusa |

## Limites

- Os clientes são inventados. Os números mostram que o processo funciona, não que o modelo é bom.
- Não há estudo de equidade. Um modelo de crédito real precisa de um, e de uma pessoa que possa rever uma recusa.
- DynamoDB e KMS foram testados com o emulador [moto](https://docs.getmoto.org). Ele não confere permissões, limites, velocidade nem custo.
- O código OpenTofu em `infra/` foi validado e nunca aplicado em uma conta real.
- Duas casas enfraquecem o ataque, mas não o impedem. Muitas perguntas diferentes sobre uma pessoa ainda se somam.
- Na versão em nuvem, um escore apagado continua no backup por até sete dias.

## Leia o código nesta ordem

1. [service.py](src/scoring_api/service.py): as regras, sem web nem banco.
2. [model.py](src/scoring_api/model.py): confere, calcula e explica.
3. [store_sqlite.py](src/scoring_api/store_sqlite.py): como um banco decide a disputa entre dois pedidos.
4. [http_rules.py](src/scoring_api/http_rules.py): dos erros aos códigos de status.
5. [test_service.py](tests/test_service.py): os casos difíceis, cada um com seu motivo.

Toda linha de código tem uma explicação, em inglês no arquivo e nas duas línguas na página. `make lint` falha quando falta uma.

## Para estudar

| Documento | Para |
|---|---|
| [Arquitetura](docs/pt-BR/architecture.md) | Visões por leitor, atributos de qualidade com evidência e o caminho até uma nuvem real |
| [Decisões](docs/pt-BR/adr) | Contexto, opções recusadas e o sinal de que é hora de mudar |
| [Guia de mentoria](docs/pt-BR/mentoring.md) | Perguntas para senior engineers, principal engineers e principal architects, e as mesmas ideias em outros repositórios |
| [Fontes](docs/pt-BR/references.md) | Artigos, uma tese, normas e documentação oficial |

<!-- portfolio:bottom -->
<img src="https://raw.githubusercontent.com/sophie-pyxis/sophie-pyxis/main/assets/house/divider.svg" width="100%" alt="">

## Mais deste portfólio

<table><tr>
<td width="33%" valign="top"><a href="https://github.com/sophie-pyxis/case-promotion-experiment/blob/main/README.pt-BR.md"><img src="https://raw.githubusercontent.com/sophie-pyxis/case-promotion-experiment/main/docs/img/pt/hero.svg" width="100%" alt="Duas barracas de feira ao anoitecer; a mais cheia perde moedas por um buraco, e uma cortina esconde a balança"></a><br><b><a href="https://github.com/sophie-pyxis/case-promotion-experiment/blob/main/README.pt-BR.md">Qual desconto compensa?</a></b></td>
<td width="33%" valign="top"><a href="https://github.com/sophie-pyxis/case-review-rating-nlp/blob/main/README.pt-BR.md"><img src="https://raw.githubusercontent.com/sophie-pyxis/case-review-rating-nlp/main/docs/img/pt/hero.svg" width="100%" alt="Lanternas de papel sobem de uma feira noturna até cinco constelações, de uma a cinco estrelas"></a><br><b><a href="https://github.com/sophie-pyxis/case-review-rating-nlp/blob/main/README.pt-BR.md">Estrelas a partir do texto da avaliação</a></b></td>
<td width="33%" valign="top"><a href="https://github.com/sophie-pyxis/case-beverage-sales-lakehouse/blob/main/README.pt-BR.md"><img src="https://raw.githubusercontent.com/sophie-pyxis/case-beverage-sales-lakehouse/main/docs/img/pt/hero.svg" width="100%" alt="Garrafas passam por um portal iluminado e saem por três faixas ao lado de um lago"></a><br><b><a href="https://github.com/sophie-pyxis/case-beverage-sales-lakehouse/blob/main/README.pt-BR.md">Lakehouse de vendas de bebidas</a></b></td>
</tr></table>

[Todos os projetos](https://github.com/sophie-pyxis/sophie-pyxis/blob/main/README.pt-BR.md#projetos-em-destaque) · [Site](https://sophie-pyxis.github.io/?lang=pt) · [LinkedIn](https://www.linkedin.com/in/sophie-pyxis/) · [Artigos](https://dev.to/sophie-pyxis)
<!-- /portfolio:bottom -->

## Licença e créditos

[MIT](LICENSE). Escrito por Sophie Pyxis. O trabalho vai direto para a `main` em commits pequenos, e o CI confere cada um.
