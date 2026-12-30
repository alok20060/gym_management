-- =====================================================================
-- Smart Gym Management and Fitness Tracking System
-- Oracle SQL Database Schema, Sequences, Triggers, Indexes & Sample Data
-- Compatible with Oracle Database 11g XE, 12c, 18c, 19c, 21c, and 23ai Free
-- =====================================================================
-- Usage (SQL*Plus / SQL Developer / SQLcl):
--   Connect as your application user (e.g., smartgym), then run:
--     @database.sql
-- =====================================================================

SET DEFINE OFF;

-- =====================================================================
-- OPTIONAL CLEANUP (Uncomment ONLY if you want to wipe & recreate tables)
-- =====================================================================
/*
DROP TABLE payments CASCADE CONSTRAINTS;
DROP TABLE attendance CASCADE CONSTRAINTS;
DROP TABLE fitness_progress CASCADE CONSTRAINTS;
DROP TABLE member_workout_plans CASCADE CONSTRAINTS;
DROP TABLE exercises CASCADE CONSTRAINTS;
DROP TABLE workout_plans CASCADE CONSTRAINTS;
DROP TABLE trainer_assignments CASCADE CONSTRAINTS;
DROP TABLE memberships CASCADE CONSTRAINTS;
DROP TABLE membership_plans CASCADE CONSTRAINTS;
DROP TABLE trainers CASCADE CONSTRAINTS;
DROP TABLE members CASCADE CONSTRAINTS;
DROP TABLE admins CASCADE CONSTRAINTS;

DROP SEQUENCE seq_admins;
DROP SEQUENCE seq_members;
DROP SEQUENCE seq_trainers;
DROP SEQUENCE seq_membership_plans;
DROP SEQUENCE seq_memberships;
DROP SEQUENCE seq_trainer_assignments;
DROP SEQUENCE seq_workout_plans;
DROP SEQUENCE seq_exercises;
DROP SEQUENCE seq_member_workouts;
DROP SEQUENCE seq_fitness_progress;
DROP SEQUENCE seq_attendance;
DROP SEQUENCE seq_payments;
*/

-- =====================================================================
-- 1. SEQUENCES (Primary Key Generators)
-- =====================================================================
CREATE SEQUENCE seq_admins START WITH 1 INCREMENT BY 1 NOCACHE;
CREATE SEQUENCE seq_members START WITH 1 INCREMENT BY 1 NOCACHE;
CREATE SEQUENCE seq_trainers START WITH 1 INCREMENT BY 1 NOCACHE;
CREATE SEQUENCE seq_membership_plans START WITH 1 INCREMENT BY 1 NOCACHE;
CREATE SEQUENCE seq_memberships START WITH 1 INCREMENT BY 1 NOCACHE;
CREATE SEQUENCE seq_trainer_assignments START WITH 1 INCREMENT BY 1 NOCACHE;
CREATE SEQUENCE seq_workout_plans START WITH 1 INCREMENT BY 1 NOCACHE;
CREATE SEQUENCE seq_exercises START WITH 1 INCREMENT BY 1 NOCACHE;
CREATE SEQUENCE seq_member_workouts START WITH 1 INCREMENT BY 1 NOCACHE;
CREATE SEQUENCE seq_fitness_progress START WITH 1 INCREMENT BY 1 NOCACHE;
CREATE SEQUENCE seq_attendance START WITH 1 INCREMENT BY 1 NOCACHE;
CREATE SEQUENCE seq_payments START WITH 1 INCREMENT BY 1 NOCACHE;

-- =====================================================================
-- 2. TABLES (Normalized Relational Schema)
-- =====================================================================

-- 2.0 Admin Users (for secure dashboard authentication)
CREATE TABLE admins (
    admin_id       NUMBER PRIMARY KEY,
    username       VARCHAR2(50)  NOT NULL,
    full_name      VARCHAR2(100) NOT NULL,
    email          VARCHAR2(120) NOT NULL,
    password_hash  VARCHAR2(255) NOT NULL,
    role           VARCHAR2(20)  DEFAULT 'admin' NOT NULL,
    created_at     TIMESTAMP     DEFAULT CURRENT_TIMESTAMP NOT NULL,
    CONSTRAINT uq_admins_username UNIQUE (username),
    CONSTRAINT uq_admins_email    UNIQUE (email),
    CONSTRAINT chk_admins_role    CHECK (role IN ('admin', 'staff'))
);

-- 2.1 MEMBERS
CREATE TABLE members (
    member_id          NUMBER PRIMARY KEY,
    full_name          VARCHAR2(100) NOT NULL,
    age                NUMBER(3)     NOT NULL,
    gender             VARCHAR2(20)  NOT NULL,
    email              VARCHAR2(120) NOT NULL,
    phone              VARCHAR2(20)  NOT NULL,
    address            VARCHAR2(255),
    emergency_contact  VARCHAR2(100),
    joining_date       DATE          DEFAULT TRUNC(SYSDATE) NOT NULL,
    status             VARCHAR2(20)  DEFAULT 'Active' NOT NULL,
    created_at         TIMESTAMP     DEFAULT CURRENT_TIMESTAMP NOT NULL,
    CONSTRAINT uq_members_email  UNIQUE (email),
    CONSTRAINT uq_members_phone  UNIQUE (phone),
    CONSTRAINT chk_members_age   CHECK (age BETWEEN 12 AND 100),
    CONSTRAINT chk_members_gen   CHECK (gender IN ('Male', 'Female', 'Other')),
    CONSTRAINT chk_members_stat  CHECK (status IN ('Active', 'Inactive'))
);

-- 2.2 TRAINERS
CREATE TABLE trainers (
    trainer_id        NUMBER PRIMARY KEY,
    full_name         VARCHAR2(100) NOT NULL,
    specialization    VARCHAR2(100) NOT NULL,
    experience_years  NUMBER(2)     NOT NULL,
    phone             VARCHAR2(20)  NOT NULL,
    email             VARCHAR2(120) NOT NULL,
    certification     VARCHAR2(120),
    hire_date         DATE          DEFAULT TRUNC(SYSDATE) NOT NULL,
    status            VARCHAR2(20)  DEFAULT 'Active' NOT NULL,
    CONSTRAINT uq_trainers_email UNIQUE (email),
    CONSTRAINT uq_trainers_phone UNIQUE (phone),
    CONSTRAINT chk_trainers_exp  CHECK (experience_years BETWEEN 0 AND 60),
    CONSTRAINT chk_trainers_stat CHECK (status IN ('Active', 'On Leave', 'Inactive'))
);

-- 2.3 MEMBERSHIP_PLANS
CREATE TABLE membership_plans (
    plan_id          NUMBER PRIMARY KEY,
    plan_name        VARCHAR2(60)  NOT NULL,
    duration_months  NUMBER(2)     NOT NULL,
    price            NUMBER(10, 2) NOT NULL,
    description      VARCHAR2(255),
    features         VARCHAR2(400),
    is_active        NUMBER(1)     DEFAULT 1 NOT NULL,
    CONSTRAINT uq_mplans_name   UNIQUE (plan_name),
    CONSTRAINT chk_mplans_dur   CHECK (duration_months IN (1, 3, 6, 12)),
    CONSTRAINT chk_mplans_price CHECK (price > 0),
    CONSTRAINT chk_mplans_act   CHECK (is_active IN (0, 1))
);

-- 2.4 MEMBERSHIPS
CREATE TABLE memberships (
    membership_id  NUMBER PRIMARY KEY,
    member_id      NUMBER       NOT NULL,
    plan_id        NUMBER       NOT NULL,
    start_date     DATE         NOT NULL,
    end_date       DATE         NOT NULL,
    status         VARCHAR2(20) DEFAULT 'Active' NOT NULL,
    notes          VARCHAR2(255),
    created_at     TIMESTAMP    DEFAULT CURRENT_TIMESTAMP NOT NULL,
    CONSTRAINT fk_memberships_member FOREIGN KEY (member_id) REFERENCES members(member_id) ON DELETE CASCADE,
    CONSTRAINT fk_memberships_plan   FOREIGN KEY (plan_id)   REFERENCES membership_plans(plan_id),
    CONSTRAINT chk_memberships_stat  CHECK (status IN ('Active', 'Expired', 'Cancelled')),
    CONSTRAINT chk_memberships_dates CHECK (end_date > start_date)
);

-- 2.5 TRAINER_ASSIGNMENTS
CREATE TABLE trainer_assignments (
    assignment_id  NUMBER PRIMARY KEY,
    member_id      NUMBER       NOT NULL,
    trainer_id     NUMBER       NOT NULL,
    assigned_date  DATE         DEFAULT TRUNC(SYSDATE) NOT NULL,
    status         VARCHAR2(20) DEFAULT 'Active' NOT NULL,
    notes          VARCHAR2(255),
    CONSTRAINT fk_ta_member  FOREIGN KEY (member_id)  REFERENCES members(member_id)  ON DELETE CASCADE,
    CONSTRAINT fk_ta_trainer FOREIGN KEY (trainer_id) REFERENCES trainers(trainer_id) ON DELETE CASCADE,
    CONSTRAINT chk_ta_stat   CHECK (status IN ('Active', 'Completed'))
);

