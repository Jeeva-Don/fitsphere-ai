"""
FitSphere AI - Recommendation Engine
======================================
Rule-based AI recommendation system for:
- Personalized Workout Plans
- Personalized Diet Plans
- BMI / Calorie calculations
"""

# ---------------------------------------------------------------------
# BMI
# ---------------------------------------------------------------------
def calculate_bmi(weight_kg, height_cm):
    height_m = height_cm / 100
    bmi = weight_kg / (height_m ** 2)
    return round(bmi, 1)


def bmi_category(bmi):
    if bmi < 18.5:
        return "Underweight", "Increase calorie intake with nutrient-dense foods. Focus on strength training to build healthy muscle mass."
    elif bmi < 25:
        return "Normal", "Great job! Maintain your current routine with balanced nutrition and regular exercise."
    elif bmi < 30:
        return "Overweight", "Incorporate cardio and strength training 4-5 times a week. Reduce calorie-dense processed foods."
    else:
        return "Obese", "Consult a healthcare provider. Start with low-impact cardio, controlled calorie deficit, and consistent tracking."


# ---------------------------------------------------------------------
# CALORIES (Mifflin-St Jeor Equation)
# ---------------------------------------------------------------------
ACTIVITY_MULTIPLIER = {
    "Sedentary": 1.2,
    "Light": 1.375,
    "Moderate": 1.55,
    "Active": 1.725,
    "Very Active": 1.9,
}


def calculate_calories(weight_kg, height_cm, age, gender, activity_level="Moderate"):
    if gender == "Male":
        bmr = 10 * weight_kg + 6.25 * height_cm - 5 * age + 5
    else:
        bmr = 10 * weight_kg + 6.25 * height_cm - 5 * age - 161

    multiplier = ACTIVITY_MULTIPLIER.get(activity_level, 1.55)
    maintenance = bmr * multiplier

    return {
        "bmr": round(bmr),
        "maintenance": round(maintenance),
        "weight_loss": round(maintenance - 500),
        "weight_gain": round(maintenance + 500),
    }


# ---------------------------------------------------------------------
# AI WORKOUT RECOMMENDATION
# ---------------------------------------------------------------------
WORKOUT_LIBRARY = {
    "Weight Loss": {
        "focus": "Fat-burning cardio + full body circuits",
        "weekly_schedule": {
            "Monday": "30 min HIIT Cardio + Core",
            "Tuesday": "Full Body Circuit Training",
            "Wednesday": "Active Recovery / Brisk Walk 40 min",
            "Thursday": "30 min HIIT Cardio + Glutes",
            "Friday": "Full Body Strength (light weights, high reps)",
            "Saturday": "45 min Cycling / Swimming",
            "Sunday": "Rest / Stretching & Mobility",
        },
        "exercises": ["Jumping Jacks", "Burpees", "Mountain Climbers", "Squats", "Push-Ups", "Plank", "High Knees"],
    },
    "Weight Gain": {
        "focus": "Progressive overload strength training",
        "weekly_schedule": {
            "Monday": "Chest & Triceps (4 sets x 8-10 reps)",
            "Tuesday": "Back & Biceps (4 sets x 8-10 reps)",
            "Wednesday": "Rest / Light Stretching",
            "Thursday": "Legs & Glutes (4 sets x 8-10 reps)",
            "Friday": "Shoulders & Abs",
            "Saturday": "Full Body Compound Lifts",
            "Sunday": "Rest",
        },
        "exercises": ["Bench Press", "Deadlifts", "Squats", "Pull-Ups", "Shoulder Press", "Barbell Rows"],
    },
    "Muscle Building": {
        "focus": "Hypertrophy training with progressive overload",
        "weekly_schedule": {
            "Monday": "Push Day (Chest, Shoulders, Triceps)",
            "Tuesday": "Pull Day (Back, Biceps)",
            "Wednesday": "Leg Day (Quads, Hamstrings, Calves)",
            "Thursday": "Rest / Mobility",
            "Friday": "Push Day (Volume Focus)",
            "Saturday": "Pull Day + Core",
            "Sunday": "Rest",
        },
        "exercises": ["Push-Ups", "Pull-Ups", "Squats", "Lunges", "Bicep Curls", "Tricep Dips", "Plank"],
    },
    "Maintenance": {
        "focus": "Balanced fitness across strength, cardio, mobility",
        "weekly_schedule": {
            "Monday": "Full Body Strength",
            "Tuesday": "Cardio 30 min",
            "Wednesday": "Yoga / Mobility",
            "Thursday": "Full Body Strength",
            "Friday": "Cardio 30 min",
            "Saturday": "Recreational Sport / Activity",
            "Sunday": "Rest",
        },
        "exercises": ["Squats", "Push-Ups", "Plank", "Lunges", "Jumping Jacks"],
    },
}


