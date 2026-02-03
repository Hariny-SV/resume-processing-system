

SET NAMES utf8mb4;
SET CHARACTER SET utf8mb4;

-- Drop existing tables
DROP TABLE IF EXISTS resume_skills;
DROP TABLE IF EXISTS extracted_resume_data;
DROP TABLE IF EXISTS resumes;

-- Table 1: resumes (raw storage)
CREATE TABLE resumes (
    id INT AUTO_INCREMENT PRIMARY KEY,
    resume_id VARCHAR(100) NOT NULL UNIQUE,
    candidate_id VARCHAR(50) NOT NULL,
    resume_base64 LONGTEXT NOT NULL,
    file_type VARCHAR(10) NOT NULL,
    file_path VARCHAR(500),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    
    INDEX idx_resume_id (resume_id),
    INDEX idx_candidate_id (candidate_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Table 2: extracted_resume_data (WITH candidate_id)
CREATE TABLE extracted_resume_data (
    resume_id VARCHAR(100) PRIMARY KEY,
    candidate_id VARCHAR(50) NOT NULL,
    name VARCHAR(255) DEFAULT '',
    email VARCHAR(255) DEFAULT '',
    phone VARCHAR(50) DEFAULT '',
    education JSON,
    experience JSON,
    skills JSON,
    summary TEXT,
    score FLOAT DEFAULT 0.0,
    temp_file_path VARCHAR(500),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    
    INDEX idx_candidate_id (candidate_id),
    INDEX idx_name (name),
    
    FOREIGN KEY (resume_id) REFERENCES resumes(resume_id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Table 3: resume_skills (normalized)
CREATE TABLE resume_skills (
    id INT AUTO_INCREMENT PRIMARY KEY,
    resume_id VARCHAR(100) NOT NULL,
    skill VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    UNIQUE KEY unique_resume_skill (resume_id, skill),
    INDEX idx_skill (skill),
    INDEX idx_resume_id (resume_id),
    
    FOREIGN KEY (resume_id) REFERENCES resumes(resume_id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;