-- 2.6 WORKOUT_PLANS
CREATE TABLE workout_plans (
    workout_plan_id   NUMBER PRIMARY KEY,
    plan_title        VARCHAR2(120) NOT NULL,
    goal              VARCHAR2(80)  NOT NULL,
    difficulty_level  VARCHAR2(20)  DEFAULT 'Intermediate' NOT NULL,
    duration_weeks    NUMBER(3)     NOT NULL,
    description       VARCHAR2(500),
    trainer_id        NUMBER,
    created_at        TIMESTAMP     DEFAULT CURRENT_TIMESTAMP NOT NULL,
    CONSTRAINT uq_wp_title     UNIQUE (plan_title),
    CONSTRAINT fk_wp_trainer   FOREIGN KEY (trainer_id) REFERENCES trainers(trainer_id) ON DELETE SET NULL,
    CONSTRAINT chk_wp_diff     CHECK (difficulty_level IN ('Beginner', 'Intermediate', 'Advanced')),
    CONSTRAINT chk_wp_duration CHECK (duration_weeks BETWEEN 1 AND 52)
);

-- 2.7 EXERCISES
CREATE TABLE exercises (
    exercise_id       NUMBER PRIMARY KEY,
    workout_plan_id   NUMBER        NOT NULL,
    exercise_name     VARCHAR2(120) NOT NULL,
    target_muscle     VARCHAR2(60),
    sets_count        NUMBER(2)     NOT NULL,
    reps              VARCHAR2(30)  NOT NULL,
    duration_minutes  NUMBER(5, 1),
    rest_seconds      NUMBER(4)     DEFAULT 60 NOT NULL,
    notes             VARCHAR2(255),
    CONSTRAINT fk_ex_plan  FOREIGN KEY (workout_plan_id) REFERENCES workout_plans(workout_plan_id) ON DELETE CASCADE,
    CONSTRAINT chk_ex_sets CHECK (sets_count BETWEEN 1 AND 20),
    CONSTRAINT chk_ex_dur  CHECK (duration_minutes IS NULL OR duration_minutes > 0),
    CONSTRAINT chk_ex_rest CHECK (rest_seconds >= 0)
);

-- 2.7b MEMBER_WORKOUT_PLANS (Junction table assigning workout plans to members)
CREATE TABLE member_workout_plans (
    assignment_id    NUMBER PRIMARY KEY,
    member_id        NUMBER       NOT NULL,
    workout_plan_id  NUMBER       NOT NULL,
    assigned_date    DATE         DEFAULT TRUNC(SYSDATE) NOT NULL,
    status           VARCHAR2(20) DEFAULT 'Active' NOT NULL,
    CONSTRAINT fk_mwp_member FOREIGN KEY (member_id)       REFERENCES members(member_id)             ON DELETE CASCADE,
    CONSTRAINT fk_mwp_plan   FOREIGN KEY (workout_plan_id) REFERENCES workout_plans(workout_plan_id) ON DELETE CASCADE,
    CONSTRAINT uq_member_workout UNIQUE (member_id, workout_plan_id),
    CONSTRAINT chk_mwp_stat  CHECK (status IN ('Active', 'Completed', 'Paused'))
);

-- 2.8 FITNESS_PROGRESS
CREATE TABLE fitness_progress (
    progress_id    NUMBER PRIMARY KEY,
    member_id      NUMBER       NOT NULL,
    recorded_date  DATE         DEFAULT TRUNC(SYSDATE) NOT NULL,
    weight_kg      NUMBER(5, 2) NOT NULL,
    height_cm      NUMBER(5, 2) NOT NULL,
    bmi            NUMBER(4, 2) NOT NULL,
    body_fat_pct   NUMBER(4, 2),
    notes          VARCHAR2(255),
    CONSTRAINT fk_fp_member  FOREIGN KEY (member_id) REFERENCES members(member_id) ON DELETE CASCADE,
    CONSTRAINT chk_fp_weight CHECK (weight_kg BETWEEN 20 AND 350),
    CONSTRAINT chk_fp_height CHECK (height_cm BETWEEN 100 AND 250),
    CONSTRAINT chk_fp_bmi    CHECK (bmi BETWEEN 5 AND 100),
    CONSTRAINT chk_fp_bf     CHECK (body_fat_pct IS NULL OR body_fat_pct BETWEEN 2 AND 70)
);

-- 2.9 ATTENDANCE
-- Unique constraint (member_id, attendance_date) guarantees no duplicate check-ins per day
CREATE TABLE attendance (
    attendance_id    NUMBER PRIMARY KEY,
    member_id        NUMBER    NOT NULL,
    attendance_date  DATE      DEFAULT TRUNC(SYSDATE) NOT NULL,
    check_in_time    TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL,
    check_out_time   TIMESTAMP,
    notes            VARCHAR2(200),
    CONSTRAINT fk_att_member FOREIGN KEY (member_id) REFERENCES members(member_id) ON DELETE CASCADE,
    CONSTRAINT uq_member_attendance_day UNIQUE (member_id, attendance_date),
    CONSTRAINT chk_attendance_times CHECK (check_out_time IS NULL OR check_out_time >= check_in_time)
);

-- 2.10 PAYMENTS
CREATE TABLE payments (
    payment_id      NUMBER PRIMARY KEY,
    member_id       NUMBER        NOT NULL,
    membership_id   NUMBER,
    amount          NUMBER(10, 2) NOT NULL,
    payment_date    DATE          DEFAULT TRUNC(SYSDATE) NOT NULL,
    payment_method  VARCHAR2(30)  NOT NULL,
    payment_status  VARCHAR2(20)  DEFAULT 'Paid' NOT NULL,
    reference_no    VARCHAR2(60),
    notes           VARCHAR2(255),
    created_at      TIMESTAMP     DEFAULT CURRENT_TIMESTAMP NOT NULL,
    CONSTRAINT fk_pay_member     FOREIGN KEY (member_id)     REFERENCES members(member_id)         ON DELETE CASCADE,
    CONSTRAINT fk_pay_membership FOREIGN KEY (membership_id) REFERENCES memberships(membership_id) ON DELETE SET NULL,
    CONSTRAINT chk_pay_amount    CHECK (amount > 0),
    CONSTRAINT chk_pay_method    CHECK (payment_method IN ('Cash', 'Card', 'UPI', 'Bank Transfer', 'Online')),
    CONSTRAINT chk_pay_status    CHECK (payment_status IN ('Paid', 'Pending', 'Refunded'))
);

-- =====================================================================
-- 3. AUTO-ID TRIGGERS (Convenient for direct SQL inserts as well)
-- =====================================================================
CREATE OR REPLACE TRIGGER trg_admins_id
BEFORE INSERT ON admins FOR EACH ROW
WHEN (NEW.admin_id IS NULL)
BEGIN SELECT seq_admins.NEXTVAL INTO :NEW.admin_id FROM dual; END;
/

CREATE OR REPLACE TRIGGER trg_members_id
BEFORE INSERT ON members FOR EACH ROW
WHEN (NEW.member_id IS NULL)
BEGIN SELECT seq_members.NEXTVAL INTO :NEW.member_id FROM dual; END;
/

CREATE OR REPLACE TRIGGER trg_trainers_id
BEFORE INSERT ON trainers FOR EACH ROW
WHEN (NEW.trainer_id IS NULL)
BEGIN SELECT seq_trainers.NEXTVAL INTO :NEW.trainer_id FROM dual; END;
/

CREATE OR REPLACE TRIGGER trg_membership_plans_id
BEFORE INSERT ON membership_plans FOR EACH ROW
WHEN (NEW.plan_id IS NULL)
BEGIN SELECT seq_membership_plans.NEXTVAL INTO :NEW.plan_id FROM dual; END;
/

CREATE OR REPLACE TRIGGER trg_memberships_id
BEFORE INSERT ON memberships FOR EACH ROW
WHEN (NEW.membership_id IS NULL)
BEGIN SELECT seq_memberships.NEXTVAL INTO :NEW.membership_id FROM dual; END;
/

CREATE OR REPLACE TRIGGER trg_trainer_assignments_id
BEFORE INSERT ON trainer_assignments FOR EACH ROW
WHEN (NEW.assignment_id IS NULL)
BEGIN SELECT seq_trainer_assignments.NEXTVAL INTO :NEW.assignment_id FROM dual; END;
/

CREATE OR REPLACE TRIGGER trg_workout_plans_id
BEFORE INSERT ON workout_plans FOR EACH ROW
WHEN (NEW.workout_plan_id IS NULL)
BEGIN SELECT seq_workout_plans.NEXTVAL INTO :NEW.workout_plan_id FROM dual; END;
/

