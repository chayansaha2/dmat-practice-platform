from equation_generator import generate_question
from equation_validator import validate_question
from difficulty_validator import validate_difficulty
from uniqueness import fingerprint


def generate_options(question):
    variables = question["variables"]
    solution = question["solution"]

    v1, v2 = variables

    correct = (
        solution[v1],
        solution[v2]
    )

    candidates = {correct}

    offsets = [
        (-1, 0), (1, 0),
        (0, -1), (0, 1),
        (-1, 1), (1, -1),
        (2, 0), (0, 2)
    ]

    for dx, dy in offsets:
        pair = (
            solution[v1] + dx,
            solution[v2] + dy
        )

        if 1 <= pair[0] <= 20 and 1 <= pair[1] <= 20:
            candidates.add(pair)

        if len(candidates) >= 4:
            break

    # Deterministic fallback
    for x in range(1, 21):
        for y in range(1, 21):
            candidates.add((x, y))

            if len(candidates) >= 4:
                break

        if len(candidates) >= 4:
            break

    candidates = sorted(candidates)[:4]

    if correct not in candidates:
        candidates[-1] = correct

    labels = ["A", "B", "C", "D"]

    return {
        label: {
            v1: pair[0],
            v2: pair[1]
        }
        for label, pair in zip(labels, candidates)
    }


def find_correct_option(question):
    solution = question["solution"]

    for label, option in question["options"].items():
        if option == solution:
            return label

    raise ValueError("Correct option missing")


def build_explanation(question):
    v1, v2 = question["variables"]

    return (
        f"Solving the system gives "
        f"{v1} = {question['solution'][v1]} and "
        f"{v2} = {question['solution'][v2]}."
    )


def build_question(difficulty, seed):
    question = generate_question(
        difficulty=difficulty,
        seed=seed
    )

    valid, reason = validate_question(question)

    if not valid:
        return None, reason

    difficulty_ok, calculated = validate_difficulty(question)

    if not difficulty_ok:
        return None, (
            f"Difficulty mismatch: "
            f"declared={difficulty}, "
            f"calculated={calculated}"
        )

    question["options"] = generate_options(question)

    question["correct_answer"] = find_correct_option(
        question
    )

    question["question_text"] = (
        "Solve the following system of equations. "
        "Determine the value of each variable."
    )

    question["explanation"] = build_explanation(
        question
    )

    question["fingerprint"] = fingerprint(
        question
    )

    question["validation_status"] = "verified"
    question["source_type"] = "original"

    return question, "VALID"
