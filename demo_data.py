"""
Isolated In-Memory Demo Mode Store for PulseFit Smart Gym.

- Uses ONLY Python dictionaries/lists in memory (no SQLite, MySQL, MongoDB, or Firebase).
- Never connects to, reads from, or writes to Oracle Database.
- Each demo login session receives its own isolated copy of realistic sample data
  which is discarded when the user signs out.
"""

from __future__ import annotations

import calendar
import secrets
import threading
from datetime import date, datetime, time, timedelta
from typing import Any

from werkzeug.security import check_password_hash

DEMO_USERNAME = "demo"
DEMO_PASSWORD_HASH = (
    "pbkdf2:sha256:1000000$uBZsmnTSR1SRMQzL$"
    "eb131402a277825fe8e86a61819764c577e3826111c82f1cde4e7e474abbe70c"
)

_LOCK = threading.Lock()
_MAX_DEMO_SESSIONS = 50
_STORES: dict[str, dict[str, Any]] = {}


def verify_demo_credentials(username: str, password: str) -> bool:
    """Return True if username/password match the dedicated demo account."""
    if not username or not password:
        return False
    return username.strip().lower() == DEMO_USERNAME and check_password_hash(
        DEMO_PASSWORD_HASH, password
    )


def _add_months(start: date, months: int) -> date:
    total = start.month - 1 + months
    year = start.year + total // 12
    month = total % 12 + 1
    day = min(start.day, calendar.monthrange(year, month)[1])
    return date(year, month, day)


def _calc_bmi(weight_kg: float, height_cm: float) -> float:
    hm = height_cm / 100.0
    return round(weight_kg / (hm * hm), 2)


def _month_keys_last_n(n: int = 6) -> list[tuple[str, str]]:
    today = date.today().replace(day=1)
    out: list[tuple[str, str]] = []
    for offset in range(n - 1, -1, -1):
        d = _add_months(today, -offset)
        out.append((d.strftime("%Y-%m"), d.strftime("%b %y")))
    return out


def _next_id(store: dict[str, Any], seq_key: str) -> int:
    store["_seq"][seq_key] += 1
    return store["_seq"][seq_key]


