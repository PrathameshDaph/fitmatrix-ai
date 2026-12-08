"""FitPath 100-exercise catalog & safety-filtered warm-up/cool-down moves."""

# Mapping from FitPath fields to DM CP 1 Exercise columns:
#   slug, name, category, muscle_group, difficulty, equipment, goal_tags,
#   duration_min, phase, default_sets, default_reps, rest_seconds, met_value,
#   benefit, impact, safety_tags, unit, easier_ids, style, instructions

_DIFF_MAP = {1: "beginner", 2: "intermediate", 3: "advanced"}


def _cat_and_tags(muscle_group, equipment, style):
    if style == "yoga":
        return "Mobility", "mobility,flexibility,general fitness", 2.5
    if muscle_group == "cardio":
        return "Cardio", "cardio,endurance,general fitness", 5.5
    if equipment == "bodyweight":
        return "Bodyweight", "strength,general fitness", 4.0
    return "Strength", "strength,general fitness", 4.8


def _row(
    slug,
    name,
    muscle_group,
    equipment,
    diff_num,
    duration_min,
    benefit,
    how_to,
    *,
    impact="low",
    tags=(),
    unit="reps",
    easier=(),
    style="strength",
):
    eq_str = ",".join(equipment) if isinstance(equipment, (list, tuple)) else str(equipment)
    cat, goal_tags, met = _cat_and_tags(muscle_group, eq_str, style)
    default_sets = 1 if (unit == "minutes" or style == "yoga") else (2 if diff_num == 1 else 3)
    default_reps = f"{duration_min} min" if unit == "minutes" else ("30 sec" if unit == "seconds" else "10-12")
    rest_seconds = 30 if style == "yoga" else (45 if diff_num == 1 else 60)
    return {
        "slug": slug,
        "name": name,
        "category": cat,
        "muscle_group": muscle_group,
        "difficulty": _DIFF_MAP.get(diff_num, "beginner"),
        "equipment": eq_str,
        "goal_tags": goal_tags,
        "duration_min": duration_min,
        "phase": "main",
        "default_sets": default_sets,
        "default_reps": default_reps,
        "rest_seconds": rest_seconds,
        "met_value": met,
        "benefit": benefit,
        "impact": impact,
        "safety_tags": ",".join(tags),
        "unit": unit,
        "easier_ids": ",".join(easier),
        "style": style,
        "instructions": how_to,
    }


