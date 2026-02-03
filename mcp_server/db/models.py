
import json
import sys


class ResumeDB:
    
    @staticmethod
    def save_resume_base64(conn, resume_id, candidate_id, base64_data, file_type, file_path):
        """Save base64 to resumes table"""
        try:
            cursor = conn.cursor()
            
            sql = """
                INSERT INTO resumes (resume_id, candidate_id, resume_base64, file_type, file_path)
                VALUES (%s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE
                resume_base64 = VALUES(resume_base64),
                file_type = VALUES(file_type),
                file_path = VALUES(file_path)
            """
            
            cursor.execute(sql, (resume_id, candidate_id, base64_data, file_type, file_path))
            conn.commit()
            
            print(f"[DB] Saved resume {resume_id} to resumes table", file=sys.stderr)
            return True
            
        except Exception as e:
            print(f"[DB ERROR] save_resume_base64: {e}", file=sys.stderr)
            conn.rollback()
            raise
    
    @staticmethod
    def fetch_resume_base64(conn, resume_id):
        """Fetch base64 from database"""
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT resume_base64 FROM resumes WHERE resume_id = %s", (resume_id,))
            result = cursor.fetchone()
            
            if not result:
                raise RuntimeError(f"Resume {resume_id} not found")
            
            return result[0]
            
        except Exception as e:
            print(f"[DB ERROR] fetch_resume_base64: {e}", file=sys.stderr)
            raise
    
    @staticmethod
    def save_extracted_resume(conn, resume_id, candidate_id, extracted_data, temp_file_path):
        
        try:
            cursor = conn.cursor()
            
            # Extract fields
            name = extracted_data.get('name', '')
            email = extracted_data.get('email', '')
            phone = extracted_data.get('phone', '')
            skills = extracted_data.get('skills', [])
            education = extracted_data.get('education', [])
            experience = extracted_data.get('experience', [])
            summary = extracted_data.get('summary', '')
            score = float(extracted_data.get('score', 0.0))
            
            # Convert to JSON
            education_json = json.dumps(education)
            experience_json = json.dumps(experience)
            skills_json = json.dumps(skills)
            
            print(f"[DB] Saving extracted data:", file=sys.stderr)
            print(f"  resume_id: {resume_id}", file=sys.stderr)
            print(f"  candidate_id: {candidate_id}", file=sys.stderr)
            print(f"  name: {name}", file=sys.stderr)
            print(f"  skills: {len(skills)}", file=sys.stderr)
            
            # Insert/update extracted_resume_data
            sql = """
                INSERT INTO extracted_resume_data 
                (resume_id, candidate_id, name, email, phone, education, experience, skills, summary, score, temp_file_path)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE
                candidate_id = VALUES(candidate_id),
                name = VALUES(name),
                email = VALUES(email),
                phone = VALUES(phone),
                education = VALUES(education),
                experience = VALUES(experience),
                skills = VALUES(skills),
                summary = VALUES(summary),
                score = VALUES(score),
                temp_file_path = VALUES(temp_file_path)
            """
            
            cursor.execute(sql, (
                resume_id, candidate_id, name, email, phone,
                education_json, experience_json, skills_json,
                summary, score, temp_file_path
            ))
            
            print(f"[DB] Inserted into extracted_resume_data", file=sys.stderr)
            
            # Delete old skills
            cursor.execute("DELETE FROM resume_skills WHERE resume_id = %s", (resume_id,))
            print(f"[DB] Deleted old skills", file=sys.stderr)
            
            # Insert new skills
            if skills:
                skill_rows = [(resume_id, skill) for skill in skills]
                cursor.executemany(
                    "INSERT INTO resume_skills (resume_id, skill) VALUES (%s, %s)",
                    skill_rows
                )
                print(f"[DB] Inserted {len(skills)} skills", file=sys.stderr)
            
            # CRITICAL: COMMIT
            conn.commit()
            print(f"[DB] COMMITTED TRANSACTION", file=sys.stderr)
            
            return True
            
        except Exception as e:
            print(f"[DB ERROR] save_extracted_resume: {e}", file=sys.stderr)
            import traceback
            traceback.print_exc(file=sys.stderr)
            conn.rollback()
            raise