[English](../architecture.md) | **Português**

# Arquitetura

## Quem lê o quê

A ISO/IEC/IEEE 42010 sugere começar pelos leitores e suas preocupações, e só então escolher uma visão para cada um.

| Leitor | Preocupação | Visão |
|---|---|---|
| Gestão de risco | Dá para explicar e repetir um escore? | Fluxo de dados, [0008](adr/0008-reasons-with-every-score.md) |
| Privacidade | O que é guardado, e por quanto tempo? | Modelo de dados, estados |
| Quem integra | Posso repetir o pedido? | Sequência no [README](../../README.pt-BR.md) |
| Engenharia de software | O que eu rodo e altero? | Contêineres no [README](../../README.pt-BR.md) |
| Principal architect | Quando este desenho deixa de servir? | Decisão, abaixo |

### O que é guardado

![As entradas ficam na memória; só o escore arredondado, os nomes dos motivos e uma assinatura são gravados](../img/pt/privacy.svg)

![Os oito campos do registro gravado](../img/pt/record.svg)

### A vida de um escore

![Um escore é gravado, pode ser apagado e volta a ficar livre após 90 dias](../img/pt/life.svg)

Apagar remove o conteúdo e mantém ids e datas até o dia 90. Sem essa marca, uma repetição atrasada gravaria a pessoa de novo.

### Quando escolher outro desenho

![JSON para somas ponderadas, ONNX para modelos que cabem na função, servidor para o resto](../img/pt/choose.svg)

## Atributos de qualidade

Nomes da ISO/IEC 25010. Atributo sem evidência é desejo.

| Atributo | Como o desenho entrega | Evidência |
|---|---|---|
| Confiabilidade | O banco confere e grava em um só passo | `test_simultaneous_retries_create_one_score`, `test_the_loser_of_a_race_gets_the_record_of_the_winner` |
| Adequação funcional | O modelo em JSON é igual ao scikit-learn | `test_the_json_model_equals_scikit_learn`; igual em 9 casas para 5.000 clientes |
| Confidencialidade | Cliente e id formam a chave; entradas nunca são gravadas nem vão para o log | `test_a_client_cannot_read_the_score_of_another`, `test_the_log_holds_no_personal_data` |
| Resistência a um banco roubado | Assinatura HMAC, escore com 2 casas | 1.732 rendas servem para um escore; na versão 1, servia 1 |
| Manutenibilidade | Uma porta com dois adaptadores | Cada teste de `test_service.py` roda nos dois bancos |
| Interoperabilidade | Documento OpenAPI feito a partir do modelo, erros conforme a RFC 9457 | `test_the_contract_names_every_input` |

Velocidade falta de propósito. Um tempo medido em um notebook não diz nada sobre o Lambda.

## O que a emulação não mostra

| Assunto | Nos testes | Em uma conta real |
|---|---|---|
| Permissões | O moto aceita qualquer chamada | O IAM recusa o que a política não cita |
| Disputas | Oito threads contra um processo, e uma disputa forçada | Muitas máquinas; a promessa vem das gravações condicionais da documentação do DynamoDB |
| Linhas vencidas | Só saem quando o código as substitui | O DynamoDB as remove em alguns dias, então o código confere a data |
| Assinatura | Calculada neste processo | Uma chamada de rede ao KMS, que soma tempo, custo e uma falha possível |
| Custo e velocidade | Não medidos | Precisam ser medidos antes de qualquer promessa |

## Opcional: o caminho até uma nuvem real

`infra/main.tf` descreve API Gateway, Lambda, DynamoDB e KMS. Foi conferido com `tofu validate` e nunca aplicado. Antes de usar: leia o plano, escolha uma região que a sua lei aceite, chame a API com assinaturas do IAM, repita contra ela os testes de `test_http.py` e meça tempo e custo.

Na nuvem quem assina é o KMS, porque a chave dele não pode ser copiada, nem pelo código nem por uma pessoa. No notebook a chave é um arquivo que só o dono acessa, o que protege muito menos.

## Onde isto entra em um método corporativo

| Documento | Fase do ADM do TOGAF |
|---|---|
| README, *Em um minuto* | A, Visão da Arquitetura |
| Visões acima | B, C e D: Negócio, Sistemas de Informação e Tecnologia |
| Registros de decisão | E, Oportunidades e Soluções |
| CI e testes | G, Governança da Implementação |

## Onde isto entra em um banco

No mapa de serviços do [BIAN](https://bian.org/semantic-apis/customer-credit-rating/), esta API apoia o domínio **Customer Credit Rating**, que mantém a classificação de crédito de cada cliente. Construir o modelo pertence a outro domínio. Separar os dois permite trocar o modelo sem trocar quem responde pela classificação.
