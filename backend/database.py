import os
from contextlib import contextmanager
from pathlib import Path
from unicodedata import normalize

import pymysql
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")


@contextmanager
def session():
    connection = pymysql.connect(
        host=os.getenv("DB_HOST", "127.0.0.1"),
        port=int(os.getenv("DB_PORT", "3306")),
        user=os.getenv("DB_USER", "warehouse_app"),
        password=os.getenv("DB_PASSWORD", ""),
        database=os.getenv("DB_NAME", "supply_chain_g3_workspaces"),
        charset="utf8mb4",
        cursorclass=pymysql.cursors.DictCursor,
        connect_timeout=5,
    )
    try:
        with connection.cursor() as cursor:
            yield cursor
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def rows(sql, params=()):
    with session() as cursor:
        cursor.execute(sql, params)
        return cursor.fetchall()


def lock_workspace(cursor, wid):
    cursor.execute("SELECT workspace_id FROM workspace WHERE workspace_id = %s FOR UPDATE", (wid,))
    cursor.fetchone()


def catalog_name_key(name):
    return normalize("NFC", name.strip().casefold())


def catalog_name_keys(cursor, wid, table, exclude_id=None):
    if table not in ("warehouse", "supplier"):
        raise ValueError("Unsupported named catalog")
    cursor.execute(
        f"SELECT {table}_name AS name FROM {table} "
        f"WHERE workspace_id = %s AND (%s IS NULL OR {table}_id <> %s)",
        (wid, exclude_id, exclude_id),
    )
    return {catalog_name_key(row["name"]) for row in cursor.fetchall()}


def warehouse_capacity(cursor, wid, warehouse_id=None):
    cursor.execute("""
        SELECT w.warehouse_id, w.capacity, COALESCE(SUM(i.quantity_on_hand), 0) AS stock
        FROM warehouse w LEFT JOIN inventory i
          ON i.workspace_id = w.workspace_id AND i.warehouse_id = w.warehouse_id
        WHERE w.workspace_id = %s AND (%s IS NULL OR w.warehouse_id = %s)
        GROUP BY w.workspace_id, w.warehouse_id, w.capacity
    """, (wid, warehouse_id, warehouse_id))
    return cursor.fetchall()
