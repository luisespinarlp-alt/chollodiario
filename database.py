import sqlite3
import os
from datetime import datetime

# Vercel usa /tmp para escritura; en local usamos el directorio del proyecto
_is_vercel = os.getenv("VERCEL") == "1"
DB_PATH = "/tmp/chollodiario.db" if _is_vercel else os.path.join(os.path.dirname(os.path.abspath(__file__)), "chollodiario.db")


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_conn()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS deals (
            id               INTEGER PRIMARY KEY AUTOINCREMENT,
            title            TEXT    NOT NULL,
            description      TEXT    DEFAULT '',
            original_price   REAL,
            sale_price       REAL    NOT NULL,
            discount_pct     INTEGER DEFAULT 0,
            image_url        TEXT    DEFAULT '',
            affiliate_url    TEXT    NOT NULL,
            source           TEXT    NOT NULL,
            category         TEXT    DEFAULT 'general',
            rating           REAL    DEFAULT 0,
            reviews_count    INTEGER DEFAULT 0,
            expires_at       TEXT,
            created_at       TEXT    DEFAULT (datetime('now')),
            published_telegram INTEGER DEFAULT 0,
            active           INTEGER DEFAULT 1
        )
    """)
    conn.execute("""
        CREATE INDEX IF NOT EXISTS idx_deals_active_created
        ON deals (active, created_at DESC)
    """)
    conn.commit()
    conn.close()


def add_deal(deal: dict) -> int:
    conn = get_conn()
    cur = conn.execute("""
        INSERT INTO deals
            (title, description, original_price, sale_price, discount_pct,
             image_url, affiliate_url, source, category, rating, reviews_count, expires_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        deal["title"],
        deal.get("description", ""),
        deal.get("original_price"),
        deal["sale_price"],
        deal.get("discount_pct", 0),
        deal.get("image_url", ""),
        deal["affiliate_url"],
        deal["source"],
        deal.get("category", "general"),
        deal.get("rating", 0),
        deal.get("reviews_count", 0),
        deal.get("expires_at"),
    ))
    deal_id = cur.lastrowid
    conn.commit()
    conn.close()
    return deal_id


def get_deals(category: str = None, source: str = None, limit: int = 50) -> list:
    conn = get_conn()
    conditions = ["active = 1"]
    params: list = []
    if category:
        conditions.append("category = ?")
        params.append(category)
    if source:
        conditions.append("source = ?")
        params.append(source)
    query = (
        "SELECT * FROM deals WHERE "
        + " AND ".join(conditions)
        + " ORDER BY created_at DESC LIMIT ?"
    )
    params.append(limit)
    rows = [dict(r) for r in conn.execute(query, params).fetchall()]
    conn.close()
    return rows


def get_deal(deal_id: int) -> dict | None:
    conn = get_conn()
    row = conn.execute("SELECT * FROM deals WHERE id = ?", (deal_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def get_flash_deals(limit: int = 6) -> list:
    conn = get_conn()
    rows = conn.execute(
        "SELECT * FROM deals WHERE active = 1 AND discount_pct >= 40 "
        "ORDER BY discount_pct DESC LIMIT ?", (limit,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_top_deals(limit: int = 3) -> list:
    conn = get_conn()
    rows = conn.execute(
        "SELECT * FROM deals WHERE active = 1 AND rating >= 4.5 "
        "ORDER BY reviews_count DESC LIMIT ?", (limit,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_unpublished_deals() -> list:
    conn = get_conn()
    rows = conn.execute(
        "SELECT * FROM deals WHERE published_telegram = 0 AND active = 1 "
        "ORDER BY discount_pct DESC"
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def mark_published_telegram(deal_id: int):
    conn = get_conn()
    conn.execute("UPDATE deals SET published_telegram = 1 WHERE id = ?", (deal_id,))
    conn.commit()
    conn.close()


def deal_exists(affiliate_url: str) -> bool:
    conn = get_conn()
    row = conn.execute(
        "SELECT id FROM deals WHERE affiliate_url = ? AND active = 1", (affiliate_url,)
    ).fetchone()
    conn.close()
    return row is not None


def deactivate_old_deals(hours: int = 72):
    conn = get_conn()
    conn.execute(
        "UPDATE deals SET active = 0 "
        "WHERE created_at < datetime('now', ?) AND active = 1",
        (f"-{hours} hours",),
    )
    conn.commit()
    conn.close()


def get_stats() -> dict:
    conn = get_conn()
    total    = conn.execute("SELECT COUNT(*) FROM deals WHERE active = 1").fetchone()[0]
    today    = conn.execute(
        "SELECT COUNT(*) FROM deals WHERE active = 1 AND date(created_at) = date('now')"
    ).fetchone()[0]
    by_source = {
        row[0]: row[1]
        for row in conn.execute(
            "SELECT source, COUNT(*) FROM deals WHERE active = 1 GROUP BY source"
        ).fetchall()
    }
    conn.close()
    return {"total": total, "today": today, "by_source": by_source}
