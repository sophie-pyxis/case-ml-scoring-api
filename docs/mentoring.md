# Mentoring guide: Serverless scoring API

Read the README first, answer alone, then compare with the decision records.

1. The model must become gradient boosting. Which decisions fall, and what replaces them?
2. A regulator asks why a customer was refused eight months ago. What can you answer with this design?
3. Traffic goes from 5 to 5,000 requests per second. What breaks first?
4. How would you release version 2 to 5% of the traffic?
5. Why is there no endpoint that lists every score?

## What a good answer has

| Level | Expect |
|---|---|
| Senior engineer | A correct solution, its tests and its failure modes |
| Principal engineer | The option refused, what breaks at ten times the volume, and the cost |
| Principal architect | Who owns the decision, when to revisit it, and what it forces on other teams |
