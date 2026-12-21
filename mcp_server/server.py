"""FastMCP tools for employee lookups and helpdesk ticket creation."""

import os
from dotenv import load_dotenv
from datetime import date, datetime
from decimal import Decimal
from typing import Any

import psycopg
from psycopg.rows import dict_row
from mcp.server.fastmcp import FastMCP

load_dotenv()

mcp = FastMCP("hr-it-helpdesk")


def _json_value(value: Any) -> Any:
    """Convert common Postgres values to JSON-friendly values."""
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    if isinstance(value, Decimal):
        return float(value)
    return value


def _connect():
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        raise RuntimeError("DATABASE_URL is not configured")
    return psycopg.connect(database_url, row_factory=dict_row)


def _clean_row(row: dict[str, Any]) -> dict[str, Any]:
    return {key: _json_value(value) for key, value in row.items()}


@mcp.tool()
def get_employee_leave(employee_id: str) -> dict:
    """Return an employee's annual and sick leave balances."""
    with _connect() as conn, conn.cursor() as cur:
        cur.execute(
            """SELECT e.employee_id, lb.annual_days, lb.sick_days
               FROM employees e LEFT JOIN leave_balances lb USING (employee_id)
               WHERE e.employee_id = %s""",
            (employee_id,),
        )
        row = cur.fetchone()
    if row is None:
        return {"ok": False, "error": "employee_not_found", "employee_id": employee_id}
    return {"ok": True, "employee_id": row["employee_id"],
            "annual_days": _json_value(row["annual_days"]),
            "sick_days": _json_value(row["sick_days"])}


@mcp.tool()
def get_employee_assets(employee_id: str) -> dict:
    """Return assets assigned to an employee."""
    with _connect() as conn, conn.cursor() as cur:
        cur.execute("SELECT employee_id FROM employees WHERE employee_id = %s", (employee_id,))
        if cur.fetchone() is None:
            return {"ok": False, "error": "employee_not_found", "employee_id": employee_id}
        cur.execute(
            """SELECT asset_id, asset_type, make_model, serial_number, assigned_at, asset_status
               FROM it_assets WHERE employee_id = %s ORDER BY asset_id""",
            (employee_id,),
        )
        rows = cur.fetchall()
    return {"ok": True, "employee_id": employee_id, "assets": [_clean_row(row) for row in rows]}


@mcp.tool()
def get_employee_profile(employee_id: str) -> dict:
    """Return basic directory information for an employee."""
    with _connect() as conn, conn.cursor() as cur:
        cur.execute(
            """SELECT employee_id, full_name, email, department, manager_employee_id, employment_status
               FROM employees WHERE employee_id = %s""",
            (employee_id,),
        )
        row = cur.fetchone()
    if row is None:
        return {"ok": False, "error": "employee_not_found", "employee_id": employee_id}
    return {"ok": True, "employee": _clean_row(row)}


@mcp.tool()
def create_ticket(employee_id: str, category: str, summary: str) -> dict:
    """Create a helpdesk ticket for a known employee."""
    category = category.strip().title()
    summary = summary.strip()
    if not summary:
        return {"ok": False, "error": "summary_required"}
    if category not in {"Hr", "It", "Facilities", "Other"}:
        return {"ok": False, "error": "invalid_category", "allowed_categories": ["HR", "IT", "Facilities", "Other"]}
    category = {"Hr": "HR", "It": "IT"}.get(category, category)

    with _connect() as conn, conn.cursor() as cur:
        cur.execute("SELECT 1 FROM employees WHERE employee_id = %s", (employee_id,))
        if cur.fetchone() is None:
            return {"ok": False, "error": "employee_not_found", "employee_id": employee_id}
        cur.execute(
            """INSERT INTO tickets (employee_id, category, subject, description)
               VALUES (%s, %s, %s, %s)
               RETURNING ticket_id, employee_id, category, priority, subject, status, created_at""",
            (employee_id, category, summary, summary),
        )
        row = cur.fetchone()
    return {"ok": True, "ticket": _clean_row(row)}


if __name__ == "__main__":
    mcp.run()
