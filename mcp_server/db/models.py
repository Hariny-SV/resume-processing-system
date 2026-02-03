"""
DB model layer – every SQL statement the MCP server executes lives here.

  fetch_resume_base64      →  SELECT from resumes
  save_extracted_resume    →  UPSERT extracted_resume_data + INSERT resume_skills
"""

import sys
import json
from typing import Dict, Any


class ResumeDB:

    # --------------------------------------------------
    # fetch base64
    # --------------------------------------------------
    @staticmethod
    def fetch_resume_base64(conn, resume_id: str) -> str:
        cur = conn.cursor()
        cur.execute(
            "SELECT resume_base64 FROM resumes WHERE resume_id = %s",
            (resume_id,),
        )
        row = cur.fetchone()
        cur.close()

        if not row or not row[0]:
            raise RuntimeError(f"No base64 in DB for resume_id={resume_id}")
        return row[0]

    # --------------------------------------------------
    # save extracted data + normalised skills
    # --------------------------------------------------
    @staticmethod
    def save_extracted_resume(
        conn,
        resume_id: str,
        candidate_id: str,
        extracted_data: Dict[str, Any],
        temp_file_path: str,
    ) -> bool:

        cur = conn.cursor()

        # ── extracted_resume_data ─────────────────────
        cur.execute(
            """
            INSERT INTO extracted_resume_data
                (resume_id, candidate_id, name, email, phone,
                 education, experience, skills, summary, score, temp_file_path)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
                candidate_id   = VALUES(candidate_id),
                name           = VALUES(name),
                email          = VALUES(email),
                phone          = VALUES(phone),
                education      = VALUES(education),
                experience     = VALUES(experience),
                skills         = VALUES(skills),
                summary        = VALUES(summary),
                score          = VALUES(score),
                temp_file_path = VALUES(temp_file_path)
            """,
            (
                resume_id,
                candidate_id,
                extracted_data.get("name", ""),
                extracted_data.get("email", ""),
                extracted_data.get("phone", ""),
                json.dumps(extracted_data.get("education", [])),
                json.dumps(extracted_data.get("experience", [])),
                json.dumps(extracted_data.get("skills", [])),
                extracted_data.get("summary", ""),
                float(extracted_data.get("score", 0.0)),
                temp_file_path,
            ),
        )
        print(f"[MCP-DB] extracted_resume_data upserted – {resume_id}", file=sys.stderr)

        # ── resume_skills  (one row per skill) ────────
        skills = [str(s).strip() for s in extracted_data.get("skills", []) if str(s).strip()]
        if skills:
            # wipe old skills for this resume, then batch-insert fresh
            cur.execute("DELETE FROM resume_skills WHERE resume_id = %s", (resume_id,))
            cur.executemany(
                "INSERT INTO resume_skills (resume_id, skill) VALUES (%s, %s)",
                [(resume_id, sk) for sk in skills],
            )
            print(f"[MCP-DB] {len(skills)} skills inserted – {resume_id}", file=sys.stderr)

        cur.close()
        return True