FITPATH_EXERCISES = [
    # ---------- LEGS (7) ----------
    _row("chair-squat", "Chair squat", "legs", ["bodyweight"], 1, 4, 6, "Stand in front of a sturdy chair. Slowly sit down until you lightly touch it, then stand back up. Keep your chest up."),
    _row("bodyweight-squat", "Bodyweight squat", "legs", ["bodyweight"], 1, 5, 8, "Feet shoulder-width apart. Push your hips back and bend your knees as if sitting in a chair, then stand up tall.", tags=("knee_load",), easier=("chair-squat",)),
    _row("reverse-lunge", "Reverse lunge", "legs", ["bodyweight"], 2, 6, 8, "Step one foot back and lower until both knees are bent. Push through the front foot to come back up. Swap legs each time.", tags=("knee_load",), easier=("bodyweight-squat",)),
    _row("jump-squat", "Jump squat", "legs", ["bodyweight"], 3, 4, 7, "Do a squat, then jump up. Land softly with bent knees and go straight into the next squat.", impact="high", tags=("knee_load",), easier=("bodyweight-squat",)),
    _row("goblet-squat", "Goblet squat", "legs", ["dumbbell"], 2, 6, 9, "Hold one dumbbell against your chest with both hands. Squat down keeping your chest tall, then stand up.", tags=("knee_load",), easier=("bodyweight-squat",)),
    _row("dumbbell-lunge", "Dumbbell lunge", "legs", ["dumbbell"], 3, 7, 9, "Hold a dumbbell in each hand by your sides. Step back into a lunge, then push up. Keep your body upright.", tags=("knee_load",), easier=("reverse-lunge", "goblet-squat")),
    _row("band-squat", "Band squat", "legs", ["band"], 2, 5, 7, "Stand on the band with the ends held at your shoulders. Squat down and stand up against the band's pull.", tags=("knee_load",), easier=("bodyweight-squat",)),

    # ---------- GLUTES (5) ----------
    _row("glute-bridge", "Glute bridge", "glutes", ["bodyweight"], 1, 4, 7, "Lie on your back, knees bent, feet flat. Squeeze your bottom and lift your hips until your body is a straight line. Lower slowly."),
    _row("donkey-kick", "Donkey kick", "glutes", ["bodyweight"], 1, 4, 5, "On hands and knees, lift one bent leg up towards the ceiling, squeezing your bottom. Lower and repeat, then switch legs.", tags=("wrist_load",)),
    _row("single-leg-bridge", "Single-leg bridge", "glutes", ["bodyweight"], 2, 5, 8, "Do a glute bridge with one leg held straight in the air. Keep your hips level. Switch legs after each set.", easier=("glute-bridge",)),
    _row("dumbbell-glute-bridge", "Dumbbell glute bridge", "glutes", ["dumbbell"], 2, 5, 8, "Do a glute bridge with a dumbbell resting on your hips. Hold it in place with both hands.", easier=("glute-bridge",)),
    _row("band-lateral-walk", "Band lateral walk", "glutes", ["band"], 2, 5, 6, "Put the band around your thighs. Bend your knees slightly and take small steps to the side, keeping tension on the band.", tags=("knee_load",)),

    # ---------- CHEST (5) ----------
    _row("wall-push-up", "Wall push-up", "chest", ["bodyweight"], 1, 4, 5, "Stand an arm's length from a wall, hands on it at chest height. Bend your elbows to bring your chest to the wall, then push away."),
    _row("knee-push-up", "Knee push-up", "chest", ["bodyweight"], 1, 5, 7, "On hands and knees, body straight from head to knees. Lower your chest to the floor, then push back up.", tags=("wrist_load",), easier=("wall-push-up",)),
    _row("push-up", "Push-up", "chest", ["bodyweight"], 2, 5, 9, "Hands under shoulders, body in a straight line. Lower your chest towards the floor, then press back up.", tags=("wrist_load",), easier=("knee-push-up",)),
    _row("dumbbell-floor-press", "Dumbbell floor press", "chest", ["dumbbell"], 2, 6, 8, "Lie on your back holding a dumbbell in each hand. Press them straight up over your chest, then lower until your elbows touch the floor.", easier=("knee-push-up",)),
    _row("band-chest-press", "Band chest press", "chest", ["band"], 2, 5, 6, "Wrap the band behind your back and hold the ends at chest height. Push your hands forward until your arms are straight, then return slowly.", easier=("knee-push-up",)),

    # ---------- BACK (6) ----------
    _row("superman", "Superman hold", "back", ["bodyweight"], 1, 4, 5, "Lie face down with arms stretched forward. Gently lift your arms and legs a few centimetres and hold. Breathe normally.", tags=("spine_load",), unit="seconds"),
    _row("reverse-snow-angel", "Reverse snow angel", "back", ["bodyweight"], 1, 4, 5, "Lie face down, arms by your sides. Lift your hands slightly and sweep them in an arc overhead, then back to your sides."),
    _row("band-row", "Band row", "back", ["band"], 1, 5, 7, "Sit with legs out, band looped round your feet. Pull the ends towards your belly, squeezing your shoulder blades together."),
    _row("dumbbell-row", "Dumbbell row", "back", ["dumbbell"], 2, 6, 9, "Rest one hand and knee on a chair. Pull a dumbbell up towards your hip, keeping your back flat. Lower slowly, then switch sides.", tags=("spine_load",), easier=("band-row",)),
    _row("dead-hang", "Dead hang", "back", ["pull_up_bar"], 1, 3, 5, "Hold a pull-up bar with both hands and hang with straight arms for as long as is comfortable. Keep your shoulders relaxed.", tags=("overhead",), unit="seconds"),
    _row("negative-pull-up", "Slow lowering pull-up", "back", ["pull_up_bar"], 3, 5, 9, "Step up so your chin is over the bar. Lower yourself as slowly as you can until your arms are straight.", tags=("overhead",), easier=("dead-hang", "band-row")),

    # ---------- SHOULDERS (5) ----------
    _row("arm-circles", "Arm circles", "shoulders", ["bodyweight"], 1, 3, 4, "Stretch your arms out to the sides. Make small circles, then bigger ones. Turn around and repeat the other way."),
    _row("band-lateral-raise", "Band lateral raise", "shoulders", ["band"], 1, 4, 6, "Stand on the band, ends in your hands. Lift your arms out to the sides up to shoulder height, then lower slowly.", easier=("arm-circles",)),
    _row("band-face-pull", "Band face pull", "shoulders", ["band"], 1, 4, 6, "Hold a band at chest height in front of you. Pull it towards your face, elbows high, then return slowly."),
    _row("dumbbell-lateral-raise", "Dumbbell lateral raise", "shoulders", ["dumbbell"], 2, 5, 7, "Hold light dumbbells by your sides. Lift them out to the sides to shoulder height, then lower with control.", easier=("band-lateral-raise",)),
    _row("dumbbell-shoulder-press", "Dumbbell shoulder press", "shoulders", ["dumbbell"], 3, 6, 9, "Hold dumbbells at shoulder height. Press them straight up until your arms are straight, then lower slowly.", tags=("overhead",), easier=("dumbbell-lateral-raise",)),

    # ---------- ARMS (5) ----------
    _row("dumbbell-curl", "Dumbbell bicep curl", "arms", ["dumbbell"], 1, 4, 6, "Stand holding dumbbells, palms forward. Bend your elbows to lift the weights to your shoulders, then lower slowly."),
    _row("band-curl", "Band bicep curl", "arms", ["band"], 1, 4, 5, "Stand on the band, ends in your hands. Curl your hands up to your shoulders, keeping elbows by your sides."),
    _row("hammer-curl", "Hammer curl", "arms", ["dumbbell"], 2, 4, 6, "Hold dumbbells with palms facing each other (like holding a hammer). Curl them up and lower slowly.", easier=("dumbbell-curl",)),
    _row("chair-dip", "Chair dip", "arms", ["bodyweight"], 2, 5, 7, "Sit on a sturdy chair edge, hands beside you. Slide forward off the seat and bend your elbows to lower a little, then press up.", tags=("wrist_load",)),
    _row("band-triceps-pushdown", "Band triceps pushdown", "arms", ["band"], 1, 4, 5, "Loop the band over a door-top or high hook. Hold the ends and push your hands down until your arms are straight."),

    # ---------- CORE (7) ----------
    _row("dead-bug", "Dead bug", "core", ["bodyweight"], 1, 4, 6, "Lie on your back, arms up, knees bent over hips. Slowly lower the opposite arm and leg, then switch. Keep your lower back flat."),
    _row("knee-plank", "Knee plank", "core", ["bodyweight"], 1, 3, 5, "On forearms and knees, body straight from head to knees. Squeeze your tummy and hold.", unit="seconds"),
    _row("plank", "Plank", "core", ["bodyweight"], 2, 3, 8, "On forearms and toes, body in a straight line. Squeeze your tummy and bottom, and hold while breathing.", unit="seconds", easier=("knee-plank",)),
    _row("bird-dog", "Bird dog", "core", ["bodyweight"], 1, 4, 6, "On hands and knees, stretch one arm forward and the opposite leg back. Hold a moment, then switch.", tags=("wrist_load",)),
    _row("bicycle-crunch", "Bicycle crunch", "core", ["bodyweight"], 2, 4, 7, "Lie on your back. Bring one elbow towards the opposite knee while the other leg straightens, then swap in a slow pedalling motion.", easier=("dead-bug",)),
    _row("mountain-climber", "Mountain climber", "core", ["bodyweight"], 3, 4, 7, "Start in a high plank. Drive one knee towards your chest, then quickly switch legs, like running on the spot.", impact="high", tags=("wrist_load", "knee_load"), easier=("plank",)),
    _row("band-pallof-press", "Band Pallof press", "core", ["band"], 2, 5, 7, "Fix a band at chest height beside you. Hold it at your chest and press it straight out, resisting the sideways pull. Return slowly.", easier=("knee-plank",)),

    # ---------- GYM (25) ----------
    _row("leg-press", "Leg press machine", "legs", ["gym"], 1, 6, 8, "Sit in the machine with your feet shoulder-width apart on the plate. Push the plate away until your legs are almost straight, then bend slowly back.", tags=("knee_load",)),
    _row("leg-curl-machine", "Seated leg curl machine", "legs", ["gym"], 1, 5, 6, "Sit with the pad resting on your lower legs. Pull your heels down and back towards you, then let them return slowly."),
    _row("leg-extension-machine", "Leg extension machine", "legs", ["gym"], 1, 5, 5, "Sit with the pad on the front of your lower legs. Straighten your legs, pause, then lower slowly. Use a light weight.", tags=("knee_load",)),
    _row("calf-raise-machine", "Calf raise machine", "legs", ["gym"], 1, 4, 4, "Stand with the balls of your feet on the platform. Rise up on your toes, pause, then lower your heels slowly."),
    _row("barbell-back-squat", "Barbell back squat", "legs", ["gym"], 3, 8, 10, "Rest the bar across your upper back. Squat down with your chest up and knees over your toes, then stand. Use a squat rack.", tags=("knee_load", "spine_load"), easier=("leg-press", "goblet-squat")),
    _row("barbell-hip-thrust", "Barbell hip thrust", "glutes", ["gym"], 2, 6, 9, "Sit with your upper back against a bench and a padded bar across your hips. Drive your hips up, then lower.", easier=("dumbbell-glute-bridge",)),
    _row("cable-kickback", "Cable glute kickback", "glutes", ["gym"], 1, 4, 6, "Clip the ankle strap to a low cable. Keeping your knee slightly bent, push your leg straight back, squeeze, and return slowly."),
    _row("hip-abduction-machine", "Hip abduction machine", "glutes", ["gym"], 1, 4, 5, "Sit with the pads on the outside of your knees. Push your legs apart, pause, and bring them back slowly."),
    _row("machine-chest-press", "Machine chest press", "chest", ["gym"], 1, 5, 7, "Sit with the handles at chest height and your back flat against the pad. Push forward until your arms are almost straight, then return slowly."),
    _row("pec-deck-fly", "Pec deck fly", "chest", ["gym"], 1, 4, 6, "Sit with your arms on the pads. Bring your arms together in front of your chest, squeeze, and open slowly."),
    _row("cable-fly", "Cable chest fly", "chest", ["gym"], 2, 5, 7, "Stand between two cables set at chest height. Bring your hands together in front of you, then open slowly.", easier=("pec-deck-fly",)),
    _row("barbell-bench-press", "Barbell bench press", "chest", ["gym"], 3, 7, 10, "Lie on a bench with your feet on the floor. Lower the bar to your chest, then press it up. Always use a spotter or safety bars.", tags=("wrist_load",), easier=("machine-chest-press", "dumbbell-floor-press")),
    _row("lat-pulldown", "Lat pulldown", "back", ["gym"], 1, 5, 8, "Sit with your thighs under the pad. Pull the bar down to your upper chest, squeezing your shoulder blades, then let it rise slowly.", tags=("overhead",)),
    _row("seated-cable-row", "Seated cable row", "back", ["gym"], 1, 5, 8, "Sit tall with your feet on the plates. Pull the handle to your belly, keeping your back straight, then return slowly."),
    _row("machine-row", "Chest-supported machine row", "back", ["gym"], 1, 5, 7, "Rest your chest on the pad and hold the handles. Pull your elbows back, squeeze, and return slowly."),
    _row("assisted-pull-up-machine", "Assisted pull-up machine", "back", ["gym"], 2, 5, 8, "Kneel on the pad, which helps lift you. Pull yourself up until your chin is over the bar, then lower slowly.", tags=("overhead",), easier=("lat-pulldown",)),
    _row("machine-shoulder-press", "Machine shoulder press", "shoulders", ["gym"], 1, 5, 8, "Sit with your back against the pad and the handles at shoulder height. Press up until your arms are almost straight, then lower slowly.", tags=("overhead",)),
    _row("cable-lateral-raise", "Cable lateral raise", "shoulders", ["gym"], 2, 4, 6, "Stand side-on to a low cable. Lift your arm out to the side to shoulder height, then lower slowly.", easier=("dumbbell-lateral-raise",)),
    _row("reverse-pec-deck", "Reverse pec deck", "shoulders", ["gym"], 1, 4, 6, "Sit facing the pad, arms out in front. Open your arms out to the sides, squeezing your shoulder blades, then return slowly."),
    _row("cable-triceps-pushdown", "Cable triceps pushdown", "arms", ["gym"], 1, 4, 6, "Stand at a high cable holding the bar. Keep your elbows by your sides and push down until your arms are straight."),
    _row("cable-biceps-curl", "Cable biceps curl", "arms", ["gym"], 1, 4, 6, "Stand facing a low cable. Curl the handle up to your shoulders, keeping your elbows still, then lower slowly."),
    _row("preacher-curl-machine", "Preacher curl machine", "arms", ["gym"], 1, 4, 5, "Rest your upper arms on the pad. Curl the handles up, then lower slowly until your arms are almost straight."),
    _row("cable-crunch", "Cable crunch", "core", ["gym"], 2, 4, 7, "Kneel below a high cable holding the rope at your head. Curl your chest towards your knees, then return slowly.", tags=("spine_load",), easier=("dead-bug",)),
    _row("cable-woodchop", "Cable woodchop", "core", ["gym"], 2, 4, 7, "Stand side-on to a high cable. Pull the handle down and across your body, turning your trunk, then return slowly.", easier=("band-pallof-press",)),
    _row("hanging-leg-raise", "Hanging leg raise", "core", ["gym"], 3, 4, 8, "Hang from a bar or use the captain's chair. Raise your bent knees towards your chest, then lower slowly without swinging.", tags=("overhead",), easier=("bicycle-crunch",)),

    # ---------- CARDIO (9) ----------
    _row("march-on-the-spot", "Marching on the spot", "cardio", ["bodyweight"], 1, 5, 5, "March in place, lifting your knees and swinging your arms. Breathe steadily. You should be able to talk.", unit="minutes"),
    _row("brisk-walk", "Brisk walk", "cardio", ["bodyweight"], 1, 10, 7, "Walk outside or indoors at a pace that makes you breathe a little faster but still lets you talk.", unit="minutes", easier=("march-on-the-spot",)),
    _row("step-ups", "Step-ups", "cardio", ["bodyweight"], 2, 5, 7, "Step up onto the bottom stair with one foot, bring the other up, then step down. Swap the leading foot every minute.", tags=("knee_load",), unit="minutes", easier=("march-on-the-spot",)),
    _row("jumping-jacks", "Jumping jacks", "cardio", ["bodyweight"], 2, 4, 7, "Jump your feet out while raising your arms, then jump back. Rest for a few seconds whenever you need to.", impact="high", tags=("knee_load",), unit="minutes", easier=("march-on-the-spot",)),
    _row("high-knees", "High knees", "cardio", ["bodyweight"], 2, 3, 7, "Jog on the spot bringing your knees up towards hip height. Go at your own pace.", impact="high", tags=("knee_load",), unit="minutes", easier=("jumping-jacks",)),
    _row("treadmill-walk", "Treadmill walk", "cardio", ["gym"], 1, 10, 8, "Walk at a brisk pace. Add a small slope if it feels easy. Use the safety clip.", unit="minutes", easier=("brisk-walk",)),
    _row("stationary-bike", "Stationary bike", "cardio", ["gym"], 1, 10, 8, "Set the seat so your knee is slightly bent at the bottom. Pedal at a steady, comfortable pace.", unit="minutes"),
    _row("elliptical", "Cross-trainer (elliptical)", "cardio", ["gym"], 1, 8, 7, "Hold the handles and move smoothly, pushing and pulling with your arms as your legs go round.", unit="minutes"),
    _row("rowing-machine", "Rowing machine", "cardio", ["gym"], 2, 6, 8, "Push with your legs first, then lean back slightly and pull the handle to your ribs. Return in reverse order.", tags=("spine_load",), unit="minutes"),

    # ---------- YOGA (26) ----------
    _row("mountain-pose", "Mountain pose", "legs", ["bodyweight"], 1, 2, 4, "Stand tall with your feet together, shoulders relaxed and arms by your sides. Breathe slowly and feel steady.", unit="seconds", style="yoga"),
    _row("chair-pose", "Chair pose", "legs", ["bodyweight"], 2, 3, 6, "Bend your knees as if sitting back into a chair, and reach your arms up. Keep your chest lifted and your weight in your heels.", tags=("knee_load", "overhead"), unit="seconds", easier=("mountain-pose",), style="yoga"),
    _row("warrior-two", "Warrior II", "legs", ["bodyweight"], 2, 4, 7, "Step your feet wide. Bend the front knee over the ankle and stretch your arms out at shoulder height. Hold, then switch sides.", tags=("knee_load",), unit="seconds", easier=("mountain-pose",), style="yoga"),
    _row("tree-pose", "Tree pose", "legs", ["bodyweight"], 2, 3, 6, "Stand on one leg and rest the other foot on your calf or inner thigh (never on the knee). Hands together at your chest. Switch sides.", unit="seconds", easier=("mountain-pose",), style="yoga"),
    _row("forward-fold", "Standing forward fold", "legs", ["bodyweight"], 1, 3, 5, "Hinge forward from your hips with soft knees and let your head hang heavy. Roll up slowly, one bone at a time.", tags=("spine_load",), unit="seconds", style="yoga"),
    _row("legs-up-wall", "Legs up the wall", "legs", ["bodyweight"], 1, 4, 5, "Lie on your back with your legs resting up a wall. Relax your arms and breathe slowly to calm your body.", unit="seconds", style="yoga"),
    _row("bridge-pose", "Bridge pose", "glutes", ["bodyweight"], 1, 3, 7, "Lie on your back with your knees bent. Press your feet down and lift your hips. Keep your neck relaxed.", unit="seconds", style="yoga"),
    _row("happy-baby", "Happy baby", "glutes", ["bodyweight"], 1, 3, 5, "Lie on your back, hold the outsides of your feet with your knees wide, and rock gently from side to side.", unit="seconds", style="yoga"),
    _row("cobbler-pose", "Cobbler's pose", "glutes", ["bodyweight"], 1, 3, 5, "Sit tall with the soles of your feet together and your knees falling open. Lean forward gently if it feels good.", unit="seconds", style="yoga"),
    _row("pigeon-pose", "Pigeon pose", "glutes", ["bodyweight"], 2, 4, 7, "From hands and knees, bring one knee forward and lay your shin across the mat. Lower down gently, then switch sides.", tags=("knee_load",), unit="seconds", easier=("cobbler-pose",), style="yoga"),
    _row("cat-cow", "Cat-cow", "back", ["bodyweight"], 1, 3, 6, "On hands and knees, round your back up, then arch it down, moving slowly with your breath.", tags=("wrist_load",), unit="seconds", style="yoga"),
    _row("childs-pose", "Child's pose", "back", ["bodyweight"], 1, 3, 5, "Kneel, sit back on your heels and fold forward with your arms stretched out. Rest your forehead on the floor and breathe.", tags=("knee_load",), unit="seconds", style="yoga"),
    _row("sphinx-pose", "Sphinx pose", "back", ["bodyweight"], 1, 3, 5, "Lie on your tummy, prop yourself on your forearms and lift your chest gently. Keep your shoulders away from your ears.", tags=("spine_load",), unit="seconds", style="yoga"),
    _row("cobra-pose", "Cobra pose", "back", ["bodyweight"], 2, 3, 6, "Lie on your tummy with your hands under your shoulders. Press up gently to lift your chest, keeping your elbows soft.", tags=("spine_load", "wrist_load"), unit="seconds", easier=("sphinx-pose",), style="yoga"),
    _row("seated-twist", "Seated twist", "back", ["bodyweight"], 1, 3, 5, "Sit tall, cross one leg over, and turn your upper body slowly towards the bent knee. Switch sides.", unit="seconds", style="yoga"),
    _row("savasana", "Final relaxation", "back", ["bodyweight"], 1, 4, 4, "Lie flat on your back with your arms relaxed and your eyes closed. Let your whole body go heavy and breathe slowly.", unit="seconds", style="yoga"),
    _row("downward-dog", "Downward dog", "shoulders", ["bodyweight"], 2, 3, 7, "From hands and knees, lift your hips up and back to make an upside-down V. Press the floor away and keep your knees soft.", tags=("wrist_load", "overhead"), unit="seconds", easier=("cat-cow",), style="yoga"),
    _row("eagle-arms", "Eagle arms", "shoulders", ["bodyweight"], 1, 3, 4, "Cross one arm over the other and wrap them together. Lift your elbows to shoulder height. Switch sides.", unit="seconds", style="yoga"),
    _row("thread-needle", "Thread the needle", "shoulders", ["bodyweight"], 2, 3, 5, "On hands and knees, slide one arm under your chest and rest your shoulder on the floor. Switch sides.", tags=("wrist_load",), unit="seconds", easier=("cat-cow",), style="yoga"),
    _row("chest-opener", "Chest opener", "chest", ["bodyweight"], 1, 3, 5, "Stand tall, clasp your hands behind your back, and gently lift them as you open your chest and breathe.", unit="seconds", style="yoga"),
    _row("upward-salute", "Upward salute", "arms", ["bodyweight"], 1, 2, 4, "Stand tall and reach both arms overhead with your palms facing in. Lengthen up through your spine.", tags=("overhead",), unit="seconds", style="yoga"),
    _row("plank-pose", "Plank pose", "core", ["bodyweight"], 2, 3, 7, "Hold a straight line from head to heels on your hands and toes (or knees). Breathe steadily and keep your tummy firm.", tags=("wrist_load",), unit="seconds", easier=("cat-cow",), style="yoga"),
    _row("boat-pose", "Boat pose", "core", ["bodyweight"], 2, 3, 7, "Sit, lean back slightly and lift your feet. Keep your chest tall and your arms reaching forward.", tags=("spine_load",), unit="seconds", style="yoga"),
    _row("belly-breathing", "Belly breathing", "core", ["bodyweight"], 1, 3, 4, "Sit or lie comfortably. Breathe in slowly through your nose so your belly rises, then breathe out for longer.", unit="seconds", style="yoga"),
    _row("gentle-flow", "Gentle yoga flow", "cardio", ["bodyweight"], 1, 5, 6, "Move slowly between cat-cow, child's pose and easy standing stretches, matching each move to your breath.", unit="minutes", style="yoga"),
    _row("sun-salutation", "Sun salutation flow", "cardio", ["bodyweight"], 2, 6, 8, "Link gentle moves with your breath: reach up, fold forward, step back to plank, lower down, cobra, downward dog, then step forward.", tags=("wrist_load",), unit="minutes", easier=("gentle-flow",), style="yoga"),
]


