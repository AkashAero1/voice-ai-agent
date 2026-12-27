# Integration design: adding the voice agent to an existing booking platform

The booking platform stays the owner of bookings. The voice agent is a separate service that reads tomorrow's visits,
makes the calls and sends back the result.

```mermaid
flowchart LR
    subgraph Platform[Existing booking platform]
        API[Booking API]
        DASH[Staff dashboard]
    end
    subgraph Agent[Voice agent service]
        SCH[Scheduler, 5 PM daily] --> Q[(Call queue)]
        Q --> G[LangGraph agents]
        HOOK[Webhook receiver] --> G
        G --> PG[(PostgreSQL)]
        G --> MG[(MongoDB)]
        PG --> OUT[Outbox sender]
    end
    TEL[Twilio or Exotel]

    API -- "1 GET visits" --> SCH
    G -- "2 start call" --> TEL
    TEL -- "3 key, speech, call status" --> HOOK
    OUT -- "4 PATCH visit" --> API
    OUT -- "5 human case" --> DASH
    API -- "6 visit changed" --> HOOK
```

## APIs and webhooks

| # | Call | Purpose |
|---|---|---|
| 1 | `GET /visits?date=tomorrow&status=booked` | load visits, technicians and the waiting list |
| 2 | Telephony `POST /calls` | dial the customer; skipped if `do_not_call` is set or it is outside 9 AM to 8 PM |
| 3 | `POST /webhooks/telephony` | key pressed, speech text, no answer, busy, hung up |
| 4 | `PATCH /visits/{id}` with status, slot, technician, version | write the decision back |
| 5 | `POST /cases` with priority, reason, transcript link | show the case to staff; urgent ones also send an alert |
| 6 | `POST /webhooks/booking` | `visit.created`, `visit.updated`, `visit.cancelled` made by staff during the calls |

Every webhook is checked by its signature, saved, answered with `200` at once and processed afterwards.

## Tables added to the ones in this project

| Table | Columns | Why |
|---|---|---|
| `external_ids` | visit_id, platform_visit_id, version | links our visit to theirs and spots old data |
| `calls` | id, visit_id, provider_call_id UNIQUE, status, attempt, next_try_at | tracks real calls and retries |
| `webhook_events` | event_id PRIMARY KEY, payload, processed_at | the same event arriving twice is ignored |
| `outbox` | id, target, payload, tries, sent_at | updates still waiting to reach the platform |

## When something fails

| Failure | What we do |
|---|---|
| Customer busy or no answer | try again after 30 minutes, then a human case; the slot is kept |
| Call drops in the middle | keep what was saved, call back once, then a human |
| Webhook arrives twice or late | `event_id` is the primary key, so the second copy does nothing |
| Booking API is down | the decision and an outbox row are saved in one transaction; the sender retries 1, 5, then 30 minutes later |
| Staff changed the visit during the call | `PATCH` carries the version; on `409 Conflict` we reload the visit and send it to a human |
| Two calls want the same slot | the unique constraint lets one win; the other is offered another slot |
| LLM or speech service is down | second model, then a human; the slot is never changed on a guess |
| MongoDB is down | the PostgreSQL result stands; the transcript is queued and saved later |

**Watch:** answer rate, share of calls sent to a human, urgent cases open for more than 15 minutes, outbox rows older than 10 minutes.

**Privacy:** the customer hears that the call is automated, phone numbers are masked in LangSmith traces, transcripts are deleted
after 90 days, and `do_not_call` is checked before every dial.