def _build_seed_store() -> dict[str, Any]:
    today = date.today()
    dt = lambda d, hh, mm: datetime.combine(d, time(hh, mm))

    plans = [
        {
            "plan_id": 1,
            "plan_name": "Monthly",
            "duration_months": 1,
            "price": 49.00,
            "description": "Flexible month-to-month gym access with no long-term commitment.",
            "features": "Full gym floor access, Locker room, 1 Orientation session",
            "is_active": 1,
        },
        {
            "plan_id": 2,
            "plan_name": "Quarterly",
            "duration_months": 3,
            "price": 129.00,
            "description": "Ideal 3-month fitness jumpstart with group classes included.",
            "features": "Full gym access, Group classes, Monthly BMI check, Locker room",
            "is_active": 1,
        },
        {
            "plan_id": 3,
            "plan_name": "Half-Yearly",
            "duration_months": 6,
            "price": 239.00,
            "description": "Committed 6-month transformation package with trainer guidance.",
            "features": "Full gym access, All group classes, 2 PT sessions/month, Sauna access",
            "is_active": 1,
        },
        {
            "plan_id": 4,
            "plan_name": "Yearly",
            "duration_months": 12,
            "price": 429.00,
            "description": "Best value annual pass with full VIP perks and nutrition check-ins.",
            "features": "Unlimited gym + classes, 4 PT sessions/month, Sauna, Guest passes, Diet consult",
            "is_active": 1,
        },
    ]

    trainers = [
        {"trainer_id": 1, "full_name": "Marcus Vance", "specialization": "Strength & Conditioning", "experience_years": 8, "phone": "555-0201", "email": "marcus.demo@pulsefit.local", "certification": "CSCS, NSCA-CPT", "hire_date": today - timedelta(days=920), "status": "Active"},
        {"trainer_id": 2, "full_name": "Priya Nair", "specialization": "HIIT & Fat Loss", "experience_years": 6, "phone": "555-0202", "email": "priya.demo@pulsefit.local", "certification": "ACE-CPT, PN L1", "hire_date": today - timedelta(days=680), "status": "Active"},
        {"trainer_id": 3, "full_name": "David Kim", "specialization": "Hypertrophy & Bodybuilding", "experience_years": 10, "phone": "555-0203", "email": "david.demo@pulsefit.local", "certification": "NASM-CPT, PES", "hire_date": today - timedelta(days=1150), "status": "Active"},
        {"trainer_id": 4, "full_name": "Elena Rostova", "specialization": "Mobility & Yoga", "experience_years": 7, "phone": "555-0204", "email": "elena.demo@pulsefit.local", "certification": "RYT-500, FRCms", "hire_date": today - timedelta(days=540), "status": "Active"},
        {"trainer_id": 5, "full_name": "Jordan Brooks", "specialization": "Functional CrossFit", "experience_years": 5, "phone": "555-0205", "email": "jordan.demo@pulsefit.local", "certification": "CF-L2, USAW-L1", "hire_date": today - timedelta(days=310), "status": "On Leave"},
    ]

    members = [
        {"member_id": 1, "full_name": "Aarav Sharma", "age": 26, "gender": "Male", "email": "aarav.demo@example.com", "phone": "555-1001", "address": "412 Oakwood Ave", "emergency_contact": "Meera Sharma (555-9001)", "joining_date": _add_months(today, -5) - timedelta(days=5), "status": "Active"},
        {"member_id": 2, "full_name": "Sophia Patel", "age": 29, "gender": "Female", "email": "sophia.demo@example.com", "phone": "555-1002", "address": "89 Maple Ridge Dr", "emergency_contact": "Raj Patel (555-9002)", "joining_date": _add_months(today, -5) + timedelta(days=4), "status": "Active"},
        {"member_id": 3, "full_name": "Liam Carter", "age": 34, "gender": "Male", "email": "liam.demo@example.com", "phone": "555-1003", "address": "17 Pinecrest Ln", "emergency_contact": "Grace Carter (555-9003)", "joining_date": _add_months(today, -4) - timedelta(days=2), "status": "Active"},
        {"member_id": 4, "full_name": "Maya Verma", "age": 24, "gender": "Female", "email": "maya.demo@example.com", "phone": "555-1004", "address": "204 Cedar Park Blvd", "emergency_contact": "Anil Verma (555-9004)", "joining_date": _add_months(today, -4) + timedelta(days=8), "status": "Active"},
        {"member_id": 5, "full_name": "Noah Fernandez", "age": 31, "gender": "Male", "email": "noah.demo@example.com", "phone": "555-1005", "address": "650 Riverfront Way", "emergency_contact": "Lucas Fernandez (555-9005)", "joining_date": _add_months(today, -3) - timedelta(days=6), "status": "Active"},
        {"member_id": 6, "full_name": "Chloe Bennett", "age": 27, "gender": "Female", "email": "chloe.demo@example.com", "phone": "555-1006", "address": "38 Willow St", "emergency_contact": "Hannah Bennett (555-9006)", "joining_date": _add_months(today, -3) + timedelta(days=7), "status": "Active"},
        {"member_id": 7, "full_name": "Rohan Kulkarni", "age": 22, "gender": "Male", "email": "rohan.demo@example.com", "phone": "555-1007", "address": "721 Elm Court", "emergency_contact": "Sanjay Kulkarni (555-9007)", "joining_date": _add_months(today, -2) - timedelta(days=4), "status": "Active"},
        {"member_id": 8, "full_name": "Isabella Morris", "age": 36, "gender": "Female", "email": "isabella.demo@example.com", "phone": "555-1008", "address": "119 Harbor View", "emergency_contact": "Daniel Morris (555-9008)", "joining_date": _add_months(today, -2) + timedelta(days=6), "status": "Active"},
        {"member_id": 9, "full_name": "Ethan Wright", "age": 28, "gender": "Male", "email": "ethan.demo@example.com", "phone": "555-1009", "address": "54 Summit Rd", "emergency_contact": "Olivia Wright (555-9009)", "joining_date": _add_months(today, -1) - timedelta(days=3), "status": "Active"},
        {"member_id": 10, "full_name": "Ananya Rao", "age": 25, "gender": "Female", "email": "ananya.demo@example.com", "phone": "555-1010", "address": "308 Lotus Terrace", "emergency_contact": "Kavita Rao (555-9010)", "joining_date": _add_months(today, -1) + timedelta(days=5), "status": "Active"},
        {"member_id": 11, "full_name": "Lucas Morales", "age": 41, "gender": "Male", "email": "lucas.demo@example.com", "phone": "555-1011", "address": "902 Birch Ave", "emergency_contact": "Elena Morales (555-9011)", "joining_date": today - timedelta(days=18), "status": "Active"},
        {"member_id": 12, "full_name": "Zoya Khan", "age": 23, "gender": "Female", "email": "zoya.demo@example.com", "phone": "555-1012", "address": "145 Greenfield Way", "emergency_contact": "Tariq Khan (555-9012)", "joining_date": today - timedelta(days=6), "status": "Active"},
    ]

    memberships = [
        {"membership_id": 1, "member_id": 1, "plan_id": 4, "start_date": _add_months(today, -5), "end_date": _add_months(today, 7), "status": "Active", "notes": "Annual VIP signup"},
        {"membership_id": 2, "member_id": 2, "plan_id": 3, "start_date": _add_months(today, -6) + timedelta(days=12), "end_date": today + timedelta(days=12), "status": "Active", "notes": "Renewal reminder sent"},
        {"membership_id": 3, "member_id": 3, "plan_id": 2, "start_date": _add_months(today, -4), "end_date": _add_months(today, -1), "status": "Expired", "notes": "Awaiting renewal"},
        {"membership_id": 4, "member_id": 4, "plan_id": 3, "start_date": _add_months(today, -3), "end_date": _add_months(today, 3), "status": "Active", "notes": "Renewed on time"},
        {"membership_id": 5, "member_id": 5, "plan_id": 1, "start_date": _add_months(today, -2), "end_date": _add_months(today, -1), "status": "Expired", "notes": "Travel pause"},
        {"membership_id": 6, "member_id": 6, "plan_id": 4, "start_date": _add_months(today, -3), "end_date": _add_months(today, 9), "status": "Active", "notes": "Corporate perk"},
        {"membership_id": 7, "member_id": 7, "plan_id": 2, "start_date": _add_months(today, -3) + timedelta(days=6), "end_date": today + timedelta(days=6), "status": "Active", "notes": "Expiring this week"},
        {"membership_id": 8, "member_id": 8, "plan_id": 2, "start_date": _add_months(today, -1), "end_date": _add_months(today, 2), "status": "Active", "notes": "Morning batch"},
        {"membership_id": 9, "member_id": 9, "plan_id": 1, "start_date": today - timedelta(days=27), "end_date": today + timedelta(days=3), "status": "Active", "notes": "Trial month"},
        {"membership_id": 10, "member_id": 10, "plan_id": 3, "start_date": today - timedelta(days=25), "end_date": _add_months(today, 6) - timedelta(days=25), "status": "Active", "notes": "Strength program"},
        {"membership_id": 11, "member_id": 11, "plan_id": 1, "start_date": today - timedelta(days=18), "end_date": today + timedelta(days=12), "status": "Active", "notes": "Evening sessions"},
        {"membership_id": 12, "member_id": 12, "plan_id": 4, "start_date": today - timedelta(days=6), "end_date": _add_months(today, 12) - timedelta(days=6), "status": "Active", "notes": "New annual member"},
    ]

    trainer_assignments = [
        {"assignment_id": 1, "member_id": 1, "trainer_id": 1, "assigned_date": _add_months(today, -5), "status": "Active", "notes": "Strength & barbell focus"},
        {"assignment_id": 2, "member_id": 2, "trainer_id": 2, "assigned_date": _add_months(today, -4), "status": "Active", "notes": "HIIT conditioning"},
        {"assignment_id": 3, "member_id": 4, "trainer_id": 4, "assigned_date": _add_months(today, -3), "status": "Active", "notes": "Mobility and posture"},
        {"assignment_id": 4, "member_id": 6, "trainer_id": 3, "assigned_date": _add_months(today, -2), "status": "Active", "notes": "Hypertrophy upper/lower"},
        {"assignment_id": 5, "member_id": 7, "trainer_id": 1, "assigned_date": _add_months(today, -2), "status": "Active", "notes": "Compound lifts"},
        {"assignment_id": 6, "member_id": 10, "trainer_id": 2, "assigned_date": today - timedelta(days=20), "status": "Active", "notes": "Fat loss circuit"},
        {"assignment_id": 7, "member_id": 12, "trainer_id": 3, "assigned_date": today - timedelta(days=5), "status": "Active", "notes": "Beginner muscle build"},
    ]

    workout_plans = [
        {"workout_plan_id": 1, "plan_title": "Titan Strength Builder", "goal": "Strength Gain", "difficulty_level": "Intermediate", "duration_weeks": 8, "description": "Progressive overload program focused on major compound lifts and core stability.", "trainer_id": 1},
        {"workout_plan_id": 2, "plan_title": "Neon Burn HIIT", "goal": "Fat Loss", "difficulty_level": "Intermediate", "duration_weeks": 6, "description": "High-intensity metabolic conditioning paired with bodyweight power movements.", "trainer_id": 2},
        {"workout_plan_id": 3, "plan_title": "Lean Hypertrophy Split", "goal": "Muscle Growth", "difficulty_level": "Advanced", "duration_weeks": 12, "description": "Structured push/pull/legs hypertrophy program maximizing time under tension.", "trainer_id": 3},
        {"workout_plan_id": 4, "plan_title": "Foundation Mobility Flow", "goal": "Flexibility & Recovery", "difficulty_level": "Beginner", "duration_weeks": 4, "description": "Joint mobility, core control, and active recovery routine for everyday athletes.", "trainer_id": 4},
    ]

    exercises = [
        {"exercise_id": 1, "workout_plan_id": 1, "exercise_name": "Barbell Back Squat", "target_muscle": "Quadriceps", "sets_count": 4, "reps": "6-8", "duration_minutes": 15.0, "rest_seconds": 120, "notes": "Full depth"},
        {"exercise_id": 2, "workout_plan_id": 1, "exercise_name": "Barbell Bench Press", "target_muscle": "Chest", "sets_count": 4, "reps": "6-8", "duration_minutes": 12.0, "rest_seconds": 90, "notes": "Pause at bottom"},
        {"exercise_id": 3, "workout_plan_id": 1, "exercise_name": "Conventional Deadlift", "target_muscle": "Posterior Chain", "sets_count": 3, "reps": "5", "duration_minutes": 14.0, "rest_seconds": 150, "notes": "Brace core"},
        {"exercise_id": 4, "workout_plan_id": 1, "exercise_name": "Weighted Plank Hold", "target_muscle": "Core", "sets_count": 3, "reps": "60 sec", "duration_minutes": 5.0, "rest_seconds": 60, "notes": "Neutral spine"},
        {"exercise_id": 5, "workout_plan_id": 2, "exercise_name": "Kettlebell Swings", "target_muscle": "Full Body", "sets_count": 4, "reps": "20", "duration_minutes": 8.0, "rest_seconds": 45, "notes": "Hip hinge"},
        {"exercise_id": 6, "workout_plan_id": 2, "exercise_name": "Battle Rope Slams", "target_muscle": "Shoulders & Cardio", "sets_count": 4, "reps": "40 sec", "duration_minutes": 6.0, "rest_seconds": 30, "notes": "Athletic stance"},
        {"exercise_id": 7, "workout_plan_id": 2, "exercise_name": "Burpee Box Jumps", "target_muscle": "Full Body", "sets_count": 3, "reps": "12", "duration_minutes": 8.0, "rest_seconds": 45, "notes": "Soft landing"},
        {"exercise_id": 8, "workout_plan_id": 2, "exercise_name": "Treadmill Sprints", "target_muscle": "Cardio", "sets_count": 6, "reps": "30 sec", "duration_minutes": 10.0, "rest_seconds": 60, "notes": "90% effort"},
        {"exercise_id": 9, "workout_plan_id": 3, "exercise_name": "Incline Dumbbell Press", "target_muscle": "Upper Chest", "sets_count": 4, "reps": "10-12", "duration_minutes": 12.0, "rest_seconds": 75, "notes": "3s eccentric"},
        {"exercise_id": 10, "workout_plan_id": 3, "exercise_name": "Weighted Pull-Ups", "target_muscle": "Back", "sets_count": 4, "reps": "8-10", "duration_minutes": 10.0, "rest_seconds": 90, "notes": "Full ROM"},
        {"exercise_id": 11, "workout_plan_id": 3, "exercise_name": "Romanian Deadlift", "target_muscle": "Hamstrings", "sets_count": 4, "reps": "10", "duration_minutes": 12.0, "rest_seconds": 90, "notes": "Deep stretch"},
        {"exercise_id": 12, "workout_plan_id": 4, "exercise_name": "Cat-Cow Thoracic Flow", "target_muscle": "Spine", "sets_count": 3, "reps": "12", "duration_minutes": 6.0, "rest_seconds": 30, "notes": "Slow breath"},
        {"exercise_id": 13, "workout_plan_id": 4, "exercise_name": "90/90 Hip Switches", "target_muscle": "Hips", "sets_count": 3, "reps": "10 each", "duration_minutes": 8.0, "rest_seconds": 30, "notes": "Upright torso"},
    ]

    member_workout_plans = [
        {"assignment_id": 1, "member_id": 1, "workout_plan_id": 1, "assigned_date": _add_months(today, -4), "status": "Active"},
        {"assignment_id": 2, "member_id": 2, "workout_plan_id": 2, "assigned_date": _add_months(today, -3), "status": "Active"},
        {"assignment_id": 3, "member_id": 4, "workout_plan_id": 4, "assigned_date": _add_months(today, -2), "status": "Active"},
        {"assignment_id": 4, "member_id": 6, "workout_plan_id": 3, "assigned_date": _add_months(today, -2), "status": "Active"},
        {"assignment_id": 5, "member_id": 7, "workout_plan_id": 1, "assigned_date": today - timedelta(days=45), "status": "Active"},
    ]

    fitness_progress = [
        {"progress_id": 1, "member_id": 1, "recorded_date": _add_months(today, -5), "weight_kg": 88.4, "height_cm": 178.0, "bmi": _calc_bmi(88.4, 178.0), "body_fat_pct": 22.8, "notes": "Baseline assessment"},
        {"progress_id": 2, "member_id": 1, "recorded_date": _add_months(today, -4), "weight_kg": 86.2, "height_cm": 178.0, "bmi": _calc_bmi(86.2, 178.0), "body_fat_pct": 21.5, "notes": "Consistent strength block"},
        {"progress_id": 3, "member_id": 1, "recorded_date": _add_months(today, -3), "weight_kg": 84.5, "height_cm": 178.0, "bmi": _calc_bmi(84.5, 178.0), "body_fat_pct": 20.1, "notes": "Added 2 cardio days"},
        {"progress_id": 4, "member_id": 1, "recorded_date": _add_months(today, -2), "weight_kg": 82.8, "height_cm": 178.0, "bmi": _calc_bmi(82.8, 178.0), "body_fat_pct": 18.9, "notes": "Squat PR"},
        {"progress_id": 5, "member_id": 1, "recorded_date": _add_months(today, -1), "weight_kg": 81.1, "height_cm": 178.0, "bmi": _calc_bmi(81.1, 178.0), "body_fat_pct": 17.6, "notes": "Great recovery"},
        {"progress_id": 6, "member_id": 1, "recorded_date": today - timedelta(days=3), "weight_kg": 79.6, "height_cm": 178.0, "bmi": _calc_bmi(79.6, 178.0), "body_fat_pct": 16.5, "notes": "Nearly at target weight"},
        {"progress_id": 7, "member_id": 2, "recorded_date": _add_months(today, -4), "weight_kg": 68.0, "height_cm": 165.0, "bmi": _calc_bmi(68.0, 165.0), "body_fat_pct": 27.4, "notes": "HIIT start"},
        {"progress_id": 8, "member_id": 2, "recorded_date": _add_months(today, -3), "weight_kg": 66.3, "height_cm": 165.0, "bmi": _calc_bmi(66.3, 165.0), "body_fat_pct": 25.9, "notes": "Endurance up"},
        {"progress_id": 9, "member_id": 2, "recorded_date": _add_months(today, -2), "weight_kg": 64.9, "height_cm": 165.0, "bmi": _calc_bmi(64.9, 165.0), "body_fat_pct": 24.5, "notes": "High protein"},
        {"progress_id": 10, "member_id": 2, "recorded_date": _add_months(today, -1), "weight_kg": 63.4, "height_cm": 165.0, "bmi": _calc_bmi(63.4, 165.0), "body_fat_pct": 23.1, "notes": "Visible toning"},
        {"progress_id": 11, "member_id": 2, "recorded_date": today - timedelta(days=4), "weight_kg": 62.1, "height_cm": 165.0, "bmi": _calc_bmi(62.1, 165.0), "body_fat_pct": 22.0, "notes": "Hit fitness goal"},
        {"progress_id": 12, "member_id": 7, "recorded_date": _add_months(today, -2), "weight_kg": 61.5, "height_cm": 175.0, "bmi": _calc_bmi(61.5, 175.0), "body_fat_pct": 12.4, "notes": "Lean bulk start"},
        {"progress_id": 13, "member_id": 7, "recorded_date": _add_months(today, -1), "weight_kg": 63.2, "height_cm": 175.0, "bmi": _calc_bmi(63.2, 175.0), "body_fat_pct": 12.8, "notes": "Solid gains"},
        {"progress_id": 14, "member_id": 7, "recorded_date": today - timedelta(days=5), "weight_kg": 64.8, "height_cm": 175.0, "bmi": _calc_bmi(64.8, 175.0), "body_fat_pct": 13.1, "notes": "On track"},
    ]

    attendance = [
        {"attendance_id": 1, "member_id": 1, "attendance_date": today, "check_in_time": dt(today, 6, 15), "check_out_time": dt(today, 7, 45), "notes": "Morning strength"},
        {"attendance_id": 2, "member_id": 2, "attendance_date": today, "check_in_time": dt(today, 6, 30), "check_out_time": dt(today, 7, 40), "notes": "HIIT class"},
        {"attendance_id": 3, "member_id": 4, "attendance_date": today, "check_in_time": dt(today, 7, 10), "check_out_time": None, "notes": "In progress"},
        {"attendance_id": 4, "member_id": 6, "attendance_date": today, "check_in_time": dt(today, 8, 0), "check_out_time": dt(today, 9, 15), "notes": "Upper body"},
        {"attendance_id": 5, "member_id": 7, "attendance_date": today, "check_in_time": dt(today, 9, 20), "check_out_time": None, "notes": "In progress"},
        {"attendance_id": 6, "member_id": 10, "attendance_date": today, "check_in_time": dt(today, 10, 5), "check_out_time": None, "notes": "Cardio circuit"},
        {"attendance_id": 7, "member_id": 1, "attendance_date": today - timedelta(days=1), "check_in_time": dt(today - timedelta(days=1), 6, 20), "check_out_time": dt(today - timedelta(days=1), 7, 35), "notes": None},
        {"attendance_id": 8, "member_id": 6, "attendance_date": today - timedelta(days=1), "check_in_time": dt(today - timedelta(days=1), 8, 10), "check_out_time": dt(today - timedelta(days=1), 9, 30), "notes": None},
        {"attendance_id": 9, "member_id": 8, "attendance_date": today - timedelta(days=1), "check_in_time": dt(today - timedelta(days=1), 7, 0), "check_out_time": dt(today - timedelta(days=1), 8, 15), "notes": None},
        {"attendance_id": 10, "member_id": 11, "attendance_date": today - timedelta(days=1), "check_in_time": dt(today - timedelta(days=1), 18, 0), "check_out_time": dt(today - timedelta(days=1), 19, 15), "notes": None},
        {"attendance_id": 11, "member_id": 12, "attendance_date": today - timedelta(days=1), "check_in_time": dt(today - timedelta(days=1), 17, 30), "check_out_time": dt(today - timedelta(days=1), 18, 45), "notes": None},
        {"attendance_id": 12, "member_id": 2, "attendance_date": today - timedelta(days=2), "check_in_time": dt(today - timedelta(days=2), 6, 30), "check_out_time": dt(today - timedelta(days=2), 7, 45), "notes": None},
        {"attendance_id": 13, "member_id": 4, "attendance_date": today - timedelta(days=2), "check_in_time": dt(today - timedelta(days=2), 7, 15), "check_out_time": dt(today - timedelta(days=2), 8, 30), "notes": None},
        {"attendance_id": 14, "member_id": 7, "attendance_date": today - timedelta(days=2), "check_in_time": dt(today - timedelta(days=2), 9, 0), "check_out_time": dt(today - timedelta(days=2), 10, 20), "notes": None},
        {"attendance_id": 15, "member_id": 1, "attendance_date": _add_months(today, -1), "check_in_time": dt(_add_months(today, -1), 6, 30), "check_out_time": dt(_add_months(today, -1), 7, 45), "notes": None},
        {"attendance_id": 16, "member_id": 2, "attendance_date": _add_months(today, -1), "check_in_time": dt(_add_months(today, -1), 7, 0), "check_out_time": dt(_add_months(today, -1), 8, 10), "notes": None},
        {"attendance_id": 17, "member_id": 6, "attendance_date": _add_months(today, -1) - timedelta(days=1), "check_in_time": dt(_add_months(today, -1) - timedelta(days=1), 8, 0), "check_out_time": dt(_add_months(today, -1) - timedelta(days=1), 9, 15), "notes": None},
        {"attendance_id": 18, "member_id": 1, "attendance_date": _add_months(today, -2), "check_in_time": dt(_add_months(today, -2), 6, 30), "check_out_time": dt(_add_months(today, -2), 7, 40), "notes": None},
        {"attendance_id": 19, "member_id": 2, "attendance_date": _add_months(today, -2) - timedelta(days=1), "check_in_time": dt(_add_months(today, -2) - timedelta(days=1), 7, 0), "check_out_time": dt(_add_months(today, -2) - timedelta(days=1), 8, 5), "notes": None},
        {"attendance_id": 20, "member_id": 1, "attendance_date": _add_months(today, -3), "check_in_time": dt(_add_months(today, -3), 6, 30), "check_out_time": dt(_add_months(today, -3), 7, 45), "notes": None},
        {"attendance_id": 21, "member_id": 2, "attendance_date": _add_months(today, -4), "check_in_time": dt(_add_months(today, -4), 6, 45), "check_out_time": dt(_add_months(today, -4), 7, 50), "notes": None},
    ]

    payments = [
        {"payment_id": 1, "member_id": 1, "membership_id": 1, "amount": 429.00, "payment_date": _add_months(today, -5), "payment_method": "Card", "payment_status": "Paid", "reference_no": "DEMO-1001", "notes": "Yearly membership"},
        {"payment_id": 2, "member_id": 2, "membership_id": 2, "amount": 239.00, "payment_date": _add_months(today, -5) + timedelta(days=4), "payment_method": "UPI", "payment_status": "Paid", "reference_no": "DEMO-1002", "notes": "Half-yearly plan"},
        {"payment_id": 3, "member_id": 3, "membership_id": 3, "amount": 129.00, "payment_date": _add_months(today, -4), "payment_method": "Cash", "payment_status": "Paid", "reference_no": "DEMO-1003", "notes": "Quarterly plan"},
        {"payment_id": 4, "member_id": 4, "membership_id": 4, "amount": 239.00, "payment_date": _add_months(today, -3), "payment_method": "Online", "payment_status": "Paid", "reference_no": "DEMO-1004", "notes": "Half-yearly renewal"},
        {"payment_id": 5, "member_id": 6, "membership_id": 6, "amount": 429.00, "payment_date": _add_months(today, -3) + timedelta(days=5), "payment_method": "Bank Transfer", "payment_status": "Paid", "reference_no": "DEMO-1005", "notes": "Yearly corporate plan"},
        {"payment_id": 6, "member_id": 5, "membership_id": 5, "amount": 49.00, "payment_date": _add_months(today, -2), "payment_method": "Card", "payment_status": "Paid", "reference_no": "DEMO-1006", "notes": "Monthly plan"},
        {"payment_id": 7, "member_id": 7, "membership_id": 7, "amount": 129.00, "payment_date": _add_months(today, -2) + timedelta(days=2), "payment_method": "UPI", "payment_status": "Paid", "reference_no": "DEMO-1007", "notes": "Quarterly plan"},
        {"payment_id": 8, "member_id": 8, "membership_id": 8, "amount": 129.00, "payment_date": _add_months(today, -1), "payment_method": "Card", "payment_status": "Paid", "reference_no": "DEMO-1008", "notes": "Quarterly plan"},
        {"payment_id": 9, "member_id": 9, "membership_id": 9, "amount": 49.00, "payment_date": _add_months(today, -1) + timedelta(days=3), "payment_method": "UPI", "payment_status": "Paid", "reference_no": "DEMO-1009", "notes": "Monthly trial"},
        {"payment_id": 10, "member_id": 10, "membership_id": 10, "amount": 239.00, "payment_date": today - timedelta(days=12), "payment_method": "Online", "payment_status": "Paid", "reference_no": "DEMO-1010", "notes": "Half-yearly plan"},
        {"payment_id": 11, "member_id": 11, "membership_id": 11, "amount": 49.00, "payment_date": today - timedelta(days=10), "payment_method": "Cash", "payment_status": "Paid", "reference_no": "DEMO-1011", "notes": "Monthly plan"},
        {"payment_id": 12, "member_id": 12, "membership_id": 12, "amount": 429.00, "payment_date": today - timedelta(days=4), "payment_method": "Card", "payment_status": "Paid", "reference_no": "DEMO-1012", "notes": "Yearly VIP plan"},
        {"payment_id": 13, "member_id": 3, "membership_id": 3, "amount": 129.00, "payment_date": today - timedelta(days=2), "payment_method": "Online", "payment_status": "Pending", "reference_no": "INV-2001", "notes": "Pending renewal invoice"},
        {"payment_id": 14, "member_id": 7, "membership_id": 7, "amount": 129.00, "payment_date": today - timedelta(days=1), "payment_method": "UPI", "payment_status": "Pending", "reference_no": "INV-2002", "notes": "Upcoming renewal"},
    ]

    return {
        "plans": plans,
        "trainers": trainers,
        "members": members,
        "memberships": memberships,
        "trainer_assignments": trainer_assignments,
        "workout_plans": workout_plans,
        "exercises": exercises,
        "member_workout_plans": member_workout_plans,
        "fitness_progress": fitness_progress,
        "attendance": attendance,
        "payments": payments,
        "_seq": {
            "plans": 4,
            "trainers": 5,
            "members": 12,
            "memberships": 12,
            "trainer_assignments": 7,
            "workout_plans": 4,
            "exercises": 13,
            "member_workout_plans": 5,
            "fitness_progress": 14,
            "attendance": 21,
            "payments": 14,
        },
    }