WARMUP_SECONDS = 180
COOLDOWN_SECONDS = 120

WARMUP_MOVES = [
    {"id": "wu-march", "name": "March on the spot", "seconds": 60, "impact": "low", "tags": [], "how_to": "Lift your knees gently and swing your arms."},
    {"id": "wu-jacks", "name": "Gentle jumping jacks", "seconds": 30, "impact": "high", "tags": ["knee_load"], "how_to": "Jump your feet out and in while your arms go up and down."},
    {"id": "wu-arm-circles", "name": "Arm circles", "seconds": 30, "impact": "low", "tags": [], "how_to": "Small circles forwards, then backwards, getting slowly bigger."},
    {"id": "wu-hip-circles", "name": "Hip circles", "seconds": 30, "impact": "low", "tags": [], "how_to": "Hands on hips, draw slow circles with your hips both ways."},
    {"id": "wu-leg-swings", "name": "Leg swings", "seconds": 30, "impact": "low", "tags": [], "how_to": "Hold a wall and gently swing one leg forwards and back, then switch."},
    {"id": "wu-step-jacks", "name": "Step jacks (no jumping)", "seconds": 30, "impact": "low", "tags": [], "how_to": "Step one foot out to the side as your arms rise, then back. Swap sides."},
    {"id": "wu-torso-twists", "name": "Torso twists", "seconds": 30, "impact": "low", "tags": [], "how_to": "Feet apart, turn your upper body slowly left and right."},
    {"id": "wu-bodyweight-squats", "name": "Half squats", "seconds": 30, "impact": "low", "tags": ["knee_load"], "how_to": "Bend your knees a little as if starting to sit, then stand."},
    {"id": "wu-shoulder-rolls", "name": "Shoulder rolls", "seconds": 30, "impact": "low", "tags": [], "how_to": "Roll your shoulders up, back and down, slowly."},
]

