"""
JobDiva API client.
  • Auth  →  JWT via clientid/username/password
  • _get  →  all HTTP with retry + back-off
  • get_resumes      →  batch list (safety-capped)
  • get_resume_content →  single resume base64
"""

import os
import requests
import logging
from typing import Any, Dict, List
from time import sleep
from datetime import datetime


class JobDivaClient:

    BASE_URL    = "https://api.jobdiva.com/apiv2"
    RETRY_LIMIT = 3
    RETRY_DELAY = 5

    # ⚡ raise this when you're comfortable
    MAX_CANDIDATES_PER_RUN = 10

    # ── init ──────────────────────────────────────────
    def __init__(self):
        self.client_id = os.getenv("JOBDIVA_CLIENT_ID")
        self.username  = os.getenv("JOBDIVA_USERNAME")
        self.password  = os.getenv("JOBDIVA_PASSWORD")

        if not all([self.client_id, self.username, self.password]):
            raise RuntimeError("JobDiva credentials not set – check .env")

        self._token = None
        logging.basicConfig(level=logging.INFO)
        self.logger = logging.getLogger(__name__)

    # ── auth ──────────────────────────────────────────
    def authenticate(self) -> str:
        url    = f"{self.BASE_URL}/authenticate"
        params = {
            "clientid": self.client_id,
            "username": self.username,
            "password": self.password,
        }
        response = requests.get(url, params=params, timeout=30)
        response.raise_for_status()

        token = response.text.strip()
        if token.count(".") != 2:
            raise RuntimeError("Invalid JWT from JobDiva")

        self._token = token
        self.logger.info("✓ JobDiva authenticated")
        return token

    def _headers(self) -> Dict[str, str]:
        if not self._token:
            self.authenticate()
        return {"Authorization": f"Bearer {self._token}", "Accept": "application/json"}

    # ── http ──────────────────────────────────────────
    def _get(self, url: str, params: Dict = None) -> requests.Response:
        for i in range(self.RETRY_LIMIT):
            try:
                r = requests.get(url, params=params, headers=self._headers(), timeout=30)
                r.raise_for_status()
                return r
            except Exception as e:
                if i == self.RETRY_LIMIT - 1:
                    raise
                self.logger.warning(f"  retry {i+1}/{self.RETRY_LIMIT}: {e}")
                sleep(self.RETRY_DELAY)

    # ── date ──────────────────────────────────────────
    @staticmethod
    def _convert_date_format(date_str: str) -> str:
        """YYYY-MM-DD  →  MM/DD/YYYY 00:00:00"""
        try:
            dt = datetime.strptime(date_str, "%Y-%m-%d")
            return dt.strftime("%m/%d/%Y 00:00:00")
        except ValueError:
            raise ValueError(f"Bad date: {date_str}  (need YYYY-MM-DD)")

    # ── public: batch list ────────────────────────────
    def get_resumes(
        self,
        from_date: str,
        to_date: str,
        max_candidates: int = None,
    ) -> List[Dict[str, str]]:
        if max_candidates is None:
            max_candidates = self.MAX_CANDIDATES_PER_RUN

        self.logger.info(f"📥 Fetching  {from_date} → {to_date}  (cap={max_candidates})")

        from_jd = self._convert_date_format(from_date)
        to_jd   = self._convert_date_format(to_date)

        all_cands = self._get_new_updated_candidates(from_jd, to_jd)
        self.logger.info(f"  API returned {len(all_cands)} candidates")

        candidates = all_cands[:max_candidates]
        if len(all_cands) > max_candidates:
            self.logger.warning(f"  ⚡ capped at {max_candidates}")

        resumes: List[Dict[str, str]] = []
        for i, cand in enumerate(candidates, 1):
            cid = cand.get("CANDIDATEID")
            if not cid:
                continue
            self.logger.info(f"  [{i}/{len(candidates)}] candidate {cid}")
            try:
                resumes.extend(self._get_candidate_resume_ids(str(cid)))
            except Exception as e:
                self.logger.warning(f"    ⚠ skip {cid}: {e}")

        self.logger.info(f"📋 {len(resumes)} resume(s) collected")
        return resumes

    # ── internal API calls ────────────────────────────
    def _get_new_updated_candidates(self, from_date: str, to_date: str) -> List[Dict]:
        url  = f"{self.BASE_URL}/bi/NewUpdatedCandidateRecords"
        resp = self._get(url, params={"fromDate": from_date, "toDate": to_date})
        data = resp.json()
        return data.get("data", [])

    def _get_candidate_resume_ids(self, candidate_id: str) -> List[Dict[str, str]]:
        url  = f"{self.BASE_URL}/bi/CandidateResumesDetail"
        resp = self._get(url, params={"candidateId": candidate_id})
        data = resp.json()

        if "data" not in data or not data["data"]:
            return []

        return [
            {"candidate_id": candidate_id, "resume_id": str(r["RESUMEID"])}
            for r in data["data"]
            if r.get("RESUMEID")
        ]

    # ── public: single resume content ─────────────────
    def get_resume_content(self, resume_id: str) -> Dict[str, Any]:
        url  = f"{self.BASE_URL}/bi/ResumeDetail"
        resp = self._get(url, params={"resumeId": resume_id})
        data = resp.json()

        if "data" not in data or not data["data"]:
            raise ValueError(f"No data for resume {resume_id}")

        rd = data["data"][0]
        return {
            "base64": rd.get("FILECONTENT_BASE64ENCODED", ""),
            "text":   rd.get("PLAINTEXT", ""),
        }