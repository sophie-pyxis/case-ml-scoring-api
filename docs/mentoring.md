**English** | [Português](pt-BR/mentoring.md)

# Mentoring guide

Read the README and run `make up`. Answer alone, then compare with the decision records. A good answer is short and names what it gives up.

## Senior engineer

1. **Two requests with the same key arrive at the same moment. Show in the code where one of them loses.**
   A good answer points at the condition inside the write, not at the read before it, and names the test that forces the race.
2. **Change `put_if_free` to read first and write later. Which test fails, and is it certain to fail on each run?**
   A good answer separates the forced race from the test with threads, which can pass by luck.
3. **Add a fifth input to the model. What do you have to change?**
   A good answer finds `INPUTS` in `train.py`, sees that checks, contract and console follow from the model file, and remembers the new version.

## Principal engineer

4. **Traffic goes from 5 to 5,000 requests per second. What breaks first?**
   A good answer separates laptop and cloud: SQLite has one writer; in AWS it checks the limits of API Gateway and KMS before DynamoDB, and it proposes a measurement.
5. **The signing key must be replaced. How do you do it without breaking retries?**
   A good answer keeps the old key for 90 days, tries both keys on a create, and says when the old one is deleted.
6. **How would you release version 2 of the model to 5% of the traffic?**
   A good answer chooses the group by client and key, so that a retry always meets the same model, and it names the measure that stops the release.
7. **An attacker is a valid client and sends 10,000 variations of one person. What do they learn?**
   A good answer sees that rounding is not enough and adds limits per person or per client.

## Principal architect

8. **A regulator asks why a customer was refused eight months ago. What can you answer with this design?**
   A good answer says: nothing after day 90. It asks who decides the retention, and separates the audit need from the operational store.
9. **Another team wants all scores for a dashboard. What do you offer?**
   A good answer refuses a list route, asks for the purpose, and proposes a separate dataset with its own legal basis, owner and access rules.
10. **Would you use this split into rules and adapters for a service with one database and no local version?**
    A good answer can be "no", with the cost of the port and the event that would change the answer.

## How to judge an answer

| Level | Expect |
|---|---|
| Senior engineer | A correct solution, its tests and its failure modes |
| Principal engineer | The option refused, what breaks at ten times the volume, and the cost |
| Principal architect | Who owns the decision, when to revisit it, and what it forces on other teams |

## The same idea in other repositories

Read the two decisions side by side. The idea is the same, and the reasons are not.

| Idea | Here | There |
|---|---|---|
| A retry has one effect | [0006](adr/0006-keys-belong-to-a-client.md) | [Azure references: the order is charged once](https://github.com/sophie-pyxis/azure-architecture-reference/blob/main/docs/adr/0005-outbox-key-and-delivery-limit.md) |
| Rules know no database and no cloud | [0005](adr/0005-rules-apart-from-adapters.md) | [Azure references: two ports and local emulators](https://github.com/sophie-pyxis/azure-architecture-reference/blob/main/docs/adr/0002-ports-and-local-emulators.md) |
| A person can contest the machine | [0008](adr/0008-reasons-with-every-score.md) | [Star rating: texts in doubt go to a person](https://github.com/sophie-pyxis/case-review-rating-nlp/blob/main/docs/adr/0008-abstain-when-in-doubt.md) |
| Data that is not kept cannot leak | [0004](adr/0004-little-personal-data.md) | [SOPA: collect the least data](https://github.com/sophie-pyxis/sopa-ontology-graph/blob/main/charter/principles/P4-least-data.md) |

**Compare.** This case keeps the key for 90 days and the Azure lab sends one to the payment provider. What decides how long a key must live?

Which level would each decision have in your company, and who would approve it? The [decision guide](https://github.com/sophie-pyxis/adr_hub/blob/main/docs/decision-guide.md) of ADR Hub helps you to answer.

The free course [Sopa Architecture Formation](https://sophie-pyxis.github.io/sopa-architecture-formation/#casos) lists the lessons that use this repository.