def create_demo_store() -> str:
    """Create a fresh isolated in-memory dataset and return its session key."""
    key = secrets.token_urlsafe(16)
    with _LOCK:
        if len(_STORES) >= _MAX_DEMO_SESSIONS:
            oldest = next(iter(_STORES))
            _STORES.pop(oldest, None)
        _STORES[key] = _build_seed_store()
    return key


def get_store(demo_key: str | None) -> dict[str, Any]:
    """Return the caller's isolated demo store, rebuilding if missing."""
    with _LOCK:
        if not demo_key or demo_key not in _STORES:
            new_key = demo_key or secrets.token_urlsafe(16)
            _STORES[new_key] = _build_seed_store()
            return _STORES[new_key]
        return _STORES[demo_key]


def destroy_store(demo_key: str | None) -> None:
    if not demo_key:
        return
    with _LOCK:
        _STORES.pop(demo_key, None)


# =====================================================================
# Lookup Helpers
# =====================================================================

def _member_map(store: dict[str, Any]) -> dict[int, dict[str, Any]]:
    return {m["member_id"]: m for m in store["members"]}


def _trainer_map(store: dict[str, Any]) -> dict[int, dict[str, Any]]:
    return {t["trainer_id"]: t for t in store["trainers"]}


def _plan_map(store: dict[str, Any]) -> dict[int, dict[str, Any]]:
    return {p["plan_id"]: p for p in store["plans"]}