CREATE OR REPLACE TRIGGER trg_exercises_id
BEFORE INSERT ON exercises FOR EACH ROW
WHEN (NEW.exercise_id IS NULL)
BEGIN SELECT seq_exercises.NEXTVAL INTO :NEW.exercise_id FROM dual; END;
/

CREATE OR REPLACE TRIGGER trg_member_workouts_id
BEFORE INSERT ON member_workout_plans FOR EACH ROW
WHEN (NEW.assignment_id IS NULL)
BEGIN SELECT seq_member_workouts.NEXTVAL INTO :NEW.assignment_id FROM dual; END;
/

CREATE OR REPLACE TRIGGER trg_fitness_progress_id
BEFORE INSERT ON fitness_progress FOR EACH ROW
WHEN (NEW.progress_id IS NULL)
BEGIN SELECT seq_fitness_progress.NEXTVAL INTO :NEW.progress_id FROM dual; END;
/

CREATE OR REPLACE TRIGGER trg_attendance_id
BEFORE INSERT ON attendance FOR EACH ROW
WHEN (NEW.attendance_id IS NULL)
BEGIN SELECT seq_attendance.NEXTVAL INTO :NEW.attendance_id FROM dual; END;
/

CREATE OR REPLACE TRIGGER trg_payments_id
BEFORE INSERT ON payments FOR EACH ROW
WHEN (NEW.payment_id IS NULL)
BEGIN SELECT seq_payments.NEXTVAL INTO :NEW.payment_id FROM dual; END;
/

-- =====================================================================
-- 4. INDEXES (Query Performance Optimization)
-- =====================================================================
CREATE INDEX idx_members_name         ON members (full_name);
CREATE INDEX idx_members_joining_date ON members (joining_date);
CREATE INDEX idx_members_status       ON members (status);

CREATE INDEX idx_memberships_member   ON memberships (member_id);
CREATE INDEX idx_memberships_plan     ON memberships (plan_id);
CREATE INDEX idx_memberships_end_date ON memberships (end_date);
CREATE INDEX idx_memberships_status   ON memberships (status);

CREATE INDEX idx_ta_member            ON trainer_assignments (member_id);
CREATE INDEX idx_ta_trainer           ON trainer_assignments (trainer_id);

CREATE INDEX idx_wp_trainer           ON workout_plans (trainer_id);
CREATE INDEX idx_exercises_plan       ON exercises (workout_plan_id);
CREATE INDEX idx_mwp_member           ON member_workout_plans (member_id);
CREATE INDEX idx_mwp_plan             ON member_workout_plans (workout_plan_id);

CREATE INDEX idx_fp_member_date       ON fitness_progress (member_id, recorded_date);

CREATE INDEX idx_att_date             ON attendance (attendance_date);
CREATE INDEX idx_att_member           ON attendance (member_id);

CREATE INDEX idx_pay_member           ON payments (member_id);
CREATE INDEX idx_pay_membership       ON payments (membership_id);
CREATE INDEX idx_pay_date             ON payments (payment_date);
CREATE INDEX idx_pay_status           ON payments (payment_status);

-- =====================================================================
-- 5. SAMPLE DATA
-- Relative dates using TRUNC(SYSDATE) ensure charts, today's attendance,
-- monthly revenue, and upcoming expirations always look realistic.
-- =====================================================================

-- Default Admin Account
-- Username: admin
-- Password: Admin@123 (Change immediately after first login in production!)
INSERT INTO admins (admin_id, username, full_name, email, password_hash, role)
VALUES (
    seq_admins.NEXTVAL,
    'admin',
    'Alex Mercer',
    'admin@pulsefitgym.com',
    'pbkdf2:sha256:1000000$G93fCSJdKxOWqsAd$f5bf0c3efbf1f45c17f33baf0c9cc2cbffb5c08f2e701e44943a7421c8fb307a',
    'admin'
);

-- Membership Plans (4 core tiers)
INSERT INTO membership_plans (plan_id, plan_name, duration_months, price, description, features, is_active)
VALUES (seq_membership_plans.NEXTVAL, 'Monthly', 1, 49.00,
        'Flexible month-to-month gym access with no long-term commitment.',
        'Full gym floor access, Locker room, 1 Orientation session', 1);

INSERT INTO membership_plans (plan_id, plan_name, duration_months, price, description, features, is_active)
VALUES (seq_membership_plans.NEXTVAL, 'Quarterly', 3, 129.00,
        'Ideal 3-month fitness jumpstart with group classes included.',
        'Full gym access, Group classes, Monthly BMI check, Locker room', 1);

INSERT INTO membership_plans (plan_id, plan_name, duration_months, price, description, features, is_active)
VALUES (seq_membership_plans.NEXTVAL, 'Half-Yearly', 6, 239.00,
        'Committed 6-month transformation package with trainer guidance.',
        'Full gym access, All group classes, 2 PT sessions/month, Sauna access', 1);

INSERT INTO membership_plans (plan_id, plan_name, duration_months, price, description, features, is_active)
VALUES (seq_membership_plans.NEXTVAL, 'Yearly', 12, 429.00,
        'Best value annual pass with full VIP perks and nutrition check-ins.',
        'Unlimited gym + classes, 4 PT sessions/month, Sauna, Guest passes, Diet consult', 1);

-- Trainers (5 specialists)
INSERT INTO trainers (trainer_id, full_name, specialization, experience_years, phone, email, certification, hire_date, status)
VALUES (seq_trainers.NEXTVAL, 'Marcus Vance', 'Strength & Conditioning', 8, '555-0201', 'marcus.vance@pulsefitgym.com', 'CSCS, NSCA-CPT', TRUNC(SYSDATE) - 920, 'Active');

INSERT INTO trainers (trainer_id, full_name, specialization, experience_years, phone, email, certification, hire_date, status)
VALUES (seq_trainers.NEXTVAL, 'Priya Nair', 'HIIT & Fat Loss', 6, '555-0202', 'priya.nair@pulsefitgym.com', 'ACE-CPT, Precision Nutrition L1', TRUNC(SYSDATE) - 680, 'Active');

INSERT INTO trainers (trainer_id, full_name, specialization, experience_years, phone, email, certification, hire_date, status)
VALUES (seq_trainers.NEXTVAL, 'David Kim', 'Hypertrophy & Bodybuilding', 10, '555-0203', 'david.kim@pulsefitgym.com', 'NASM-CPT, PES', TRUNC(SYSDATE) - 1150, 'Active');

INSERT INTO trainers (trainer_id, full_name, specialization, experience_years, phone, email, certification, hire_date, status)
VALUES (seq_trainers.NEXTVAL, 'Elena Rostova', 'Mobility & Yoga', 7, '555-0204', 'elena.rostova@pulsefitgym.com', 'RYT-500, FRCms', TRUNC(SYSDATE) - 540, 'Active');

INSERT INTO trainers (trainer_id, full_name, specialization, experience_years, phone, email, certification, hire_date, status)
VALUES (seq_trainers.NEXTVAL, 'Jordan Brooks', 'Functional CrossFit', 5, '555-0205', 'jordan.brooks@pulsefitgym.com', 'CF-L2, USAW-L1', TRUNC(SYSDATE) - 310, 'On Leave');

-- Members (12 realistic members spread over the past 6 months)
INSERT INTO members (member_id, full_name, age, gender, email, phone, address, emergency_contact, joining_date, status)
VALUES (seq_members.NEXTVAL, 'Aarav Sharma', 26, 'Male', 'aarav.sharma@example.com', '555-1001', '412 Oakwood Ave', 'Meera Sharma (555-9001)', ADD_MONTHS(TRUNC(SYSDATE), -5) - 5, 'Active');

INSERT INTO members (member_id, full_name, age, gender, email, phone, address, emergency_contact, joining_date, status)
VALUES (seq_members.NEXTVAL, 'Sophia Patel', 29, 'Female', 'sophia.patel@example.com', '555-1002', '89 Maple Ridge Dr', 'Raj Patel (555-9002)', ADD_MONTHS(TRUNC(SYSDATE), -5) + 4, 'Active');

INSERT INTO members (member_id, full_name, age, gender, email, phone, address, emergency_contact, joining_date, status)
VALUES (seq_members.NEXTVAL, 'Liam Carter', 34, 'Male', 'liam.carter@example.com', '555-1003', '17 Pinecrest Ln', 'Grace Carter (555-9003)', ADD_MONTHS(TRUNC(SYSDATE), -4) - 2, 'Active');

INSERT INTO members (member_id, full_name, age, gender, email, phone, address, emergency_contact, joining_date, status)
VALUES (seq_members.NEXTVAL, 'Maya Verma', 24, 'Female', 'maya.verma@example.com', '555-1004', '204 Cedar Park Blvd', 'Anil Verma (555-9004)', ADD_MONTHS(TRUNC(SYSDATE), -4) + 8, 'Active');