COOLDOWN_MOVES = [
    {"id": "cd-breathing", "name": "Slow breathing", "seconds": 30, "impact": "low", "tags": [], "how_to": "Stand or sit tall. Breathe in for 4 counts and out for 6."},
    {"id": "cd-hamstring", "name": "Hamstring stretch", "seconds": 30, "impact": "low", "tags": [], "how_to": "Put one heel forward, toes up, and lean forward gently from the hips. Switch legs halfway."},
    {"id": "cd-quad", "name": "Standing thigh stretch", "seconds": 30, "impact": "low", "tags": ["knee_load"], "how_to": "Hold a wall, bend one knee and hold your foot behind you. Switch halfway."},
    {"id": "cd-chest", "name": "Chest stretch", "seconds": 30, "impact": "low", "tags": [], "how_to": "Clasp your hands behind your back and open your chest gently."},
    {"id": "cd-cross-arm", "name": "Cross-body shoulder stretch", "seconds": 30, "impact": "low", "tags": [], "how_to": "Bring one arm across your chest and hold it with the other. Switch halfway."},
    {"id": "cd-calf", "name": "Calf stretch", "seconds": 30, "impact": "low", "tags": [], "how_to": "Hands on a wall, one leg back with the heel down. Switch halfway."},
    {"id": "cd-side-bend", "name": "Side bend", "seconds": 30, "impact": "low", "tags": [], "how_to": "Reach one arm over your head and lean gently to the side. Switch halfway."},
]
