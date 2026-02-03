

import os
import sys
import base64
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
        self.jobdiva = JobDivaClient()
        FileStorageConfig.initialize_directories()

        print("\n" + "=" * 60)
        print("RESUME AGENT INITIALIZED")
        print("=" * 60 + "\n")

   

    def _detect_file_type(self, base64_content):
        try:
            decoded = base64.b64decode(base64_content[:100])
            if decoded.startswith(b"%PDF"):
                return "pdf"
            if decoded.startswith(b"PK"):
                return "docx"
            if decoded.startswith(b"\xd0\xcf\x11\xe0"):
                return "doc"
            return "pdf"
        except Exception:
            return "pdf"

    def save_original_file(self, resume_id, base64_content, file_type):
        file_path = FileStorageConfig.get_resume_path(resume_id, file_type)
        saved_path = FileStorageConfig.save_base64_to_file(base64_content, file_path)
        print(f"[AGENT] Original file saved: {saved_path}")
        return saved_path

    def create_temp_file(self, resume_id, base64_content, file_type):
        temp_path = FileStorageConfig.get_temp_path(resume_id, file_type)
        saved_path = FileStorageConfig.save_base64_to_file(base64_content, temp_path)
        print(f"[AGENT] Temp file created: {saved_path}")
        return saved_path


    # DB Operations (DIRECT for base64)


    def save_base64_direct(self, resume_id, candidate_id, base64_data, file_type, file_path):
        print("[AGENT] Saving base64 to DB (DIRECT)")

        conn = mysql.connector.connect(
            host=os.getenv("MYSQL_HOST"),
            port=int(os.getenv("MYSQL_PORT")),
            database=os.getenv("MYSQL_DATABASE"),
            user=os.getenv("MYSQL_USER"),
            password=os.getenv("MYSQL_PASSWORD"),
        )

        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO resumes (resume_id, candidate_id, resume_base64, file_type, file_path)
            VALUES (%s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
                resume_base64 = VALUES(resume_base64),
                file_type = VALUES(file_type),
                file_path = VALUES(file_path)
            """,
            (resume_id, candidate_id, base64_data, file_type, file_path),
        )

        conn.commit()
        cursor.close()
        conn.close()

        print("[AGENT] Base64 saved successfully")

    def fetch_base64_from_db(self, resume_id):
        print(f"[AGENT] Fetching base64 FROM DB for {resume_id}")

        conn = mysql.connector.connect(
            host=os.getenv("MYSQL_HOST"),
            port=int(os.getenv("MYSQL_PORT")),
            database=os.getenv("MYSQL_DATABASE"),
            user=os.getenv("MYSQL_USER"),
            password=os.getenv("MYSQL_PASSWORD"),
        )

        cursor = conn.cursor()
        cursor.execute("SELECT resume_base64 FROM resumes WHERE resume_id = %s", (resume_id,))
        row = cursor.fetchone()

        cursor.close()
        conn.close()

        if not row:
            raise RuntimeError(f"Resume {resume_id} not found in DB")

        return row[0]


    # MCP (EXTRACTED DATA ONLY)

    async def save_extracted_via_mcp(self, resume_id, candidate_id, extracted_data, temp_file_path):
        print("[AGENT] Saving extracted data via MCP")

        params = StdioServerParameters(
            command="python",
            args=["-m", "mcp_server.server"],
        )

        async with stdio_client(params) as (r, w):
            async with ClientSession(r, w) as session:
                await session.initialize()
                await session.call_tool(
                    "save_extracted_resume",
                    {
                        "resume_id": resume_id,
                        "candidate_id": candidate_id,
                        "extracted_data": extracted_data,
                        "temp_file_path": temp_file_path,
                    },
                )

        print("[AGENT] Extracted data saved via MCP")

    # --------------------------------------------------
    # SINGLE RESUME INGESTION
    # --------------------------------------------------

    async def ingest_jobdiva_resume(self, candidate_id, resume_id):
        print("\n" + "=" * 70)
        print("PROCESSING RESUME")
        print("=" * 70)
        print(f"Resume ID:    {resume_id}")
        print(f"Candidate ID: {candidate_id}")
        print("=" * 70 + "\n")

        # STEP 1: JobDiva
        content = self.jobdiva.get_resume_content(resume_id)
        base64_data = content["base64"]
        text = content["text"]

        if not base64_data:
            raise RuntimeError("Empty base64 from JobDiva")

        # STEP 2: Detect type
        file_type = self._detect_file_type(base64_data)

        # STEP 3: Save original file
        file_path = self.save_original_file(resume_id, base64_data, file_type)

        # STEP 4: Save base64 to DB
        self.save_base64_direct(resume_id, candidate_id, base64_data, file_type, file_path)

        # STEP 5: Fetch base64 from DB (SOURCE OF TRUTH)
        db_base64 = self.fetch_base64_from_db(resume_id)

        # STEP 6: Temp file from DB base64
        temp_file_path = self.create_temp_file(resume_id, db_base64, file_type)

        # STEP 7: Extract
        extracted = self.extractor.extract(text)
        extracted["score"] = float(extracted.get("score", 0.0))

        # STEP 8: Save extracted via MCP
        await self.save_extracted_via_mcp(resume_id, candidate_id, extracted, temp_file_path)

        print("\n" + "=" * 70)
        print(f"✓ SUCCESS: {resume_id}")
        print("=" * 70 + "\n")

        return extracted



    async def ingest_from_jobdiva(self, from_date: str, to_date: str):
        print("\n" + "=" * 70)
        print("JOBDIVA BATCH INGESTION")
        print("=" * 70)
        print(f"Date range: {from_date} → {to_date}")
        print("=" * 70 + "\n")

        resumes = self.jobdiva.get_resumes(from_date, to_date)
        print(f"Found {len(resumes)} resume(s)")

        success = 0
        failed = 0

        for i, item in enumerate(resumes, 1):
            print(f"\n[{i}/{len(resumes)}]")
            try:
                await self.ingest_jobdiva_resume(
                    candidate_id=item["candidate_id"],
                    resume_id=item["resume_id"],
                )
                success += 1
            except Exception as e:
                print(f" Failed {item['resume_id']}: {e}")
                failed += 1

        print("\n" + "=" * 70)
        print("BATCH COMPLETE")
        print(f"Success: {success}")
        print(f"Failed:  {failed}")
        print("=" * 70 + "\n")
