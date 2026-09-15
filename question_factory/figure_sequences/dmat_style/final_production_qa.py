import json
from collections import Counter
from pathlib import Path

BANK = Path("figure_sequence_production_5000.jsonl")

errors = []
warnings = []
fingerprints = set()
structures = set()

difficulty = Counter()
answers = Counter()
figure_counts = Counter()
rule_counts = Counter()

def structural_signature(q):
    frames = q["sequence_figures"]
    return json.dumps(frames, sort_keys=True, separators=(",", ":"))

with BANK.open("r", encoding="utf-8") as f:
    for line_no, line in enumerate(f, 1):
        try:
            q = json.loads(line)

            # Required fields
            required = [
                "fingerprint",
                "difficulty",
                "observed_matrices",
                "future_matrices",
                "options",
                "correct_answer",
                "rules",
                "figure_count",
                "sequence_figures",
            ]

            for field in required:
                if field not in q:
                    errors.append(f"Line {line_no}: missing {field}")

            if errors and errors[-1].startswith(f"Line {line_no}: missing"):
                continue

            # Fingerprint
            fp = q["fingerprint"]
            if fp in fingerprints:
                errors.append(f"Line {line_no}: duplicate fingerprint")
            fingerprints.add(fp)

            # Structure
            sig = structural_signature(q)
            if sig in structures:
                errors.append(f"Line {line_no}: duplicate structure")
            structures.add(sig)

            # Difficulty
            d = q["difficulty"]
            if d not in {"easy", "medium", "hard"}:
                errors.append(f"Line {line_no}: invalid difficulty {d}")
            difficulty[d] += 1

            # Frames
            if len(q["observed_matrices"]) != 4:
                errors.append(f"Line {line_no}: observed frames != 4")

            if len(q["future_matrices"]) != 2:
                errors.append(f"Line {line_no}: future frames != 2")

            if len(q["sequence_figures"]) != 6:
                errors.append(f"Line {line_no}: sequence frames != 6")

            # Options
            opts = q["options"]

            if set(opts.keys()) != {"A", "B", "C", "D"}:
                errors.append(f"Line {line_no}: options are not exactly A-D")

            if len(opts) != 4:
                errors.append(f"Line {line_no}: option count != 4")

            if q["correct_answer"] not in {"A", "B", "C", "D"}:
                errors.append(f"Line {line_no}: invalid correct answer")

            answers[q["correct_answer"]] += 1

            # Duplicate options
            option_sigs = [
                json.dumps(opts[k], sort_keys=True, separators=(",", ":"))
                for k in ["A", "B", "C", "D"]
            ]

            if len(set(option_sigs)) != 4:
                errors.append(f"Line {line_no}: duplicate answer options")

            # Figure count
            fc = q["figure_count"]

            if fc not in {2, 3, 4}:
                errors.append(f"Line {line_no}: invalid figure count {fc}")

            figure_counts[fc] += 1

            # Hard complexity
            if d == "hard" and len(q["rules"]) < 3:
                errors.append(
                    f"Line {line_no}: hard question has <3 rules"
                )

            # Colour-only detection
            seq = q["sequence_figures"]

            def without_colour(frame):
                return [
                    (
                        fig.get("x"),
                        fig.get("y"),
                        fig.get("shape"),
                        fig.get("rotation"),
                    )
                    for fig in frame
                ]

            base = [without_colour(frame) for frame in seq]

            if all(base[i] == base[0] for i in range(1, len(base))):
                errors.append(
                    f"Line {line_no}: colour-only/static structural question"
                )

            # Rule counts
            for rule in q["rules"]:
                if isinstance(rule, dict):
                    rule_counts[rule.get("kind", "unknown")] += 1
                else:
                    rule_counts[str(rule)] += 1

        except Exception as e:
            errors.append(f"Line {line_no}: {type(e).__name__}: {e}")

print("=" * 70)
print("FINAL PRODUCTION QA")
print("=" * 70)

print("\nTOTAL:", sum(difficulty.values()))
print("DIFFICULTY:", difficulty)
print("ANSWERS:", answers)
print("FIGURE COUNTS:", figure_counts)

print("\nUNIQUE FINGERPRINTS:", len(fingerprints))
print("UNIQUE STRUCTURES:", len(structures))

print("\nRULE USAGE:")
for rule, count in rule_counts.most_common():
    print(f"  {rule}: {count}")

print("\nERRORS:", len(errors))
print("WARNINGS:", len(warnings))

if errors:
    print("\nFIRST ERRORS:")
    for e in errors[:20]:
        print(" -", e)

print("\n" + "=" * 70)

expected_diff = {"easy": 1700, "medium": 1700, "hard": 1600}
expected_ans = {"A": 1250, "B": 1250, "C": 1250, "D": 1250}

passed = (
    sum(difficulty.values()) == 5000
    and difficulty == expected_diff
    and answers == expected_ans
    and len(fingerprints) == 5000
    and len(structures) == 5000
    and not errors
)

print("STATUS:", "PASS" if passed else "FAIL")
print("=" * 70)
