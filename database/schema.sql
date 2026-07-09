-- =====================================================================
-- FitSphere AI - Intelligent Fitness Coaching and Gym Management Platform
-- Complete MySQL Database Schema
-- =====================================================================

CREATE DATABASE IF NOT EXISTS fitsphere_ai CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE fitsphere_ai;

-- ---------------------------------------------------------------------
-- USERS TABLE
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    full_name VARCHAR(120) NOT NULL,
    email VARCHAR(150) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    phone VARCHAR(20),
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    is_active TINYINT(1) DEFAULT 1,
    reset_token VARCHAR(255) DEFAULT NULL,
    reset_token_expiry DATETIME DEFAULT NULL
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- PROFILES TABLE
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS profiles (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL UNIQUE,
    age INT,
    gender ENUM('Male', 'Female', 'Other'),
    height_cm DECIMAL(5,2),
    weight_kg DECIMAL(5,2),
    fitness_goal ENUM('Weight Loss', 'Weight Gain', 'Muscle Building', 'Maintenance') DEFAULT 'Maintenance',
    diet_preference ENUM('Vegetarian', 'Non-Vegetarian', 'Vegan') DEFAULT 'Vegetarian',
    activity_level ENUM('Sedentary', 'Light', 'Moderate', 'Active', 'Very Active') DEFAULT 'Moderate',
    profile_photo VARCHAR(255) DEFAULT NULL,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- MEMBERSHIPS TABLE
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS memberships (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    plan_type ENUM('Monthly', 'Quarterly', 'Half-Yearly', 'Yearly') NOT NULL,
    price DECIMAL(10,2) NOT NULL,
    start_date DATE NOT NULL,
    end_date DATE NOT NULL,
    payment_status ENUM('Paid', 'Pending', 'Failed') DEFAULT 'Pending',
    payment_method VARCHAR(50) DEFAULT 'Cash',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- TRAINERS TABLE
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS trainers (
    id INT AUTO_INCREMENT PRIMARY KEY,
    full_name VARCHAR(120) NOT NULL,
    specialization VARCHAR(150),
    experience_years INT DEFAULT 0,
    available_timings VARCHAR(150),
    phone VARCHAR(20),
    email VARCHAR(150),
    photo VARCHAR(255) DEFAULT NULL,
    rating DECIMAL(3,2) DEFAULT 4.5,
    bio TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- ATTENDANCE TABLE
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS attendance (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    attendance_date DATE NOT NULL,
    check_in_time TIME,
    check_out_time TIME,
    status ENUM('Present', 'Absent') DEFAULT 'Present',
    UNIQUE KEY unique_attendance (user_id, attendance_date),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- WORKOUTS TABLE (AI Recommended + Plans)
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS workouts (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    plan_type ENUM('30-Day', '90-Day', '300-Day', 'AI-Generated') NOT NULL,
    day_number INT,
    exercise_name VARCHAR(150),
    sets INT,
    reps INT,
    duration_minutes INT,
    week_schedule TEXT,
    generated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- DIET PLANS TABLE
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS diet_plans (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    plan_category ENUM('Weight Loss', 'Weight Gain', 'Muscle Building') NOT NULL,
    diet_type ENUM('Vegetarian', 'Non-Vegetarian', 'Vegan') NOT NULL,
    breakfast TEXT,
    lunch TEXT,
    dinner TEXT,
    snacks TEXT,
    total_calories INT,
    protein_grams INT,
    generated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- WEIGHT TRACKING TABLE
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS weight_tracking (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    weight_kg DECIMAL(5,2) NOT NULL,
    log_date DATE NOT NULL,
    notes VARCHAR(255),
    UNIQUE KEY unique_weight_log (user_id, log_date),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- WATER INTAKE TABLE
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS water_intake (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    log_date DATE NOT NULL,
    glasses_consumed INT DEFAULT 0,
    goal_glasses INT DEFAULT 8,
    UNIQUE KEY unique_water_log (user_id, log_date),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- ACHIEVEMENTS TABLE
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS achievements (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    badge_type ENUM('Bronze', 'Silver', 'Gold', 'Platinum') NOT NULL,
    badge_name VARCHAR(150) NOT NULL,
    description VARCHAR(255),
    earned_date DATE DEFAULT (CURRENT_DATE),
    streak_count INT DEFAULT 0,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- ADMIN TABLE
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS admin (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(80) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    full_name VARCHAR(120),
    email VARCHAR(150),
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- WEIGHT PREDICTIONS TABLE (ML Output Cache)
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS weight_predictions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    current_weight DECIMAL(5,2),
    predicted_30day DECIMAL(5,2),
    predicted_90day DECIMAL(5,2),
    predicted_300day DECIMAL(5,2),
    goal ENUM('Weight Loss', 'Weight Gain', 'Muscle Building', 'Maintenance'),
    predicted_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- WORKOUT SESSIONS TABLE (Camera-Based AI Rep Tracking)
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS workout_sessions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    session_date DATETIME DEFAULT CURRENT_TIMESTAMP,
    duration_seconds INT DEFAULT 0,
    total_calories_burned DECIMAL(6,2) DEFAULT 0,
    overall_form_score INT DEFAULT 0,
    notes VARCHAR(255),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- WORKOUT SESSION EXERCISES TABLE (Per-Exercise Rep Counts in a Session)
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS workout_session_exercises (
    id INT AUTO_INCREMENT PRIMARY KEY,
    session_id INT NOT NULL,
    exercise_name VARCHAR(80) NOT NULL,
    rep_count INT DEFAULT 0,
    good_form_reps INT DEFAULT 0,
    bad_form_reps INT DEFAULT 0,
    avg_rep_duration_seconds DECIMAL(5,2) DEFAULT 0,
    calories_burned DECIMAL(6,2) DEFAULT 0,
    FOREIGN KEY (session_id) REFERENCES workout_sessions(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- SEED DATA
-- ---------------------------------------------------------------------

-- Default Admin (username: admin / password: Admin@123 -- hashed via bcrypt at app first-run)
INSERT INTO admin (username, password_hash, full_name, email)
VALUES ('admin', '$2b$12$placeholder_will_be_set_by_seed_script', 'Super Admin', 'admin@fitsphere.ai')
ON DUPLICATE KEY UPDATE username = username;

-- Sample Trainers
INSERT INTO trainers (full_name, specialization, experience_years, available_timings, phone, email, rating, bio) VALUES
('Arjun Mehta', 'Strength & Conditioning', 8, '6:00 AM - 10:00 AM, 5:00 PM - 8:00 PM', '9876543210', 'arjun@fitsphere.ai', 4.8, 'Specialist in powerlifting and functional strength training.'),
('Priya Sharma', 'Yoga & Flexibility', 6, '7:00 AM - 11:00 AM', '9876543211', 'priya@fitsphere.ai', 4.9, 'Certified yoga instructor focused on mobility and recovery.'),
('Rahul Verma', 'Weight Loss & Cardio', 5, '5:00 AM - 9:00 AM, 6:00 PM - 9:00 PM', '9876543212', 'rahul@fitsphere.ai', 4.7, 'HIIT and cardio expert helping clients lose weight sustainably.'),
('Sneha Kapoor', 'Bodybuilding & Nutrition', 10, '6:00 AM - 12:00 PM', '9876543213', 'sneha@fitsphere.ai', 4.9, 'Competitive bodybuilder and certified sports nutritionist.')
ON DUPLICATE KEY UPDATE full_name = full_name;
