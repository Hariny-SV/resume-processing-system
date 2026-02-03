"""
ResumeAgent – orchestrates the full 9-step ingestion pipeline.

FLOW (do not change order):
  1  Fetch base64 from JobDiva
  2  Detect file type from magic bytes
  3  Save PERMANENT decoded file  →  resumes/<id>.<pdf|docx|doc>
  4  Save base64 to MySQL         →  resumes table  (source of truth)
  5  Re-fetch base64 FROM MySQL   →  enforces DB as source of truth
  6  Save TEMP base64 text file   →  temp/<id>_temp.base64
  7  Read temp file → decode in memory → extract text (pdfminer / python-docx)
  8  OpenAI structured extraction
  9  Save extracted data via MCP  →  extracted_resume_data + resume_skills
"""

import os
import sys
import base64
import io
import mysql.connector
from dotenv import load_dotenv

load_dotenv()

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from resume_agent.extractors.openai_extractor import OpenAIResumeExtractor
from resume_agent.integrations.jobdiva_client import JobDivaClient
from resume_agent.file_storage import FileStorageConfig


class ResumeAgent:

    def __init__(self):
        if not os.getenv("OPENAI_API_KEY"):
            raise RuntimeError("OPENAI_API_KEY not set")
        if not os.getenv("MYSQL_HOST"):
            raise RuntimeError("MYSQL env vars not set")

        self.extractor = OpenAIResumeExtractor()
        self.jobdiva   = JobDivaClient()
        FileStorageConfig.initialize_directories()

        print("\n" + "=" * 60)
        print("RESUME AGENT INITIALIZED")
        print("=" * 60 + "\n")

    # ==================================================
    # FILE TYPE DETECTION  (magic-byte sniff)
    # ==================================================

    @staticmethod
    def _detect_file_type(base64_content: str) -> str:
        try:
            # Only need first ~16 bytes worth of base64 to sniff magic bytes
            decoded = base64.b64decode(base64_content[:100])
            if decoded[:4] == b"%PDF":
                return "pdf"
            if decoded[:2] == b"PK":                          # zip → docx
                return "docx"
            if decoded[:4] == b"\xd0\xcf\x11\xe0":           # OLE2 → doc
                return "doc"
            return "pdf"                                      # default fallback
        except Exception:
            return "pdf"

    # ==================================================
    # TEXT EXTRACTION  (in-memory, nothing written to disk)
    # ==================================================

    @staticmethod
    def _extract_text_from_base64(base64_content: str, file_type: str) -> str:
        """
        Decode base64 → bytes in memory → extract text.
        Supports pdf (pdfminer) and docx (python-docx).
        Nothing is written to disk here.
        """
        raw_bytes = base64.b64decode(base64_content)

        if file_type == "pdf":
            from pdfminer.high_level import extract_text as pdf_extract
            text = pdf_extract(io.BytesIO(raw_bytes))
            return text or ""

        if file_type in ("docx",):
            from docx import Document as DocxDocument
            doc = DocxDocument(io.BytesIO(raw_bytes))
            return "\n".join(p.text for p in doc.paragraphs)

        if file_type == "doc":
            # python-docx can't read legacy .doc
            # Best-effort: try pdfminer (will fail gracefully)
            print("[AGENT] WARNING: .doc format – falling back to pdfminer (may be empty)")
            from pdfminer.high_level import extract_text as pdf_extract
            try:
                return pdf_extract(io.BytesIO(raw_bytes)) or ""
            except Exception:
                return ""

        return ""

    # ==================================================
    # DB  –  direct MySQL  (base64 in / out only)
    # ==================================================

    @staticmethod
    def _db_connect():
        return mysql.connector.connect(
            host=os.getenv("MYSQL_HOST"),
            port=int(os.getenv("MYSQL_PORT")),
            database=os.getenv("MYSQL_DATABASE"),
            user=os.getenv("MYSQL_USER"),
            password=os.getenv("MYSQL_PASSWORD"),
        )

    def save_base64_to_db(self, resume_id, candidate_id, base64_data, file_type, file_path):
        """Step 4 – upsert into resumes table."""
        print("[AGENT] Saving base64 to DB …")
        conn = self._db_connect()
        cur  = conn.cursor()
        cur.execute(
            """
            INSERT INTO resumes (resume_id, candidate_id, resume_base64, file_type, file_path)
            VALUES (%s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
                resume_base64 = VALUES(resume_base64),
                file_type     = VALUES(file_type),
                file_path     = VALUES(file_path)
            """,
            (resume_id, candidate_id, base64_data, file_type, file_path),
        )
        conn.commit()
        cur.close()
        conn.close()
        print("[AGENT] Base64 saved to DB ✓")

    def fetch_base64_from_db(self, resume_id) -> str:
        """Step 5 – always re-read from DB (source of truth)."""
        print(f"[AGENT] Re-fetching base64 FROM DB for {resume_id} …")
        conn = self._db_connect()
        cur  = conn.cursor()
        cur.execute("SELECT resume_base64 FROM resumes WHERE resume_id = %s", (resume_id,))
        row  = cur.fetchone()
        cur.close()
        conn.close()
        if not row:
            raise RuntimeError(f"Resume {resume_id} not found in DB")
        print("[AGENT] Base64 fetched from DB ✓")
        return row[0]

    # ==================================================
    # MCP  –  extracted data only
    # ==================================================

    async def _save_extracted_via_mcp(self, resume_id, candidate_id, extracted_data, temp_file_path):
        """Step 9 – spin up MCP server subprocess, call save tool."""
        print("[AGENT] Saving extracted data via MCP …")

        params = StdioServerParameters(
            command="python",
            args=["-m", "mcp_server.server"],
        )

        async with stdio_client(params) as (read_stream, write_stream):
            async with ClientSession(read_stream, write_stream) as session:
                await session.initialize()
                await session.call_tool(
                    "save_extracted_resume",
                    {
                        "resume_id":      resume_id,
                        "candidate_id":   candidate_id,
                        "extracted_data": extracted_data,
                        "temp_file_path": temp_file_path,
                    },
                )

        print("[AGENT] Extracted data saved via MCP ✓")

    # ==================================================
    # SINGLE RESUME  –  full 9-step pipeline
    # ==================================================

    async def ingest_jobdiva_resume(self, candidate_id: str, resume_id: str) -> dict:
        print("\n" + "=" * 70)
        print("PROCESSING RESUME")
        print("=" * 70)
        print(f"  Resume ID:    {resume_id}")
        print(f"  Candidate ID: {candidate_id}")
        print("=" * 70 + "\n")

        # ── 1  Fetch base64 from JobDiva ────────────────────────
        content    = self.jobdiva.get_resume_content(resume_id)
        base64_data = content["base64"]
        if not base64_data:
            raise RuntimeError("Empty base64 from JobDiva")
        print("[AGENT] Step 1 ✓  base64 received from JobDiva")

        # ── 2  Detect file type ─────────────────────────────────
        file_type = self._detect_file_type(base64_data)
        print(f"[AGENT] Step 2 ✓  detected file_type = {file_type}")

        # ── 3  Save PERMANENT decoded file ──────────────────────
        perm_path = FileStorageConfig.get_resume_path(resume_id, file_type)
        perm_saved = FileStorageConfig.save_decoded_file(base64_data, perm_path)
        print(f"[AGENT] Step 3 ✓  permanent file: {perm_saved}")

        # ── 4  Save base64 to DB ────────────────────────────────
        self.save_base64_to_db(resume_id, candidate_id, base64_data, file_type, perm_saved)
        print("[AGENT] Step 4 ✓  base64 in DB")

        # ── 5  Re-fetch base64 from DB  (source of truth) ──────
        db_base64 = self.fetch_base64_from_db(resume_id)
        print("[AGENT] Step 5 ✓  base64 re-fetched from DB")

        # ── 6  Save TEMP base64 text file ───────────────────────
        temp_path  = FileStorageConfig.get_temp_path(resume_id)
        temp_saved = FileStorageConfig.save_base64_text(db_base64, temp_path)
        print(f"[AGENT] Step 6 ✓  temp base64 file: {temp_saved}")

        # ── 7  Read temp file → decode in memory → extract text ─
        #       We READ the temp file back (enforces it exists & is valid),
        #       then decode in-memory for the text parser.
        raw_b64_from_temp = open(temp_path, "r", encoding="utf-8").read()
        resume_text = self._extract_text_from_base64(raw_b64_from_temp, file_type)
        print(f"[AGENT] Step 7 ✓  extracted {len(resume_text)} chars of text")

        # ── 8  OpenAI structured extraction ─────────────────────
        extracted = self.extractor.extract(resume_text)
        extracted["score"] = float(extracted.get("score", 0.0))
        print(f"[AGENT] Step 8 ✓  OpenAI extraction done (score={extracted['score']})")

        # ── 9  Save via MCP ─────────────────────────────────────
        await self._save_extracted_via_mcp(
            resume_id, candidate_id, extracted, temp_saved
        )
        print("[AGENT] Step 9 ✓  saved via MCP")

        print("\n" + "=" * 70)
        print(f"✓  SUCCESS: {resume_id}")
        print("=" * 70 + "\n")
        return extracted

    # ==================================================
    # BATCH  –  the method the test scripts actually call
    # ==================================================

    async def ingest_from_jobdiva(self, from_date: str, to_date: str):
        """
        Fetch candidate list from JobDiva for date range,
        then run ingest_jobdiva_resume for each one.
        """
        print(f"\n[AGENT] Fetching resume list: {from_date} → {to_date}")
        resumes = self.jobdiva.get_resumes(from_date, to_date)

        if not resumes:
            print("[AGENT] No resumes found in date range.")
            return

        print(f"[AGENT] Processing {len(resumes)} resume(s) …\n")

        succeeded = 0
        failed    = 0

        for item in resumes:
            candidate_id = item["candidate_id"]
            resume_id    = item["resume_id"]
            try:
                await self.ingest_jobdiva_resume(candidate_id, resume_id)
                succeeded += 1
            except Exception as e:
                print(f"\n[AGENT] ✗  FAILED {resume_id}: {e}")
                import traceback
                traceback.print_exc()
                failed += 1

        print("\n" + "=" * 70)
        print(f"BATCH COMPLETE  –  succeeded: {succeeded}  |  failed: {failed}")
        print("=" * 70 + "\n")