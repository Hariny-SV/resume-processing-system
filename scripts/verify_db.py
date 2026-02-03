"""Verify database contents"""
import os
import mysql.connector
from dotenv import load_dotenv

load_dotenv()


def verify():
    conn = mysql.connector.connect(
        host=os.getenv("MYSQL_HOST"),
        port=int(os.getenv("MYSQL_PORT")),
        database=os.getenv("MYSQL_DATABASE"),
        user=os.getenv("MYSQL_USER"),
        password=os.getenv("MYSQL_PASSWORD")
    )
    
    cursor = conn.cursor(dictionary=True)
    
    print("\n" + "=" * 70)
    print("DATABASE VERIFICATION")
    print("=" * 70)
    
    # Counts
    print("\n[1] ROW COUNTS:")
    cursor.execute("SELECT COUNT(*) as cnt FROM resumes")
    resumes_count = cursor.fetchone()['cnt']
    
    cursor.execute("SELECT COUNT(*) as cnt FROM extracted_resume_data")
    extracted_count = cursor.fetchone()['cnt']
    
    cursor.execute("SELECT COUNT(*) as cnt FROM resume_skills")
    skills_count = cursor.fetchone()['cnt']
    
    print(f"  resumes:               {resumes_count}")
    print(f"  extracted_resume_data: {extracted_count}")
    print(f"  resume_skills:         {skills_count}")
    
    if resumes_count == 0 and extracted_count == 0 and skills_count == 0:
        print("\n NO DATA IN DATABASE!")
        print("Data is NOT being saved.\n")
        conn.close()
        return
    
    # Sample data
    print("\n[2] SAMPLE RESUME:")
    cursor.execute("""
        SELECT resume_id, candidate_id, file_type, file_path
        FROM resumes LIMIT 1
    """)
    resume = cursor.fetchone()
    if resume:
        print(f"  resume_id:    {resume['resume_id']}")
        print(f"  candidate_id: {resume['candidate_id']}")
        print(f"  file_type:    {resume['file_type']}")
        print(f"  file_path:    {resume['file_path']}")
    
    print("\n[3] SAMPLE EXTRACTED DATA:")
    cursor.execute("""
        SELECT resume_id, candidate_id, name, email, phone, score
        FROM extracted_resume_data LIMIT 1
    """)
    extracted = cursor.fetchone()
    if extracted:
        print(f"  resume_id:    {extracted['resume_id']}")
        print(f"  candidate_id: {extracted['candidate_id']}")
        print(f"  name:         {extracted['name']}")
        print(f"  email:        {extracted['email']}")
        print(f"  phone:        {extracted['phone']}")
        print(f"  score:        {extracted['score']}")
    
    print("\n[4] SAMPLE SKILLS:")
    cursor.execute("SELECT skill FROM resume_skills LIMIT 10")
    skills = cursor.fetchall()
    for skill in skills:
        print(f"  - {skill['skill']}")
    
    print("\n" + "=" * 70)
    print("✓ DATA EXISTS IN DATABASE")
    print("=" * 70 + "\n")
    
    conn.close()


if __name__ == "__main__":
    try:
        verify()
    except Exception as e:
        print(f"\nERROR: {e}\n")
        import traceback
        traceback.print_exc()