def _workout_map(store: dict[str, Any]) -> dict[int, dict[str, Any]]:
    return {w["workout_plan_id"]: w for w in store["workout_plans"]}


def _sync_expired(store: dict[str, Any]) -> None:
    today = date.today()
    for ms in store["memberships"]:
        if ms["status"] == "Active" and ms["end_date"] < today:
            ms["status"] = "Expired"


# =====================================================================
# Analytics & Dashboard
# =====================================================================

def get_analytics(store: dict[str, Any], currency: str, member_id: int | None = None) -> dict[str, Any]:
    months = _month_keys_last_n(6)
    labels = [label for _, label in months]
    keys = [k for k, _ in months]

    rev_map: dict[str, float] = {}
    for p in store["payments"]:
        if p["payment_status"] == "Paid":
            ym = p["payment_date"].strftime("%Y-%m")
            rev_map[ym] = rev_map.get(ym, 0.0) + float(p["amount"])

    att_map: dict[str, int] = {}
    for a in store["attendance"]:
        ym = a["attendance_date"].strftime("%Y-%m")
        att_map[ym] = att_map.get(ym, 0) + 1

    reg_map: dict[str, int] = {}
    for m in store["members"]:
        ym = m["joining_date"].strftime("%Y-%m")
        reg_map[ym] = reg_map.get(ym, 0) + 1

    ms_counts = {"Active": 0, "Expired": 0, "Cancelled": 0}
    for ms in store["memberships"]:
        ms_counts[ms["status"]] = ms_counts.get(ms["status"], 0) + 1

    plan_labels = [p["plan_name"] for p in sorted(store["plans"], key=lambda x: x["duration_months"])]
    plan_counts = [
        sum(1 for ms in store["memberships"] if ms["plan_id"] == p["plan_id"] and ms["status"] == "Active")
        for p in sorted(store["plans"], key=lambda x: x["duration_months"])
    ]

    fitness_series = {"labels": [], "weights": [], "bmis": [], "member_name": ""}
    if member_id:
        member = _member_map(store).get(member_id)
        if member:
            rows = sorted(
                [r for r in store["fitness_progress"] if r["member_id"] == member_id],
                key=lambda x: (x["recorded_date"], x["progress_id"]),
            )
            fitness_series = {
                "member_name": member["full_name"],
                "labels": [r["recorded_date"].strftime("%b %d") for r in rows],
                "weights": [float(r["weight_kg"]) for r in rows],
                "bmis": [float(r["bmi"]) for r in rows],
            }

    return {
        "labels": labels,
        "revenue": [round(rev_map.get(k, 0.0), 2) for k in keys],
        "attendance": [att_map.get(k, 0) for k in keys],
        "registrations": [reg_map.get(k, 0) for k in keys],
        "membership_status": ms_counts,
        "plan_distribution": {"labels": plan_labels, "counts": plan_counts},
        "fitness": fitness_series,
        "currency": currency,
    }


