"""
Example / demo script.
Shows the simplest way to kick off a batch ingestion.
"""
import asyncio
from resume_agent.agent import ResumeAgent


async def main():
    agent = ResumeAgent()

    print("\n" + "=" * 60)
    print("JOBDIVA RESUME INGESTION – EXAMPLE")
    print("=" * 60)

    await agent.ingest_from_jobdiva(
        from_date="2024-01-01",
        to_date="2024-01-02",   # keep small for demo
    )

    print("\n" + "=" * 60)
    print("DONE")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())