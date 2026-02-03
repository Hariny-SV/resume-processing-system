"""
SAFE batch test with clear limits.

This script will ONLY process the first 10 candidates by default.
"""

import asyncio
from resume_agent.agent import ResumeAgent


async def main():
    agent = ResumeAgent()

    print("\n" + "=" * 60)
    print("SAFE BATCH TEST (LIMITED)")
    print("=" * 60)

    # 🚨 SAFE DATES: Use recent dates that will have resumes
    from_date = "2026-01-29"
    to_date = "2026-01-30"

    print(f"\n Date range: {from_date} → {to_date}")
    print("  SAFETY LIMIT: Will process maximum 10 candidates")
    print("    (You can increase this in jobdiva_client.py)")
    print("")

    try:
        await agent.ingest_from_jobdiva(from_date, to_date)
        
        print("\n" + "=" * 60)
        print(" SUCCESS!")
        print("=" * 60)
        print("\nNext steps:")
        print("1. Run: python quick_check.py")
        print("2. If you want more resumes, edit jobdiva_client.py:")
        print("   Change: MAX_CANDIDATES_PER_RUN = 10")
        print("   To:     MAX_CANDIDATES_PER_RUN = 50  (or whatever you want)")
        
    except Exception as e:
        print("\n" + "=" * 60)
        print(f" FAILED: {e}")
        print("=" * 60)
        
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())