def get_dashboard(store: dict[str, Any], currency: str) -> dict[str, Any]:
    _sync_expired(store)
    today = date.today()
    cur_ym = today.strftime("%Y-%m")
    mmap = _member_map(store)
    pmap = _plan_map(store)

    stats = {
        "total_members": len(store["members"]),
        "active_memberships": sum(1 for ms in store["memberships"] if ms["status"] == "Active"),
        "expired_memberships": sum(1 for ms in store["memberships"] if ms["status"] == "Expired"),
        "total_trainers": sum(1 for t in store["trainers"] if t["status"] == "Active"),
        "today_attendance": sum(1 for a in store["attendance"] if a["attendance_date"] == today),
        "monthly_revenue": sum(
            float(p["amount"])
            for p in store["payments"]
            if p["payment_status"] == "Paid" and p["payment_date"].strftime("%Y-%m") == cur_ym
        ),
        "pending_payments": sum(
            float(p["amount"]) for p in store["payments"] if p["payment_status"] == "Pending"
        ),
        "expiring_soon_count": sum(
            1
            for ms in store["memberships"]
            if ms["status"] == "Active" and 0 <= (ms["end_date"] - today).days <= 14
        ),
    }

    recent_members = []
    for m in sorted(store["members"], key=lambda x: (x["joining_date"], x["member_id"]), reverse=True)[:6]:
        ms_for_m = sorted(
            [ms for ms in store["memberships"] if ms["member_id"] == m["member_id"]],
            key=lambda x: x["end_date"],
            reverse=True,
        )
        plan_name = pmap[ms_for_m[0]["plan_id"]]["plan_name"] if ms_for_m else None
        recent_members.append({**m, "plan_name": plan_name})

    upcoming_expirations = []
    for ms in sorted(store["memberships"], key=lambda x: x["end_date"]):
        days_left = (ms["end_date"] - today).days
        if ms["status"] == "Active" and 0 <= days_left <= 30:
            upcoming_expirations.append({
                "membership_id": ms["membership_id"],
                "full_name": mmap.get(ms["member_id"], {}).get("full_name", "Unknown"),
                "plan_name": pmap.get(ms["plan_id"], {}).get("plan_name", ""),
                "end_date": ms["end_date"],
                "days_left": days_left,
            })
    upcoming_expirations = upcoming_expirations[:5]

    today_checkins = []
    for a in sorted(
        [a for a in store["attendance"] if a["attendance_date"] == today],
        key=lambda x: x["check_in_time"],
        reverse=True,
    )[:5]:
        today_checkins.append({
            **a,
            "full_name": mmap.get(a["member_id"], {}).get("full_name", "Unknown"),
        })

    return {
        "stats": stats,
        "recent_members": recent_members,
        "upcoming_expirations": upcoming_expirations,
        "today_checkins": today_checkins,
        "chart_data": get_analytics(store, currency),
    }


