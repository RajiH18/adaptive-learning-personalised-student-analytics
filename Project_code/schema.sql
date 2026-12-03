CREATE DATABASE IF NOT EXISTS adaptivelearn
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE adaptivelearn;

CREATE TABLE IF NOT EXISTS users (
  id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(120) NOT NULL,
  email VARCHAR(255) NOT NULL UNIQUE,
  password VARCHAR(255) NOT NULL,
  role VARCHAR(20) NOT NULL DEFAULT 'student'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS enrollments (
  user_id INT NOT NULL,
  course_id VARCHAR(80) NOT NULL,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (user_id, course_id),
  CONSTRAINT fk_enrollments_user FOREIGN KEY (user_id)
    REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS attempts (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  course_id VARCHAR(80) NOT NULL,
  correct INT NOT NULL,
  total INT NOT NULL,
  response_seconds DOUBLE,
  hints INT,
  confidence INT,
  answer VARCHAR(255),
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_attempts_user FOREIGN KEY (user_id)
    REFERENCES users(id) ON DELETE CASCADE,
  INDEX idx_attempts_user_course (user_id, course_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS mistakes (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  course_id VARCHAR(80) NOT NULL,
  question TEXT,
  explanation TEXT,
  due_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  reviewed TINYINT(1) DEFAULT 0,
  CONSTRAINT fk_mistakes_user FOREIGN KEY (user_id)
    REFERENCES users(id) ON DELETE CASCADE,
  INDEX idx_mistakes_user_reviewed (user_id, reviewed)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