INSERT INTO members (member_id, full_name, age, gender, email, phone, address, emergency_contact, joining_date, status)
VALUES (seq_members.NEXTVAL, 'Noah Fernandez', 31, 'Male', 'noah.fernandez@example.com', '555-1005', '650 Riverfront Way', 'Lucas Fernandez (555-9005)', ADD_MONTHS(TRUNC(SYSDATE), -3) - 6, 'Active');

INSERT INTO members (member_id, full_name, age, gender, email, phone, address, emergency_contact, joining_date, status)
VALUES (seq_members.NEXTVAL, 'Chloe Bennett', 27, 'Female', 'chloe.bennett@example.com', '555-1006', '38 Willow St', 'Hannah Bennett (555-9006)', ADD_MONTHS(TRUNC(SYSDATE), -3) + 7, 'Active');

INSERT INTO members (member_id, full_name, age, gender, email, phone, address, emergency_contact, joining_date, status)
VALUES (seq_members.NEXTVAL, 'Rohan Kulkarni', 22, 'Male', 'rohan.kulkarni@example.com', '555-1007', '721 Elm Court', 'Sanjay Kulkarni (555-9007)', ADD_MONTHS(TRUNC(SYSDATE), -2) - 4, 'Active');

INSERT INTO members (member_id, full_name, age, gender, email, phone, address, emergency_contact, joining_date, status)
VALUES (seq_members.NEXTVAL, 'Isabella Morris', 36, 'Female', 'isabella.morris@example.com', '555-1008', '119 Harbor View', 'Daniel Morris (555-9008)', ADD_MONTHS(TRUNC(SYSDATE), -2) + 6, 'Active');

INSERT INTO members (member_id, full_name, age, gender, email, phone, address, emergency_contact, joining_date, status)
VALUES (seq_members.NEXTVAL, 'Ethan Wright', 28, 'Male', 'ethan.wright@example.com', '555-1009', '54 Summit Rd', 'Olivia Wright (555-9009)', ADD_MONTHS(TRUNC(SYSDATE), -1) - 3, 'Active');

INSERT INTO members (member_id, full_name, age, gender, email, phone, address, emergency_contact, joining_date, status)
VALUES (seq_members.NEXTVAL, 'Ananya Rao', 25, 'Female', 'ananya.rao@example.com', '555-1010', '308 Lotus Terrace', 'Kavita Rao (555-9010)', ADD_MONTHS(TRUNC(SYSDATE), -1) + 5, 'Active');

INSERT INTO members (member_id, full_name, age, gender, email, phone, address, emergency_contact, joining_date, status)
VALUES (seq_members.NEXTVAL, 'Lucas Morales', 41, 'Male', 'lucas.morales@example.com', '555-1011', '902 Birch Ave', 'Elena Morales (555-9011)', TRUNC(SYSDATE) - 18, 'Active');

INSERT INTO members (member_id, full_name, age, gender, email, phone, address, emergency_contact, joining_date, status)
VALUES (seq_members.NEXTVAL, 'Zoya Khan', 23, 'Female', 'zoya.khan@example.com', '555-1012', '145 Greenfield Way', 'Tariq Khan (555-9012)', TRUNC(SYSDATE) - 6, 'Active');

-- Memberships (mix of Active, Expiring Soon, and Expired)
-- Member 1: Yearly (Active)
INSERT INTO memberships (membership_id, member_id, plan_id, start_date, end_date, status, notes)
VALUES (seq_memberships.NEXTVAL, 1, 4, ADD_MONTHS(TRUNC(SYSDATE), -5), ADD_MONTHS(TRUNC(SYSDATE), 7), 'Active', 'Annual VIP signup');

-- Member 2: Half-Yearly (Active, expiring soon in 12 days)
INSERT INTO memberships (membership_id, member_id, plan_id, start_date, end_date, status, notes)
VALUES (seq_memberships.NEXTVAL, 2, 3, ADD_MONTHS(TRUNC(SYSDATE), -6) + 12, TRUNC(SYSDATE) + 12, 'Active', 'Renewal reminder sent');

-- Member 3: Quarterly (Expired)
INSERT INTO memberships (membership_id, member_id, plan_id, start_date, end_date, status, notes)
VALUES (seq_memberships.NEXTVAL, 3, 2, ADD_MONTHS(TRUNC(SYSDATE), -4), ADD_MONTHS(TRUNC(SYSDATE), -1), 'Expired', 'Awaiting renewal');

-- Member 4: Half-Yearly (Active)
INSERT INTO memberships (membership_id, member_id, plan_id, start_date, end_date, status, notes)
VALUES (seq_memberships.NEXTVAL, 4, 3, ADD_MONTHS(TRUNC(SYSDATE), -3), ADD_MONTHS(TRUNC(SYSDATE), 3), 'Active', 'Renewed on time');

-- Member 5: Monthly (Expired)
INSERT INTO memberships (membership_id, member_id, plan_id, start_date, end_date, status, notes)
VALUES (seq_memberships.NEXTVAL, 5, 1, ADD_MONTHS(TRUNC(SYSDATE), -2), ADD_MONTHS(TRUNC(SYSDATE), -1), 'Expired', 'Switched travel schedule');

-- Member 6: Yearly (Active)
INSERT INTO memberships (membership_id, member_id, plan_id, start_date, end_date, status, notes)
VALUES (seq_memberships.NEXTVAL, 6, 4, ADD_MONTHS(TRUNC(SYSDATE), -3), ADD_MONTHS(TRUNC(SYSDATE), 9), 'Active', 'Annual corporate perk');

-- Member 7: Quarterly (Active, expiring in 6 days)
INSERT INTO memberships (membership_id, member_id, plan_id, start_date, end_date, status, notes)
VALUES (seq_memberships.NEXTVAL, 7, 2, ADD_MONTHS(TRUNC(SYSDATE), -3) + 6, TRUNC(SYSDATE) + 6, 'Active', 'Expiring this week');

-- Member 8: Quarterly (Active)
INSERT INTO memberships (membership_id, member_id, plan_id, start_date, end_date, status, notes)
VALUES (seq_memberships.NEXTVAL, 8, 2, ADD_MONTHS(TRUNC(SYSDATE), -1), ADD_MONTHS(TRUNC(SYSDATE), 2), 'Active', 'Morning batch');

-- Member 9: Monthly (Active, expiring in 3 days)
INSERT INTO memberships (membership_id, member_id, plan_id, start_date, end_date, status, notes)
VALUES (seq_memberships.NEXTVAL, 9, 1, TRUNC(SYSDATE) - 27, TRUNC(SYSDATE) + 3, 'Active', 'Trial month');

-- Member 10: Half-Yearly (Active)
INSERT INTO memberships (membership_id, member_id, plan_id, start_date, end_date, status, notes)
VALUES (seq_memberships.NEXTVAL, 10, 3, TRUNC(SYSDATE) - 25, ADD_MONTHS(TRUNC(SYSDATE), 6) - 25, 'Active', 'Strength program');

-- Member 11: Monthly (Active)
INSERT INTO memberships (membership_id, member_id, plan_id, start_date, end_date, status, notes)
VALUES (seq_memberships.NEXTVAL, 11, 1, TRUNC(SYSDATE) - 18, TRUNC(SYSDATE) + 12, 'Active', 'Evening sessions');

-- Member 12: Yearly (Active)
INSERT INTO memberships (membership_id, member_id, plan_id, start_date, end_date, status, notes)
VALUES (seq_memberships.NEXTVAL, 12, 4, TRUNC(SYSDATE) - 6, ADD_MONTHS(TRUNC(SYSDATE), 12) - 6, 'Active', 'New annual member');

-- Trainer Assignments
INSERT INTO trainer_assignments (assignment_id, member_id, trainer_id, assigned_date, status, notes)
VALUES (seq_trainer_assignments.NEXTVAL, 1, 1, ADD_MONTHS(TRUNC(SYSDATE), -5), 'Active', 'Strength & barbell focus');

INSERT INTO trainer_assignments (assignment_id, member_id, trainer_id, assigned_date, status, notes)
VALUES (seq_trainer_assignments.NEXTVAL, 2, 2, ADD_MONTHS(TRUNC(SYSDATE), -4), 'Active', 'HIIT conditioning');

INSERT INTO trainer_assignments (assignment_id, member_id, trainer_id, assigned_date, status, notes)
VALUES (seq_trainer_assignments.NEXTVAL, 4, 4, ADD_MONTHS(TRUNC(SYSDATE), -3), 'Active', 'Mobility and posture');

INSERT INTO trainer_assignments (assignment_id, member_id, trainer_id, assigned_date, status, notes)
VALUES (seq_trainer_assignments.NEXTVAL, 6, 3, ADD_MONTHS(TRUNC(SYSDATE), -2), 'Active', 'Hypertrophy upper/lower split');