# =====================================================================
# Members
# =====================================================================

def list_members(store: dict[str, Any], search: str, gender: str, status: str) -> list[dict[str, Any]]:
    pmap = _plan_map(store)
    tmap = _trainer_map(store)
    q = search.lower()
    out = []
    for m in sorted(store["members"], key=lambda x: x["member_id"], reverse=True):
        if q and q not in m["full_name"].lower() and q not in m["email"].lower() and q not in m["phone"]:
            continue
        if gender and m["gender"] != gender:
            continue
        if status and m["status"] != status:
            continue
        ms_for_m = sorted(
            [ms for ms in store["memberships"] if ms["member_id"] == m["member_id"]],
            key=lambda x: x["end_date"],
            reverse=True,
        )
        latest_plan = f"{pmap[ms_for_m[0]['plan_id']]['plan_name']} ({ms_for_m[0]['status']})" if ms_for_m else None
        ta = next((x for x in store["trainer_assignments"] if x["member_id"] == m["member_id"] and x["status"] == "Active"), None)
        trainer_name = tmap[ta["trainer_id"]]["full_name"] if ta and ta["trainer_id"] in tmap else None
        out.append({**m, "latest_plan": latest_plan, "trainer_name": trainer_name})
    return out


def add_member(store: dict[str, Any], data: dict[str, Any]) -> str | None:
    if any(m["email"].lower() == data["email"].lower() for m in store["members"]):
        return "A record with that email address already exists."
    if any(m["phone"] == data["phone"] for m in store["members"]):
        return "A record with that phone number already exists."
    new_id = _next_id(store, "members")
    store["members"].append({"member_id": new_id, **data})
    return None


def edit_member(store: dict[str, Any], member_id: int, data: dict[str, Any]) -> str | None:
    target = _member_map(store).get(member_id)
    if not target:
        return "Member not found."
    if any(m["member_id"] != member_id and m["email"].lower() == data["email"].lower() for m in store["members"]):
        return "A record with that email address already exists."
    if any(m["member_id"] != member_id and m["phone"] == data["phone"] for m in store["members"]):
        return "A record with that phone number already exists."
    target.update(data)
    return None


def delete_member(store: dict[str, Any], member_id: int) -> None:
    store["members"] = [m for m in store["members"] if m["member_id"] != member_id]
    for col in ("memberships", "trainer_assignments", "member_workout_plans", "fitness_progress", "attendance", "payments"):
        store[col] = [r for r in store[col] if r["member_id"] != member_id]


# =====================================================================
# Trainers
# =====================================================================

