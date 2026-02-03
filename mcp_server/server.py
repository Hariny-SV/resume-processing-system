"""
MCP Server – two tools only:
    fetch_resume_base64      – reads base64 out of DB
    save_extracted_resume    – writes extracted fields + skills

Base64 is saved to the resumes table DIRECTLY by the agent.
MCP never touches base64 writes.
"""

import sys
from typing import Dict, Any
from mcp.server.fastmcp import FastMCP
from mcp_server.db.connection import get_db_connection
from mcp_server.db.models import ResumeDB

mcp = FastMCP("resume-mcp")


# ──────────────────────────────────────────────────────
# TOOL 1  –  fetch base64
# ──────────────────────────────────────────────────────
@mcp.tool()
def fetch_resume_base64(resume_id: str) -> str:
    """Fetch the raw base64 string for a resume from the database."""
    try:
        print(f"[MCP] fetch_resume_base64: {resume_id}", file=sys.stderr)
        with get_db_connection() as conn:
            result = ResumeDB.fetch_resume_base64(conn, resume_id)
        print(f"[MCP] returned {len(result)} chars", file=sys.stderr)
        return result
    except Exception as e:
        print(f"[MCP ERROR] fetch_resume_base64: {e}", file=sys.stderr)
        raise


# ──────────────────────────────────────────────────────
# TOOL 2  –  save extracted data
# ──────────────────────────────────────────────────────
@mcp.tool()
def save_extracted_resume(
    resume_id: str,
    candidate_id: str,
    extracted_data: Dict[str, Any],
    temp_file_path: str,
) -> bool:
    """Persist extracted resume fields + normalised skills."""
    try:
        print(f"[MCP] save_extracted_resume: {resume_id}", file=sys.stderr)
        print(f"[MCP]   candidate_id : {candidate_id}", file=sys.stderr)
        print(f"[MCP]   skills count : {len(extracted_data.get('skills', []))}", file=sys.stderr)

        with get_db_connection() as conn:
            result = ResumeDB.save_extracted_resume(
                conn, resume_id, candidate_id, extracted_data, temp_file_path
            )

        print("[MCP] save_extracted_resume ✓", file=sys.stderr)
        return result

    except Exception as e:
        print(f"[MCP ERROR] save_extracted_resume: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc(file=sys.stderr)
        raise


# ──────────────────────────────────────────────────────
# entry-point  →  python -m mcp_server.server
# ──────────────────────────────────────────────────────
if __name__ == "__main__":
    mcp.run()