"""
SAFE batch test – processes max 10 candidates by default.
Increase MAX_CANDIDATES_PER_RUN in jobdiva_client.py when ready.
"""
import asyncio
from resume_agent.agent import ResumeAgent


async def main():
    agent = ResumeAgent()

    print("\n" + "=" * 60)
    print("SAFE BATCH TEST (LIMITED)")
    print("=" * 60)

    from_date = "2026-01-29"
    to_date   = "2026-01-30"

    print(f"\n  Date range  : {from_date} → {to_date}")
    print("  Safety limit: 10 candidates  (edit jobdiva_client.py to raise)")
    print("")

    try:
        await agent.ingest_from_jobdiva(from_date, to_date)

        print("\n" + "=" * 60)
        print("✓ SUCCESS")
        print("=" * 60)
        print("\nNext steps:")
        print("  1.  python scripts/verify_db.py")
        print("  2.  To process more, open resume_agent/integrations/jobdiva_client.py")
        print("      and change  MAX_CANDIDATES_PER_RUN = 10  →  50  (or whatever)")

    except Exception as e:
        print("\n" + "=" * 60)
        print(f"✗ FAILED: {e}")
        print("=" * 60)
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())