def get_trainers(store: dict[str, Any]) -> dict[str, Any]:
    mmap = _member_map(store)
    tmap = _trainer_map(store)
    trainers = [
        {
            **t,
            "active_clients": sum(
                1 for ta in store["trainer_assignments"] if ta["trainer_id"] == t["trainer_id"] and ta["status"] == "Active"
            ),
        }
        for t in sorted(store["trainers"], key=lambda x: x["trainer_id"], reverse=True)
    ]
    assignments = [
        {
            **ta,
            "member_name": mmap.get(ta["member_id"], {}).get("full_name", "Unknown"),
            "trainer_name": tmap.get(ta["trainer_id"], {}).get("full_name", "Unknown"),
            "specialization": tmap.get(ta["trainer_id"], {}).get("specialization", ""),
        }
        for ta in sorted(store["trainer_assignments"], key=lambda x: (x["status"] != "Active", x["assigned_date"]), reverse=False)
    ]
    members = sorted([m for m in store["members"] if m["status"] == "Active"], key=lambda x: x["full_name"])
    return {"trainers": trainers, "assignments": assignments, "members": members}


def add_trainer(store: dict[str, Any], data: dict[str, Any]) -> str | None:
    if any(t["email"].lower() == data["email"].lower() for t in store["trainers"]):
        return "A record with that email address already exists."
    if any(t["phone"] == data["phone"] for t in store["trainers"]):
        return "A record with that phone number already exists."
    store["trainers"].append({"trainer_id": _next_id(store, "trainers"), **data})
    return None


def edit_trainer(store: dict[str, Any], trainer_id: int, data: dict[str, Any]) -> str | None:
    target = _trainer_map(store).get(trainer_id)
    if not target:
        return "Trainer not found."
    target.update(data)
    return None


def delete_trainer(store: dict[str, Any], trainer_id: int) -> None:
    store["trainers"] = [t for t in store["trainers"] if t["trainer_id"] != trainer_id]
    store["trainer_assignments"] = [a for a in store["trainer_assignments"] if a["trainer_id"] != trainer_id]
    for w in store["workout_plans"]:
        if w["trainer_id"] == trainer_id:
            w["trainer_id"] = None


# =====================================================================
# Memberships
# =====================================================================

def get_memberships(store: dict[str, Any], status_filter: str) -> dict[str, Any]:
    _sync_expired(store)
    today = date.today()
    mmap = _member_map(store)
    pmap = _plan_map(store)

    plans = [
        {
            **p,
            "active_count": sum(1 for ms in store["memberships"] if ms["plan_id"] == p["plan_id"] and ms["status"] == "Active"),
        }
        for p in sorted(store["plans"], key=lambda x: x["duration_months"])
    ]

    rows = []
    upcoming = []
    for ms in sorted(store["memberships"], key=lambda x: (x["end_date"], -x["membership_id"])):
        m = mmap.get(ms["member_id"], {})
        p = pmap.get(ms["plan_id"], {})
        days_left = (ms["end_date"] - today).days
        item = {
            **ms,
            "member_name": m.get("full_name", "Unknown"),
            "email": m.get("email", ""),
            "plan_name": p.get("plan_name", ""),
            "duration_months": p.get("duration_months", 1),
            "price": p.get("price", 0.0),
            "days_left": days_left,
        }
        if ms["status"] == "Active" and 0 <= days_left <= 30:
            upcoming.append(item)
        if status_filter == "Expiring Soon":
            if not (ms["status"] == "Active" and 0 <= days_left <= 30):
                continue
        elif status_filter in {"Active", "Expired", "Cancelled"} and ms["status"] != status_filter:
            continue
        rows.append(item)

    members = sorted(store["members"], key=lambda x: x["full_name"])
    return {"plans": plans, "memberships": rows, "upcoming": upcoming, "members": members}


def assign_membership(store: dict[str, Any], member_id: int, plan_id: int, start_date: date, record_payment: bool, payment_method: str, notes: str | None) -> tuple[date | None, str | None]:
    plan = _plan_map(store).get(plan_id)
    if not plan:
        return None, "Selected membership plan was not found."
    end_date = _add_months(start_date, int(plan["duration_months"]))
    status = "Expired" if end_date < date.today() else "Active"
    ms_id = _next_id(store, "memberships")
    store["memberships"].append({
        "membership_id": ms_id, "member_id": member_id, "plan_id": plan_id,
        "start_date": start_date, "end_date": end_date, "status": status, "notes": notes,
    })
    if record_payment:
        store["payments"].append({
            "payment_id": _next_id(store, "payments"), "member_id": member_id, "membership_id": ms_id,
            "amount": float(plan["price"]), "payment_date": start_date, "payment_method": payment_method,
            "payment_status": "Paid", "reference_no": f"DEMO-MS-{ms_id}", "notes": f"{plan['plan_name']} signup",
        })
    return end_date, None


def renew_membership(store: dict[str, Any], membership_id: int, payment_method: str, record_payment: bool) -> tuple[date | None, str | None]:
    ms = next((x for x in store["memberships"] if x["membership_id"] == membership_id), None)
    if not ms:
        return None, "Membership not found."
    plan = _plan_map(store).get(ms["plan_id"])
    base = ms["end_date"] if ms["end_date"] >= date.today() else date.today()
    new_end = _add_months(base, int(plan["duration_months"]))
    ms["end_date"] = new_end
    ms["status"] = "Active"
    ms["notes"] = f"Renewed on {date.today().isoformat()} (Demo)"
    if record_payment:
        store["payments"].append({
            "payment_id": _next_id(store, "payments"), "member_id": ms["member_id"], "membership_id": membership_id,
            "amount": float(plan["price"]), "payment_date": date.today(), "payment_method": payment_method,
            "payment_status": "Paid", "reference_no": f"DEMO-RNW-{membership_id}", "notes": f"{plan['plan_name']} renewal",
        })
    return new_end, None


# =====================================================================
# Workouts
# =====================================================================

def get_workouts(store: dict[str, Any]) -> dict[str, Any]:
    tmap = _trainer_map(store)
    mmap = _member_map(store)
    wmap = _workout_map(store)

    plans = []
    for wp in sorted(store["workout_plans"], key=lambda x: x["workout_plan_id"], reverse=True):
        exs = [e for e in store["exercises"] if e["workout_plan_id"] == wp["workout_plan_id"]]
        plans.append({
            **wp,
            "trainer_name": tmap.get(wp["trainer_id"], {}).get("full_name") if wp["trainer_id"] else None,
            "exercises": exs,
            "exercise_count": len(exs),
            "total_minutes": round(sum(float(e.get("duration_minutes") or 0) for e in exs), 1),
        })

    assignments = [
        {
            **a,
            "member_name": mmap.get(a["member_id"], {}).get("full_name", "Unknown"),
            "plan_title": wmap.get(a["workout_plan_id"], {}).get("plan_title", ""),
            "difficulty_level": wmap.get(a["workout_plan_id"], {}).get("difficulty_level", ""),
        }
        for a in sorted(store["member_workout_plans"], key=lambda x: (x["assigned_date"], x["assignment_id"]), reverse=True)
    ]
    return {
        "plans": plans,
        "assignments": assignments,
        "trainers": sorted(store["trainers"], key=lambda x: x["full_name"]),
        "members": sorted([m for m in store["members"] if m["status"] == "Active"], key=lambda x: x["full_name"]),
    }


