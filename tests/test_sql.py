import re
from decimal import Decimal
from pathlib import Path

import psycopg
import pytest
from psycopg.rows import dict_row


ROOT = Path(__file__).resolve().parents[1]


def _query_section(sql: str, letter: str) -> str:
    match = re.search(
        rf"(?ms)^-- {letter}\..*?^\s*(SELECT\b.*?;)",
        sql,
    )
    assert match is not None, f"Query section {letter} is missing"
    return match.group(1)


def test_reporting_queries_and_database_constraints(seeded_database: str) -> None:
    sql = (ROOT / "queries.sql").read_text(encoding="utf-8")

    with psycopg.connect(seeded_database, row_factory=dict_row) as connection:
        pending_rows = connection.execute(
            _query_section(sql, "A"), prepare=False
        ).fetchall()
        monthly_rows = connection.execute(
            _query_section(sql, "B"), prepare=False
        ).fetchall()
        no_transfer_rows = connection.execute(
            _query_section(sql, "C"), prepare=False
        ).fetchall()

    assert {row["transfer_id"] for row in pending_rows} == {1, 2, 8}
    monthly_by_customer = {row["customer_id"]: row for row in monthly_rows}
    assert monthly_rows[0]["customer_id"] == 2
    assert monthly_by_customer[2]["monthly_transfer_amount"] == Decimal("1576.67")
    assert monthly_by_customer[2]["monthly_fees"] == Decimal("49.00")
    assert monthly_by_customer[3]["monthly_transfer_amount"] == Decimal("0.00")
    assert [row["id"] for row in no_transfer_rows] == [3]


@pytest.mark.parametrize(
    "values",
    [
        (1, 1, Decimal("9.99"), Decimal("2.00"), Decimal("11.99"), "PENDING"),
        (1, 1, Decimal("1000.01"), Decimal("30.00"), Decimal("1030.01"), "PENDING"),
        (1, 1, Decimal("100.00"), Decimal("1.99"), Decimal("101.99"), "PENDING"),
        (1, 1, Decimal("100.00"), Decimal("3.00"), Decimal("104.00"), "PENDING"),
        (1, 1, Decimal("10.00"), Decimal("2.00"), Decimal("12.00"), "UNKNOWN"),
        (1, 3, Decimal("10.00"), Decimal("2.00"), Decimal("12.00"), "PENDING"),
    ],
)
def test_database_rejects_invalid_transfer_rows(
    seeded_database: str,
    values: tuple[int, int, Decimal, Decimal, Decimal, str],
) -> None:
    with pytest.raises(psycopg.IntegrityError):
        with psycopg.connect(seeded_database) as connection:
            connection.execute(
                """
                INSERT INTO transfers
                    (customer_id, recipient_id, amount, fee, total, status)
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                values,
            )