def generate_workout_plan(age, weight_kg, goal):
    plan = WORKOUT_LIBRARY.get(goal, WORKOUT_LIBRARY["Maintenance"])
    intensity = "Low Impact" if age > 50 else ("Moderate" if age > 35 else "High Intensity")
    return {
        "goal": goal,
        "focus": plan["focus"],
        "intensity": intensity,
        "weekly_schedule": plan["weekly_schedule"],
        "recommended_exercises": plan["exercises"],
    }


# ---------------------------------------------------------------------
# AI DIET RECOMMENDATION
# ---------------------------------------------------------------------
DIET_LIBRARY = {
    ("Weight Loss", "Vegetarian"): {
        "breakfast": "Vegetable oats with chia seeds + green tea",
        "lunch": "Quinoa salad with chickpeas, cucumber & lemon dressing",
        "dinner": "Grilled paneer with steamed broccoli & spinach",
        "snacks": "Roasted chana, buttermilk, sliced apple",
    },
    ("Weight Loss", "Non-Vegetarian"): {
        "breakfast": "Egg white omelette with spinach + green tea",
        "lunch": "Grilled chicken breast with mixed greens salad",
        "dinner": "Baked fish with steamed vegetables",
        "snacks": "Boiled eggs, Greek yogurt, almonds (10)",
    },
    ("Weight Gain", "Vegetarian"): {
        "breakfast": "Peanut butter banana smoothie + whole wheat toast",
        "lunch": "Brown rice, paneer curry, dal, mixed vegetables, curd",
        "dinner": "Chole with 2 whole wheat rotis & ghee",
        "snacks": "Mixed nuts, full-fat milk, sweet potato",
    },
    ("Weight Gain", "Non-Vegetarian"): {
        "breakfast": "4 whole eggs scrambled + whole wheat toast + milk",
        "lunch": "Chicken curry with brown rice and dal",
        "dinner": "Mutton/fish curry with 2 rotis and salad",
        "snacks": "Boiled eggs, banana shake, peanut butter toast",
    },
    ("Muscle Building", "Vegetarian"): {
        "breakfast": "Paneer bhurji + whole wheat paratha + milk",
        "lunch": "Soy chunks curry, brown rice, dal, salad",
        "dinner": "Tofu stir fry with quinoa",
        "snacks": "Protein shake (plant-based), almonds, Greek yogurt",
    },
    ("Muscle Building", "Non-Vegetarian"): {
        "breakfast": "5 egg whites + 2 whole eggs + oats",
        "lunch": "Grilled chicken breast, brown rice, vegetables",
        "dinner": "Salmon/fish with sweet potato and broccoli",
        "snacks": "Whey protein shake, cottage cheese, almonds",
    },
}


def generate_diet_plan(age, weight_kg, goal, diet_preference, height_cm=170, gender="Male"):
    key = (goal, diet_preference)
    if key not in DIET_LIBRARY:
        key = ("Weight Loss", "Vegetarian") if diet_preference == "Vegetarian" else ("Weight Loss", "Non-Vegetarian")
    meals = DIET_LIBRARY[key]

    calorie_data = calculate_calories(weight_kg, height_cm, age, gender)
    if goal == "Weight Loss":
        target_cal = calorie_data["weight_loss"]
        protein_per_kg = 1.6
    elif goal in ("Weight Gain", "Muscle Building"):
        target_cal = calorie_data["weight_gain"]
        protein_per_kg = 2.0
    else:
        target_cal = calorie_data["maintenance"]
        protein_per_kg = 1.2

    protein_grams = round(weight_kg * protein_per_kg)

    return {
        "goal": goal,
        "diet_type": diet_preference,
        "breakfast": meals["breakfast"],
        "lunch": meals["lunch"],
        "dinner": meals["dinner"],
        "snacks": meals["snacks"],
        "total_calories": target_cal,
        "protein_grams": protein_grams,
    }


# ---------------------------------------------------------------------
# ACHIEVEMENT / BADGE LOGIC
# ---------------------------------------------------------------------
def evaluate_badge(streak_days):
    if streak_days >= 100:
        return "Platinum", f"{streak_days}-Day Streak Champion"
    elif streak_days >= 30:
        return "Gold", f"{streak_days}-Day Consistency Master"
    elif streak_days >= 14:
        return "Silver", f"{streak_days}-Day Dedicated Streak"
    elif streak_days >= 5:
        return "Bronze", f"{streak_days}-Day Starter Streak"
    return None, None
