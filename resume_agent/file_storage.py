"""
File storage configuration.

TWO kinds of files live on disk:
  permanent  →  resumes/<id>.<pdf|docx|doc>   – the DECODED resume binary
  temp       →  temp/<id>_temp.base64          – the raw base64 TEXT (never decoded on disk)

Decoding the temp .base64 file happens IN MEMORY only (inside agent) for pdfminer.
"""

import os
import base64
from pathlib import Path
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parents[1]
load_dotenv(ROOT_DIR / ".env")


class FileStorageConfig:
    BASE_DIR  = Path(os.getenv("FILE_STORAGE_BASE", "C:/data/resume_system"))
    RESUMES_DIR = BASE_DIR / "resumes"   # permanent decoded files
    TEMP_DIR    = BASE_DIR / "temp"      # temp base64-text files

    # --------------------------------------------------
    # bootstrap
    # --------------------------------------------------
    @classmethod
    def initialize_directories(cls):
        cls.RESUMES_DIR.mkdir(parents=True, exist_ok=True)
        cls.TEMP_DIR.mkdir(parents=True, exist_ok=True)
        print(f"[FILE] Directories ready: {cls.BASE_DIR}")

    # --------------------------------------------------
    # path helpers
    # --------------------------------------------------
    @classmethod
    def get_resume_path(cls, resume_id: str, file_type: str) -> Path:
        """Path for the PERMANENT decoded resume file."""
        ext = file_type.lower().lstrip(".")
        return cls.RESUMES_DIR / f"{resume_id}.{ext}"

    @classmethod
    def get_temp_path(cls, resume_id: str) -> Path:
        """Path for the TEMP base64 text file (always .base64)."""
        return cls.TEMP_DIR / f"{resume_id}_temp.base64"

    # --------------------------------------------------
    # writers
    # --------------------------------------------------
    @classmethod
    def save_decoded_file(cls, base64_content: str, file_path) -> str:
        """
        PERMANENT file writer.
        Decodes base64 → writes raw bytes (pdf / docx / doc).
        """
        file_path = Path(file_path)
        file_path.parent.mkdir(parents=True, exist_ok=True)

        decoded = base64.b64decode(base64_content)
        file_path.write_bytes(decoded)

        print(f"[FILE] Permanent file saved: {file_path} ({len(decoded)} bytes)")
        return str(file_path.absolute())

    @classmethod
    def save_base64_text(cls, base64_content: str, file_path) -> str:
        """
        TEMP file writer.
        Writes the base64 string AS-IS (plain text).  No decoding.
        """
        file_path = Path(file_path)
        file_path.parent.mkdir(parents=True, exist_ok=True)

        file_path.write_text(base64_content, encoding="utf-8")

        print(f"[FILE] Temp base64 file saved: {file_path} ({len(base64_content)} chars)")
        return str(file_path.absolute())