# =====================================================================
# Fitness Tracking
# =====================================================================

def get_fitness(store: dict[str, Any], member_id: int | None) -> dict[str, Any]:
    members = sorted(store["members"], key=lambda x: x["full_name"])
    if not member_id and members:
        member_id = 1 if any(m["member_id"] == 1 for m in members) else members[0]["member_id"]
    selected = next((m for m in members if m["member_id"] == member_id), None)
    history = sorted(
        [r for r in store["fitness_progress"] if r["member_id"] == member_id],
        key=lambda x: (x["recorded_date"], x["progress_id"]),
        reverse=True,
    )
    summary: dict[str, Any] = {"previous": None, "current": None, "weight_delta": None, "bmi_delta": None}
    chart_payload: dict[str, Any] = {"labels": [], "weights": [], "bmis": []}
    if history:
        summary["current"] = history[0]
        if len(history) >= 2:
            summary["previous"] = history[1]
            summary["weight_delta"] = round(float(history[0]["weight_kg"]) - float(history[1]["weight_kg"]), 2)
            summary["bmi_delta"] = round(float(history[0]["bmi"]) - float(history[1]["bmi"]), 2)
        asc = list(reversed(history))
        chart_payload = {
            "labels": [r["recorded_date"].strftime("%b %d") for r in asc],
            "weights": [float(r["weight_kg"]) for r in asc],
            "bmis": [float(r["bmi"]) for r in asc],
        }
    return {
        "members": members,
        "selected_member": selected,
        "selected_member_id": member_id,
        "history": history,
        "summary": summary,
        "chart_payload": chart_payload,
    }


# =====================================================================
# Attendance
# =====================================================================

def get_attendance(store: dict[str, Any], selected_date: date | None, search: str, show_all: bool) -> dict[str, Any]:
    today = date.today()
    cur_ym = today.strftime("%Y-%m")
    mmap = _member_map(store)
    q = search.lower()

    target = selected_date or today
    records = []
    for a in sorted(store["attendance"], key=lambda x: (x["attendance_date"], x["check_in_time"]), reverse=True):
        if not show_all and a["attendance_date"] != target:
            continue
        m = mmap.get(a["member_id"], {})
        name = m.get("full_name", "Unknown")
        phone = m.get("phone", "")
        if q and q not in name.lower() and q not in phone:
            continue
        records.append({**a, "member_name": name, "phone": phone})

    stats = {
        "today_total": sum(1 for a in store["attendance"] if a["attendance_date"] == today),
        "currently_in": sum(1 for a in store["attendance"] if a["attendance_date"] == today and a["check_out_time"] is None),
        "month_total": sum(1 for a in store["attendance"] if a["attendance_date"].strftime("%Y-%m") == cur_ym),
    }
    return {
        "records": records,
        "stats": stats,
        "members": sorted([m for m in store["members"] if m["status"] == "Active"], key=lambda x: x["full_name"]),
        "selected_date": "" if show_all else target.isoformat(),
    }


# =====================================================================
# Payments
# =====================================================================

def get_payments(store: dict[str, Any], status_filter: str, method_filter: str, search: str) -> dict[str, Any]:
    today = date.today()
    cur_ym = today.strftime("%Y-%m")
    mmap = _member_map(store)
    pmap = _plan_map(store)
    msmap = {ms["membership_id"]: ms for ms in store["memberships"]}
    q = search.lower()

    rows = []
    for p in sorted(store["payments"], key=lambda x: (x["payment_date"], x["payment_id"]), reverse=True):
        m_name = mmap.get(p["member_id"], {}).get("full_name", "Unknown")
        ref = p.get("reference_no") or ""
        if status_filter and p["payment_status"] != status_filter:
            continue
        if method_filter and p["payment_method"] != method_filter:
            continue
        if q and q not in m_name.lower() and q not in ref.lower():
            continue
        ms = msmap.get(p.get("membership_id"))
        plan_name = pmap.get(ms["plan_id"], {}).get("plan_name") if ms else None
        rows.append({**p, "member_name": m_name, "plan_name": plan_name})

    summary_map: dict[str, dict[str, Any]] = {}
    for p in store["payments"]:
        ym = p["payment_date"].strftime("%Y-%m")
        entry = summary_map.setdefault(
            ym,
            {"ym": ym, "month_label": p["payment_date"].strftime("%b %Y"), "tx_count": 0, "paid_total": 0.0, "pending_total": 0.0},
        )
        entry["tx_count"] += 1
        if p["payment_status"] == "Paid":
            entry["paid_total"] += float(p["amount"])
        elif p["payment_status"] == "Pending":
            entry["pending_total"] += float(p["amount"])

    paid_list = [float(p["amount"]) for p in store["payments"] if p["payment_status"] == "Paid"]
    pending_list = [float(p["amount"]) for p in store["payments"] if p["payment_status"] == "Pending"]
    totals = {
        "total_revenue": sum(paid_list),
        "monthly_revenue": sum(
            float(p["amount"])
            for p in store["payments"]
            if p["payment_status"] == "Paid" and p["payment_date"].strftime("%Y-%m") == cur_ym
        ),
        "pending_total": sum(pending_list),
        "pending_count": len(pending_list),
    }

    memberships_dropdown = [
        {
            "membership_id": ms["membership_id"],
            "full_name": mmap.get(ms["member_id"], {}).get("full_name", "Unknown"),
            "plan_name": pmap.get(ms["plan_id"], {}).get("plan_name", ""),
            "price": pmap.get(ms["plan_id"], {}).get("price", 0.0),
        }
        for ms in sorted(store["memberships"], key=lambda x: x["membership_id"], reverse=True)
    ]

    return {
        "payments": rows,
        "totals": totals,
        "monthly_summary": [summary_map[k] for k in sorted(summary_map.keys(), reverse=True)],
        "members": sorted(store["members"], key=lambda x: x["full_name"]),
        "memberships": memberships_dropdown,
    }


def get_reports(store: dict[str, Any], currency: str, member_id: int | None) -> dict[str, Any]:
    _sync_expired(store)
    members = sorted(store["members"], key=lambda x: x["full_name"])
    if not member_id and members:
        member_id = 1 if any(m["member_id"] == 1 for m in members) else members[0]["member_id"]
    paid = [float(p["amount"]) for p in store["payments"] if p["payment_status"] == "Paid"]
    total_ms = len(store["memberships"])
    active_ms = sum(1 for ms in store["memberships"] if ms["status"] == "Active")
    return {
        "members": members,
        "selected_member_id": member_id,
        "chart_data": get_analytics(store, currency, member_id=member_id),
        "highlights": {
            "total_revenue": sum(paid),
            "avg_payment": (sum(paid) / len(paid)) if paid else 0.0,
            "total_checkins": len(store["attendance"]),
            "active_rate": round((active_ms / total_ms) * 100, 1) if total_ms else 0.0,
        },
    }
