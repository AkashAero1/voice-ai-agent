"""All PostgreSQL reads and writes: customers, visits, schedule, waiting list, call responses."""

from datetime import datetime, timedelta, timezone

import psycopg
from psycopg.errors import UniqueViolation
from psycopg.rows import dict_row

from voice_agent import seed_data
from voice_agent.config import POSTGRES_URL, ROOT, tomorrow


def connect():
    # "with connect() as conn" commits at the end, or rolls back if there was an error.
    return psycopg.connect(POSTGRES_URL, row_factory=dict_row, connect_timeout=5)


def reset_and_seed() -> None:
    """Drop everything and load the mock day again, so every run starts the same."""
    with connect() as conn:
        conn.execute((ROOT / "data" / "schema.sql").read_text(encoding="utf-8"))
        for tech_id, name in seed_data.TECHNICIANS:
            conn.execute("INSERT INTO technicians VALUES (%s, %s)", (tech_id, name))
        for v in seed_data.VISITS:
            customer_id = _add_customer(conn, v["name"], f"+91-00000-{v['id']:05d}", v["language"])
            conn.execute("INSERT INTO visits (id, customer_id, appliance) VALUES (%s, %s, %s)",
                         (v["id"], customer_id, v["appliance"]))
            conn.execute("INSERT INTO schedule (visit_id, technician_id, visit_date, slot) VALUES (%s, %s, %s, %s)",
                         (v["id"], v["technician"], tomorrow(), v["slot"]))
        # The visits above set their own ids, so move the id counter past them.
        conn.execute("SELECT setval(pg_get_serial_sequence('visits', 'id'), (SELECT max(id) FROM visits))")
        start = datetime.now(timezone.utc) - timedelta(days=3)
        for i, w in enumerate(seed_data.WAITING_LIST):
            customer_id = _add_customer(conn, w["name"], f"+91-00001-{i:05d}", w["language"])
            conn.execute(
                "INSERT INTO waiting_list (customer_id, appliance, available_slots, added_at) VALUES (%s, %s, %s, %s)",
                (customer_id, w["appliance"], w["available_slots"], start + timedelta(hours=i)))


def _add_customer(conn, name, phone, language) -> int:
    row = conn.execute("INSERT INTO customers (name, phone, language) VALUES (%s, %s, %s) RETURNING id",
                       (name, phone, language)).fetchone()
    return row["id"]


def get_visit(visit_id: int) -> dict:
    with connect() as conn:
        return conn.execute(
            """SELECT v.id, v.appliance, v.status, c.id AS customer_id, c.name AS customer, c.language,
                      c.do_not_call, s.slot, t.name AS technician
               FROM visits v JOIN customers c ON c.id = v.customer_id
               LEFT JOIN schedule s ON s.visit_id = v.id
               LEFT JOIN technicians t ON t.id = s.technician_id
               WHERE v.id = %s""", (visit_id,)).fetchone()


def save_call_response(visit_id: int, attempt: int, result: str, raw_input: str | None) -> None:
    with connect() as conn:
        conn.execute("INSERT INTO call_responses (visit_id, attempt, result, raw_input) VALUES (%s, %s, %s, %s)",
                     (visit_id, attempt, result, raw_input))


def update_visit(visit_id: int, status: str, problem: str | None = None, landmark: str | None = None) -> None:
    with connect() as conn:
        conn.execute("""UPDATE visits SET status = %s, problem = COALESCE(%s, problem),
                        landmark = COALESCE(%s, landmark) WHERE id = %s""",
                     (status, problem, landmark, visit_id))


def set_do_not_call(customer_id: int) -> None:
    with connect() as conn:
        conn.execute("UPDATE customers SET do_not_call = TRUE WHERE id = %s", (customer_id,))


def free_technician_slots() -> list[dict]:
    """Every (slot, technician) pair for tomorrow that has no row in the schedule."""
    with connect() as conn:
        return conn.execute(
            """SELECT slots.slot, t.id AS technician_id, t.name AS technician
               FROM technicians t
               CROSS JOIN unnest(ARRAY['09-11', '11-13', '14-16', '16-18']) AS slots(slot)
               LEFT JOIN schedule s ON s.technician_id = t.id AND s.slot = slots.slot AND s.visit_date = %s
               WHERE s.id IS NULL
               ORDER BY slots.slot, t.id""", (tomorrow(),)).fetchall()


def release_slot(visit_id: int) -> None:
    with connect() as conn:
        conn.execute("DELETE FROM schedule WHERE visit_id = %s", (visit_id,))


def move_visit(visit_id: int, slot: str) -> str | None:
    """Move a visit to any free technician in the new slot. Returns their name, or None if full.

    Another call may take the slot between our check and our write. Then the unique
    constraint raises UniqueViolation, and we simply try the next free technician.
    """
    for free in free_technician_slots():
        if free["slot"] != slot:
            continue
        try:
            with connect() as conn:
                conn.execute("UPDATE schedule SET technician_id = %s, slot = %s WHERE visit_id = %s",
                             (free["technician_id"], slot, visit_id))
            return free["technician"]
        except UniqueViolation:
            continue
    return None


def give_slot_to_waiting_customer(free: dict) -> dict | None:
    """Book one free slot for the customer who has waited longest and is home at that time."""
    with connect() as conn:  # one transaction: the visit, the slot and the list change together
        waiting = conn.execute(
            """SELECT w.id, w.customer_id, w.appliance, c.name AS customer
               FROM waiting_list w JOIN customers c ON c.id = w.customer_id
               WHERE w.status = 'waiting' AND NOT c.do_not_call AND %s = ANY(w.available_slots)
               ORDER BY w.added_at LIMIT 1 FOR UPDATE OF w""", (free["slot"],)).fetchone()
        if waiting is None:
            return None
        visit = conn.execute("INSERT INTO visits (customer_id, appliance) VALUES (%s, %s) RETURNING id",
                             (waiting["customer_id"], waiting["appliance"])).fetchone()
        conn.execute("INSERT INTO schedule (visit_id, technician_id, visit_date, slot) VALUES (%s, %s, %s, %s)",
                     (visit["id"], free["technician_id"], tomorrow(), free["slot"]))
        conn.execute("UPDATE waiting_list SET status = 'scheduled' WHERE id = %s", (waiting["id"],))
        return {"visit_id": visit["id"], "customer": waiting["customer"]}


def still_waiting() -> list[dict]:
    with connect() as conn:
        return conn.execute(
            """SELECT c.name AS customer, w.available_slots FROM waiting_list w
               JOIN customers c ON c.id = w.customer_id WHERE w.status = 'waiting' ORDER BY w.added_at""").fetchall()


def schedule_by_technician() -> list[dict]:
    with connect() as conn:
        return conn.execute((ROOT / "queries" / "schedule_by_technician.sql").read_text(encoding="utf-8")).fetchall()
