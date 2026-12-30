[English](../mentoring.md) | **Português**

# Guia de mentoria

Leia o README e rode `make up`. Responda sem ajuda e depois compare com os registros de decisão. Uma boa resposta é curta e diz do que abre mão.

## Senior engineer

1. **Dois pedidos com a mesma chave chegam no mesmo instante. Mostre no código onde um deles perde.**
   Uma boa resposta aponta a condição dentro da gravação, não a leitura anterior, e cita o teste que força a disputa.
2. **Mude `put_if_free` para ler primeiro e gravar depois. Qual teste falha, e ele falha sempre?**
   Uma boa resposta separa a disputa forçada do teste com threads, que pode passar por sorte.
3. **Acrescente uma quinta entrada ao modelo. O que precisa mudar?**
   Uma boa resposta encontra `INPUTS` em `train.py`, percebe que validação, contrato e console vêm do arquivo do modelo e se lembra da nova versão.

## Principal engineer

4. **O tráfego sobe de 5 para 5.000 pedidos por segundo. O que quebra primeiro?**
   Uma boa resposta separa notebook e nuvem: o SQLite tem um só gravador; na AWS ela olha os limites do API Gateway e do KMS antes do DynamoDB, e propõe uma medição.
5. **A chave de assinatura precisa ser trocada. Como fazer isso sem quebrar as repetições?**
   Uma boa resposta mantém a chave antiga por 90 dias, tenta as duas na criação e diz quando a antiga é apagada.
6. **Como liberar a versão 2 do modelo para 5% do tráfego?**
   Uma boa resposta escolhe o grupo por cliente e chave, para a repetição sempre encontrar o mesmo modelo, e diz qual medida interrompe a liberação.
7. **O atacante é um cliente válido e envia 10.000 variações de uma pessoa. O que ele aprende?**
   Uma boa resposta percebe que arredondar não basta e acrescenta limites por pessoa ou por cliente.

## Principal architect

8. **O regulador pergunta por que um cliente foi recusado há oito meses. O que este desenho consegue responder?**
   Uma boa resposta diz: nada depois do dia 90. Ela pergunta quem decide a retenção e separa a necessidade de auditoria do banco operacional.
9. **Outro time quer todos os escores para um painel. O que você oferece?**
   Uma boa resposta recusa a rota de listagem, pergunta a finalidade e propõe um conjunto de dados à parte, com base legal, dono e regras de acesso próprios.
10. **Você usaria esta separação entre regras e adaptadores em um serviço com um só banco e sem versão local?**
    Uma boa resposta pode ser "não", com o custo da porta e o evento que mudaria a resposta.

## Como avaliar uma resposta

| Nível | Espere |
|---|---|
| Senior engineer | Uma solução correta, seus testes e seus modos de falha |
| Principal engineer | A opção recusada, o que quebra com dez vezes o volume e o custo |
| Principal architect | Quem responde pela decisão, quando revê-la e o que ela impõe a outros times |

## A mesma ideia em outros repositórios

Leia as duas decisões lado a lado. A ideia é a mesma, e os motivos não.

| Ideia | Aqui | Lá |
|---|---|---|
| Repetir tem um só efeito | [0006](adr/0006-keys-belong-to-a-client.md) | [Referências Azure: o pedido é cobrado uma vez](https://github.com/sophie-pyxis/azure-architecture-reference/blob/main/docs/pt-BR/adr/0005-outbox-key-and-delivery-limit.md) |
| A regra não conhece banco nem nuvem | [0005](adr/0005-rules-apart-from-adapters.md) | [Referências Azure: duas portas e emuladores locais](https://github.com/sophie-pyxis/azure-architecture-reference/blob/main/docs/pt-BR/adr/0002-ports-and-local-emulators.md) |
| Uma pessoa pode contestar a máquina | [0008](adr/0008-reasons-with-every-score.md) | [Estrelas da avaliação: textos em dúvida vão para uma pessoa](https://github.com/sophie-pyxis/case-review-rating-nlp/blob/main/docs/pt-BR/adr/0008-abstain-when-in-doubt.md) |
| Dado que não é guardado não vaza | [0004](adr/0004-little-personal-data.md) | [SOPA: colete o mínimo de dados](https://github.com/sophie-pyxis/sopa-ontology-graph/blob/main/docs/pt/charter.md#p4-colete-o-mínimo-de-dados-que-responde-à-pergunta) |

**Compare.** Este caso guarda a chave por 90 dias, e o laboratório da Azure envia uma para quem processa o pagamento. O que decide por quanto tempo uma chave precisa viver?

Que nível cada decisão teria na sua empresa, e quem aprovaria? O [guia de decisão](https://github.com/sophie-pyxis/adr_hub/blob/main/docs/pt-BR/decision-guide.md) do ADR Hub ajuda a responder.

O curso gratuito [Sopa Architecture Formation](https://sophie-pyxis.github.io/sopa-architecture-formation/pt/#casos) mostra as aulas que usam este repositório.
