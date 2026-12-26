[English](../references.md) | **Português**

# Fontes

Cada fonte apoia uma escolha deste repositório. Todas foram abertas ou confirmadas em um catálogo oficial em 26 de dezembro de 2026.

| Fonte | O que apoia aqui | Tipo |
|---|---|---|
| Fredrikson, M., Jha, S. and Ristenpart, T. (2015). [Model inversion attacks that exploit confidence information and basic countermeasures](https://doi.org/10.1145/2810103.2813677). *ACM CCS 2015*. | O ataque ao escore, e o arredondamento como primeira defesa | Artigo revisado por pares |
| Tramèr, F., Zhang, F., Juels, A., Reiter, M. K. and Ristenpart, T. (2016). [Stealing machine learning models via prediction APIs](https://www.usenix.org/conference/usenixsecurity16/technical-sessions/presentation/tramer). *USENIX Security 2016*. | Escores exatos revelam mais do que se pretende | Artigo revisado por pares |
| Ramalingam, G. and Vaswani, K. (2013). [Fault tolerance via idempotence](https://doi.org/10.1145/2429069.2429100). *POPL 2013*, 249-262. | Repetições como método contra falhas | Artigo revisado por pares |
| Hand, D. J. and Henley, W. E. (1997). [Statistical classification methods in consumer credit scoring: a review](https://doi.org/10.1111/j.1467-985X.1997.00078.x). *Journal of the Royal Statistical Society A*, 160(3), 523-541. | Regressão logística como escolha comum em escore de crédito | Artigo revisado por pares |
| Sculley, D. et al. (2015). [Hidden technical debt in machine learning systems](https://papers.nips.cc/paper/5656-hidden-technical-debt-in-machine-learning-systems). *NeurIPS 28*. | Uma superfície pequena em volta do modelo | Artigo revisado por pares |
| Breck, E., Cai, S., Nielsen, E., Salib, M. and Sculley, D. (2017). [The ML test score: a rubric for ML production readiness and technical debt reduction](https://doi.org/10.1109/BigData.2017.8258038). *IEEE Big Data 2017*. | Testes para dados, modelo e serviço | Artigo revisado por pares |
| Mitchell, M. et al. (2019). [Model cards for model reporting](https://doi.org/10.1145/3287560.3287596). *FAT\* 2019*, 220-229. | O que publicar junto com um modelo | Artigo revisado por pares |
| Helland, P. (2012). [Idempotence is not a medical condition](https://doi.org/10.1145/2160718.2160734). *Communications of the ACM*, 55(5). | Por que mensagens chegam duas vezes | Artigo técnico |
| Potvin, R. and Levenberg, J. (2016). [Why Google stores billions of lines of code in a single repository](https://doi.org/10.1145/2854146). *Communications of the ACM*, 59(7). | Commits pequenos direto na `main` | Artigo técnico |
| Fielding, R. T. (2000). [Architectural styles and the design of network-based software architectures](https://ics.uci.edu/~fielding/pubs/dissertation/top.htm). University of California, Irvine. | Recursos e o significado dos métodos HTTP | Tese de doutorado |
| Cockburn, A. (2005). [Hexagonal architecture](https://alistair.cockburn.us/hexagonal-architecture/). | Regras separadas dos adaptadores | Artigo técnico de quem criou o padrão |
| Nygard, M. (2011). [Documenting architecture decisions](https://cognitect.com/blog/2011/11/15/documenting-architecture-decisions). | Formato dos registros de decisão | Artigo técnico de quem criou o formato |
| [RFC 9457](https://doi.org/10.17487/RFC9457) (2023). *Problem details for HTTP APIs*. | Uma só forma para todos os erros | Norma do IETF |
| [RFC 9562](https://doi.org/10.17487/RFC9562) (2024). *Universally unique identifiers (UUIDs)*. | Formato de chaves e ids | Norma do IETF |
| [RFC 2104](https://doi.org/10.17487/RFC2104) (1997). *HMAC: keyed-hashing for message authentication*. | Assinatura das entradas | Documento do IETF |
| IETF HTTPAPI working group. [The Idempotency-Key HTTP header field](https://datatracker.ietf.org/doc/draft-ietf-httpapi-idempotency-key-header/). | Nome e uso do cabeçalho | Internet-Draft, ainda não é norma |
| [ISO/IEC/IEEE 42010:2022](https://www.iso.org/standard/74393.html). *Architecture description*. | Leitores, preocupações e visões | Norma |
| [ISO/IEC 25010:2023](https://www.iso.org/standard/78176.html). *Product quality model*. | Nomes dos atributos de qualidade | Norma |
| [ISO/IEC 42001:2023](https://www.iso.org/standard/42001). *AI management systems*. | Governança em volta do modelo | Norma |
| Brasil. [Lei 13.709, de 14 de agosto de 2018 (LGPD)](https://www2.camara.leg.br/legin/fed/lei/2018/lei-13709-14-agosto-2018-787077-publicacaooriginal-156212-pl.html), artigo 20. | Motivos, e revisão de decisões automatizadas | Lei |
| Python Software Foundation. [pickle](https://docs.python.org/3/library/pickle.html), aviso de segurança. | Por que o pickle é recusado | Documentação oficial |
| SQLite. [UPSERT](https://www.sqlite.org/lang_upsert.html). | Conferir e gravar em um só passo | Documentação oficial |
| AWS. [Condition expressions](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/Expressions.ConditionExpressions.html) and [time to live](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/TTL.html) in DynamoDB. | Gravações condicionais, e por que o código confere a data | Documentação oficial |
| AWS. [GenerateMac](https://docs.aws.amazon.com/kms/latest/APIReference/API_GenerateMac.html) in KMS. | Uma chave de assinatura que ninguém copia | Documentação oficial |
| BIAN. [Customer Credit Rating](https://bian.org/semantic-apis/customer-credit-rating/). | A capacidade de negócio atendida aqui | Modelo de referência bancário |
| Brown, S. [The C4 model](https://c4model.com). | Níveis dos diagramas | Método, pelo próprio autor |
| The Open Group. [The TOGAF Standard](https://www.opengroup.org/togaf). | Fase de cada documento | Framework |

Dos artigos da própria autora: [quando vale descer ao diagrama de componentes](https://dev.to/sophie-pyxis/c4-quando-vale-descer-ao-diagrama-de-componentes-afi) usa o mesmo problema do pedido repetido.
