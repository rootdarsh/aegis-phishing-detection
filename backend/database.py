import json
import os
import sqlite3

DB_PATH = os.path.join(os.path.dirname(__file__), "aegis.db")


def _get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, timeout=5.0)
    conn.execute("PRAGMA journal_mode=WAL;")
    return conn


def init_db():
    conn = _get_conn()
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS scans (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            url TEXT NOT NULL,
            risk_score INTEGER NOT NULL,
            verdict TEXT NOT NULL,
            reasons TEXT,
            features TEXT,
            source TEXT DEFAULT 'chrome_extension',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_scans_verdict ON scans(verdict);")
    conn.commit()
    conn.close()


def log_scan(url: str, risk_score: int, verdict: str, reasons: list[str], features: dict, source: str = "chrome_extension"):
    conn = _get_conn()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO scans (url, risk_score, verdict, reasons, features, source)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        url,
        risk_score,
        verdict,
        json.dumps(reasons),
        json.dumps(features),
        source
    ))
    conn.commit()
    conn.close()


def log_scans_batch(records: list[dict], source: str = "chrome_extension"):
    """Persist an entire scan batch inside a single SQLite transaction."""
    if not records:
        return
    conn = _get_conn()
    cursor = conn.cursor()
    rows = [
        (
            r["url"],
            r["risk_score"],
            r["verdict"],
            json.dumps(r["reasons"]),
            json.dumps(r["features"]),
            source,
        )
        for r in records
    ]
    cursor.executemany("""
        INSERT INTO scans (url, risk_score, verdict, reasons, features, source)
        VALUES (?, ?, ?, ?, ?, ?)
    """, rows)
    conn.commit()
    conn.close()


def get_recent_scans(limit: int = 50):
    conn = _get_conn()
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, url, risk_score, verdict, reasons, source, created_at
        FROM scans
        ORDER BY id DESC
        LIMIT ?
    """, (limit,))
    rows = [dict(row) for row in cursor.fetchall()]
    conn.close()
    for row in rows:
        if row.get("reasons"):
            try:
                row["reasons"] = json.loads(row["reasons"])
            except Exception:
                pass
    return rows


def get_stats():
    conn = _get_conn()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT
            COUNT(*) AS total,
            SUM(CASE WHEN verdict = 'Safe' THEN 1 ELSE 0 END) AS safe_cnt,
            SUM(CASE WHEN verdict = 'Suspicious' THEN 1 ELSE 0 END) AS susp_cnt,
            SUM(CASE WHEN verdict = 'Dangerous' THEN 1 ELSE 0 END) AS dang_cnt
        FROM scans
    """)
    row = cursor.fetchone()
    conn.close()
    return {
        "total_scans": row[0] or 0,
        "safe_count": row[1] or 0,
        "suspicious_count": row[2] or 0,
        "dangerous_count": row[3] or 0,
    }


if __name__ == "__main__":
    init_db()
    print("AEGIS database initialized successfully at", DB_PATH)
