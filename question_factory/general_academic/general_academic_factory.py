import json
import random
import hashlib
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import List, Dict, Any


DOMAINS = [
    "mathematics",
    "computational_sciences",
    "natural_sciences",
    "engineering",
    "business_administration",
    "economics",
    "social_sciences",
    "humanities",
]


@dataclass
class Question:
    id: str
    category: str
    domain: str
    subtopic: str
    difficulty: str
    question_text: str
    options: List[str]
    correct_answer: str
    explanation: str
    question_data: Dict[str, Any]
    fingerprint: str
    validation_status: str = "verified"
    source_type: str = "original"


class GeneralAcademicFactory:

    def __init__(self, seed=20260914):
        self.rng = random.Random(seed)

    def fp(self, text, options):
        raw = (
            text.strip().lower()
            + "|"
            + "|".join(x.strip().lower() for x in options)
        )
        return hashlib.sha256(raw.encode()).hexdigest()

    def make(
        self,
        domain,
        subtopic,
        difficulty,
        text,
        correct,
        distractors,
        explanation,
        data=None,
    ):
        correct = str(correct)
        values = [correct] + [str(x) for x in distractors]

        if len(set(values)) != 4:
            raise ValueError("Options are not unique.")

        self.rng.shuffle(values)

        if correct not in values:
            raise ValueError("Correct answer missing.")

        return Question(
            id="",
            category="general_academic",
            domain=domain,
            subtopic=subtopic,
            difficulty=difficulty,
            question_text=text,
            options=values,
            correct_answer=correct,
            explanation=explanation,
            question_data=data or {},
            fingerprint=self.fp(text, values),
        )

    # =========================================================
    # MATHEMATICS
    # =========================================================

    def mathematics(self, difficulty):

        if difficulty == "easy":
            a = self.rng.randint(12, 95)
            b = self.rng.randint(4, 40)
            mode = self.rng.randint(0, 2)

            if mode == 0:
                ans = a + b
                text = f"What is {a} + {b}?"
                exp = f"Adding {a} and {b} gives {ans}."
            elif mode == 1 and a > b:
                ans = a - b
                text = f"What is {a} − {b}?"
                exp = f"Subtracting {b} from {a} gives {ans}."
            else:
                ans = a * b
                text = f"What is {a} × {b}?"
                exp = f"Multiplying {a} by {b} gives {ans}."

            return self.make(
                "mathematics",
                "arithmetic",
                difficulty,
                text,
                ans,
                [ans + 3, ans - 2, ans + 7],
                exp,
            )

        if difficulty == "medium":
            x = self.rng.randint(2, 20)
            a = self.rng.randint(2, 9)
            b = self.rng.randint(3, 40)
            rhs = a * x + b

            return self.make(
                "mathematics",
                "algebra",
                difficulty,
                f"If {a}x + {b} = {rhs}, what is x?",
                x,
                [x + 1, x - 1, x + 2],
                f"Subtract {b} from both sides and divide by {a}.",
            )

        a = self.rng.randint(3, 15)
        b = self.rng.randint(2, 12)
        c = self.rng.randint(2, 9)
        ans = a * b + c

        return self.make(
            "mathematics",
            "algebra",
            difficulty,
            f"Evaluate {a} × {b} + {c}.",
            ans,
            [a * (b + c), ans + a, ans - c],
            "Multiplication is performed before addition.",
        )

    # =========================================================
    # COMPUTATIONAL SCIENCES
    # =========================================================

    def computing(self, difficulty):

        if difficulty == "easy":
            n = self.rng.randint(2, 15)

            return self.make(
                "computational_sciences",
                "algorithms",
                difficulty,
                f"An algorithm processes {n} items once each. "
                "What is its time complexity in terms of n?",
                "O(n)",
                ["O(log n)", "O(n²)", "O(2ⁿ)"],
                "Processing every item once gives linear time complexity.",
            )

        if difficulty == "medium":
            n = self.rng.randint(5, 80)

            return self.make(
                "computational_sciences",
                "algorithms",
                difficulty,
                f"A loop runs once for each of {n} input elements, "
                "and inside each iteration performs a constant amount of work. "
                "What is the complexity?",
                "O(n)",
                ["O(n²)", "O(log n)", "O(2ⁿ)"],
                "A single pass through n elements is O(n).",
            )

        n = self.rng.randint(3, 20)

        return self.make(
            "computational_sciences",
            "algorithms",
            difficulty,
            f"An algorithm contains two independent nested loops, "
            f"each iterating {n} times. What is the dominant time complexity?",
            "O(n²)",
            ["O(n)", "O(log n)", "O(2ⁿ)"],
            "Two nested loops over n elements produce quadratic growth.",
        )

    # =========================================================
    # NATURAL SCIENCES
    # =========================================================

    def science(self, difficulty):

        if difficulty == "easy":
            mass = self.rng.randint(2, 20)
            acceleration = self.rng.randint(2, 10)
            force = mass * acceleration

            return self.make(
                "natural_sciences",
                "physics",
                difficulty,
                f"A {mass} kg object accelerates at "
                f"{acceleration} m/s². What is the net force?",
                f"{force} N",
                [
                    f"{force + mass} N",
                    f"{force - acceleration} N",
                    f"{mass + acceleration} N",
                ],
                "Newton's second law gives F = ma.",
            )

        if difficulty == "medium":
            voltage = self.rng.randint(10, 80)
            resistance = self.rng.randint(2, 10)
            current = voltage / resistance

            if current.is_integer():
                answer = f"{int(current)} A"
            else:
                answer = f"{current:.1f} A"

            return self.make(
                "natural_sciences",
                "physics",
                difficulty,
                f"A circuit has {voltage} V across a "
                f"{resistance} Ω resistance. What current flows?",
                answer,
                [
                    f"{current + 1:g} A",
                    f"{current + 2:g} A",
                    f"{voltage + resistance:g} A",
                ],
                "Ohm's law gives I = V/R.",
            )

        concentration = self.rng.randint(2, 9)
        volume = self.rng.randint(2, 8)
        amount = concentration * volume

        return self.make(
            "natural_sciences",
            "chemistry",
            difficulty,
            f"A solution has concentration {concentration} mol/L "
            f"and volume {volume} L. How many moles of solute are present?",
            f"{amount} mol",
            [
                f"{amount + concentration} mol",
                f"{amount - volume} mol",
                f"{concentration + volume} mol",
            ],
            "The amount of substance is concentration multiplied by volume.",
        )

    # =========================================================
    # ENGINEERING
    # =========================================================

    def engineering(self, difficulty):

        if difficulty == "easy":
            length = self.rng.randint(2, 20)
            width = self.rng.randint(2, 15)
            area = length * width

            return self.make(
                "engineering",
                "civil_engineering",
                difficulty,
                f"A rectangular component is {length} m long "
                f"and {width} m wide. What is its area?",
                f"{area} m²",
                [
                    f"{area + length} m²",
                    f"{area + width} m²",
                    f"{2 * (length + width)} m²",
                ],
                "The area of a rectangle is length × width.",
            )

        if difficulty == "medium":
            voltage = self.rng.randint(20, 100)
            resistance = self.rng.randint(2, 10)
            power = voltage * voltage / resistance

            return self.make(
                "engineering",
                "electrical_engineering",
                difficulty,
                f"A resistor has {voltage} V across it and resistance "
                f"{resistance} Ω. What power is dissipated?",
                f"{power:g} W",
                [
                    f"{power + voltage:g} W",
                    f"{power - resistance:g} W",
                    f"{voltage / resistance:g} W",
                ],
                "Electrical power can be calculated using P = V²/R.",
            )

        force = self.rng.randint(50, 500)
        area = self.rng.randint(2, 20)
        stress = force / area

        return self.make(
            "engineering",
            "mechanical_engineering",
            difficulty,
            f"A component experiences a force of {force} N "
            f"over an area of {area} m². What is the average stress?",
            f"{stress:g} Pa",
            [
                f"{stress + 10:g} Pa",
                f"{stress * 2:g} Pa",
                f"{force + area:g} Pa",
            ],
            "Stress is force divided by cross-sectional area.",
        )

    # =========================================================
    # BUSINESS
    # =========================================================

    def business(self, difficulty):

        price = self.rng.randint(15, 150)
        quantity = self.rng.randint(3, 30)
        revenue = price * quantity

        if difficulty == "easy":
            return self.make(
                "business_administration",
                "accounting",
                difficulty,
                f"A business sells {quantity} units at "
                f"{price} currency units per unit. "
                "What is its total sales revenue?",
                revenue,
                [
                    revenue + price,
                    revenue - price,
                    price + quantity,
                ],
                "Revenue equals price multiplied by quantity sold.",
            )

        if difficulty == "medium":
            cost = self.rng.randint(100, 800)
            sales = cost + self.rng.randint(50, 500)
            profit = sales - cost

            return self.make(
                "business_administration",
                "accounting",
                difficulty,
                f"A business has revenue of {sales} and total costs "
                f"of {cost}. What is its profit?",
                profit,
                [
                    sales + cost,
                    cost - sales,
                    sales + 2 * cost,
                ],
                "Profit equals revenue minus total costs.",
            )

        fixed = self.rng.randint(100, 900)
        variable = self.rng.randint(5, 40)
        units = self.rng.randint(10, 80)
        total = fixed + variable * units

        return self.make(
            "business_administration",
            "operations",
            difficulty,
            f"A firm has fixed costs of {fixed} and variable costs "
            f"of {variable} per unit. If it produces {units} units, "
            "what is total cost?",
            total,
            [
                total + fixed,
                total - variable,
                fixed + units,
            ],
            "Total cost = fixed cost + variable cost × quantity.",
        )

    # =========================================================
    # ECONOMICS
    # =========================================================

    def economics(self, difficulty):

        if difficulty == "easy":
            price = self.rng.randint(10, 80)
            quantity = self.rng.randint(5, 30)
            revenue = price * quantity

            return self.make(
                "economics",
                "markets",
                difficulty,
                f"If a product sells for {price} currency units "
                f"and {quantity} units are sold, what is total revenue?",
                revenue,
                [
                    revenue + price,
                    revenue - quantity,
                    price + quantity,
                ],
                "Total revenue equals price multiplied by quantity.",
            )

        if difficulty == "medium":
            income = self.rng.randint(1000, 5000)
            spending = self.rng.randint(400, income - 100)
            saving = income - spending

            return self.make(
                "economics",
                "macroeconomics",
                difficulty,
                f"A household earns {income} currency units and spends "
                f"{spending}. How much does it save?",
                saving,
                [
                    income + spending,
                    spending - income,
                    income // 2,
                ],
                "Saving equals income minus expenditure.",
            )

        initial = self.rng.randint(100, 500)
        increase = self.rng.randint(5, 30)
        final = initial * (100 + increase) / 100

        return self.make(
            "economics",
            "markets",
            difficulty,
            f"A price of {initial} currency units increases by "
            f"{increase}%. What is the new price?",
            f"{final:g}",
            [
                f"{initial + increase:g}",
                f"{initial - increase:g}",
                f"{initial * (100 - increase) / 100:g}",
            ],
            "The new price is initial price multiplied by "
            "(1 + percentage increase).",
        )

    # =========================================================
    # SOCIAL SCIENCES
    # =========================================================

    def social(self, difficulty):

        if difficulty == "easy":
            sample = self.rng.randint(20, 200)
            selected = self.rng.randint(5, sample - 5)

            return self.make(
                "social_sciences",
                "research_methods",
                difficulty,
                f"A researcher surveys {selected} people from a population "
                f"of {sample}. What is the sample size?",
                selected,
                [
                    sample,
                    sample - selected,
                    selected + sample,
                ],
                "The sample size is the number of participants selected "
                "for the study.",
            )

        if difficulty == "medium":
            participants = self.rng.randint(40, 200)
            responses = self.rng.randint(20, participants - 1)
            rate = responses / participants * 100

            return self.make(
                "social_sciences",
                "research_methods",
                difficulty,
                f"A study receives {responses} valid responses from "
                f"{participants} participants. Approximately what percentage "
                "responded?",
                f"{rate:.1f}%",
                [
                    f"{rate + 10:.1f}%",
                    f"{max(0, rate - 10):.1f}%",
                    f"{rate / 2:.1f}%",
                ],
                "Response rate = responses ÷ participants × 100.",
            )

        groups = self.rng.randint(3, 8)
        members = self.rng.randint(10, 50)
        total = groups * members

        return self.make(
            "social_sciences",
            "research_methods",
            difficulty,
            f"A study divides participants into {groups} equal groups "
            f"with {members} participants in each. How many participants "
            "are there altogether?",
            total,
            [
                total + members,
                total - groups,
                groups + members,
            ],
            "Total participants equal groups multiplied by participants per group.",
        )

    # =========================================================
    # HUMANITIES
    # =========================================================

    def humanities(self, difficulty):

        years = self.rng.randint(10, 90)
        start = self.rng.randint(1800, 1950)
        end = start + years

        if difficulty == "easy":
            return self.make(
                "humanities",
                "history",
                difficulty,
                f"An historical period begins in {start} and ends "
                f"in {end}. How many years does it span?",
                years,
                [
                    years + 10,
                    years - 5,
                    end + start,
                ],
                f"The span is {end} − {start} = {years} years.",
            )

        if difficulty == "medium":
            books = self.rng.randint(3, 12)
            pages = self.rng.randint(80, 300)
            total = books * pages

            return self.make(
                "humanities",
                "literature",
                difficulty,
                f"A researcher examines {books} books, each containing "
                f"approximately {pages} pages. How many pages are examined "
                "in total?",
                total,
                [
                    total + pages,
                    total - books,
                    books + pages,
                ],
                "Total pages equal number of books multiplied by pages per book.",
            )

        sources = self.rng.randint(4, 15)
        each = self.rng.randint(3, 20)
        total = sources * each

        return self.make(
            "humanities",
            "historical_research",
            difficulty,
            f"A historian classifies {sources} source collections with "
            f"{each} documents in each collection. How many documents "
            "are classified?",
            total,
            [
                total + sources,
                total - each,
                sources + each,
            ],
            "Multiply the number of collections by documents per collection.",
        )

    # =========================================================
    # DISPATCH
    # =========================================================

    def generate(self, domain, difficulty):

        if domain == "mathematics":
            return self.mathematics(difficulty)

        if domain == "computational_sciences":
            return self.computing(difficulty)

        if domain == "natural_sciences":
            return self.science(difficulty)

        if domain == "engineering":
            return self.engineering(difficulty)

        if domain == "business_administration":
            return self.business(difficulty)

        if domain == "economics":
            return self.economics(difficulty)

        if domain == "social_sciences":
            return self.social(difficulty)

        return self.humanities(difficulty)