INSERT INTO trainer_assignments (assignment_id, member_id, trainer_id, assigned_date, status, notes)
VALUES (seq_trainer_assignments.NEXTVAL, 7, 1, ADD_MONTHS(TRUNC(SYSDATE), -2), 'Active', 'Compound lift progression');

INSERT INTO trainer_assignments (assignment_id, member_id, trainer_id, assigned_date, status, notes)
VALUES (seq_trainer_assignments.NEXTVAL, 10, 2, TRUNC(SYSDATE) - 20, 'Active', 'Fat loss circuit');

INSERT INTO trainer_assignments (assignment_id, member_id, trainer_id, assigned_date, status, notes)
VALUES (seq_trainer_assignments.NEXTVAL, 12, 3, TRUNC(SYSDATE) - 5, 'Active', 'Beginner muscle build');

-- Workout Plans
INSERT INTO workout_plans (workout_plan_id, plan_title, goal, difficulty_level, duration_weeks, description, trainer_id)
VALUES (seq_workout_plans.NEXTVAL, 'Titan Strength Builder', 'Strength Gain', 'Intermediate', 8,
        'Progressive overload program focused on major compound lifts and core stability.', 1);

INSERT INTO workout_plans (workout_plan_id, plan_title, goal, difficulty_level, duration_weeks, description, trainer_id)
VALUES (seq_workout_plans.NEXTVAL, 'Neon Burn HIIT', 'Fat Loss', 'Intermediate', 6,
        'High-intensity metabolic conditioning paired with bodyweight power movements.', 2);

INSERT INTO workout_plans (workout_plan_id, plan_title, goal, difficulty_level, duration_weeks, description, trainer_id)
VALUES (seq_workout_plans.NEXTVAL, 'Lean Hypertrophy Split', 'Muscle Growth', 'Advanced', 12,
        'Structured push/pull/legs hypertrophy program maximizing time under tension.', 3);

INSERT INTO workout_plans (workout_plan_id, plan_title, goal, difficulty_level, duration_weeks, description, trainer_id)
VALUES (seq_workout_plans.NEXTVAL, 'Foundation Mobility Flow', 'Flexibility & Recovery', 'Beginner', 4,
        'Joint mobility, core control, and active recovery routine for everyday athletes.', 4);

-- Exercises
INSERT INTO exercises (exercise_id, workout_plan_id, exercise_name, target_muscle, sets_count, reps, duration_minutes, rest_seconds, notes)
VALUES (seq_exercises.NEXTVAL, 1, 'Barbell Back Squat', 'Quadriceps', 4, '6-8', 15, 120, 'Keep chest tall, full depth');
INSERT INTO exercises (exercise_id, workout_plan_id, exercise_name, target_muscle, sets_count, reps, duration_minutes, rest_seconds, notes)
VALUES (seq_exercises.NEXTVAL, 1, 'Barbell Bench Press', 'Chest', 4, '6-8', 12, 90, 'Pause briefly at bottom');
INSERT INTO exercises (exercise_id, workout_plan_id, exercise_name, target_muscle, sets_count, reps, duration_minutes, rest_seconds, notes)
VALUES (seq_exercises.NEXTVAL, 1, 'Conventional Deadlift', 'Posterior Chain', 3, '5', 14, 150, 'Brace core tightly');
INSERT INTO exercises (exercise_id, workout_plan_id, exercise_name, target_muscle, sets_count, reps, duration_minutes, rest_seconds, notes)
VALUES (seq_exercises.NEXTVAL, 1, 'Weighted Plank Hold', 'Core', 3, '60 sec', 5, 60, 'Neutral spine');

INSERT INTO exercises (exercise_id, workout_plan_id, exercise_name, target_muscle, sets_count, reps, duration_minutes, rest_seconds, notes)
VALUES (seq_exercises.NEXTVAL, 2, 'Kettlebell Swings', 'Full Body', 4, '20', 8, 45, 'Explosive hip hinge');
INSERT INTO exercises (exercise_id, workout_plan_id, exercise_name, target_muscle, sets_count, reps, duration_minutes, rest_seconds, notes)
VALUES (seq_exercises.NEXTVAL, 2, 'Battle Rope Slams', 'Shoulders & Cardio', 4, '40 sec', 6, 30, 'Maintain athletic stance');
INSERT INTO exercises (exercise_id, workout_plan_id, exercise_name, target_muscle, sets_count, reps, duration_minutes, rest_seconds, notes)
VALUES (seq_exercises.NEXTVAL, 2, 'Burpee Box Jumps', 'Full Body', 3, '12', 8, 45, 'Step down to protect joints');
INSERT INTO exercises (exercise_id, workout_plan_id, exercise_name, target_muscle, sets_count, reps, duration_minutes, rest_seconds, notes)
VALUES (seq_exercises.NEXTVAL, 2, 'Treadmill Sprint Intervals', 'Cardio', 6, '30 sec', 10, 60, '90% effort sprints');

INSERT INTO exercises (exercise_id, workout_plan_id, exercise_name, target_muscle, sets_count, reps, duration_minutes, rest_seconds, notes)
VALUES (seq_exercises.NEXTVAL, 3, 'Incline Dumbbell Press', 'Upper Chest', 4, '10-12', 12, 75, 'Controlled 3s eccentric');
INSERT INTO exercises (exercise_id, workout_plan_id, exercise_name, target_muscle, sets_count, reps, duration_minutes, rest_seconds, notes)
VALUES (seq_exercises.NEXTVAL, 3, 'Weighted Pull-Ups', 'Back', 4, '8-10', 10, 90, 'Full hang at bottom');
INSERT INTO exercises (exercise_id, workout_plan_id, exercise_name, target_muscle, sets_count, reps, duration_minutes, rest_seconds, notes)
VALUES (seq_exercises.NEXTVAL, 3, 'Romanian Deadlift', 'Hamstrings', 4, '10', 12, 90, 'Stretch hamstrings deeply');
INSERT INTO exercises (exercise_id, workout_plan_id, exercise_name, target_muscle, sets_count, reps, duration_minutes, rest_seconds, notes)
VALUES (seq_exercises.NEXTVAL, 3, 'Cable Lateral Raises', 'Shoulders', 3, '15', 8, 45, 'Lead with elbows');

INSERT INTO exercises (exercise_id, workout_plan_id, exercise_name, target_muscle, sets_count, reps, duration_minutes, rest_seconds, notes)
VALUES (seq_exercises.NEXTVAL, 4, 'Cat-Cow Thoracic Flow', 'Spine', 3, '12', 6, 30, 'Sync movement with breath');
INSERT INTO exercises (exercise_id, workout_plan_id, exercise_name, target_muscle, sets_count, reps, duration_minutes, rest_seconds, notes)
VALUES (seq_exercises.NEXTVAL, 4, '90/90 Hip Switches', 'Hips', 3, '10 each', 8, 30, 'Keep torso upright');
INSERT INTO exercises (exercise_id, workout_plan_id, exercise_name, target_muscle, sets_count, reps, duration_minutes, rest_seconds, notes)
VALUES (seq_exercises.NEXTVAL, 4, 'Dead Bug Core Sequence', 'Core', 3, '12 each', 6, 45, 'Press lower back to floor');

-- Member Workout Plan Assignments
INSERT INTO member_workout_plans (assignment_id, member_id, workout_plan_id, assigned_date, status)
VALUES (seq_member_workouts.NEXTVAL, 1, 1, ADD_MONTHS(TRUNC(SYSDATE), -4), 'Active');
INSERT INTO member_workout_plans (assignment_id, member_id, workout_plan_id, assigned_date, status)
VALUES (seq_member_workouts.NEXTVAL, 2, 2, ADD_MONTHS(TRUNC(SYSDATE), -3), 'Active');
INSERT INTO member_workout_plans (assignment_id, member_id, workout_plan_id, assigned_date, status)
VALUES (seq_member_workouts.NEXTVAL, 4, 4, ADD_MONTHS(TRUNC(SYSDATE), -2), 'Active');
INSERT INTO member_workout_plans (assignment_id, member_id, workout_plan_id, assigned_date, status)
VALUES (seq_member_workouts.NEXTVAL, 6, 3, ADD_MONTHS(TRUNC(SYSDATE), -2), 'Active');
INSERT INTO member_workout_plans (assignment_id, member_id, workout_plan_id, assigned_date, status)
VALUES (seq_member_workouts.NEXTVAL, 7, 1, TRUNC(SYSDATE) - 45, 'Active');
INSERT INTO member_workout_plans (assignment_id, member_id, workout_plan_id, assigned_date, status)
VALUES (seq_member_workouts.NEXTVAL, 10, 2, TRUNC(SYSDATE) - 20, 'Active');
INSERT INTO member_workout_plans (assignment_id, member_id, workout_plan_id, assigned_date, status)
VALUES (seq_member_workouts.NEXTVAL, 12, 4, TRUNC(SYSDATE) - 5, 'Active');

