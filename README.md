# Voice AI Agent: confirm tomorrow's repair visits

A home-appliance repair service has 10 visits booked for tomorrow. This project "calls" each customer
(as a text simulation), confirms the visit, collects the details, fixes the schedule and hands difficult
cases to a human. All names, numbers and prices are mock data.

**Main idea: the LLM only understands what people say. Plain code makes every decision.**
So the same call always gives the same decision, every decision has a one-line reason, and the rules can
be tested without an LLM.

- [Results of the 8 test cases](results/test_case_results.md)
- [Integration design (one page)](docs/integration_design.md)
- [10 fine-tuning samples (JSONL)](data/training_samples.jsonl)

## Setup

You need Docker and Python 3.12.

```bash
python -m venv .venv
.venv\Scripts\activate            # Windows. On Mac or Linux: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env            # Mac or Linux: cp .env.example .env
```

Put a Gemini key and a LangSmith key in `.env`. Then:

```bash
docker compose up -d --wait
python main.py run
```

The last command runs all 8 test cases (plus 2 normal calls and the waiting list) and saves the output in `results/`.

| Command | What it does |
|---|---|
| `python main.py run` | the whole mock day, end to end |
| `python main.py call 7` | you play customer 7 by typing |
| `python main.py show` | the schedule and the human cases, read back from the databases |
| `python main.py demo-failure` | one call with a broken LLM, to show the failure path |
| `python -m pytest` | tests; they use keyword rules instead of the LLM, so no key is needed |

`run`, `call`, `demo-failure` and the tests all reset the mock data first. No API key? Set `LLM_MODE=offline` in `.env`
to try the flow with simple keyword rules.

## Flow

One run of the graph is one phone call. Boxes are LangGraph nodes, diamonds are conditional routes.

```mermaid
flowchart TD
    S([Start call]) --> C[Calling agent<br/>play 1/2/3 menu, save response]
    C --> R1{Which key?}
    R1 -- "wrong key or no answer, first time" --> C
    R1 -- "1, 3 or speech" --> D[Detail agent<br/>ask, listen, extract JSON]
    R1 -- "2, or second failure" --> X[Decision agent<br/>decide, update schedule, give reason]
    D --> R2{What is needed?}
    R2 -- "customer asked something" --> Q[Answer question<br/>RAG over FAQ and prices]
    R2 -- "missing, vague or slot full" --> D
    R2 -- "clear, or danger" --> X
    Q -- "follow-up needed" --> D
    Q -- "done" --> X
    X --> R3{Needs a human?}
    R3 -- yes --> H[Human handoff<br/>open a case with the context]
    R3 -- no --> M[Save call<br/>MongoDB]
    H --> M
    M --> E([End call])

    S2([After all calls]) --> W[Decision agent<br/>fill free slots from waiting list]
    W --> M2[Save decisions<br/>MongoDB]
```

| Agent | File | Job |
|---|---|---|
| Calling agent | `voice_agent/agents/calling.py` | plays the menu and saves every response, including wrong keys and no answer |
| Detail agent | `voice_agent/agents/detail.py` | turns Hindi or English replies into JSON, asks one follow-up per gap, answers questions with RAG |
| Decision agent | `voice_agent/agents/decision.py` | confirms, moves, releases or holds the slot, fills free slots, decides who needs a human |

The state they share is in `voice_agent/state.py`, and the graph is in `voice_agent/graph.py`.

### Decision rules, in order

| Situation | What happens to the slot | Human? |
|---|---|---|
| No answer twice, or wrong key twice | kept, marked `on_hold` | yes |
| Burning smell, smoke, shock | kept, `on_hold`; customer is told to switch the appliance off | **urgent** |
| "Do not call me again" | kept, `on_hold`; number is blocked from more calls | yes, by text message |
| LLM failed | kept, `on_hold` | yes |
| Cancelled | released to the waiting list | no |
| Not home tomorrow | released to the waiting list | yes, to fix a new day |
| Asks for a free slot | moved | only if a question is open |
| Confirms | `confirmed` | only if a question is open |
| Still unclear after a follow-up | kept, `on_hold` | yes |

`on_hold` means: keep the slot, but do not send the technician until a human has checked. Silence is never treated as a cancellation.

The waiting list is filled only after all calls. That way customers who already had a visit get first choice of free slots.
The customer who has waited longest and is home at that time gets the slot. These visits stay `booked`, not `confirmed`,
because nobody has phoned them yet.

### RAG

