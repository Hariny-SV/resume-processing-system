"""Test single resume ingestion"""
import asyncio
from resume_agent.agent import ResumeAgent


async def main():
    agent = ResumeAgent()
    
    # CHANGE THESE TO YOUR VALUES
    candidate_id = "20115549739376"
    resume_id = "20115549739376_1013_1"
    
    print("=" * 70)
    print("SINGLE RESUME TEST")
    print("=" * 70)
    print(f"Candidate: {candidate_id}")
    print(f"Resume:    {resume_id}")
    print("=" * 70)
    print()
    
    try:
        extracted = await agent.ingest_jobdiva_resume(candidate_id, resume_id)
        
        print("\n" + "=" * 70)
        print("EXTRACTION RESULTS")
        print("=" * 70)
        print(f"Name:       {extracted.get('name', 'N/A')}")
        print(f"Email:      {extracted.get('email', 'N/A')}")
        print(f"Phone:      {extracted.get('phone', 'N/A')}")
        print(f"Skills:     {len(extracted.get('skills', []))} skills")
        print(f"Education:  {len(extracted.get('education', []))} entries")
        print(f"Experience: {len(extracted.get('experience', []))} entries")
        print(f"Score:      {extracted.get('score', 0):.1f}/100")
        print("=" * 70)
        
        skills = extracted.get('skills', [])
        if skills:
            print("\nFirst 10 skills:")
            for i, skill in enumerate(skills[:10], 1):
                print(f"  {i}. {skill}")
        
        print("\n✓ Test completed!")
        print("\nRun verify_db.py to check database")
        
    except Exception as e:
        print(f"\n✗ Test failed: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    return 0


if __name__ == "__main__":
    exit(asyncio.run(main()))