-- Fitness Progress History (shows clear trends for line charts!)
-- Aarav Sharma (cutting weight smoothly)
INSERT INTO fitness_progress (progress_id, member_id, recorded_date, weight_kg, height_cm, bmi, body_fat_pct, notes)
VALUES (seq_fitness_progress.NEXTVAL, 1, ADD_MONTHS(TRUNC(SYSDATE), -5), 88.4, 178, 27.90, 22.8, 'Initial baseline assessment');
INSERT INTO fitness_progress (progress_id, member_id, recorded_date, weight_kg, height_cm, bmi, body_fat_pct, notes)
VALUES (seq_fitness_progress.NEXTVAL, 1, ADD_MONTHS(TRUNC(SYSDATE), -4), 86.2, 178, 27.21, 21.5, 'Consistent strength sessions');
INSERT INTO fitness_progress (progress_id, member_id, recorded_date, weight_kg, height_cm, bmi, body_fat_pct, notes)
VALUES (seq_fitness_progress.NEXTVAL, 1, ADD_MONTHS(TRUNC(SYSDATE), -3), 84.5, 178, 26.67, 20.1, 'Added 2 cardio days');
INSERT INTO fitness_progress (progress_id, member_id, recorded_date, weight_kg, height_cm, bmi, body_fat_pct, notes)
VALUES (seq_fitness_progress.NEXTVAL, 1, ADD_MONTHS(TRUNC(SYSDATE), -2), 82.8, 178, 26.13, 18.9, 'Strength PR on squat');
INSERT INTO fitness_progress (progress_id, member_id, recorded_date, weight_kg, height_cm, bmi, body_fat_pct, notes)
VALUES (seq_fitness_progress.NEXTVAL, 1, ADD_MONTHS(TRUNC(SYSDATE), -1), 81.1, 178, 25.60, 17.6, 'Great energy and recovery');
INSERT INTO fitness_progress (progress_id, member_id, recorded_date, weight_kg, height_cm, bmi, body_fat_pct, notes)
VALUES (seq_fitness_progress.NEXTVAL, 1, TRUNC(SYSDATE) - 3, 79.6, 178, 25.12, 16.5, 'Nearly at target weight');

-- Sophia Patel (toning & recomposition)
INSERT INTO fitness_progress (progress_id, member_id, recorded_date, weight_kg, height_cm, bmi, body_fat_pct, notes)
VALUES (seq_fitness_progress.NEXTVAL, 2, ADD_MONTHS(TRUNC(SYSDATE), -4), 68.0, 165, 24.98, 27.4, 'Starting HIIT block');
INSERT INTO fitness_progress (progress_id, member_id, recorded_date, weight_kg, height_cm, bmi, body_fat_pct, notes)
VALUES (seq_fitness_progress.NEXTVAL, 2, ADD_MONTHS(TRUNC(SYSDATE), -3), 66.3, 165, 24.35, 25.9, 'Improved endurance');
INSERT INTO fitness_progress (progress_id, member_id, recorded_date, weight_kg, height_cm, bmi, body_fat_pct, notes)
VALUES (seq_fitness_progress.NEXTVAL, 2, ADD_MONTHS(TRUNC(SYSDATE), -2), 64.9, 165, 23.84, 24.5, 'Consistent protein intake');
INSERT INTO fitness_progress (progress_id, member_id, recorded_date, weight_kg, height_cm, bmi, body_fat_pct, notes)
VALUES (seq_fitness_progress.NEXTVAL, 2, ADD_MONTHS(TRUNC(SYSDATE), -1), 63.4, 165, 23.29, 23.1, 'Visible waist reduction');
INSERT INTO fitness_progress (progress_id, member_id, recorded_date, weight_kg, height_cm, bmi, body_fat_pct, notes)
VALUES (seq_fitness_progress.NEXTVAL, 2, TRUNC(SYSDATE) - 4, 62.1, 165, 22.81, 22.0, 'Hit fitness goal');

-- Rohan Kulkarni (lean bulk)
INSERT INTO fitness_progress (progress_id, member_id, recorded_date, weight_kg, height_cm, bmi, body_fat_pct, notes)
VALUES (seq_fitness_progress.NEXTVAL, 7, ADD_MONTHS(TRUNC(SYSDATE), -2), 61.5, 175, 20.08, 12.4, 'Lean bulk baseline');
INSERT INTO fitness_progress (progress_id, member_id, recorded_date, weight_kg, height_cm, bmi, body_fat_pct, notes)
VALUES (seq_fitness_progress.NEXTVAL, 7, ADD_MONTHS(TRUNC(SYSDATE), -1), 63.2, 175, 20.64, 12.8, 'Solid strength increase');
INSERT INTO fitness_progress (progress_id, member_id, recorded_date, weight_kg, height_cm, bmi, body_fat_pct, notes)
VALUES (seq_fitness_progress.NEXTVAL, 7, TRUNC(SYSDATE) - 5, 64.8, 175, 21.16, 13.1, 'On track for +5 kg goal');

-- Maya Verma & Chloe Bennett & Zoya Khan
INSERT INTO fitness_progress (progress_id, member_id, recorded_date, weight_kg, height_cm, bmi, body_fat_pct, notes)
VALUES (seq_fitness_progress.NEXTVAL, 4, ADD_MONTHS(TRUNC(SYSDATE), -3), 59.0, 162, 22.48, 24.0, 'Baseline');
INSERT INTO fitness_progress (progress_id, member_id, recorded_date, weight_kg, height_cm, bmi, body_fat_pct, notes)
VALUES (seq_fitness_progress.NEXTVAL, 4, TRUNC(SYSDATE) - 10, 57.5, 162, 21.91, 22.2, 'Great posture improvements');

INSERT INTO fitness_progress (progress_id, member_id, recorded_date, weight_kg, height_cm, bmi, body_fat_pct, notes)
VALUES (seq_fitness_progress.NEXTVAL, 6, ADD_MONTHS(TRUNC(SYSDATE), -2), 65.5, 170, 22.66, 23.0, 'Hypertrophy start');
INSERT INTO fitness_progress (progress_id, member_id, recorded_date, weight_kg, height_cm, bmi, body_fat_pct, notes)
VALUES (seq_fitness_progress.NEXTVAL, 6, TRUNC(SYSDATE) - 7, 66.2, 170, 22.91, 22.1, 'Added lean muscle mass');

INSERT INTO fitness_progress (progress_id, member_id, recorded_date, weight_kg, height_cm, bmi, body_fat_pct, notes)
VALUES (seq_fitness_progress.NEXTVAL, 12, TRUNC(SYSDATE) - 5, 55.8, 160, 21.80, 23.5, 'Onboarding assessment');