`data/faq.md` has 13 short sections; each one is a chunk. Search is hybrid: BM25 for exact words and Gemini embeddings
for meaning, merged with reciprocal rank fusion. The LLM sees the best 3 chunks and must return `found: true` or `false`.
If it is false, the agent says it does not know and a human gets the question. With 13 chunks an in-memory index is enough;
for thousands I would use pgvector.

### LLM

Gemini 3.5 Flash-Lite with "thinking" set to minimal, and Gemini 3.5 Flash as the backup. A caller cannot wait long for a
reply. In a quick test on one Hinglish sentence, Flash with default thinking hit a 50-second limit, Flash with minimal
thinking took 19 seconds, and Flash-Lite took 4 seconds with the same intent and slot.

## Why two databases

| Data | Database | Why |
|---|---|---|
| customers, technicians, visits, schedule | PostgreSQL | These are linked, and a mistake sends a technician to the wrong home. Foreign keys and transactions keep them correct. |
| waiting list | PostgreSQL | Giving a slot away changes the list, the visit and the schedule together. One transaction does all three or none. |
| call responses | PostgreSQL | Small rows with fixed columns that we count, for example "how many did not answer?" |
| transcripts | MongoDB | Each call has a different number of turns, and we always read it as one piece. |
| extracted JSON | MongoDB | Its fields will change as the prompt improves. No table migration is needed. |
| decision logs | MongoDB | Written once and never edited. Each kind of decision carries different extra data (FAQ results, human case). |

PostgreSQL is the truth. MongoDB explains how we got there. Both sides share `visit_id`.

### PostgreSQL schema

Full version: [`data/schema.sql`](data/schema.sql).

```text
customers      (id, name, phone UNIQUE, language, do_not_call)
technicians    (id, name)
visits         (id, customer_id -> customers, appliance, problem, landmark, status)
schedule       (id, visit_id UNIQUE -> visits, technician_id -> technicians, visit_date, slot)
waiting_list   (id, customer_id -> customers, appliance, available_slots, added_at, status)
call_responses (id, visit_id -> visits, attempt, result, raw_input, created_at)
```

The same technician slot cannot be booked twice, because the database refuses it:

```sql
CONSTRAINT one_visit_per_technician_slot UNIQUE (technician_id, visit_date, slot)
```

If two calls want the last place at the same moment, one gets it. The other gets a `UniqueViolation`, tries the next free
technician, and goes to a human if there is none. `tests/test_schedule.py` runs exactly this race.

### SQL query: tomorrow's schedule by technician

```sql
SELECT t.name AS technician, s.slot, c.name AS customer, v.appliance, v.status, v.landmark
FROM schedule s
JOIN technicians t ON t.id = s.technician_id
JOIN visits v      ON v.id = s.visit_id
JOIN customers c   ON c.id = v.customer_id
WHERE s.visit_date = CURRENT_DATE + 1
ORDER BY t.name, s.slot;
```

Run it directly: `docker compose exec postgres psql -U voice voice_agent`, then paste the query.

### Mongo query: cases sent to a human

```js
db.decision_logs.find(
  { needs_human: true },
  { _id: 0, customer: 1, action: 1, reason: 1, "human_case.priority": 1 }
).sort({ "human_case.priority": -1 })   // urgent first
```

Run it directly: `docker compose exec mongo mongosh voice_agent`, then paste the query.
Saved documents: [`results/mongo_sample_documents.json`](results/mongo_sample_documents.json).

## LangSmith traces

Each call is one trace, named after its test case.

- Successful call: [case 7, "How much will the repair cost?"](https://aws.smith.langchain.com/public/336ca1c8-28b3-44d6-a867-c586cd648933/r)
- Failed call (`python main.py demo-failure`): [the LLM is down](https://aws.smith.langchain.com/public/167ed7cf-02a6-4f13-ac2f-866a8ffa8c0f/r). The LLM step fails, the agent catches it, keeps the slot and
  sends the customer to a human.

## Fine-tuning samples

`data/training_samples.jsonl` has 10 examples in the chat format (system, user, assistant): 3 English, 3 Hindi and
4 Hinglish. The answers use the same JSON format as the app (`voice_agent/schemas.py`), and a test checks this.

## Limits

- Text only. `voice_agent/phone.py` has two methods, `speak` and `listen`; a Twilio or Exotel version would replace that file.
- Any technician can repair any appliance. Real data would need skills and travel time.
- One question per reply is answered.
- The schedule covers only tomorrow, so another day is fixed by a human.
