"""OpenAI Extractor – production-ready LangChain extraction chain."""
import os
from typing import List, Dict, Any
from pydantic import BaseModel, Field
from langchain_openai import ChatOpenAI
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import PydanticOutputParser

from resume_agent.extractors.base import ResumeExtractor


# ── Pydantic output schemas ───────────────────────────
class EducationItem(BaseModel):
    degree:      str = Field(default="")
    institution: str = Field(default="")
    year:        str = Field(default="")


class ExperienceItem(BaseModel):
    role:        str = Field(default="")
    company:     str = Field(default="")
    duration:    str = Field(default="")
    description: str = Field(default="")


class ResumeSchema(BaseModel):
    name:        str              = Field(default="")
    email:       str              = Field(default="")
    phone:       str              = Field(default="")
    skills:      List[str]        = Field(default_factory=list)
    education:   List[EducationItem]   = Field(default_factory=list)
    experience:  List[ExperienceItem]  = Field(default_factory=list)
    summary:     str              = Field(default="")


# ── Extractor class ──────────────────────────────────
class OpenAIResumeExtractor(ResumeExtractor):

    def __init__(self):
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise RuntimeError("OPENAI_API_KEY not set")

        self.llm = ChatOpenAI(
            model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
            temperature=0,
            api_key=api_key,
        )
        self.parser = PydanticOutputParser(pydantic_object=ResumeSchema)

        self.prompt = PromptTemplate(
            input_variables=["resume_text"],
            partial_variables={"format_instructions": self.parser.get_format_instructions()},
            template="""Extract ALL information from this resume.

{format_instructions}

Rules:
- Extract ALL skills (technical, tools, frameworks)
- Extract ALL education entries
- Extract ALL experience entries
- If a field is missing return empty string or empty list
- Be thorough and complete

Resume:
{resume_text}""",
        )

    # ── public ──────────────────────────────────────
    def extract(self, resume_text: str) -> Dict[str, Any]:
        try:
            chain  = self.prompt | self.llm | self.parser
            result: ResumeSchema = chain.invoke({"resume_text": resume_text})

            extracted = result.model_dump()          # pydantic v2
            extracted["score"] = self._compute_score(extracted)
            return extracted

        except Exception as e:
            print(f"[EXTRACTOR ERROR] {e}")
            return {
                "name": "", "email": "", "phone": "",
                "skills": [], "education": [], "experience": [],
                "summary": "Extraction failed",
                "score": 0.0,
            }

    # ── scoring ─────────────────────────────────────
    @staticmethod
    def _compute_score(ext: Dict[str, Any]) -> float:
        score = 10.0
        score += min(len(ext.get("skills", []))      * 2,  40)
        score += min(len(ext.get("experience", []))   * 5,  30)
        score += min(len(ext.get("education", []))    * 5,  15)
        if ext.get("name"):    score += 5
        if ext.get("email"):   score += 5
        if ext.get("phone"):   score += 5
        return min(score, 100.0)