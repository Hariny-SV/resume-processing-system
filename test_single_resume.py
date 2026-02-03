"""Test single resume ingestion end-to-end."""
import asyncio
from resume_agent.agent import ResumeAgent


async def main():
    agent = ResumeAgent()

    # ── CHANGE THESE to a real candidate/resume from your JobDiva ──
    candidate_id = "620538139791"
    resume_id    = "620538139791_59_1"

    print("=" * 70)
    print("SINGLE RESUME TEST")
    print("=" * 70)
    print(f"  Candidate : {candidate_id}")
    print(f"  Resume    : {resume_id}")
    print("=" * 70 + "\n")

    try:
        extracted = await agent.ingest_jobdiva_resume(candidate_id, resume_id)

        print("\n" + "=" * 70)
        print("EXTRACTION RESULTS")
        print("=" * 70)
        print(f"  Name       : {extracted.get('name', 'N/A')}")
        print(f"  Email      : {extracted.get('email', 'N/A')}")
        print(f"  Phone      : {extracted.get('phone', 'N/A')}")
        print(f"  Skills     : {len(extracted.get('skills', []))} found")
        print(f"  Education  : {len(extracted.get('education', []))} entries")
        print(f"  Experience : {len(extracted.get('experience', []))} entries")
        print(f"  Score      : {extracted.get('score', 0):.1f}/100")
        print("=" * 70)

        skills = extracted.get("skills", [])
        if skills:
            print("\n  First 10 skills:")
            for i, s in enumerate(skills[:10], 1):
                print(f"    {i}. {s}")

        print("\n✓ Test completed!  Run:  python scripts/verify_db.py")
        return 0

    except Exception as e:
        print(f"\n✗ Test failed: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    exit(asyncio.run(main()))