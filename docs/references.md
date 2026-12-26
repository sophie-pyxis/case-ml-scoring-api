**English** | [Português](pt-BR/references.md)

# Sources

Each source supports a choice in this repository. All were opened or confirmed in an official catalogue on 26 December 2026.

| Source | What it supports here | Type |
|---|---|---|
| Fredrikson, M., Jha, S. and Ristenpart, T. (2015). [Model inversion attacks that exploit confidence information and basic countermeasures](https://doi.org/10.1145/2810103.2813677). *ACM CCS 2015*. | The attack on the score, and rounding as a first defence | Peer-reviewed paper |
| Tramèr, F., Zhang, F., Juels, A., Reiter, M. K. and Ristenpart, T. (2016). [Stealing machine learning models via prediction APIs](https://www.usenix.org/conference/usenixsecurity16/technical-sessions/presentation/tramer). *USENIX Security 2016*. | Exact scores reveal more than intended | Peer-reviewed paper |
| Ramalingam, G. and Vaswani, K. (2013). [Fault tolerance via idempotence](https://doi.org/10.1145/2429069.2429100). *POPL 2013*, 249-262. | Retries as a method against failures | Peer-reviewed paper |
| Hand, D. J. and Henley, W. E. (1997). [Statistical classification methods in consumer credit scoring: a review](https://doi.org/10.1111/j.1467-985X.1997.00078.x). *Journal of the Royal Statistical Society A*, 160(3), 523-541. | Logistic regression as a normal choice in credit scoring | Peer-reviewed paper |
| Sculley, D. et al. (2015). [Hidden technical debt in machine learning systems](https://papers.nips.cc/paper/5656-hidden-technical-debt-in-machine-learning-systems). *NeurIPS 28*. | A small surface around the model | Peer-reviewed paper |
| Breck, E., Cai, S., Nielsen, E., Salib, M. and Sculley, D. (2017). [The ML test score: a rubric for ML production readiness and technical debt reduction](https://doi.org/10.1109/BigData.2017.8258038). *IEEE Big Data 2017*. | Tests for data, model and serving | Peer-reviewed paper |
| Mitchell, M. et al. (2019). [Model cards for model reporting](https://doi.org/10.1145/3287560.3287596). *FAT\* 2019*, 220-229. | What to publish with a model | Peer-reviewed paper |
| Helland, P. (2012). [Idempotence is not a medical condition](https://doi.org/10.1145/2160718.2160734). *Communications of the ACM*, 55(5). | Why messages arrive twice | Technical article |
| Potvin, R. and Levenberg, J. (2016). [Why Google stores billions of lines of code in a single repository](https://doi.org/10.1145/2854146). *Communications of the ACM*, 59(7). | Small commits straight to `main` | Technical article |
| Fielding, R. T. (2000). [Architectural styles and the design of network-based software architectures](https://ics.uci.edu/~fielding/pubs/dissertation/top.htm). University of California, Irvine. | Resources and the meaning of HTTP methods | PhD thesis |
| Cockburn, A. (2005). [Hexagonal architecture](https://alistair.cockburn.us/hexagonal-architecture/). | Rules apart from adapters | Technical article by the author of the pattern |
| Nygard, M. (2011). [Documenting architecture decisions](https://cognitect.com/blog/2011/11/15/documenting-architecture-decisions). | Format of the decision records | Technical article by the author of the format |
| [RFC 9457](https://doi.org/10.17487/RFC9457) (2023). *Problem details for HTTP APIs*. | One shape for all errors | IETF standard |
| [RFC 9562](https://doi.org/10.17487/RFC9562) (2024). *Universally unique identifiers (UUIDs)*. | Format of keys and ids | IETF standard |
| [RFC 2104](https://doi.org/10.17487/RFC2104) (1997). *HMAC: keyed-hashing for message authentication*. | Signature of the inputs | IETF document |
| IETF HTTPAPI working group. [The Idempotency-Key HTTP header field](https://datatracker.ietf.org/doc/draft-ietf-httpapi-idempotency-key-header/). | Name and use of the header | Internet-Draft, not yet a standard |
| [ISO/IEC/IEEE 42010:2022](https://www.iso.org/standard/74393.html). *Architecture description*. | Readers, concerns and views | Standard |
| [ISO/IEC 25010:2023](https://www.iso.org/standard/78176.html). *Product quality model*. | Names of the quality attributes | Standard |
| [ISO/IEC 42001:2023](https://www.iso.org/standard/42001). *AI management systems*. | Governance around the model | Standard |
| Brazil. [Law 13,709 of 14 August 2018 (LGPD)](https://www2.camara.leg.br/legin/fed/lei/2018/lei-13709-14-agosto-2018-787077-publicacaooriginal-156212-pl.html), article 20. | Reasons, and review of automated decisions | Law |
| Python Software Foundation. [pickle](https://docs.python.org/3/library/pickle.html), security warning. | Why pickle is refused | Official documentation |
| SQLite. [UPSERT](https://www.sqlite.org/lang_upsert.html). | Check and write in one step | Official documentation |
| AWS. [Condition expressions](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/Expressions.ConditionExpressions.html) and [time to live](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/TTL.html) in DynamoDB. | Conditional writes, and why the code checks the date | Official documentation |
| AWS. [GenerateMac](https://docs.aws.amazon.com/kms/latest/APIReference/API_GenerateMac.html) in KMS. | A signing key that nobody can copy | Official documentation |
| BIAN. [Customer Credit Rating](https://bian.org/semantic-apis/customer-credit-rating/). | The business capability served here | Banking reference model |
| Brown, S. [The C4 model](https://c4model.com). | Levels of the diagrams | Method, by its author |
| The Open Group. [The TOGAF Standard](https://www.opengroup.org/togaf). | Phase of each document | Framework |

From the author's own articles: [when to go down to the component diagram](https://dev.to/sophie-pyxis/c4-quando-vale-descer-ao-diagrama-de-componentes-afi) (in Portuguese) uses the same problem of a repeated request.
