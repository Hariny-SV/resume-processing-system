"""Verify database contents after an ingestion run."""
import os
import mysql.connector
from dotenv import load_dotenv

load_dotenv()


def verify():
    conn = mysql.connector.connect(
        host=os.getenv("MYSQL_HOST"),
        port=int(os.getenv("MYSQL_PORT")),
        database=os.getenv("MYSQL_DATABASE"),
        user=os.getenv("MYSQL_USER"),
        password=os.getenv("MYSQL_PASSWORD"),
    )
    cur = conn.cursor(dictionary=True)

    print("\n" + "=" * 70)
    print("DATABASE VERIFICATION")
    print("=" * 70)

    # ── counts ────────────────────────────────────────
    print("\n[1] ROW COUNTS:")
    for tbl in ("resumes", "extracted_resume_data", "resume_skills"):
        cur.execute(f"SELECT COUNT(*) as cnt FROM {tbl}")
        print(f"    {tbl:30s} {cur.fetchone()['cnt']}")

    cur.execute("SELECT COUNT(*) as cnt FROM resumes")
    if cur.fetchone()["cnt"] == 0:
        print("\n  ⚠  No data in database yet.")
        conn.close()
        return

    # ── sample resume row ─────────────────────────────
    print("\n[2] SAMPLE – resumes:")
    cur.execute("SELECT resume_id, candidate_id, file_type, file_path FROM resumes LIMIT 1")
    row = cur.fetchone()
    if row:
        for k, v in row.items():
            print(f"    {k:20s} {v}")

    # ── sample extracted row ──────────────────────────
    print("\n[3] SAMPLE – extracted_resume_data:")
    cur.execute(
        "SELECT resume_id, candidate_id, name, email, phone, score "
        "FROM extracted_resume_data LIMIT 1"
    )
    row = cur.fetchone()
    if row:
        for k, v in row.items():
            print(f"    {k:20s} {v}")

    # ── sample skills ─────────────────────────────────
    print("\n[4] SAMPLE – resume_skills (first 10):")
    cur.execute("SELECT skill FROM resume_skills LIMIT 10")
    for r in cur.fetchall():
        print(f"    - {r['skill']}")

    print("\n" + "=" * 70)
    print("✓ Data exists in database")
    print("=" * 70 + "\n")
    conn.close()


if __name__ == "__main__":
    try:
        verify()
    except Exception as e:
        print(f"\nERROR: {e}")
        import traceback
        traceback.print_exc()