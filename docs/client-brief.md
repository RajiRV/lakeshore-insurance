# Lakeshore Mutual: client brief

**Client:** Lakeshore Mutual, a fictional auto and home insurer. Everything in this course (people, policies, claims) is synthetic.

## The problem
New claims wait too long. When a customer reports a loss (first notice of loss, FNOL), an adjuster spends about **45 minutes** reading the report, checking coverage in the policy wording, and typing it into the claims system. At busy times a new claim can wait up to **3 days** before anyone calls the customer back.

**Goal:** first contact within **24 hours**, without breaking any rules or getting coverage wrong.

## The people
| Person | Role | What they care about |
|---|---|---|
| Dana Okafor | VP of Claims, project sponsor | Faster first contact and a win for the board. AI character you pitch to. |
| John | Senior claims adjuster, main user | Less reading and retyping. AI character you interview. |
| Marcus Lee | IT security lead | No policyholder data leaves approved systems. |
| Elena Ruiz | Compliance and model risk | Explainable, monitored, fair AI. |
| Tom Becker | Claims system admin | Nothing can break the core claims system. |

## What the assistant will do
- Read new claim emails and forms
- Check coverage against the policy wording and cite the clause
- Sort claims into **fast-track** or **adjuster review**
- Draft the acknowledgment letter
- Create the claim in the claims system **after an adjuster approves**

## What it will not do
- Decide or settle a claim on its own
- Promise or make any payment
- Detect fraud (out of scope on purpose)

## Data you get
Policy wordings (auto and home), 200 sample claim emails, 10 historical claim files, a mock policy system and a mock claims system, and a 30-claim golden test set with expert-agreed answers.

## Escalation rules (the client's rules)
Any claim that mentions an injury, a possible total loss, an amount over **$25,000**, a lawyer or lawsuit, a complaint, or a vulnerable customer goes to an adjuster. So does any claim where coverage is not clearly confirmed, the policy number is missing or lapsed, or the report is too vague to act on.