def build_bank(
    target=5000,
    seed=20260914,
    output="data/general_academic_bank.jsonl",
):

    factory = GeneralAcademicFactory(seed)

    difficulty_pool = (
        ["easy"] * 1700
        + ["medium"] * 1700
        + ["hard"] * 1600
    )

    factory.rng.shuffle(difficulty_pool)

    questions = []
    fingerprints = set()

    attempts = 0
    max_attempts = target * 50

    while len(questions) < target and attempts < max_attempts:

        attempts += 1

        difficulty = difficulty_pool[len(questions)]

        domain = DOMAINS[
            len(questions) % len(DOMAINS)
        ]

        try:
            q = factory.generate(domain, difficulty)

            if q.fingerprint in fingerprints:
                continue

            q.id = f"GA{len(questions) + 1:05d}"

            fingerprints.add(q.fingerprint)
            questions.append(q)

        except (ValueError, ZeroDivisionError):
            continue

    if len(questions) != target:
        raise RuntimeError(
            f"Could generate only {len(questions)} / {target} questions."
        )

    path = Path(output)
    path.parent.mkdir(parents=True, exist_ok=True)

    with path.open("w", encoding="utf-8") as f:
        for q in questions:
            f.write(
                json.dumps(
                    asdict(q),
                    ensure_ascii=False,
                )
                + "\n"
            )

    print("=" * 60)
    print("GENERAL ACADEMIC BANK GENERATED")
    print("=" * 60)
    print("Total:", len(questions))
    print("Attempts:", attempts)

    print("\nDifficulty:")
    for d in ["easy", "medium", "hard"]:
        print(
            d + ":",
            sum(q.difficulty == d for q in questions)
        )

    print("\nDomains:")
    for domain in DOMAINS:
        print(
            domain + ":",
            sum(q.domain == domain for q in questions)
        )

    print("\nUnique fingerprints:", len(fingerprints))
    print("Output:", path)


if __name__ == "__main__":
    build_bank()