-- Attendance Records (Past days + Today's live check-ins)
-- Today
INSERT INTO attendance (attendance_id, member_id, attendance_date, check_in_time, check_out_time, notes)
VALUES (seq_attendance.NEXTVAL, 1, TRUNC(SYSDATE), CAST(TRUNC(SYSDATE) AS TIMESTAMP) + INTERVAL '06:15' HOUR TO MINUTE, CAST(TRUNC(SYSDATE) AS TIMESTAMP) + INTERVAL '07:45' HOUR TO MINUTE, 'Morning strength');
INSERT INTO attendance (attendance_id, member_id, attendance_date, check_in_time, check_out_time, notes)
VALUES (seq_attendance.NEXTVAL, 2, TRUNC(SYSDATE), CAST(TRUNC(SYSDATE) AS TIMESTAMP) + INTERVAL '06:30' HOUR TO MINUTE, CAST(TRUNC(SYSDATE) AS TIMESTAMP) + INTERVAL '07:40' HOUR TO MINUTE, 'HIIT class');
INSERT INTO attendance (attendance_id, member_id, attendance_date, check_in_time, check_out_time, notes)
VALUES (seq_attendance.NEXTVAL, 4, TRUNC(SYSDATE), CAST(TRUNC(SYSDATE) AS TIMESTAMP) + INTERVAL '07:10' HOUR TO MINUTE, NULL, 'In progress');
INSERT INTO attendance (attendance_id, member_id, attendance_date, check_in_time, check_out_time, notes)
VALUES (seq_attendance.NEXTVAL, 6, TRUNC(SYSDATE), CAST(TRUNC(SYSDATE) AS TIMESTAMP) + INTERVAL '08:00' HOUR TO MINUTE, CAST(TRUNC(SYSDATE) AS TIMESTAMP) + INTERVAL '09:15' HOUR TO MINUTE, 'Upper body day');
INSERT INTO attendance (attendance_id, member_id, attendance_date, check_in_time, check_out_time, notes)
VALUES (seq_attendance.NEXTVAL, 7, TRUNC(SYSDATE), CAST(TRUNC(SYSDATE) AS TIMESTAMP) + INTERVAL '09:20' HOUR TO MINUTE, NULL, 'In progress');
INSERT INTO attendance (attendance_id, member_id, attendance_date, check_in_time, check_out_time, notes)
VALUES (seq_attendance.NEXTVAL, 10, TRUNC(SYSDATE), CAST(TRUNC(SYSDATE) AS TIMESTAMP) + INTERVAL '10:05' HOUR TO MINUTE, NULL, 'Cardio circuit');

-- Yesterday (SYSDATE - 1)
INSERT INTO attendance (attendance_id, member_id, attendance_date, check_in_time, check_out_time, notes)
VALUES (seq_attendance.NEXTVAL, 1, TRUNC(SYSDATE) - 1, CAST(TRUNC(SYSDATE) - 1 AS TIMESTAMP) + INTERVAL '06:20' HOUR TO MINUTE, CAST(TRUNC(SYSDATE) - 1 AS TIMESTAMP) + INTERVAL '07:35' HOUR TO MINUTE, NULL);
INSERT INTO attendance (attendance_id, member_id, attendance_date, check_in_time, check_out_time, notes)
VALUES (seq_attendance.NEXTVAL, 6, TRUNC(SYSDATE) - 1, CAST(TRUNC(SYSDATE) - 1 AS TIMESTAMP) + INTERVAL '08:10' HOUR TO MINUTE, CAST(TRUNC(SYSDATE) - 1 AS TIMESTAMP) + INTERVAL '09:30' HOUR TO MINUTE, NULL);
INSERT INTO attendance (attendance_id, member_id, attendance_date, check_in_time, check_out_time, notes)
VALUES (seq_attendance.NEXTVAL, 8, TRUNC(SYSDATE) - 1, CAST(TRUNC(SYSDATE) - 1 AS TIMESTAMP) + INTERVAL '07:00' HOUR TO MINUTE, CAST(TRUNC(SYSDATE) - 1 AS TIMESTAMP) + INTERVAL '08:15' HOUR TO MINUTE, NULL);
INSERT INTO attendance (attendance_id, member_id, attendance_date, check_in_time, check_out_time, notes)
VALUES (seq_attendance.NEXTVAL, 11, TRUNC(SYSDATE) - 1, CAST(TRUNC(SYSDATE) - 1 AS TIMESTAMP) + INTERVAL '18:00' HOUR TO MINUTE, CAST(TRUNC(SYSDATE) - 1 AS TIMESTAMP) + INTERVAL '19:15' HOUR TO MINUTE, NULL);
INSERT INTO attendance (attendance_id, member_id, attendance_date, check_in_time, check_out_time, notes)
VALUES (seq_attendance.NEXTVAL, 12, TRUNC(SYSDATE) - 1, CAST(TRUNC(SYSDATE) - 1 AS TIMESTAMP) + INTERVAL '17:30' HOUR TO MINUTE, CAST(TRUNC(SYSDATE) - 1 AS TIMESTAMP) + INTERVAL '18:45' HOUR TO MINUTE, NULL);

-- Earlier this week & past months (for attendance trend charts)
INSERT INTO attendance (attendance_id, member_id, attendance_date, check_in_time, check_out_time)
VALUES (seq_attendance.NEXTVAL, 2, TRUNC(SYSDATE) - 2, CAST(TRUNC(SYSDATE) - 2 AS TIMESTAMP) + INTERVAL '06:30' HOUR TO MINUTE, CAST(TRUNC(SYSDATE) - 2 AS TIMESTAMP) + INTERVAL '07:45' HOUR TO MINUTE);
INSERT INTO attendance (attendance_id, member_id, attendance_date, check_in_time, check_out_time)
VALUES (seq_attendance.NEXTVAL, 4, TRUNC(SYSDATE) - 2, CAST(TRUNC(SYSDATE) - 2 AS TIMESTAMP) + INTERVAL '07:15' HOUR TO MINUTE, CAST(TRUNC(SYSDATE) - 2 AS TIMESTAMP) + INTERVAL '08:30' HOUR TO MINUTE);
INSERT INTO attendance (attendance_id, member_id, attendance_date, check_in_time, check_out_time)
VALUES (seq_attendance.NEXTVAL, 7, TRUNC(SYSDATE) - 2, CAST(TRUNC(SYSDATE) - 2 AS TIMESTAMP) + INTERVAL '09:00' HOUR TO MINUTE, CAST(TRUNC(SYSDATE) - 2 AS TIMESTAMP) + INTERVAL '10:20' HOUR TO MINUTE);
INSERT INTO attendance (attendance_id, member_id, attendance_date, check_in_time, check_out_time)
VALUES (seq_attendance.NEXTVAL, 9, TRUNC(SYSDATE) - 2, CAST(TRUNC(SYSDATE) - 2 AS TIMESTAMP) + INTERVAL '17:45' HOUR TO MINUTE, CAST(TRUNC(SYSDATE) - 2 AS TIMESTAMP) + INTERVAL '19:00' HOUR TO MINUTE);
INSERT INTO attendance (attendance_id, member_id, attendance_date, check_in_time, check_out_time)
VALUES (seq_attendance.NEXTVAL, 1, TRUNC(SYSDATE) - 3, CAST(TRUNC(SYSDATE) - 3 AS TIMESTAMP) + INTERVAL '06:15' HOUR TO MINUTE, CAST(TRUNC(SYSDATE) - 3 AS TIMESTAMP) + INTERVAL '07:30' HOUR TO MINUTE);
INSERT INTO attendance (attendance_id, member_id, attendance_date, check_in_time, check_out_time)
VALUES (seq_attendance.NEXTVAL, 6, TRUNC(SYSDATE) - 3, CAST(TRUNC(SYSDATE) - 3 AS TIMESTAMP) + INTERVAL '08:05' HOUR TO MINUTE, CAST(TRUNC(SYSDATE) - 3 AS TIMESTAMP) + INTERVAL '09:20' HOUR TO MINUTE);
INSERT INTO attendance (attendance_id, member_id, attendance_date, check_in_time, check_out_time)
VALUES (seq_attendance.NEXTVAL, 10, TRUNC(SYSDATE) - 3, CAST(TRUNC(SYSDATE) - 3 AS TIMESTAMP) + INTERVAL '10:15' HOUR TO MINUTE, CAST(TRUNC(SYSDATE) - 3 AS TIMESTAMP) + INTERVAL '11:25' HOUR TO MINUTE);
INSERT INTO attendance (attendance_id, member_id, attendance_date, check_in_time, check_out_time)
VALUES (seq_attendance.NEXTVAL, 12, TRUNC(SYSDATE) - 3, CAST(TRUNC(SYSDATE) - 3 AS TIMESTAMP) + INTERVAL '18:00' HOUR TO MINUTE, CAST(TRUNC(SYSDATE) - 3 AS TIMESTAMP) + INTERVAL '19:10' HOUR TO MINUTE);

INSERT INTO attendance (attendance_id, member_id, attendance_date, check_in_time, check_out_time)
VALUES (seq_attendance.NEXTVAL, 1, ADD_MONTHS(TRUNC(SYSDATE), -1), CAST(ADD_MONTHS(TRUNC(SYSDATE), -1) AS TIMESTAMP) + INTERVAL '06:30' HOUR TO MINUTE, CAST(ADD_MONTHS(TRUNC(SYSDATE), -1) AS TIMESTAMP) + INTERVAL '07:45' HOUR TO MINUTE);
INSERT INTO attendance (attendance_id, member_id, attendance_date, check_in_time, check_out_time)
VALUES (seq_attendance.NEXTVAL, 2, ADD_MONTHS(TRUNC(SYSDATE), -1), CAST(ADD_MONTHS(TRUNC(SYSDATE), -1) AS TIMESTAMP) + INTERVAL '07:00' HOUR TO MINUTE, CAST(ADD_MONTHS(TRUNC(SYSDATE), -1) AS TIMESTAMP) + INTERVAL '08:10' HOUR TO MINUTE);
INSERT INTO attendance (attendance_id, member_id, attendance_date, check_in_time, check_out_time)
VALUES (seq_attendance.NEXTVAL, 6, ADD_MONTHS(TRUNC(SYSDATE), -1) - 1, CAST(ADD_MONTHS(TRUNC(SYSDATE), -1) - 1 AS TIMESTAMP) + INTERVAL '08:00' HOUR TO MINUTE, CAST(ADD_MONTHS(TRUNC(SYSDATE), -1) - 1 AS TIMESTAMP) + INTERVAL '09:15' HOUR TO MINUTE);
INSERT INTO attendance (attendance_id, member_id, attendance_date, check_in_time, check_out_time)
VALUES (seq_attendance.NEXTVAL, 7, ADD_MONTHS(TRUNC(SYSDATE), -1) - 2, CAST(ADD_MONTHS(TRUNC(SYSDATE), -1) - 2 AS TIMESTAMP) + INTERVAL '09:00' HOUR TO MINUTE, CAST(ADD_MONTHS(TRUNC(SYSDATE), -1) - 2 AS TIMESTAMP) + INTERVAL '10:00' HOUR TO MINUTE);
INSERT INTO attendance (attendance_id, member_id, attendance_date, check_in_time, check_out_time)
VALUES (seq_attendance.NEXTVAL, 8, ADD_MONTHS(TRUNC(SYSDATE), -1) - 3, CAST(ADD_MONTHS(TRUNC(SYSDATE), -1) - 3 AS TIMESTAMP) + INTERVAL '07:30' HOUR TO MINUTE, CAST(ADD_MONTHS(TRUNC(SYSDATE), -1) - 3 AS TIMESTAMP) + INTERVAL '08:30' HOUR TO MINUTE);

INSERT INTO attendance (attendance_id, member_id, attendance_date, check_in_time, check_out_time)
VALUES (seq_attendance.NEXTVAL, 1, ADD_MONTHS(TRUNC(SYSDATE), -2), CAST(ADD_MONTHS(TRUNC(SYSDATE), -2) AS TIMESTAMP) + INTERVAL '06:30' HOUR TO MINUTE, CAST(ADD_MONTHS(TRUNC(SYSDATE), -2) AS TIMESTAMP) + INTERVAL '07:40' HOUR TO MINUTE);
INSERT INTO attendance (attendance_id, member_id, attendance_date, check_in_time, check_out_time)
VALUES (seq_attendance.NEXTVAL, 2, ADD_MONTHS(TRUNC(SYSDATE), -2) - 1, CAST(ADD_MONTHS(TRUNC(SYSDATE), -2) - 1 AS TIMESTAMP) + INTERVAL '07:00' HOUR TO MINUTE, CAST(ADD_MONTHS(TRUNC(SYSDATE), -2) - 1 AS TIMESTAMP) + INTERVAL '08:05' HOUR TO MINUTE);
INSERT INTO attendance (attendance_id, member_id, attendance_date, check_in_time, check_out_time)
VALUES (seq_attendance.NEXTVAL, 4, ADD_MONTHS(TRUNC(SYSDATE), -2) - 2, CAST(ADD_MONTHS(TRUNC(SYSDATE), -2) - 2 AS TIMESTAMP) + INTERVAL '07:15' HOUR TO MINUTE, CAST(ADD_MONTHS(TRUNC(SYSDATE), -2) - 2 AS TIMESTAMP) + INTERVAL '08:25' HOUR TO MINUTE);
INSERT INTO attendance (attendance_id, member_id, attendance_date, check_in_time, check_out_time)
VALUES (seq_attendance.NEXTVAL, 1, ADD_MONTHS(TRUNC(SYSDATE), -3), CAST(ADD_MONTHS(TRUNC(SYSDATE), -3) AS TIMESTAMP) + INTERVAL '06:30' HOUR TO MINUTE, CAST(ADD_MONTHS(TRUNC(SYSDATE), -3) AS TIMESTAMP) + INTERVAL '07:45' HOUR TO MINUTE);
INSERT INTO attendance (attendance_id, member_id, attendance_date, check_in_time, check_out_time)
VALUES (seq_attendance.NEXTVAL, 2, ADD_MONTHS(TRUNC(SYSDATE), -3) - 1, CAST(ADD_MONTHS(TRUNC(SYSDATE), -3) - 1 AS TIMESTAMP) + INTERVAL '07:00' HOUR TO MINUTE, CAST(ADD_MONTHS(TRUNC(SYSDATE), -3) - 1 AS TIMESTAMP) + INTERVAL '08:15' HOUR TO MINUTE);
INSERT INTO attendance (attendance_id, member_id, attendance_date, check_in_time, check_out_time)
VALUES (seq_attendance.NEXTVAL, 1, ADD_MONTHS(TRUNC(SYSDATE), -4), CAST(ADD_MONTHS(TRUNC(SYSDATE), -4) AS TIMESTAMP) + INTERVAL '06:45' HOUR TO MINUTE, CAST(ADD_MONTHS(TRUNC(SYSDATE), -4) AS TIMESTAMP) + INTERVAL '07:50' HOUR TO MINUTE);

-- Payments (spread across past 6 months + Paid & Pending)
INSERT INTO payments (payment_id, member_id, membership_id, amount, payment_date, payment_method, payment_status, reference_no, notes)
VALUES (seq_payments.NEXTVAL, 1, 1, 429.00, ADD_MONTHS(TRUNC(SYSDATE), -5), 'Card', 'Paid', 'TXN-1001', 'Yearly membership');
INSERT INTO payments (payment_id, member_id, membership_id, amount, payment_date, payment_method, payment_status, reference_no, notes)
VALUES (seq_payments.NEXTVAL, 2, 2, 239.00, ADD_MONTHS(TRUNC(SYSDATE), -5) + 4, 'UPI', 'Paid', 'TXN-1002', 'Half-yearly membership');
INSERT INTO payments (payment_id, member_id, membership_id, amount, payment_date, payment_method, payment_status, reference_no, notes)
VALUES (seq_payments.NEXTVAL, 3, 3, 129.00, ADD_MONTHS(TRUNC(SYSDATE), -4), 'Cash', 'Paid', 'TXN-1003', 'Quarterly membership');
INSERT INTO payments (payment_id, member_id, membership_id, amount, payment_date, payment_method, payment_status, reference_no, notes)
VALUES (seq_payments.NEXTVAL, 4, 4, 239.00, ADD_MONTHS(TRUNC(SYSDATE), -3), 'Online', 'Paid', 'TXN-1004', 'Half-yearly renewal');
INSERT INTO payments (payment_id, member_id, membership_id, amount, payment_date, payment_method, payment_status, reference_no, notes)
VALUES (seq_payments.NEXTVAL, 5, 5, 49.00, ADD_MONTHS(TRUNC(SYSDATE), -2), 'Card', 'Paid', 'TXN-1005', 'Monthly membership');
INSERT INTO payments (payment_id, member_id, membership_id, amount, payment_date, payment_method, payment_status, reference_no, notes)
VALUES (seq_payments.NEXTVAL, 6, 6, 429.00, ADD_MONTHS(TRUNC(SYSDATE), -3) + 5, 'Bank Transfer', 'Paid', 'TXN-1006', 'Yearly corporate plan');
INSERT INTO payments (payment_id, member_id, membership_id, amount, payment_date, payment_method, payment_status, reference_no, notes)
VALUES (seq_payments.NEXTVAL, 7, 7, 129.00, ADD_MONTHS(TRUNC(SYSDATE), -2) + 2, 'UPI', 'Paid', 'TXN-1007', 'Quarterly membership');
INSERT INTO payments (payment_id, member_id, membership_id, amount, payment_date, payment_method, payment_status, reference_no, notes)
VALUES (seq_payments.NEXTVAL, 8, 8, 129.00, ADD_MONTHS(TRUNC(SYSDATE), -1), 'Card', 'Paid', 'TXN-1008', 'Quarterly membership');
INSERT INTO payments (payment_id, member_id, membership_id, amount, payment_date, payment_method, payment_status, reference_no, notes)
VALUES (seq_payments.NEXTVAL, 9, 9, 49.00, ADD_MONTHS(TRUNC(SYSDATE), -1) + 3, 'UPI', 'Paid', 'TXN-1009', 'Monthly trial');
INSERT INTO payments (payment_id, member_id, membership_id, amount, payment_date, payment_method, payment_status, reference_no, notes)
VALUES (seq_payments.NEXTVAL, 10, 10, 239.00, TRUNC(SYSDATE) - 12, 'Online', 'Paid', 'TXN-1010', 'Half-yearly membership');
INSERT INTO payments (payment_id, member_id, membership_id, amount, payment_date, payment_method, payment_status, reference_no, notes)
VALUES (seq_payments.NEXTVAL, 11, 11, 49.00, TRUNC(SYSDATE) - 10, 'Cash', 'Paid', 'TXN-1011', 'Monthly membership');
INSERT INTO payments (payment_id, member_id, membership_id, amount, payment_date, payment_method, payment_status, reference_no, notes)
VALUES (seq_payments.NEXTVAL, 12, 12, 429.00, TRUNC(SYSDATE) - 4, 'Card', 'Paid', 'TXN-1012', 'Yearly VIP membership');
-- Pending payments (for Pending Payments widget & follow-up)
INSERT INTO payments (payment_id, member_id, membership_id, amount, payment_date, payment_method, payment_status, reference_no, notes)
VALUES (seq_payments.NEXTVAL, 3, 3, 129.00, TRUNC(SYSDATE) - 2, 'Online', 'Pending', 'INV-2001', 'Pending quarterly renewal invoice');
INSERT INTO payments (payment_id, member_id, membership_id, amount, payment_date, payment_method, payment_status, reference_no, notes)
VALUES (seq_payments.NEXTVAL, 7, 7, 129.00, TRUNC(SYSDATE) - 1, 'UPI', 'Pending', 'INV-2002', 'Upcoming quarterly renewal');

COMMIT;

-- =====================================================================
-- End of Smart Gym Management and Fitness Tracking System schema
-- =====================================================================
