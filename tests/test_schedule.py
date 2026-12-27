"""The rule from the assignment: the same technician slot must not be bookable twice."""

from concurrent.futures import ThreadPoolExecutor

import pytest
from psycopg.errors import UniqueViolation

from voice_agent import postgres_db


def test_database_refuses_a_double_booking(day):
    with pytest.raises(UniqueViolation, match="one_visit_per_technician_slot"):
        with postgres_db.connect() as conn:  # visit 1 already has technician 1 at 09-11
            conn.execute("UPDATE schedule SET technician_id = 1, slot = '09-11' WHERE visit_id = 2")


def test_two_calls_race_for_the_last_place(day):
    # 16-18 has one free technician. Two customers ask for it at the same moment.
    with ThreadPoolExecutor(2) as pool:
        results = list(pool.map(lambda visit_id: postgres_db.move_visit(visit_id, "16-18"), [1, 2]))
    assert sorted(results, key=str) == [None, "Suresh"]
