from __future__ import annotations

import json
import math
import random
import re
import hashlib
from pathlib import Path
from collections import Counter, defaultdict
from dataclasses import dataclass, asdict


# ============================================================
# GENERAL ACADEMIC QUESTION FACTORY
# ============================================================

BASE = Path(__file__).resolve().parent
DATA = BASE / "data"
DATA.mkdir(parents=True, exist_ok=True)

BANK = DATA / "general_academic_bank.jsonl"
REPORT = DATA / "general_academic_qa_report.json"


# ============================================================
# DATA MODEL
# ============================================================

@dataclass
class Question:
    id: str
    domain: str
    topic: str
    subtopic: str
    difficulty: str
    question_text: str
    options: list[str]
    correct_answer: str
    explanation: str
    topic_note: dict
    question_data: dict
    fingerprint: str
    source_type: str = "original"
    validation_status: str = "verified"


# ============================================================
# UTILITIES
# ============================================================

def fmt(x):
    if isinstance(x, float):
        if x.is_integer():
            return str(int(x))
        return f"{x:.4f}".rstrip("0").rstrip(".")
    return str(x)


def money(x):
    return f"${x:,.2f}"


def fingerprint(text, options, answer):
    raw = json.dumps(
        {
            "q": re.sub(r"\s+", " ", text.strip().lower()),
            "o": [str(x).strip().lower() for x in options],
            "a": answer.strip().lower(),
        },
        sort_keys=True,
    )
    return hashlib.sha256(raw.encode()).hexdigest()


def normalized_template(text):
    t = text.lower()
    t = re.sub(r"\b\d+(?:\.\d+)?\b", "<NUM>", t)
    t = re.sub(r"\b[a-z]\b", "<VAR>", t)
    t = re.sub(r"[^a-z<>]+", " ", t)
    return " ".join(t.split())


def shuffle_options(correct, distractors, rng):
    values = [str(correct)] + [str(x) for x in distractors]

    # remove accidental duplicates
    unique = []
    seen = set()

    for x in values:
        key = x.strip().lower()
        if key not in seen:
            seen.add(key)
            unique.append(x)

    if len(unique) != 4:
        return None

    rng.shuffle(unique)
    return unique


def make_question(
    *,
    domain,
    topic,
    subtopic,
    difficulty,
    question_text,
    correct,
    distractors,
    explanation,
    topic_note,
    question_data=None,
    rng,
):
    options = shuffle_options(correct, distractors, rng)

    if options is None:
        return None

    correct_answer = str(correct)

    return {
        "domain": domain,
        "topic": topic,
        "subtopic": subtopic,
        "difficulty": difficulty,
        "question_text": question_text,
        "options": options,
        "correct_answer": correct_answer,
        "explanation": explanation,
        "topic_note": topic_note,
        "question_data": question_data or {},
    }


# ============================================================
# TOPIC NOTES
# ============================================================

NOTES = {

    # ---------------- MATHEMATICS ----------------

    "Percentage": {
        "summary": "A percentage expresses a quantity as a fraction of 100.",
        "key_points": [
            "Percentage = part / whole × 100",
            "Percentage increase compares the change with the original value.",
            "Percentage decrease also uses the original value as the reference."
        ],
        "formula": "Percentage = (Part / Whole) × 100"
    },

    "Ratio and Proportion": {
        "summary": "A ratio compares quantities, while a proportion states that two ratios are equal.",
        "key_points": [
            "Equivalent ratios are obtained by multiplying or dividing both terms by the same non-zero value.",
            "Cross multiplication can be used to solve proportions."
        ],
        "formula": "a/b = c/d  ⇒  ad = bc"
    },

    "Probability": {
        "summary": "Probability measures how likely an event is to occur.",
        "key_points": [
            "For equally likely outcomes, P(E) = favourable outcomes / total outcomes.",
            "Probability lies between 0 and 1."
        ],
        "formula": "P(E) = favourable outcomes / total outcomes"
    },

    "Algebra": {
        "summary": "Algebra uses variables and equations to represent unknown quantities and relationships.",
        "key_points": [
            "Apply the same valid operation to both sides of an equation.",
            "Simplify expressions before solving when useful."
        ],
        "formula": "ax + b = c  ⇒  x = (c-b)/a"
    },

    "Statistics": {
        "summary": "Statistics involves collecting, summarizing, interpreting, and analyzing data.",
        "key_points": [
            "Mean is the arithmetic average.",
            "Median is the middle value after sorting.",
            "Mode is the most frequent value."
        ],
        "formula": "Mean = Sum of observations / Number of observations"
    },

    "Geometry": {
        "summary": "Geometry studies shapes, dimensions, angles, lengths, areas, and volumes.",
        "key_points": [
            "Triangle angles sum to 180°.",
            "Rectangle area equals length × width.",
            "Circle area equals πr²."
        ],
        "formula": "A_circle = πr²"
    },

    # ---------------- COMPUTATIONAL SCIENCES ----------------

    "Algorithms": {
        "summary": "An algorithm is a finite sequence of precise steps for solving a problem.",
        "key_points": [
            "Good algorithms are precise and finite.",
            "Time complexity describes how running time grows with input size.",
            "Binary search requires sorted data."
        ],
        "formula": "Binary search: O(log n)"
    },

    "Data Structures": {
        "summary": "Data structures organize data so that operations can be performed efficiently.",
        "key_points": [
            "Stacks follow LIFO.",
            "Queues follow FIFO.",
            "Arrays provide indexed access."
        ],
        "formula": ""
    },

    "Databases": {
        "summary": "A database organizes and manages structured information for efficient storage and retrieval.",
        "key_points": [
            "Primary keys identify records.",
            "SQL is widely used for relational databases.",
            "Normalization helps reduce unnecessary redundancy."
        ],
        "formula": ""
    },

    "Computer Networks": {
        "summary": "Computer networking enables devices to exchange data through communication protocols.",
        "key_points": [
            "IP addresses identify network interfaces.",
            "TCP provides reliable, ordered delivery.",
            "DNS maps domain names to network addresses."
        ],
        "formula": ""
    },

    "Operating Systems": {
        "summary": "An operating system manages hardware resources and provides services to applications.",
        "key_points": [
            "Processes are programs in execution.",
            "Memory management controls allocation of main memory.",
            "Scheduling determines which process gets CPU time."
        ],
        "formula": ""
    },

    "Artificial Intelligence": {
        "summary": "Artificial intelligence concerns systems that perform tasks associated with intelligent behavior.",
        "key_points": [
            "Machine learning is a major approach within AI.",
            "Classification predicts discrete categories.",
            "Training data is used to learn model parameters."
        ],
        "formula": ""
    },

    # ---------------- NATURAL SCIENCES ----------------

    "Physics": {
        "summary": "Physics studies matter, energy, motion, forces, fields, and their interactions.",
        "key_points": [
            "Force relates mass and acceleration.",
            "Speed measures distance per unit time.",
            "Energy can change form while total energy is conserved in closed systems."
        ],
        "formula": "F = ma"
    },

    "Chemistry": {
        "summary": "Chemistry studies matter, its composition, properties, and transformations.",
        "key_points": [
            "Atoms contain protons, neutrons, and electrons.",
            "Chemical reactions rearrange atoms.",
            "pH describes acidity or basicity."
        ],
        "formula": "pH = -log10[H+]"
    },

    "Biology": {
        "summary": "Biology studies living organisms and their structures, processes, and interactions.",
        "key_points": [
            "Cells are fundamental units of life.",
            "DNA stores hereditary information.",
            "Photosynthesis converts light energy into chemical energy."
        ],
        "formula": ""
    },

    "Earth Science": {
        "summary": "Earth science examines Earth's physical structure, processes, atmosphere, and natural systems.",
        "key_points": [
            "The water cycle moves water through Earth's systems.",
            "Weather describes short-term atmospheric conditions.",
            "Climate describes long-term patterns."
        ],
        "formula": ""
    },

    "Astronomy": {
        "summary": "Astronomy studies celestial objects and phenomena beyond Earth's atmosphere.",
        "key_points": [
            "Planets orbit stars.",
            "Stars generate energy through nuclear processes.",
            "Light from distant objects provides information about the universe."
        ],
        "formula": ""
    },

    "Ecology": {
        "summary": "Ecology studies relationships between organisms and their environments.",
        "key_points": [
            "Energy flows through ecosystems.",
            "Food webs describe feeding relationships.",
            "Producers generally convert external energy into chemical energy."
        ],
        "formula": ""
    },

    # ---------------- ENGINEERING ----------------

    "Electrical Engineering": {
        "summary": "Electrical engineering studies electrical circuits, systems, signals, and energy.",
        "key_points": [
            "Ohm's law relates voltage, current, and resistance.",
            "Power can be calculated as voltage × current.",
            "Series and parallel circuits behave differently."
        ],
        "formula": "V = IR"
    },

    "Mechanical Engineering": {
        "summary": "Mechanical engineering applies mechanics, energy, materials, and design to physical systems.",
        "key_points": [
            "Force can produce acceleration.",
            "Mechanical work depends on force and displacement.",
            "Efficiency compares useful output with input."
        ],
        "formula": "W = Fd"
    },

    "Civil Engineering": {
        "summary": "Civil engineering deals with infrastructure, structures, transportation, water, and the built environment.",
        "key_points": [
            "Structural design considers loads and material strength.",
            "Area and volume calculations are important in construction.",
            "Drainage and water management are important infrastructure concerns."
        ],
        "formula": ""
    },

    "Engineering Materials": {
        "summary": "Engineering materials are selected according to mechanical, thermal, electrical, and chemical properties.",
        "key_points": [
            "Strength measures resistance to failure.",
            "Ductility describes the ability to deform plastically before fracture.",
            "Hardness measures resistance to indentation or scratching."
        ],
        "formula": ""
    },

    "Control Systems": {
        "summary": "Control systems regulate a process by comparing desired and actual behavior.",
        "key_points": [
            "Feedback compares output with a reference.",
            "Closed-loop systems use feedback.",
            "Controllers can reduce error between desired and actual output."
        ],
        "formula": ""
    },

    "Engineering Economics": {
        "summary": "Engineering economics evaluates costs, benefits, investments, and financial decisions related to engineering projects.",
        "key_points": [
            "Present and future values account for the time value of money.",
            "Costs and benefits can be compared using economic measures.",
            "Interest affects the value of money over time."
        ],
        "formula": "FV = PV(1+r)^n"
    },

    # ---------------- BUSINESS ----------------

    "Accounting": {
        "summary": "Accounting records and communicates financial information about organizations.",
        "key_points": [
            "Assets are resources controlled by an entity.",
            "Liabilities are obligations.",
            "Equity represents the residual interest."
        ],
        "formula": "Assets = Liabilities + Equity"
    },

    "Marketing": {
        "summary": "Marketing involves understanding customers and creating, communicating, and delivering value.",
        "key_points": [
            "Segmentation divides markets into groups.",
            "Targeting selects groups to serve.",
            "Positioning establishes how a product is perceived."
        ],
        "formula": ""
    },

    "Management": {
        "summary": "Management involves planning, organizing, leading, and controlling resources to achieve objectives.",
        "key_points": [
            "Planning defines objectives and actions.",
            "Organizing allocates resources and responsibilities.",
            "Controlling compares performance with objectives."
        ],
        "formula": ""
    },

    "Finance": {
        "summary": "Finance concerns money, investment, risk, and financial decision-making.",
        "key_points": [
            "Interest affects the value of money over time.",
            "Diversification can reduce concentration risk.",
            "Return represents financial gain relative to an investment."
        ],
        "formula": "FV = PV(1+r)^n"
    },

    "Entrepreneurship": {
        "summary": "Entrepreneurship involves identifying opportunities and organizing resources to create value.",
        "key_points": [
            "Entrepreneurs evaluate opportunities and risks.",
            "A business model explains how value is created and captured.",
            "Customer needs are central to product development."
        ],
        "formula": ""
    },

    "Operations": {
        "summary": "Operations management focuses on producing goods or delivering services efficiently.",
        "key_points": [
            "Capacity describes the maximum productive capability.",
            "Inventory management balances availability and holding costs.",
            "Process efficiency aims to reduce waste."
        ],
        "formula": ""
    },

    # ---------------- ECONOMICS ----------------

    "Microeconomics": {
        "summary": "Microeconomics studies decisions of consumers, firms, and individual markets.",
        "key_points": [
            "Demand describes quantities consumers are willing and able to buy.",
            "Supply describes quantities producers are willing and able to sell.",
            "Prices coordinate market activity."
        ],
        "formula": ""
    },

    "Macroeconomics": {
        "summary": "Macroeconomics studies economy-wide measures such as output, inflation, and unemployment.",
        "key_points": [
            "GDP measures the value of final goods and services produced.",
            "Inflation is a sustained increase in the general price level.",
            "Unemployment measures people without work who are seeking work."
        ],
        "formula": ""
    },

    "Elasticity": {
        "summary": "Elasticity measures how responsive one economic variable is to another.",
        "key_points": [
            "Price elasticity of demand compares percentage changes in quantity and price.",
            "Elasticity above one in absolute value indicates relatively elastic demand."
        ],
        "formula": "Elasticity = % change in quantity / % change in price"
    },

    "Market Structures": {
        "summary": "Market structures describe how firms compete and how markets are organized.",
        "key_points": [
            "Perfect competition has many firms selling similar products.",
            "A monopoly has a single dominant seller.",
            "Oligopoly contains a small number of significant firms."
        ],
        "formula": ""
    },

    "Public Economics": {
        "summary": "Public economics examines government taxation, spending, and their effects on society.",
        "key_points": [
            "Taxes provide government revenue.",
            "Public goods have characteristics such as non-rivalry and non-excludability.",
            "Government intervention can address certain market failures."
        ],
        "formula": ""
    },

    "International Economics": {
        "summary": "International economics studies trade, exchange rates, and economic relationships between countries.",
        "key_points": [
            "Comparative advantage explains gains from specialization and trade.",
            "Exchange rates determine the relative value of currencies.",
            "Trade allows countries to specialize."
        ],
        "formula": ""
    },

    # ---------------- SOCIAL SCIENCES ----------------

    "Psychology": {
        "summary": "Psychology studies behavior and mental processes.",
        "key_points": [
            "Learning involves changes associated with experience.",
            "Memory involves encoding, storage, and retrieval.",
            "Motivation influences goal-directed behavior."
        ],
        "formula": ""
    },

    "Sociology": {
        "summary": "Sociology studies social relationships, institutions, groups, and patterns of social behavior.",
        "key_points": [
            "Social institutions organize important areas of social life.",
            "Norms are expectations about behavior.",
            "Groups influence individual behavior."
        ],
        "formula": ""
    },

    "Political Science": {
        "summary": "Political science examines governments, institutions, political behavior, and power.",
        "key_points": [
            "Institutions structure political decision-making.",
            "Elections are mechanisms for selecting representatives in many systems.",
            "Public policy refers to decisions and actions taken by governments."
        ],
        "formula": ""
    },

    "Geography": {
        "summary": "Geography studies places, spatial relationships, environments, and human activity.",
        "key_points": [
            "Maps represent spatial information.",
            "Population distribution describes where people live.",
            "Physical geography studies natural features and processes."
        ],
        "formula": ""
    },

    "Education": {
        "summary": "Education concerns learning, teaching, assessment, and development.",
        "key_points": [
            "Formative assessment provides feedback during learning.",
            "Summative assessment evaluates learning at the end of a period.",
            "Learning objectives describe intended outcomes."
        ],
        "formula": ""
    },

    "Communication": {
        "summary": "Communication involves transmitting and interpreting information between participants.",
        "key_points": [
            "Feedback helps determine whether a message was understood.",
            "Noise can interfere with communication.",
            "Clear messages reduce ambiguity."
        ],
        "formula": ""
    },

    # ---------------- HUMANITIES ----------------

    "History": {
        "summary": "History studies past events, societies, institutions, and changes through evidence.",
        "key_points": [
            "Primary sources originate from the period being studied.",
            "Secondary sources interpret or analyze historical evidence.",
            "Chronology organizes events by time."
        ],
        "formula": ""
    },

    "Philosophy": {
        "summary": "Philosophy examines fundamental questions about knowledge, reality, ethics, reasoning, and existence.",
        "key_points": [
            "Logic studies valid reasoning.",
            "Ethics examines questions concerning right and wrong.",
            "Epistemology concerns knowledge."
        ],
        "formula": ""
    },

    "Language": {
        "summary": "Language is a structured system used for communication and expression.",
        "key_points": [
            "Syntax concerns sentence structure.",
            "Semantics concerns meaning.",
            "Context can influence interpretation."
        ],
        "formula": ""
    },

    "Literature": {
        "summary": "Literature uses written or spoken language to explore ideas, experiences, and artistic expression.",
        "key_points": [
            "Theme is a central idea.",
            "Setting concerns time and place.",
            "Narrative perspective concerns who tells the story."
        ],
        "formula": ""
    },

    "Art": {
        "summary": "Art involves creative expression through visual, auditory, literary, or performance forms.",
        "key_points": [
            "Composition concerns arrangement of elements.",
            "Contrast can distinguish visual elements.",
            "Balance concerns visual distribution."
        ],
        "formula": ""
    },

    "Ethics": {
        "summary": "Ethics examines principles and reasoning concerning moral conduct.",
        "key_points": [
            "Ethical reasoning evaluates actions and consequences.",
            "Different ethical theories use different principles.",
            "A conflict of values can require careful consideration of competing principles."
        ],
        "formula": ""
    },
}


# ============================================================
# DOMAIN / TOPIC MAP
# ============================================================

TOPICS = {

    "mathematics": [
        "Percentage", "Ratio and Proportion", "Probability",
        "Algebra", "Statistics", "Geometry"
    ],

    "computational_sciences": [
        "Algorithms", "Data Structures", "Databases",
        "Computer Networks", "Operating Systems", "Artificial Intelligence"
    ],

    "natural_sciences": [
        "Physics", "Chemistry", "Biology",
        "Earth Science", "Astronomy", "Ecology"
    ],

    "engineering": [
        "Electrical Engineering", "Mechanical Engineering",
        "Civil Engineering", "Engineering Materials",
        "Control Systems", "Engineering Economics"
    ],

    "business_administration": [
        "Accounting", "Marketing", "Management",
        "Finance", "Entrepreneurship", "Operations"
    ],

    "economics": [
        "Microeconomics", "Macroeconomics", "Elasticity",
        "Market Structures", "Public Economics", "International Economics"
    ],

    "social_sciences": [
        "Psychology", "Sociology", "Political Science",
        "Geography", "Education", "Communication"
    ],

    "humanities": [
        "History", "Philosophy", "Language",
        "Literature", "Art", "Ethics"
    ],
}


# ============================================================
# QUESTION GENERATORS
# ============================================================

def numeric_distractors(correct, rng, minimum=0, maximum=100):
    correct = float(correct)
    pool = set()

    offsets = [
        -1, 1, -2, 2, -3, 3,
        -5, 5, -10, 10,
        -correct * 0.1,
        correct * 0.1,
    ]

    for d in offsets:
        x = correct + d
        if x >= minimum and x <= maximum and abs(x - correct) > 1e-9:
            pool.add(round(x, 4))

    while len(pool) < 3:
        x = correct + rng.randint(-20, 20)
        if minimum <= x <= maximum and x != correct:
            pool.add(x)

    values = list(pool)
    rng.shuffle(values)
    return [fmt(x) for x in values[:3]]


def generate_percentage(difficulty, rng):
    frames = [
        "A training program has {base} participants. {p}% complete the first module. How many participants is that?",
        "A survey records {base} responses, and {p}% support option A. What is the number supporting option A?",
        "A company processes {base} applications. If {p}% are approved, how many applications are approved?",
        "Out of {base} observations, {p}% belong to category X. How many observations belong to X?",
        "A library has {base} registered users. {p}% borrow at least one book this month. How many users is that?",
        "A production batch contains {base} units. Quality control finds {p}% defective. How many units are defective?",
        "A class contains {base} students, of whom {p}% submitted the assignment. How many submitted it?",
        "A dataset contains {base} records. {p}% satisfy a condition. How many records satisfy it?",
    ]

    base = rng.choice(
        [80, 100, 120, 150, 160, 200, 240, 250, 300, 400, 500]
    )

    p = rng.choice(
        [5, 10, 12, 15, 20, 25, 30, 35, 40, 45, 50, 60, 75]
    )

    correct = base * p / 100
    text = rng.choice(frames).format(base=base, p=p)

    distractors = numeric_distractors(correct, rng, 0, base)

    return make_question(
        domain="mathematics",
        topic="Percentage",
        subtopic="Percentage of a Quantity",
        difficulty=difficulty,
        question_text=text,
        correct=fmt(correct),
        distractors=distractors,
        explanation=(
            f"Convert {p}% to a decimal: {p}/100. "
            f"Then multiply by {base}: ({p}/100) × {base} = {fmt(correct)}."
        ),
        topic_note=NOTES["Percentage"],
        question_data={"base": base, "percentage": p},
        rng=rng,
    )


def generate_ratio(difficulty, rng):
    frames = [
        "The ratio of red to blue items is {a}:{b}. If there are {total} items in total, how many are red?",
        "A project divides its budget between research and testing in the ratio {a}:{b}. If the total budget is {total} units, how many units go to research?",
        "Two quantities are in the ratio {a}:{b}. Their sum is {total}. What is the first quantity?",
        "A mixture uses ingredient A and B in the ratio {a}:{b}. If the mixture contains {total} units, how many units are ingredient A?",
        "A team has junior and senior members in the ratio {a}:{b}. If there are {total} members, how many are junior?",
        "A map uses two categories in a {a}:{b} ratio. If the combined count is {total}, what is the count of the first category?",
    ]

    while True:
        a = rng.randint(2, 8)
        b = rng.randint(2, 9)
        k = rng.randint(3, 15)
        total = (a + b) * k
        correct = a * k

        if correct not in (a, b):
            break

    text = rng.choice(frames).format(a=a, b=b, total=total)

    return make_question(
        domain="mathematics",
        topic="Ratio and Proportion",
        subtopic="Part-to-Whole Ratio",
        difficulty=difficulty,
        question_text=text,
        correct=fmt(correct),
        distractors=numeric_distractors(correct, rng, 1, total),
        explanation=(
            f"The total number of ratio parts is {a}+{b}={a+b}. "
            f"Each part represents {total}/{a+b}={k}. "
            f"The first quantity therefore equals {a}×{k}={correct}."
        ),
        topic_note=NOTES["Ratio and Proportion"],
        question_data={"ratio": [a, b], "total": total},
        rng=rng,
    )


def generate_probability(difficulty, rng):
    frames = [
        "A box contains {red} red balls and {blue} blue balls. One ball is selected at random. What is the probability of selecting a red ball?",
        "A card is selected from a set containing {good} favorable cards and {bad} unfavorable cards. What is the probability of a favorable selection?",
        "A system has {success} successful states and {failure} unsuccessful states, all equally likely. What is the probability of success?",
        "A survey randomly selects one record from {good} valid and {bad} invalid records. What is the probability that the record is valid?",
        "A bag contains {good} marked objects and {bad} unmarked objects. One object is selected randomly. What is the probability of a marked object?",
    ]

    good = rng.randint(2, 12)
    bad = rng.randint(2, 12)
    total = good + bad

    fraction = f"{good}/{total}"

    text = rng.choice(frames).format(
        red=good,
        blue=bad,
        good=good,
        bad=bad,
        success=good,
        failure=bad,
    )

    distractors = {
        f"{bad}/{total}",
        f"{good}/{max(1, total-1)}",
        f"{total}/{good}",
    }

    distractors = list(distractors)
    while len(distractors) < 3:
        distractors.append(f"{rng.randint(1,total)}/{total}")

    return make_question(
        domain="mathematics",
        topic="Probability",
        subtopic="Simple Probability",
        difficulty=difficulty,
        question_text=text,
        correct=fraction,
        distractors=distractors[:3],
        explanation=(
            f"There are {total} equally likely outcomes in total, "
            f"with {good} favorable outcomes. Therefore probability = "
            f"{good}/{total}."
        ),
        topic_note=NOTES["Probability"],
        question_data={"favorable": good, "total": total},
        rng=rng,
    )


def generate_algebra(difficulty, rng):
    frames = [
        "Solve the equation {a}x + {b} = {c}. What is x?",
        "A variable x satisfies {a}x + {b} = {c}. Determine x.",
        "After applying a linear relationship, the equation is {a}x + {b} = {c}. Which value satisfies it?",
        "Find the unknown in the equation {a}x + {b} = {c}.",
        "A model contains the constraint {a}x + {b} = {c}. What value must x take?",
        "If {a} times a number plus {b} equals {c}, what is the number?",
        "Which value of x makes {a}x + {b} equal to {c}?",
    ]

    a = rng.randint(2, 12)
    x = rng.randint(1, 20)
    b = rng.randint(-15, 15)
    c = a * x + b

    text = rng.choice(frames).format(a=a, b=b, c=c)

    return make_question(
        domain="mathematics",
        topic="Algebra",
        subtopic="Linear Equations",
        difficulty=difficulty,
        question_text=text,
        correct=fmt(x),
        distractors=numeric_distractors(x, rng, -30, 50),
        explanation=(
            f"Start with {a}x + ({b}) = {c}. "
            f"Subtract {b} from both sides and divide by {a}. "
            f"This gives x = {x}."
        ),
        topic_note=NOTES["Algebra"],
        question_data={"a": a, "b": b, "c": c},
        rng=rng,
    )


def generate_statistics(difficulty, rng):
    frames = [
        "A dataset contains the values {values}. What is the arithmetic mean?",
        "The observations recorded are {values}. Calculate their mean.",
        "Consider the following measurements: {values}. What is their average?",
        "A researcher obtains these values: {values}. What is the mean?",
        "A sample is represented by {values}. Determine its arithmetic average.",
        "The following scores were observed: {values}. What is the mean score?",
    ]

    n = rng.choice([4, 5, 6, 7])
    values = [rng.randint(5, 40) for _ in range(n)]
    total = sum(values)
    mean = total / n

    text = rng.choice(frames).format(
        values=", ".join(map(str, values))
    )

    return make_question(
        domain="mathematics",
        topic="Statistics",
        subtopic="Arithmetic Mean",
        difficulty=difficulty,
        question_text=text,
        correct=fmt(mean),
        distractors=numeric_distractors(mean, rng, 0, 50),
        explanation=(
            f"Add all observations: {total}. "
            f"There are {n} observations. "
            f"Mean = {total}/{n} = {fmt(mean)}."
        ),
        topic_note=NOTES["Statistics"],
        question_data={"values": values},
        rng=rng,
    )


def generate_geometry(difficulty, rng):
    frames = [
        "A rectangle has length {l} units and width {w} units. What is its area?",
        "A rectangular panel measures {l} by {w} units. Find its area.",
        "A field is rectangular with dimensions {l} and {w}. What is the area?",
        "A data visualization uses a rectangular region of {l} units by {w} units. What is its area?",
        "A room has dimensions {l} m by {w} m. What is its floor area?",
        "A rectangular component has sides {l} and {w}. Determine its area.",
    ]

    l = rng.randint(5, 30)
    w = rng.randint(4, 20)
    correct = l * w

    text = rng.choice(frames).format(l=l, w=w)

    return make_question(
        domain="mathematics",
        topic="Geometry",
        subtopic="Rectangle Area",
        difficulty=difficulty,
        question_text=text,
        correct=fmt(correct),
        distractors=[
            fmt(2 * (l + w)),
            fmt(l + w),
            fmt(l * w + rng.choice([-l, w, 5])),
        ],
        explanation=f"Rectangle area = length × width = {l} × {w} = {correct} square units.",
        topic_note=NOTES["Geometry"],
        question_data={"length": l, "width": w},
        rng=rng,
    )


# ============================================================
# COMPUTATIONAL SCIENCES
# ============================================================

def generate_algorithms(difficulty, rng):
    cases = [
        (
            "Which time complexity best describes binary search on a sorted array of n elements?",
            "O(log n)",
            ["O(n)", "O(n log n)", "O(n²)"],
            "Binary search repeatedly halves the remaining search interval, giving logarithmic time.",
        ),
        (
            "A loop examines every element of an array exactly once. What is its usual time complexity?",
            "O(n)",
            ["O(1)", "O(log n)", "O(n²)"],
            "One pass through n elements performs work proportional to n.",
        ),
        (
            "Two nested loops each run n times. What is the usual time complexity?",
            "O(n²)",
            ["O(n)", "O(log n)", "O(2n)"],
            "The inner loop executes n times for each of n outer-loop iterations, giving n² operations.",
        ),
        (
            "An algorithm repeatedly divides the problem size by two and performs constant work at each level. What is its complexity?",
            "O(log n)",
            ["O(n)", "O(n²)", "O(1)"],
            "Halving the problem repeatedly creates logarithmically many levels.",
        ),
        (
            "Which requirement is essential for standard binary search?",
            "The data must be ordered",
            ["Every element must be unique", "The array must contain exactly 100 elements", "The data must be stored in a linked list"],
            "Binary search relies on ordering to determine which half can be discarded.",
        ),
    ]

    q, a, d, e = rng.choice(cases)

    # Add varied framing without changing the concept.
    prefixes = [
        "",
        "From an algorithm-analysis perspective, ",
        "For a computer science student, ",
        "When evaluating this procedure, ",
        "In a basic complexity analysis, ",
        "Suppose you are reviewing this algorithm: ",
    ]

    q = rng.choice(prefixes) + q[0].lower() + q[1:] if q else q

    return make_question(
        domain="computational_sciences",
        topic="Algorithms",
        subtopic="Algorithm Analysis",
        difficulty=difficulty,
        question_text=q,
        correct=a,
        distractors=d,
        explanation=e,
        topic_note=NOTES["Algorithms"],
        rng=rng,
    )


def generate_data_structures(difficulty, rng):
    cases = [
        (
            "Which data structure follows the LIFO principle?",
            "Stack",
            ["Queue", "Heap", "Graph"],
            "A stack follows Last-In, First-Out: the most recently inserted item is removed first."
        ),
        (
            "Which data structure follows the FIFO principle?",
            "Queue",
            ["Stack", "Tree", "Hash table"],
            "A queue follows First-In, First-Out: the earliest inserted item is removed first."
        ),
        (
            "Which structure is generally associated with key-value lookup?",
            "Hash table",
            ["Stack", "Queue", "Binary tree only"],
            "Hash tables associate keys with values and can provide efficient average-case lookup."
        ),
        (
            "Which structure is naturally suited to representing hierarchical relationships?",
            "Tree",
            ["Stack", "Queue", "Array"],
            "Trees represent hierarchical relationships using parent-child relationships."
        ),
        (
            "Which structure is commonly used to represent relationships between connected entities?",
            "Graph",
            ["Stack", "Queue", "Scalar variable"],
            "Graphs consist of vertices and edges and can represent arbitrary relationships."
        ),
    ]

    q, a, d, e = rng.choice(cases)

    variants = [
        q,
        "In a basic data-structures question, " + q[0].lower() + q[1:],
        "When choosing a structure for this purpose, " + q[0].lower() + q[1:],
        "Which option correctly answers the following data-structure question: " + q,
        "Consider the standard definitions of data structures. " + q,
    ]

    return make_question(
        domain="computational_sciences",
        topic="Data Structures",
        subtopic="Fundamental Data Structures",
        difficulty=difficulty,
        question_text=rng.choice(variants),
        correct=a,
        distractors=d,
        explanation=e,
        topic_note=NOTES["Data Structures"],
        rng=rng,
    )


def generate_databases(difficulty, rng):
    cases = [
        (
            "Which database concept uniquely identifies a row in a relational table?",
            "Primary key",
            ["Foreign key", "View", "Index page"],
            "A primary key uniquely identifies each record in a relational table."
        ),
        (
            "Which language is most directly associated with querying relational databases?",
            "SQL",
            ["HTML", "CSS", "SMTP"],
            "SQL is the standard language family used for querying and manipulating relational databases."
        ),
        (
            "What is a major purpose of database normalization?",
            "Reduce unnecessary data redundancy",
            ["Increase duplicate records", "Remove all indexes", "Convert every table into a single column"],
            "Normalization organizes relations to reduce unnecessary redundancy and update anomalies."
        ),
        (
            "What does a foreign key generally represent?",
            "A reference to a key in another table",
            ["A password", "A compressed image", "A CPU register"],
            "A foreign key creates a relationship by referencing a key, typically a primary key, in another table."
        ),
        (
            "What is the purpose of an index in a database?",
            "Speed up certain data retrieval operations",
            ["Guarantee every query is constant time", "Replace all tables", "Encrypt every record"],
            "Indexes provide auxiliary structures that can accelerate suitable queries."
        ),
    ]

    q, a, d, e = rng.choice(cases)

    return make_question(
        domain="computational_sciences",
        topic="Databases",
        subtopic="Database Fundamentals",
        difficulty=difficulty,
        question_text=rng.choice([
            q,
            "In relational database systems, " + q[0].lower() + q[1:],
            "When reviewing database fundamentals, " + q[0].lower() + q[1:],
            "Which statement best answers this database question? " + q,
            "Consider a standard relational database. " + q,
            "A student is revising database concepts. " + q,
        ]),
        correct=a,
        distractors=d,
        explanation=e,
        topic_note=NOTES["Databases"],
        rng=rng,
    )


def generate_networks(difficulty, rng):
    cases = [
        (
            "Which protocol is designed to provide reliable, ordered delivery of data?",
            "TCP",
            ["IP", "DNS", "ARP"],
            "TCP provides connection-oriented, reliable and ordered delivery."
        ),
        (
            "What is the main purpose of DNS?",
            "Translate domain names into network addresses",
            ["Encrypt every packet", "Increase CPU speed", "Store files locally"],
            "DNS resolves human-readable domain names to IP addresses and related records."
        ),
        (
            "What does an IP address primarily identify?",
            "A network interface or host address",
            ["A programming language", "A database table", "A CPU instruction"],
            "IP addressing provides identifiers used for routing traffic to network interfaces."
        ),
        (
            "Which device commonly forwards packets between different networks?",
            "Router",
            ["Keyboard", "Monitor", "Compiler"],
            "Routers forward packets between networks based on network-layer addressing."
        ),
        (
            "Which protocol is commonly used for secure web communication?",
            "HTTPS",
            ["FTP", "HTTP without encryption", "SMTP"],
            "HTTPS uses HTTP over a secure transport mechanism, typically TLS."
        ),
    ]

    q, a, d, e = rng.choice(cases)

    return make_question(
        domain="computational_sciences",
        topic="Computer Networks",
        subtopic="Networking Fundamentals",
        difficulty=difficulty,
        question_text=rng.choice([
            q,
            "In a basic networking scenario, " + q[0].lower() + q[1:],
            "When analyzing network communication, " + q[0].lower() + q[1:],
            "Which option best answers this networking question? " + q,
            "A network administrator is reviewing fundamentals. " + q,
        ]),
        correct=a,
        distractors=d,
        explanation=e,
        topic_note=NOTES["Computer Networks"],
        rng=rng,
    )


def generate_os(difficulty, rng):
    cases = [
        (
            "What is a process?",
            "A program in execution",
            ["A stored file only", "A network cable", "A database schema"],
            "A process is an executing instance of a program."
        ),
        (
            "What is the primary purpose of CPU scheduling?",
            "Decide which ready process receives CPU time",
            ["Format every disk", "Translate every website", "Replace the operating system"],
            "CPU scheduling determines which eligible process should run."
        ),
        (
            "What does virtual memory provide?",
            "An abstraction that allows programs to use an address space beyond physical RAM",
            ["Unlimited physical RAM", "A faster CPU", "A replacement for storage"],
            "Virtual memory provides an address-space abstraction using mechanisms such as paging."
        ),
        (
            "Which component manages resources and provides core services to applications?",
            "Operating system",
            ["Text editor", "Web page", "Spreadsheet"],
            "The operating system manages hardware resources and provides system services."
        ),
        (
            "What is a thread?",
            "A unit of execution within a process",
            ["A physical hard disk", "A database row", "A network protocol"],
            "A thread is a schedulable execution unit within a process."
        ),
    ]

    q, a, d, e = rng.choice(cases)

    return make_question(
        domain="computational_sciences",
        topic="Operating Systems",
        subtopic="Operating System Fundamentals",
        difficulty=difficulty,
        question_text=rng.choice([
            q,
            "In operating-system fundamentals, " + q[0].lower() + q[1:],
            "When studying process management, " + q[0].lower() + q[1:],
            "Which statement is correct? " + q,
            "Consider a standard operating system. " + q,
        ]),
        correct=a,
        distractors=d,
        explanation=e,
        topic_note=NOTES["Operating Systems"],
        rng=rng,
    )


def generate_ai(difficulty, rng):
    cases = [
        (
            "Which task is an example of classification?",
            "Assigning an email to spam or not spam",
            ["Predicting next year's temperature as a continuous value", "Sorting files alphabetically", "Compressing an image"],
            "Classification predicts a discrete category or class."
        ),
        (
            "What is training data used for in supervised machine learning?",
            "Learning model parameters from labeled examples",
            ["Only displaying predictions", "Replacing the computer's operating system", "Guaranteeing perfect accuracy"],
            "Supervised models learn relationships from examples containing inputs and target labels."
        ),
        (
            "Which statement best describes machine learning?",
            "A system learns patterns from data to perform a task",
            ["A method that always requires handwritten rules", "A database storage format", "A type of computer cable"],
            "Machine learning uses data-driven methods to learn patterns or relationships."
        ),
        (
            "What is overfitting?",
            "When a model fits training data too closely and generalizes poorly",
            ["When a model has no parameters", "When every prediction is correct", "When data contains no features"],
            "An overfit model captures training-specific patterns, including noise, and performs poorly on unseen data."
        ),
        (
            "Which task is naturally a regression problem?",
            "Predicting the numerical price of a house",
            ["Identifying whether an image contains a cat", "Assigning a news article to a category", "Detecting spam as a binary label"],
            "Regression predicts a continuous numerical value."
        ),
    ]

    q, a, d, e = rng.choice(cases)

    return make_question(
        domain="computational_sciences",
        topic="Artificial Intelligence",
        subtopic="AI and Machine Learning Fundamentals",
        difficulty=difficulty,
        question_text=rng.choice([
            q,
            "From an introductory AI perspective, " + q[0].lower() + q[1:],
            "When reviewing machine-learning fundamentals, " + q[0].lower() + q[1:],
            "Which option is correct? " + q,
            "Consider a basic AI application. " + q,
            "A student is analyzing an AI system. " + q,
        ]),
        correct=a,
        distractors=d,
        explanation=e,
        topic_note=NOTES["Artificial Intelligence"],
        rng=rng,
    )


# ============================================================
# NATURAL SCIENCES
# ============================================================

def generate_physics(difficulty, rng):
    mode = rng.choice(["force", "speed", "power", "work"])

    if mode == "force":
        m = rng.randint(2, 20)
        a = rng.randint(2, 10)
        c = m * a

        frames = [
            f"A {m} kg object accelerates at {a} m/s². What net force acts on it?",
            f"An object of mass {m} kg has acceleration {a} m/s². Determine its net force.",
            f"A laboratory measurement gives mass {m} kg and acceleration {a} m/s². Find the force.",
            f"If a body with mass {m} kg accelerates at {a} m/s², what is the resulting net force?",
        ]

        return make_question(
            domain="natural_sciences",
            topic="Physics",
            subtopic="Newton's Second Law",
            difficulty=difficulty,
            question_text=rng.choice(frames),
            correct=f"{c} N",
            distractors=[f"{m+a} N", f"{m*a+5} N", f"{abs(m-a)} N"],
            explanation=f"Newton's second law gives F = ma = {m} × {a} = {c} N.",
            topic_note=NOTES["Physics"],
            question_data={"mass": m, "acceleration": a},
            rng=rng,
        )

    if mode == "speed":
        d = rng.randint(20, 300)
        t = rng.randint(2, 20)
        c = d / t

        return make_question(
            domain="natural_sciences",
            topic="Physics",
            subtopic="Speed",
            difficulty=difficulty,
            question_text=rng.choice([
                f"A vehicle travels {d} km in {t} hours. What is its average speed?",
                f"An object covers {d} km over {t} hours. Determine its average speed.",
                f"During an experiment, {d} km is covered in {t} h. What is the average speed?",
                f"If a journey covers {d} km in {t} h, what average speed is required?",
            ]),
            correct=f"{fmt(c)} km/h",
            distractors=[
                f"{fmt(d+t)} km/h",
                f"{fmt(d-t)} km/h",
                f"{fmt(t/d)} km/h",
            ],
            explanation=f"Average speed = distance/time = {d}/{t} = {fmt(c)} km/h.",
            topic_note=NOTES["Physics"],
            question_data={"distance": d, "time": t},
            rng=rng,
        )

    if mode == "work":
        f = rng.randint(5, 30)
        d = rng.randint(2, 20)
        c = f * d

        return make_question(
            domain="natural_sciences",
            topic="Physics",
            subtopic="Mechanical Work",
            difficulty=difficulty,
            question_text=rng.choice([
                f"A constant force of {f} N moves an object {d} m in the direction of the force. What work is done?",
                f"An object is displaced {d} m by a force of {f} N acting in the displacement direction. Find the work.",
                f"A force of {f} N produces a displacement of {d} m along its direction. Calculate the work.",
                f"If {f} N acts through a displacement of {d} m in the same direction, how much work is performed?",
            ]),
            correct=f"{c} J",
            distractors=[f"{f+d} J", f"{abs(f-d)} J", f"{f*d+10} J"],
            explanation=f"Work = force × displacement = {f} × {d} = {c} J.",
            topic_note=NOTES["Physics"],
            question_data={"force": f, "distance": d},
            rng=rng,
        )

    v = rng.randint(2, 20)
    i = rng.randint(2, 15)
    c = v * i

    return make_question(
        domain="natural_sciences",
        topic="Physics",
        subtopic="Power",
        difficulty=difficulty,
        question_text=rng.choice([
            f"A device transfers {v} units of energy every second at a rate represented by {i}. What is the power if P = VI?",
            f"Using P = VI, calculate the power when V = {v} and I = {i}.",
            f"A circuit has values V = {v} and I = {i}. Determine its power.",
            f"If voltage is {v} and current is {i}, what power follows from P = VI?",
        ]),
        correct=f"{c} W",
        distractors=[f"{v+i} W", f"{abs(v-i)} W", f"{v*i+5} W"],
        explanation=f"Using P = VI, P = {v} × {i} = {c} W.",
        topic_note=NOTES["Physics"],
        question_data={"voltage": v, "current": i},
        rng=rng,
    )


def generate_chemistry(difficulty, rng):
    cases = [
        (
            "Which particle has a positive electric charge?",
            "Proton",
            ["Electron", "Neutron", "Photon"],
            "A proton carries positive charge, while an electron is negative and a neutron is neutral."
        ),
        (
            "Which particle has approximately no electric charge?",
            "Neutron",
            ["Proton", "Electron", "Ion"],
            "A neutron is electrically neutral."
        ),
        (
            "What does a lower pH generally indicate?",
            "Greater acidity",
            ["Greater basicity", "No chemical properties", "Higher electrical resistance"],
            "Lower pH values correspond to higher hydrogen-ion concentration and greater acidity."
        ),
        (
            "What happens to atoms during an ordinary chemical reaction?",
            "They are rearranged into new combinations",
            ["They are necessarily destroyed", "They disappear completely", "They all become neutrons"],
            "Chemical reactions rearrange atoms and bonds rather than destroying atoms."
        ),
        (
            "Which subatomic particle primarily determines an element's atomic number?",
            "Proton",
            ["Neutron", "Electron shell", "Photon"],
            "The atomic number is defined by the number of protons in the nucleus."
        ),
        (
            "Which type of bond involves sharing electrons between atoms?",
            "Covalent bond",
            ["Nuclear bond", "Gravitational bond", "Magnetic monopole"],
            "Covalent bonds involve shared electron pairs between atoms."
        ),
    ]

    q, a, d, e = rng.choice(cases)

    return make_question(
        domain="natural_sciences",
        topic="Chemistry",
        subtopic="Fundamental Chemistry",
        difficulty=difficulty,
        question_text=rng.choice([
            q,
            "In introductory chemistry, " + q[0].lower() + q[1:],
            "When reviewing basic chemical concepts, " + q[0].lower() + q[1:],
            "Which statement is chemically correct? " + q,
            "A student is revising chemistry fundamentals. " + q,
            "Consider the following chemistry concept. " + q,
        ]),
        correct=a,
        distractors=d,
        explanation=e,
        topic_note=NOTES["Chemistry"],
        rng=rng,
    )


def generate_biology(difficulty, rng):
    cases = [
        (
            "What is generally considered the basic structural and functional unit of life?",
            "Cell",
            ["Atom", "Organ", "Ecosystem"],
            "Cells are the fundamental structural and functional units of living organisms."
        ),
        (
            "Which molecule stores hereditary information in most organisms?",
            "DNA",
            ["ATP only", "Glucose", "Water"],
            "DNA stores genetic information in most organisms."
        ),
        (
            "What is the primary role of chlorophyll in photosynthesis?",
            "Absorb light energy",
            ["Digest proteins", "Store genetic information", "Break bones"],
            "Chlorophyll absorbs light energy used in photosynthesis."
        ),
        (
            "Which process produces two genetically similar daughter cells in ordinary body-cell division?",
            "Mitosis",
            ["Meiosis", "Fertilization", "Transcription"],
            "Mitosis produces daughter cells for growth, repair, and related functions."
        ),
        (
            "Which organelle is commonly associated with cellular energy production?",
            "Mitochondrion",
            ["Ribosome", "Cell wall", "Golgi apparatus"],
            "Mitochondria are central to aerobic cellular respiration and ATP production."
        ),
        (
            "What is the main function of ribosomes?",
            "Protein synthesis",
            ["DNA replication only", "Fat storage only", "Cell movement only"],
            "Ribosomes translate messenger RNA information to synthesize proteins."
        ),
    ]

    q, a, d, e = rng.choice(cases)

    return make_question(
        domain="natural_sciences",
        topic="Biology",
        subtopic="Biological Fundamentals",
        difficulty=difficulty,
        question_text=rng.choice([
            q,
            "In introductory biology, " + q[0].lower() + q[1:],
            "When reviewing life-science fundamentals, " + q[0].lower() + q[1:],
            "Which statement is biologically correct? " + q,
            "A student is studying biology. " + q,
            "Consider this basic biology question: " + q,
        ]),
        correct=a,
        distractors=d,
        explanation=e,
        topic_note=NOTES["Biology"],
        rng=rng,
    )


def generate_earth(difficulty, rng):
    cases = [
        (
            "Which process describes the continuous movement of water between Earth's surface and atmosphere?",
            "Water cycle",
            ["Rock cycle only", "Carbon dating", "Plate locking"],
            "The water cycle includes evaporation, condensation, precipitation, infiltration, and related processes."
        ),
        (
            "Which term describes short-term atmospheric conditions?",
            "Weather",
            ["Climate", "Geology", "Ecology"],
            "Weather describes short-term atmospheric conditions, while climate concerns long-term patterns."
        ),
        (
            "What is climate?",
            "The long-term pattern of weather in a region",
            ["A single day's temperature", "A single storm", "A rock layer"],
            "Climate describes long-term patterns and averages of atmospheric conditions."
        ),
        (
            "Which process converts liquid water into water vapor?",
            "Evaporation",
            ["Condensation", "Precipitation", "Freezing"],
            "Evaporation changes liquid water into water vapor."
        ),
        (
            "Which process changes water vapor into liquid water?",
            "Condensation",
            ["Evaporation", "Sublimation", "Runoff"],
            "Condensation occurs when water vapor changes into liquid water."
        ),
    ]

    q, a, d, e = rng.choice(cases)

    return make_question(
        domain="natural_sciences",
        topic="Earth Science",
        subtopic="Earth Systems",
        difficulty=difficulty,
        question_text=rng.choice([
            q,
            "In Earth science, " + q[0].lower() + q[1:],
            "When studying Earth's systems, " + q[0].lower() + q[1:],
            "Which statement correctly describes an Earth-system concept? " + q,
            "Consider the following Earth-science question. " + q,
        ]),
        correct=a,
        distractors=d,
        explanation=e,
        topic_note=NOTES["Earth Science"],
        rng=rng,
    )


def generate_astronomy(difficulty, rng):
    cases = [
        (
            "What is a star?",
            "A luminous astronomical object powered by internal energy-generating processes",
            ["A planet reflecting only sunlight", "A human-made satellite", "A cloud of ordinary air"],
            "Stars generate and emit their own radiation through processes occurring within them."
        ),
        (
            "What does a planet generally do in a planetary system?",
            "Orbit a star",
            ["Produce all its own starlight", "Remain fixed in space", "Orbit only a mountain"],
            "Planets are gravitationally bound objects that orbit stars in planetary systems."
        ),
        (
            "Why can astronomers learn about distant objects from their light?",
            "Light carries information about the object's properties",
            ["Light contains no information", "All stars have identical spectra", "Light cannot travel through space"],
            "Measurements of wavelength, intensity, and spectra provide information about distant objects."
        ),
        (
            "What is a galaxy?",
            "A gravitationally bound system containing stars and other matter",
            ["A single atom", "A weather event", "A type of ocean current"],
            "Galaxies are large gravitationally bound systems containing stars, gas, dust, and dark matter."
        ),
    ]

    q, a, d, e = rng.choice(cases)

    return make_question(
        domain="natural_sciences",
        topic="Astronomy",
        subtopic="Astronomical Fundamentals",
        difficulty=difficulty,
        question_text=rng.choice([
            q,
            "In introductory astronomy, " + q[0].lower() + q[1:],
            "When studying celestial objects, " + q[0].lower() + q[1:],
            "Which statement best describes the astronomical concept? " + q,
            "A student is reviewing astronomy. " + q,
        ]),
        correct=a,
        distractors=d,
        explanation=e,
        topic_note=NOTES["Astronomy"],
        rng=rng,
    )


def generate_ecology(difficulty, rng):
    cases = [
        (
            "Which organisms are generally called producers in an ecosystem?",
            "Organisms that make organic matter using an external energy source",
            ["Only top predators", "Organisms that consume all other organisms", "Nonliving rocks"],
            "Producers such as plants and algae capture energy and synthesize organic matter."
        ),
        (
            "What happens to energy as it moves through trophic levels?",
            "Some energy is lost as heat at each transfer",
            ["All energy is preserved for the next level", "Energy becomes matter", "Energy disappears before entering the ecosystem"],
            "Energy transfers are inefficient, and some energy is dissipated as heat."
        ),
        (
            "What does a food web represent?",
            "Feeding relationships among organisms",
            ["Only weather patterns", "Only soil composition", "Planetary orbits"],
            "Food webs connect multiple feeding relationships within an ecosystem."
        ),
        (
            "What is a population in ecology?",
            "Members of the same species living in a particular area",
            ["Every organism on Earth", "Only abiotic factors", "A single molecule"],
            "A population is a group of individuals of the same species occupying an area."
        ),
    ]

    q, a, d, e = rng.choice(cases)

    return make_question(
        domain="natural_sciences",
        topic="Ecology",
        subtopic="Ecosystems",
        difficulty=difficulty,
        question_text=rng.choice([
            q,
            "In ecology, " + q[0].lower() + q[1:],
            "When examining an ecosystem, " + q[0].lower() + q[1:],
            "Which statement correctly describes the ecological concept? " + q,
            "Consider this ecosystem question. " + q,
        ]),
        correct=a,
        distractors=d,
        explanation=e,
        topic_note=NOTES["Ecology"],
        rng=rng,
    )


# ============================================================
# ENGINEERING
# ============================================================

def generate_electrical(difficulty, rng):
    mode = rng.choice(["ohm", "power"])

    if mode == "ohm":
        r = rng.randint(2, 20)
        i = rng.randint(1, 12)
        v = r * i

        return make_question(
            domain="engineering",
            topic="Electrical Engineering",
            subtopic="Ohm's Law",
            difficulty=difficulty,
            question_text=rng.choice([
                f"A resistor has resistance {r} Ω and carries {i} A. What voltage is required according to Ohm's law?",
                f"Using V = IR, determine the voltage for R = {r} Ω and I = {i} A.",
                f"A circuit element has R = {r} Ω and current {i} A. Find its voltage.",
                f"If current is {i} A through a {r} Ω resistor, what is the voltage?",
                f"Calculate V when I = {i} A and R = {r} Ω.",
            ]),
            correct=f"{v} V",
            distractors=[f"{r+i} V", f"{abs(r-i)} V", f"{v+5} V"],
            explanation=f"By Ohm's law, V = IR = {i} × {r} = {v} V.",
            topic_note=NOTES["Electrical Engineering"],
            question_data={"resistance": r, "current": i},
            rng=rng,
        )

    v = rng.randint(2, 30)
    i = rng.randint(2, 10)
    p = v * i

    return make_question(
        domain="engineering",
        topic="Electrical Engineering",
        subtopic="Electrical Power",
        difficulty=difficulty,
        question_text=rng.choice([
            f"A circuit operates at {v} V and {i} A. What electrical power does it consume?",
            f"Calculate the power of a device supplied with {v} V and drawing {i} A.",
            f"Using P = VI, determine power when V = {v} V and I = {i} A.",
            f"A load has voltage {v} V and current {i} A. Find its power.",
        ]),
        correct=f"{p} W",
        distractors=[f"{v+i} W", f"{abs(v-i)} W", f"{p+10} W"],
        explanation=f"P = VI = {v} × {i} = {p} W.",
        topic_note=NOTES["Electrical Engineering"],
        question_data={"voltage": v, "current": i},
        rng=rng,
    )


def generate_mechanical(difficulty, rng):
    mode = rng.choice(["work", "efficiency"])

    if mode == "work":
        f = rng.randint(10, 100)
        d = rng.randint(2, 20)
        w = f * d

        return make_question(
            domain="engineering",
            topic="Mechanical Engineering",
            subtopic="Mechanical Work",
            difficulty=difficulty,
            question_text=rng.choice([
                f"A machine applies a force of {f} N through a distance of {d} m. Assuming the force is aligned with the motion, what work is done?",
                f"Find the mechanical work when force = {f} N and displacement = {d} m.",
                f"A component moves {d} m under a {f} N force. Calculate the work.",
                f"If a {f} N force produces a {d} m displacement in its direction, determine the work.",
            ]),
            correct=f"{w} J",
            distractors=[f"{f+d} J", f"{abs(f-d)} J", f"{w+20} J"],
            explanation=f"Work = Fd = {f} × {d} = {w} J.",
            topic_note=NOTES["Mechanical Engineering"],
            rng=rng,
        )

    useful = rng.randint(20, 90)
    input_energy = rng.choice([100, 120, 150, 200, 250])
    if useful >= input_energy:
        useful = input_energy // 2

    eff = useful / input_energy * 100

    return make_question(
        domain="engineering",
        topic="Mechanical Engineering",
        subtopic="Efficiency",
        difficulty=difficulty,
        question_text=rng.choice([
            f"A machine receives {input_energy} J of input energy and delivers {useful} J of useful output. What is its efficiency?",
            f"A device converts {input_energy} J of input into {useful} J of useful output. Determine efficiency.",
            f"Calculate the efficiency of a machine with useful output {useful} J and input {input_energy} J.",
            f"A system has useful energy {useful} J from an input of {input_energy} J. What percentage efficiency does it have?",
        ]),
        correct=f"{fmt(eff)}%",
        distractors=[f"{fmt(eff+10)}%", f"{fmt(max(1,eff-10))}%", f"{fmt(100-eff)}%"],
        explanation=f"Efficiency = useful output/input × 100 = {useful}/{input_energy} × 100 = {fmt(eff)}%.",
        topic_note=NOTES["Mechanical Engineering"],
        rng=rng,
    )


def generate_civil(difficulty, rng):
    l = rng.randint(5, 30)
    w = rng.randint(5, 25)

    return make_question(
        domain="engineering",
        topic="Civil Engineering",
        subtopic="Basic Quantity Calculation",
        difficulty=difficulty,
        question_text=rng.choice([
            f"A rectangular construction area is {l} m long and {w} m wide. What is its area?",
            f"A site has rectangular dimensions {l} m × {w} m. Determine its area.",
            f"A floor section measures {l} m by {w} m. How many square metres does it cover?",
            f"Calculate the plan area of a rectangular region measuring {l} m and {w} m.",
            f"A rectangular slab has length {l} m and width {w} m. Find its surface area.",
        ]),
        correct=f"{l*w} m²",
        distractors=[
            f"{2*(l+w)} m",
            f"{l+w} m",
            f"{l*w+10} m²",
        ],
        explanation=f"Area = length × width = {l} × {w} = {l*w} m².",
        topic_note=NOTES["Civil Engineering"],
        rng=rng,
    )


def generate_materials(difficulty, rng):
    cases = [
        (
            "Which property describes a material's ability to undergo plastic deformation before fracture?",
            "Ductility",
            ["Density", "Color", "Electrical resistance"],
            "Ductility is the ability to deform plastically before breaking."
        ),
        (
            "Which property measures resistance to indentation or scratching?",
            "Hardness",
            ["Ductility", "Density only", "Porosity"],
            "Hardness characterizes resistance to indentation, scratching, or localized deformation."
        ),
        (
            "Which property indicates resistance to failure under an applied load?",
            "Strength",
            ["Color", "Transparency", "Odor"],
            "Strength refers to the ability of a material to withstand applied stress without failure."
        ),
        (
            "Why is material selection important in engineering design?",
            "Material properties must match functional and environmental requirements",
            ["All materials behave identically", "Only color matters", "Materials never affect performance"],
            "Mechanical, thermal, electrical, chemical, and economic properties affect suitability."
        ),
    ]

    q, a, d, e = rng.choice(cases)

    return make_question(
        domain="engineering",
        topic="Engineering Materials",
        subtopic="Material Properties",
        difficulty=difficulty,
        question_text=rng.choice([
            q,
            "In engineering materials, " + q[0].lower() + q[1:],
            "When selecting materials for a component, " + q[0].lower() + q[1:],
            "Which statement about engineering materials is correct? " + q,
            "A designer is reviewing material properties. " + q,
        ]),
        correct=a,
        distractors=d,
        explanation=e,
        topic_note=NOTES["Engineering Materials"],
        rng=rng,
    )


def generate_control(difficulty, rng):
    cases = [
        (
            "What is the main role of feedback in a closed-loop control system?",
            "Compare actual output with a reference",
            ["Remove all sensors", "Guarantee zero cost", "Eliminate the controlled process"],
            "Feedback provides information about actual output so it can be compared with the desired reference."
        ),
        (
            "Which system uses feedback to influence its control action?",
            "Closed-loop system",
            ["Open-loop system only", "Passive resistor", "Static data file"],
            "Closed-loop systems use feedback information to adjust control behavior."
        ),
        (
            "What does control error usually represent?",
            "The difference between desired and actual output",
            ["The size of the computer", "The number of files", "The cable length"],
            "Control error is commonly defined as reference input minus measured output."
        ),
        (
            "Why are sensors important in feedback control?",
            "They measure relevant system output or state",
            ["They replace all controllers", "They eliminate physical systems", "They guarantee perfect performance"],
            "Sensors provide measurements that the controller can use as feedback."
        ),
    ]

    q, a, d, e = rng.choice(cases)

    return make_question(
        domain="engineering",
        topic="Control Systems",
        subtopic="Feedback and Control",
        difficulty=difficulty,
        question_text=rng.choice([
            q,
            "In a basic control-system analysis, " + q[0].lower() + q[1:],
            "When studying feedback systems, " + q[0].lower() + q[1:],
            "Which statement about control systems is correct? " + q,
            "Consider a standard feedback-control system. " + q,
        ]),
        correct=a,
        distractors=d,
        explanation=e,
        topic_note=NOTES["Control Systems"],
        rng=rng,
    )


def generate_engineering_economics(difficulty, rng):
    pv = rng.choice([100, 200, 500, 1000, 1500, 2000])
    r = rng.choice([0.05, 0.10, 0.20])
    n = rng.choice([1, 2, 3, 4])
    fv = pv * ((1 + r) ** n)

    return make_question(
        domain="engineering",
        topic="Engineering Economics",
        subtopic="Future Value",
        difficulty=difficulty,
        question_text=rng.choice([
            f"An amount of {pv} units is invested at {int(r*100)}% annual compound growth for {n} year(s). What is its future value?",
            f"Using FV = PV(1+r)^n, calculate the future value of {pv} units at {int(r*100)}% for {n} year(s).",
            f"A project reserve of {pv} units grows at {int(r*100)}% per year for {n} years. Determine its future value.",
            f"If PV = {pv}, annual rate = {int(r*100)}%, and n = {n}, what is FV?",
        ]),
        correct=fmt(round(fv, 2)),
        distractors=[
            fmt(round(pv * (1 + r * n), 2)),
            fmt(round(pv + pv*r, 2)),
            fmt(round(fv + 50, 2)),
        ],
        explanation=(
            f"Future value = PV(1+r)^n = {pv}(1+{r})^{n} "
            f"= {fmt(round(fv,2))}."
        ),
        topic_note=NOTES["Engineering Economics"],
        question_data={"pv": pv, "rate": r, "years": n},
        rng=rng,
    )


# ============================================================
# BUSINESS
# ============================================================

def generate_accounting(difficulty, rng):
    assets = rng.randint(100, 900)
    liabilities = rng.randint(20, assets - 10)
    equity = assets - liabilities

    return make_question(
        domain="business_administration",
        topic="Accounting",
        subtopic="Accounting Equation",
        difficulty=difficulty,
        question_text=rng.choice([
            f"A business reports assets of {assets} units and liabilities of {liabilities} units. What is its equity?",
            f"If total assets are {assets} and total liabilities are {liabilities}, determine equity.",
            f"Using the accounting equation, find equity when assets = {assets} and liabilities = {liabilities}.",
            f"A company's balance sheet shows {assets} units of assets and {liabilities} units of liabilities. What residual equity is implied?",
            f"Calculate owner's equity for assets of {assets} and liabilities of {liabilities}.",
        ]),
        correct=fmt(equity),
        distractors=[
            fmt(assets + liabilities),
            fmt(liabilities - assets),
            fmt(equity + rng.choice([10,20,30])),
        ],
        explanation=f"Assets = Liabilities + Equity, so Equity = {assets} - {liabilities} = {equity}.",
        topic_note=NOTES["Accounting"],
        rng=rng,
    )


def generate_marketing(difficulty, rng):
    cases = [
        (
            "What is market segmentation?",
            "Dividing a broad market into groups with shared characteristics",
            ["Setting every product price to zero", "Eliminating customer research", "Producing without identifying customers"],
            "Segmentation divides a broad market into meaningful groups."
        ),
        (
            "What does targeting involve?",
            "Selecting market segments to serve",
            ["Deleting all customer data", "Avoiding market research", "Removing a product from every market"],
            "Targeting involves evaluating segments and choosing which ones to serve."
        ),
        (
            "What is positioning?",
            "Establishing a desired perception of a product in the customer's mind",
            ["Counting inventory", "Writing source code", "Measuring warehouse size"],
            "Positioning concerns how a product is intended to be perceived relative to alternatives."
        ),
        (
            "Why is customer research important in marketing?",
            "It helps identify needs, preferences, and behavior",
            ["It guarantees every product succeeds", "It eliminates competition", "It makes production unnecessary"],
            "Customer research helps organizations understand markets and customer needs."
        ),
    ]

    q, a, d, e = rng.choice(cases)

    return make_question(
        domain="business_administration",
        topic="Marketing",
        subtopic="Marketing Fundamentals",
        difficulty=difficulty,
        question_text=rng.choice([
            q,
            "In a marketing strategy discussion, " + q[0].lower() + q[1:],
            "When analyzing a target market, " + q[0].lower() + q[1:],
            "Which statement best reflects marketing fundamentals? " + q,
            "A marketing manager is reviewing strategy. " + q,
            "Consider a basic marketing scenario. " + q,
        ]),
        correct=a,
        distractors=d,
        explanation=e,
        topic_note=NOTES["Marketing"],
        rng=rng,
    )


def generate_management(difficulty, rng):
    cases = [
        (
            "Which management function establishes objectives and determines actions to achieve them?",
            "Planning",
            ["Controlling", "Auditing only", "Recruiting only"],
            "Planning determines objectives and the actions needed to pursue them."
        ),
        (
            "Which management function compares actual performance with intended objectives?",
            "Controlling",
            ["Planning only", "Packaging", "Manufacturing"],
            "Controlling involves monitoring performance and taking corrective action where necessary."
        ),
        (
            "What does organizing primarily involve?",
            "Arranging resources and responsibilities to accomplish objectives",
            ["Eliminating objectives", "Ignoring employees", "Removing all processes"],
            "Organizing allocates tasks, authority, and resources."
        ),
        (
            "What is leadership primarily concerned with?",
            "Influencing and guiding people toward objectives",
            ["Calculating taxes only", "Repairing hardware", "Storing database rows"],
            "Leadership involves influencing and guiding people toward shared goals."
        ),
    ]

    q, a, d, e = rng.choice(cases)

    return make_question(
        domain="business_administration",
        topic="Management",
        subtopic="Management Functions",
        difficulty=difficulty,
        question_text=rng.choice([
            q,
            "From a management perspective, " + q[0].lower() + q[1:],
            "When reviewing management functions, " + q[0].lower() + q[1:],
            "Which option correctly describes management? " + q,
            "A manager is reviewing organizational practice. " + q,
        ]),
        correct=a,
        distractors=d,
        explanation=e,
        topic_note=NOTES["Management"],
        rng=rng,
    )


def generate_finance(difficulty, rng):
    pv = rng.choice([100, 250, 500, 1000])
    r = rng.choice([0.05, 0.10, 0.15])
    n = rng.choice([1, 2, 3])
    fv = pv * (1+r)**n

    return make_question(
        domain="business_administration",
        topic="Finance",
        subtopic="Compound Growth",
        difficulty=difficulty,
        question_text=rng.choice([
            f"An investment of {pv} units grows at {int(r*100)}% annually for {n} years. What is its compound future value?",
            f"Calculate the future value of {pv} units invested at {int(r*100)}% per year for {n} years.",
            f"A financial asset starts at {pv} units and compounds at {int(r*100)}% annually for {n} years. Determine its value.",
            f"Using compound growth, what will {pv} units become after {n} years at {int(r*100)}% annually?",
        ]),
        correct=fmt(round(fv,2)),
        distractors=[
            fmt(round(pv*(1+r*n),2)),
            fmt(round(pv*(1+r),2)),
            fmt(round(fv+25,2)),
        ],
        explanation=f"FV = PV(1+r)^n = {pv}(1+{r})^{n} = {fmt(round(fv,2))}.",
        topic_note=NOTES["Finance"],
        rng=rng,
    )


def generate_entrepreneurship(difficulty, rng):
    cases = [
        (
            "What is a business model?",
            "A description of how an organization creates, delivers, and captures value",
            ["A list of employee birthdays", "A computer's operating system", "A building blueprint only"],
            "A business model explains how an organization creates value for customers and captures value economically."
        ),
        (
            "Why is identifying customer needs important for a new venture?",
            "It helps determine whether the proposed offering solves a meaningful problem",
            ["It guarantees zero competition", "It eliminates all costs", "It makes testing unnecessary"],
            "Understanding customer needs helps validate whether a proposed product or service provides value."
        ),
        (
            "What is an entrepreneurial opportunity?",
            "A situation in which a solution can potentially create value",
            ["Any random expense", "A guaranteed profit", "A computer password"],
            "An opportunity exists when a problem, need, or market condition can potentially be addressed through value creation."
        ),
    ]

    q, a, d, e = rng.choice(cases)

    return make_question(
        domain="business_administration",
        topic="Entrepreneurship",
        subtopic="Venture Fundamentals",
        difficulty=difficulty,
        question_text=rng.choice([
            q,
            "In entrepreneurship, " + q[0].lower() + q[1:],
            "When evaluating a new venture, " + q[0].lower() + q[1:],
            "Which statement best reflects entrepreneurial thinking? " + q,
            "A founder is evaluating an opportunity. " + q,
        ]),
        correct=a,
        distractors=d,
        explanation=e,
        topic_note=NOTES["Entrepreneurship"],
        rng=rng,
    )


def generate_operations(difficulty, rng):
    cases = [
        (
            "What does production capacity represent?",
            "The maximum output a system can produce under specified conditions",
            ["The number of customers only", "The selling price", "The employee's age"],
            "Capacity refers to the productive capability of a process or system."
        ),
        (
            "Why is inventory management important?",
            "It balances product availability with inventory-related costs",
            ["It eliminates all demand", "It guarantees infinite storage", "It makes forecasting unnecessary"],
            "Inventory management seeks an appropriate balance between availability, ordering, and holding costs."
        ),
        (
            "What is process efficiency generally concerned with?",
            "Using resources effectively while reducing unnecessary waste",
            ["Increasing every type of waste", "Ignoring resource use", "Removing all quality checks"],
            "Efficient processes seek useful output with appropriate resource use and limited waste."
        ),
    ]

    q, a, d, e = rng.choice(cases)

    return make_question(
        domain="business_administration",
        topic="Operations",
        subtopic="Operations Fundamentals",
        difficulty=difficulty,
        question_text=rng.choice([
            q,
            "From an operations-management perspective, " + q[0].lower() + q[1:],
            "When reviewing an operational process, " + q[0].lower() + q[1:],
            "Which statement correctly describes operations management? " + q,
            "An operations manager is evaluating a process. " + q,
        ]),
        correct=a,
        distractors=d,
        explanation=e,
        topic_note=NOTES["Operations"],
        rng=rng,
    )


# ============================================================
# ECONOMICS
# ============================================================

def generate_microeconomics(difficulty, rng):
    cases = [
        (
            "What does demand describe?",
            "The quantity consumers are willing and able to buy at different prices",
            ["Only the quantity producers manufacture", "Government revenue only", "A company's employee count"],
            "Demand describes consumers' willingness and ability to purchase at different prices."
        ),
        (
            "What does supply describe?",
            "The quantity producers are willing and able to sell",
            ["Only household income", "Consumer preferences only", "The number of bank branches"],
            "Supply describes the quantities producers are willing and able to offer."
        ),
        (
            "What is equilibrium in a basic competitive market?",
            "A point where quantity demanded equals quantity supplied",
            ["A point where demand is always zero", "A point where supply is always zero", "A government budget"],
            "Market equilibrium occurs where quantity demanded and quantity supplied are equal."
        ),
        (
            "What usually happens to quantity demanded when price rises, other things equal?",
            "It tends to decrease",
            ["It must always double", "It becomes infinite", "It cannot change"],
            "The law of demand states that quantity demanded generally decreases as price rises, ceteris paribus."
        ),
    ]

    q, a, d, e = rng.choice(cases)

    return make_question(
        domain="economics",
        topic="Microeconomics",
        subtopic="Basic Market Concepts",
        difficulty=difficulty,
        question_text=rng.choice([
            q,
            "In introductory microeconomics, " + q[0].lower() + q[1:],
            "When analyzing a simple market, " + q[0].lower() + q[1:],
            "Which statement correctly describes market behavior? " + q,
            "Consider a basic market model. " + q,
        ]),
        correct=a,
        distractors=d,
        explanation=e,
        topic_note=NOTES["Microeconomics"],
        rng=rng,
    )


def generate_macro(difficulty, rng):
    cases = [
        (
            "What does GDP primarily measure?",
            "The value of final goods and services produced within an economy",
            ["Only household savings", "Only imports", "The number of firms"],
            "GDP measures the market value of final goods and services produced within an economy over a period."
        ),
        (
            "What is inflation?",
            "A sustained increase in the general price level",
            ["A fall in every individual price", "A rise in one company's sales", "A decrease in production only"],
            "Inflation refers to a sustained increase in the general price level."
        ),
        (
            "What does the unemployment rate broadly measure?",
            "The share of the labor force without work and seeking employment",
            ["Everyone who does not work", "All retired people", "Only full-time students"],
            "The unemployment rate relates unemployed people seeking work to the labor force."
        ),
        (
            "What is a recession generally associated with?",
            "A significant decline in overall economic activity",
            ["Guaranteed growth in every sector", "Zero unemployment", "A permanent rise in exports"],
            "A recession is broadly characterized by a substantial decline in economic activity."
        ),
    ]

    q, a, d, e = rng.choice(cases)

    return make_question(
        domain="economics",
        topic="Macroeconomics",
        subtopic="Macroeconomic Indicators",
        difficulty=difficulty,
        question_text=rng.choice([
            q,
            "In macroeconomics, " + q[0].lower() + q[1:],
            "When reviewing economic indicators, " + q[0].lower() + q[1:],
            "Which statement best describes the macroeconomic concept? " + q,
            "An economics student is reviewing national economic activity. " + q,
        ]),
        correct=a,
        distractors=d,
        explanation=e,
        topic_note=NOTES["Macroeconomics"],
        rng=rng,
    )


def generate_elasticity(difficulty, rng):
    price_change = rng.choice([5, 10, 20, 25, 30])
    quantity_change = rng.choice([5, 10, 20, 30, 40, 50])

    e = quantity_change / price_change

    return make_question(
        domain="economics",
        topic="Elasticity",
        subtopic="Price Elasticity",
        difficulty=difficulty,
        question_text=rng.choice([
            f"Quantity demanded changes by {quantity_change}% when price changes by {price_change}%. What is the absolute value of price elasticity?",
            f"A {price_change}% price change causes a {quantity_change}% change in quantity demanded. Calculate elasticity in absolute value.",
            f"If quantity changes {quantity_change}% and price changes {price_change}%, what is |elasticity|?",
            f"An economist observes a {quantity_change}% quantity response to a {price_change}% price movement. What is the elasticity magnitude?",
        ]),
        correct=fmt(e),
        distractors=numeric_distractors(e, rng, 0, 10),
        explanation=f"Elasticity magnitude = % change in quantity / % change in price = {quantity_change}/{price_change} = {fmt(e)}.",
        topic_note=NOTES["Elasticity"],
        rng=rng,
    )


def generate_market_structures(difficulty, rng):
    cases = [
        (
            "Which market structure is characterized by a single dominant seller?",
            "Monopoly",
            ["Perfect competition", "Oligopoly", "Monopsony with many sellers"],
            "A monopoly is characterized by a single seller serving the market."
        ),
        (
            "Which market structure contains a small number of significant firms?",
            "Oligopoly",
            ["Perfect competition", "Pure monopoly with one firm", "No market"],
            "An oligopoly has a small number of important firms whose decisions can affect one another."
        ),
        (
            "Which market structure has many firms selling similar products?",
            "Perfect competition",
            ["Monopoly", "Oligopoly only", "Single-buyer market"],
            "Perfect competition is characterized by many firms and standardized products in the idealized model."
        ),
    ]

    q, a, d, e = rng.choice(cases)

    return make_question(
        domain="economics",
        topic="Market Structures",
        subtopic="Types of Markets",
        difficulty=difficulty,
        question_text=rng.choice([
            q,
            "In basic market-structure theory, " + q[0].lower() + q[1:],
            "When classifying markets, " + q[0].lower() + q[1:],
            "Which market classification is correct? " + q,
            "An economics student is comparing market structures. " + q,
        ]),
        correct=a,
        distractors=d,
        explanation=e,
        topic_note=NOTES["Market Structures"],
        rng=rng,
    )


def generate_public_economics(difficulty, rng):
    cases = [
        (
            "Which characteristic is associated with a public good?",
            "Non-rivalry and non-excludability",
            ["It must be privately owned", "It can only be consumed by one person", "It always has zero production cost"],
            "Public goods are commonly characterized by non-rivalry and non-excludability."
        ),
        (
            "Why might governments use taxation?",
            "To raise revenue and influence economic behavior",
            ["To eliminate all markets", "To guarantee every firm profits", "To prevent all consumption"],
            "Taxes provide government revenue and can also influence incentives and behavior."
        ),
        (
            "What is a market failure?",
            "A situation where an unregulated market allocation is inefficient",
            ["A successful trade", "A normal price change only", "A company's holiday"],
            "Market failure refers to circumstances in which market outcomes may not be socially efficient."
        ),
    ]

    q, a, d, e = rng.choice(cases)

    return make_question(
        domain="economics",
        topic="Public Economics",
        subtopic="Government and Markets",
        difficulty=difficulty,
        question_text=rng.choice([
            q,
            "In public economics, " + q[0].lower() + q[1:],
            "When considering government intervention, " + q[0].lower() + q[1:],
            "Which statement best describes the public-economics concept? " + q,
            "An economist is evaluating government and markets. " + q,
        ]),
        correct=a,
        distractors=d,
        explanation=e,
        topic_note=NOTES["Public Economics"],
        rng=rng,
    )


def generate_international(difficulty, rng):
    cases = [
        (
            "What does comparative advantage explain?",
            "Why specialization and trade can benefit countries even when productivity differs",
            ["Why trade must always be zero", "Why currencies cannot change", "Why all countries must produce everything"],
            "Comparative advantage is based on relative opportunity costs and explains gains from specialization and trade."
        ),
        (
            "What does an exchange rate represent?",
            "The value of one currency relative to another",
            ["A country's population", "A tax rate only", "A firm's production capacity"],
            "An exchange rate states how much of one currency exchanges for another."
        ),
        (
            "Why can international trade create gains?",
            "Countries can specialize according to relative advantages and exchange goods",
            ["Every country has identical resources", "Trade eliminates scarcity", "No country needs specialization"],
            "Trade can allow specialization based on comparative advantage and increase consumption possibilities."
        ),
    ]

    q, a, d, e = rng.choice(cases)

    return make_question(
        domain="economics",
        topic="International Economics",
        subtopic="Trade and Exchange Rates",
        difficulty=difficulty,
        question_text=rng.choice([
            q,
            "In international economics, " + q[0].lower() + q[1:],
            "When analyzing cross-border trade, " + q[0].lower() + q[1:],
            "Which statement about international economics is correct? " + q,
            "An economics student is studying international trade. " + q,
        ]),
        correct=a,
        distractors=d,
        explanation=e,
        topic_note=NOTES["International Economics"],
        rng=rng,
    )


# ============================================================
# SOCIAL SCIENCES
# ============================================================

def generate_psychology(difficulty, rng):
    cases = [
        (
            "Which process refers to taking in information so that it can later be remembered?",
            "Encoding",
            ["Evaporation", "Digestion", "Randomization"],
            "Encoding is the process of transforming information into a form that can be stored."
        ),
        (
            "What is motivation broadly concerned with?",
            "Processes that influence goal-directed behavior",
            ["Only muscle size", "Only weather", "Database indexing"],
            "Motivation concerns factors that initiate, direct, and sustain behavior toward goals."
        ),
        (
            "What does memory retrieval involve?",
            "Accessing stored information",
            ["Destroying all information", "Creating a new species", "Changing physical mass"],
            "Retrieval is accessing information that has been stored."
        ),
        (
            "What is learning generally associated with?",
            "A relatively lasting change associated with experience",
            ["Only biological aging", "A temporary weather event", "A database query"],
            "Learning is commonly defined in terms of relatively lasting changes resulting from experience."
        ),
    ]

    q, a, d, e = rng.choice(cases)

    return make_question(
        domain="social_sciences",
        topic="Psychology",
        subtopic="Psychological Fundamentals",
        difficulty=difficulty,
        question_text=rng.choice([
            q,
            "In introductory psychology, " + q[0].lower() + q[1:],
            "When reviewing psychological processes, " + q[0].lower() + q[1:],
            "Which statement best reflects basic psychology? " + q,
            "A psychology student is reviewing the concept. " + q,
        ]),
        correct=a,
        distractors=d,
        explanation=e,
        topic_note=NOTES["Psychology"],
        rng=rng,
    )


def generate_sociology(difficulty, rng):
    cases = [
        (
            "What is a social norm?",
            "An expectation about appropriate behavior",
            ["A chemical reaction", "A computer instruction", "A weather measurement"],
            "Norms are shared expectations about behavior within a social context."
        ),
        (
            "What is a social institution?",
            "An established pattern or structure organizing an important area of social life",
            ["A single random conversation", "A chemical compound", "A computer processor"],
            "Social institutions organize enduring areas of social life such as family, education, and government."
        ),
        (
            "Why do social groups matter in sociology?",
            "Groups can influence identity, behavior, and expectations",
            ["Groups have no social effects", "Groups only contain machines", "Groups eliminate culture"],
            "Social groups provide interaction contexts that can shape identity and behavior."
        ),
    ]

    q, a, d, e = rng.choice(cases)

    return make_question(
        domain="social_sciences",
        topic="Sociology",
        subtopic="Social Structures",
        difficulty=difficulty,
        question_text=rng.choice([
            q,
            "In sociology, " + q[0].lower() + q[1:],
            "When studying social structures, " + q[0].lower() + q[1:],
            "Which statement correctly describes the sociological concept? " + q,
            "A sociology student is reviewing social organization. " + q,
        ]),
        correct=a,
        distractors=d,
        explanation=e,
        topic_note=NOTES["Sociology"],
        rng=rng,
    )


def generate_political(difficulty, rng):
    cases = [
        (
            "What is public policy?",
            "A government's decisions and actions concerning public issues",
            ["A private diary", "A chemical formula", "A computer algorithm only"],
            "Public policy consists of governmental decisions and actions addressing public concerns."
        ),
        (
            "What is the purpose of an election in a representative political system?",
            "To select representatives or officials through voting",
            ["To eliminate all political institutions", "To replace the constitution with a database", "To guarantee unanimous opinions"],
            "Elections allow citizens to select representatives or officials."
        ),
        (
            "What do political institutions do?",
            "Structure and organize political decision-making",
            ["Only calculate weather", "Store biological DNA", "Eliminate all public choices"],
            "Political institutions establish structures and procedures through which political decisions are made."
        ),
    ]

    q, a, d, e = rng.choice(cases)

    return make_question(
        domain="social_sciences",
        topic="Political Science",
        subtopic="Political Institutions",
        difficulty=difficulty,
        question_text=rng.choice([
            q,
            "In political science, " + q[0].lower() + q[1:],
            "When studying political institutions, " + q[0].lower() + q[1:],
            "Which statement best reflects the political-science concept? " + q,
            "A student is reviewing basic political science. " + q,
        ]),
        correct=a,
        distractors=d,
        explanation=e,
        topic_note=NOTES["Political Science"],
        rng=rng,
    )


def generate_geography(difficulty, rng):
    cases = [
        (
            "What does population distribution describe?",
            "How people are spatially distributed across an area",
            ["Only the age of rocks", "The speed of wind", "A country's tax code"],
            "Population distribution describes where people live across geographic space."
        ),
        (
            "What is a map?",
            "A representation of geographic or spatial information",
            ["A chemical equation", "A database password", "A biological cell"],
            "Maps represent geographic relationships, locations, and spatial information."
        ),
        (
            "What does physical geography primarily study?",
            "Natural features and processes of Earth's surface and environment",
            ["Only company finances", "Only literature", "Only programming languages"],
            "Physical geography examines natural features and processes such as landforms, climate, and water."
        ),
    ]

    q, a, d, e = rng.choice(cases)

    return make_question(
        domain="social_sciences",
        topic="Geography",
        subtopic="Geographic Fundamentals",
        difficulty=difficulty,
        question_text=rng.choice([
            q,
            "In geography, " + q[0].lower() + q[1:],
            "When analyzing spatial patterns, " + q[0].lower() + q[1:],
            "Which statement correctly describes the geographic concept? " + q,
            "A geography student is reviewing spatial information. " + q,
        ]),
        correct=a,
        distractors=d,
        explanation=e,
        topic_note=NOTES["Geography"],
        rng=rng,
    )


def generate_education(difficulty, rng):
    cases = [
        (
            "What is formative assessment primarily used for?",
            "Providing feedback during learning",
            ["Only issuing final certificates", "Replacing all teaching", "Measuring rainfall"],
            "Formative assessment provides information that can guide learning while instruction is ongoing."
        ),
        (
            "What is summative assessment?",
            "Assessment used to evaluate learning at the end of a period",
            ["A weather forecast", "A programming language", "A classroom decoration"],
            "Summative assessment evaluates achievement after a period of instruction."
        ),
        (
            "What is a learning objective?",
            "A statement describing an intended learning outcome",
            ["A school building", "A student's bank account", "A random question"],
            "Learning objectives specify what learners are expected to know or do."
        ),
    ]

    q, a, d, e = rng.choice(cases)

    return make_question(
        domain="social_sciences",
        topic="Education",
        subtopic="Learning and Assessment",
        difficulty=difficulty,
        question_text=rng.choice([
            q,
            "In educational practice, " + q[0].lower() + q[1:],
            "When reviewing assessment methods, " + q[0].lower() + q[1:],
            "Which statement correctly describes education practice? " + q,
            "A teacher is reviewing assessment concepts. " + q,
        ]),
        correct=a,
        distractors=d,
        explanation=e,
        topic_note=NOTES["Education"],
        rng=rng,
    )


def generate_communication(difficulty, rng):
    cases = [
        (
            "What is feedback in communication?",
            "Information that helps determine how a message was received or understood",
            ["A chemical reaction", "A type of database key", "A replacement for language"],
            "Feedback allows communicators to assess understanding and adjust messages."
        ),
        (
            "What is noise in communication?",
            "Anything that interferes with accurate transmission or interpretation of a message",
            ["Perfect understanding", "A learning objective", "A mathematical constant"],
            "Noise can be physical, semantic, psychological, or technological interference."
        ),
        (
            "Why does context matter in communication?",
            "It can influence how a message is interpreted",
            ["Context has no effect", "It changes gravity", "It determines CPU frequency"],
            "Context provides information that can affect meaning and interpretation."
        ),
    ]

    q, a, d, e = rng.choice(cases)

    return make_question(
        domain="social_sciences",
        topic="Communication",
        subtopic="Communication Fundamentals",
        difficulty=difficulty,
        question_text=rng.choice([
            q,
            "In communication theory, " + q[0].lower() + q[1:],
            "When analyzing a communication process, " + q[0].lower() + q[1:],
            "Which statement correctly describes communication? " + q,
            "A communication researcher is reviewing the process. " + q,
        ]),
        correct=a,
        distractors=d,
        explanation=e,
        topic_note=NOTES["Communication"],
        rng=rng,
    )


# ============================================================
# HUMANITIES
# ============================================================

def generate_history(difficulty, rng):
    cases = [
        (
            "What is a primary historical source?",
            "Evidence originating from the period or event being studied",
            ["A modern summary only", "A random mathematical equation", "A weather forecast"],
            "Primary sources originate from the historical period or event under investigation."
        ),
        (
            "What is chronology?",
            "The organization of events according to time",
            ["Classification by color", "Measurement of mass", "Analysis of computer code"],
            "Chronology arranges events in temporal order."
        ),
        (
            "What is a secondary historical source?",
            "A later interpretation or analysis of historical evidence",
            ["An artifact necessarily from the event", "A chemical reaction", "A weather instrument"],
            "Secondary sources interpret, analyze, or discuss primary evidence."
        ),
        (
            "Why is historical evidence important?",
            "It supports interpretations of past events and conditions",
            ["It guarantees one interpretation", "It removes the need for analysis", "It predicts every future event"],
            "Historical interpretations should be grounded in available evidence."
        ),
    ]

    q, a, d, e = rng.choice(cases)

    return make_question(
        domain="humanities",
        topic="History",
        subtopic="Historical Method",
        difficulty=difficulty,
        question_text=rng.choice([
            q,
            "In historical study, " + q[0].lower() + q[1:],
            "When evaluating historical evidence, " + q[0].lower() + q[1:],
            "Which statement correctly describes historical research? " + q,
            "A history student is evaluating sources. " + q,
        ]),
        correct=a,
        distractors=d,
        explanation=e,
        topic_note=NOTES["History"],
        rng=rng,
    )


def generate_philosophy(difficulty, rng):
    cases = [
        (
            "What does epistemology study?",
            "Knowledge and justified belief",
            ["Only economic markets", "Only biological cells", "Only architectural design"],
            "Epistemology is the branch of philosophy concerned with knowledge."
        ),
        (
            "What does ethics examine?",
            "Questions about moral conduct and values",
            ["Only planetary motion", "Only database storage", "Only geometry"],
            "Ethics examines questions concerning right action, values, duties, and moral reasoning."
        ),
        (
            "What does logic study?",
            "Principles of valid reasoning",
            ["Weather systems", "Chemical bonding", "Population density only"],
            "Logic studies the structure and validity of reasoning and arguments."
        ),
        (
            "What is an argument in philosophy?",
            "A set of premises offered in support of a conclusion",
            ["A disagreement necessarily involving anger", "A mathematical graph only", "A historical artifact"],
            "A philosophical argument contains premises intended to support a conclusion."
        ),
    ]

    q, a, d, e = rng.choice(cases)

    return make_question(
        domain="humanities",
        topic="Philosophy",
        subtopic="Philosophical Fundamentals",
        difficulty=difficulty,
        question_text=rng.choice([
            q,
            "In introductory philosophy, " + q[0].lower() + q[1:],
            "When examining philosophical concepts, " + q[0].lower() + q[1:],
            "Which statement correctly describes the philosophical concept? " + q,
            "A philosophy student is reviewing the concept. " + q,
        ]),
        correct=a,
        distractors=d,
        explanation=e,
        topic_note=NOTES["Philosophy"],
        rng=rng,
    )


def generate_language(difficulty, rng):
    cases = [
        (
            "What does syntax primarily concern?",
            "The structure and arrangement of words in sentences",
            ["The chemical composition of words", "The price of books", "The speed of speech only"],
            "Syntax concerns how words and phrases are structured into sentences."
        ),
        (
            "What does semantics concern?",
            "Meaning",
            ["Sentence temperature", "Physical distance only", "Computer memory"],
            "Semantics is concerned with meaning in language."
        ),
        (
            "Why can context affect meaning?",
            "The surrounding situation can influence interpretation",
            ["Meaning never depends on context", "Context changes gravity", "Context deletes grammar"],
            "Words and expressions can have different interpretations depending on context."
        ),
    ]

    q, a, d, e = rng.choice(cases)

    return make_question(
        domain="humanities",
        topic="Language",
        subtopic="Language Fundamentals",
        difficulty=difficulty,
        question_text=rng.choice([
            q,
            "In language study, " + q[0].lower() + q[1:],
            "When analyzing language, " + q[0].lower() + q[1:],
            "Which statement correctly describes the language concept? " + q,
            "A language student is reviewing linguistic concepts. " + q,
        ]),
        correct=a,
        distractors=d,
        explanation=e,
        topic_note=NOTES["Language"],
        rng=rng,
    )


def generate_literature(difficulty, rng):
    cases = [
        (
            "What is a theme in literature?",
            "A central idea or recurring concern explored by a work",
            ["The price of the book", "The author's age only", "The page count"],
            "A theme is a central idea, concern, or insight developed through a literary work."
        ),
        (
            "What does setting describe?",
            "The time and place in which a narrative occurs",
            ["Only the title", "Only the author's biography", "The number of chapters"],
            "Setting includes the temporal and geographic or social environment of a narrative."
        ),
        (
            "What is narrative perspective?",
            "The viewpoint from which a story is presented",
            ["The book's price", "The printing method", "The paper size"],
            "Narrative perspective concerns who tells or presents the story and from what viewpoint."
        ),
        (
            "What is characterization?",
            "The way a writer develops a character",
            ["The number of pages", "The book's publication cost", "The font size"],
            "Characterization includes techniques used to reveal and develop characters."
        ),
    ]

    q, a, d, e = rng.choice(cases)

    return make_question(
        domain="humanities",
        topic="Literature",
        subtopic="Literary Concepts",
        difficulty=difficulty,
        question_text=rng.choice([
            q,
            "In literary analysis, " + q[0].lower() + q[1:],
            "When interpreting a literary work, " + q[0].lower() + q[1:],
            "Which statement correctly describes the literary concept? " + q,
            "A literature student is analyzing a text. " + q,
        ]),
        correct=a,
        distractors=d,
        explanation=e,
        topic_note=NOTES["Literature"],
        rng=rng,
    )


def generate_art(difficulty, rng):
    cases = [
        (
            "What does composition refer to in visual art?",
            "The arrangement of elements within the artwork",
            ["The artist's bank account", "The artwork's weight only", "The room temperature"],
            "Composition concerns how visual elements are arranged within a work."
        ),
        (
            "What can contrast accomplish in an artwork?",
            "Make differences between visual elements more noticeable",
            ["Remove every visual distinction", "Guarantee historical accuracy", "Change the artist's age"],
            "Contrast emphasizes differences in properties such as lightness, size, or color."
        ),
        (
            "What does balance concern in visual composition?",
            "The distribution of visual weight",
            ["Only the price of materials", "Only the artwork's age", "The number of viewers"],
            "Balance concerns how visual weight is distributed across a composition."
        ),
    ]

    q, a, d, e = rng.choice(cases)

    return make_question(
        domain="humanities",
        topic="Art",
        subtopic="Visual Art Concepts",
        difficulty=difficulty,
        question_text=rng.choice([
            q,
            "In visual-art analysis, " + q[0].lower() + q[1:],
            "When examining a composition, " + q[0].lower() + q[1:],
            "Which statement correctly describes visual-art practice? " + q,
            "An art student is analyzing a composition. " + q,
        ]),
        correct=a,
        distractors=d,
        explanation=e,
        topic_note=NOTES["Art"],
        rng=rng,
    )


def generate_ethics(difficulty, rng):
    cases = [
        (
            "What is an ethical dilemma?",
            "A situation involving competing moral considerations",
            ["A simple arithmetic operation", "A weather forecast", "A database index"],
            "An ethical dilemma involves competing values, duties, or principles that make a decision morally complex."
        ),
        (
            "Why is ethical reasoning important?",
            "It helps evaluate actions using relevant moral principles and consequences",
            ["It guarantees everyone agrees", "It eliminates all uncertainty", "It replaces factual evidence"],
            "Ethical reasoning provides a structured way to examine competing moral considerations."
        ),
        (
            "What is a conflict of values?",
            "A situation in which important values point toward different choices",
            ["A programming syntax error", "A chemical reaction", "A map projection"],
            "Conflicts of values occur when two or more valued principles support different courses of action."
        ),
    ]

    q, a, d, e = rng.choice(cases)

    return make_question(
        domain="humanities",
        topic="Ethics",
        subtopic="Ethical Reasoning",
        difficulty=difficulty,
        question_text=rng.choice([
            q,
            "In applied ethics, " + q[0].lower() + q[1:],
            "When evaluating a moral decision, " + q[0].lower() + q[1:],
            "Which statement correctly describes ethical reasoning? " + q,
            "A student is analyzing an ethical situation. " + q,
        ]),
        correct=a,
        distractors=d,
        explanation=e,
        topic_note=NOTES["Ethics"],
        rng=rng,
    )


# ============================================================
# GENERATOR REGISTRY
# ============================================================

GENERATORS = {

    # Mathematics
    ("mathematics", "Percentage"): generate_percentage,
    ("mathematics", "Ratio and Proportion"): generate_ratio,
    ("mathematics", "Probability"): generate_probability,
    ("mathematics", "Algebra"): generate_algebra,
    ("mathematics", "Statistics"): generate_statistics,
    ("mathematics", "Geometry"): generate_geometry,

    # Computational
    ("computational_sciences", "Algorithms"): generate_algorithms,
    ("computational_sciences", "Data Structures"): generate_data_structures,
    ("computational_sciences", "Databases"): generate_databases,
    ("computational_sciences", "Computer Networks"): generate_networks,
    ("computational_sciences", "Operating Systems"): generate_os,
    ("computational_sciences", "Artificial Intelligence"): generate_ai,

    # Natural sciences
    ("natural_sciences", "Physics"): generate_physics,
    ("natural_sciences", "Chemistry"): generate_chemistry,
    ("natural_sciences", "Biology"): generate_biology,
    ("natural_sciences", "Earth Science"): generate_earth,
    ("natural_sciences", "Astronomy"): generate_astronomy,
    ("natural_sciences", "Ecology"): generate_ecology,

    # Engineering
    ("engineering", "Electrical Engineering"): generate_electrical,
    ("engineering", "Mechanical Engineering"): generate_mechanical,
    ("engineering", "Civil Engineering"): generate_civil,
    ("engineering", "Engineering Materials"): generate_materials,
    ("engineering", "Control Systems"): generate_control,
    ("engineering", "Engineering Economics"): generate_engineering_economics,

    # Business
    ("business_administration", "Accounting"): generate_accounting,
    ("business_administration", "Marketing"): generate_marketing,
    ("business_administration", "Management"): generate_management,
    ("business_administration", "Finance"): generate_finance,
    ("business_administration", "Entrepreneurship"): generate_entrepreneurship,
    ("business_administration", "Operations"): generate_operations,

    # Economics
    ("economics", "Microeconomics"): generate_microeconomics,
    ("economics", "Macroeconomics"): generate_macro,
    ("economics", "Elasticity"): generate_elasticity,
    ("economics", "Market Structures"): generate_market_structures,
    ("economics", "Public Economics"): generate_public_economics,
    ("economics", "International Economics"): generate_international,

    # Social sciences
    ("social_sciences", "Psychology"): generate_psychology,
    ("social_sciences", "Sociology"): generate_sociology,
    ("social_sciences", "Political Science"): generate_political,
    ("social_sciences", "Geography"): generate_geography,
    ("social_sciences", "Education"): generate_education,
    ("social_sciences", "Communication"): generate_communication,

    # Humanities
    ("humanities", "History"): generate_history,
    ("humanities", "Philosophy"): generate_philosophy,
    ("humanities", "Language"): generate_language,
    ("humanities", "Literature"): generate_literature,
    ("humanities", "Art"): generate_art,
    ("humanities", "Ethics"): generate_ethics,
}


# ============================================================
# DIFFICULTY PLAN
# ============================================================

DIFFICULTY_TARGET = {
    "easy": 1700,
    "medium": 1700,
    "hard": 1600,
}

DOMAIN_TARGET = {
    domain: 625
    for domain in TOPICS
}


def difficulty_adjustment(q, difficulty, rng):
    """
    Adds difficulty through reasoning/context without changing
    the underlying verified answer.
    """

    if difficulty == "easy":
        return q

    if difficulty == "medium":
        q["question_text"] = (
            rng.choice([
                "Choose the best answer. ",
                "Based on the information given, ",
                "After applying the relevant principle, ",
                "Which option follows from the stated information? ",
                "Using the concept described in the question, ",
            ])
            + q["question_text"]
        )

    else:
        q["question_text"] = (
            rng.choice([
                "A careful analysis is required. ",
                "Consider the underlying principle before answering. ",
                "An analyst is evaluating the following situation. ",
                "Use the relevant concept rather than relying on intuition. ",
                "A student is comparing the possible interpretations. ",
            ])
            + q["question_text"]
        )

    return q


# ============================================================
# VALIDATION
# ============================================================

def validate_question(q):
    errors = []

    required = [
        "domain",
        "topic",
        "subtopic",
        "difficulty",
        "question_text",
        "options",
        "correct_answer",
        "explanation",
        "topic_note",
    ]

    for field in required:
        if not q.get(field):
            errors.append(f"missing:{field}")

    if len(q.get("options", [])) != 4:
        errors.append("options_not_4")

    if len(set(x.strip().lower() for x in q.get("options", []))) != 4:
        errors.append("duplicate_options")

    if q.get("correct_answer") not in q.get("options", []):
        errors.append("correct_answer_not_in_options")

    if len(q.get("question_text", "")) < 20:
        errors.append("question_too_short")

    if len(q.get("explanation", "")) < 20:
        errors.append("explanation_too_short")

    note = q.get("topic_note", {})

    if not note.get("summary"):
        errors.append("missing_topic_summary")

    if not note.get("key_points"):
        errors.append("missing_topic_key_points")

    if "formula" not in note:
        errors.append("missing_topic_formula_field")

    # Prevent answer appearing trivially in the question.
    q_text = q.get("question_text", "").lower()

    # Only reject long answer strings that are literally embedded.
    answer = q.get("correct_answer", "").lower()

    if len(answer) > 8 and answer in q_text:
        errors.append("answer_leaked_in_question")

    return errors


# ============================================================
# MAIN FACTORY
# ============================================================

def generate_bank(total=5000, seed=20260915):
    rng = random.Random(seed)

    # Balanced domain allocation.
    domain_order = list(TOPICS.keys())

    # Difficulty allocation.
    difficulties = (
        ["easy"] * DIFFICULTY_TARGET["easy"]
        + ["medium"] * DIFFICULTY_TARGET["medium"]
        + ["hard"] * DIFFICULTY_TARGET["hard"]
    )

    rng.shuffle(difficulties)

    # Domain allocation.
    domains = []

    for domain in domain_order:
        domains.extend([domain] * DOMAIN_TARGET[domain])

    rng.shuffle(domains)

    questions = []
    fingerprints = set()
    templates = Counter()
    concept_counts = Counter()

    max_attempts = total * 40
    attempts = 0

    while len(questions) < total and attempts < max_attempts:

        attempts += 1

        domain = domains[len(questions)]
        difficulty = difficulties[len(questions)]

        topic = rng.choice(TOPICS[domain])

        generator = GENERATORS[(domain, topic)]

        try:
            q = generator(difficulty, rng)

            if q is None:
                continue

            q = difficulty_adjustment(q, difficulty, rng)

            errors = validate_question(q)

            if errors:
                continue

            fp = fingerprint(
                q["question_text"],
                q["options"],
                q["correct_answer"],
            )

            if fp in fingerprints:
                continue

            # Add internal metadata.
            q["question_data"]["generator"] = "general_academic_factory_v2"
            q["question_data"]["original"] = True

            fingerprints.add(fp)

            q["fingerprint"] = fp

            questions.append(q)

            templates[normalized_template(q["question_text"])] += 1
            concept_counts[(domain, topic)] += 1

            if len(questions) % 250 == 0:
                print(
                    f"Generated {len(questions)}/{total} | "
                    f"attempts={attempts}"
                )

        except Exception:
            continue

    if len(questions) < total:
        raise RuntimeError(
            f"Only generated {len(questions)}/{total} "
            f"after {attempts} attempts."
        )

    # Write JSONL.
    if BANK.exists():
        BANK.unlink()

    with BANK.open("w", encoding="utf-8") as f:
        for index, q in enumerate(questions, start=1):

            record = {
                "id": f"GA-{index:05d}",
                **q,
            }

            f.write(
                json.dumps(
                    record,
                    ensure_ascii=False,
                )
                + "\n"
            )

    return questions, templates, concept_counts


# ============================================================
# QA
# ============================================================

def run_qa(questions, templates, concept_counts):

    errors = []
    fingerprints = []
    normalized = []

    domain_counts = Counter()
    difficulty_counts = Counter()
    topic_counts = Counter()

    for i, q in enumerate(questions, start=1):

        errs = validate_question(q)

        if errs:
            errors.append(
                {
                    "index": i,
                    "errors": errs,
                }
            )

        fp = q.get("fingerprint")

        if not fp:
            errors.append(
                {
                    "index": i,
                    "errors": ["missing_fingerprint"],
                }
            )
        else:
            fingerprints.append(fp)

        normalized.append(
            normalized_template(q["question_text"])
        )

        domain_counts[q["domain"]] += 1
        difficulty_counts[q["difficulty"]] += 1
        topic_counts[(q["domain"], q["topic"])] += 1

    duplicate_fps = len(fingerprints) - len(set(fingerprints))

    repeated_templates = {
        k: v
        for k, v in templates.items()
        if v > 1
    }

    # A template occurring hundreds of times is a strong warning.
    max_template_repetition = max(
        templates.values()
    ) if templates else 0

    report = {
        "total": len(questions),
        "exact_unique": len(set(fingerprints)),
        "exact_duplicates": duplicate_fps,
        "unique_normalized_templates": len(set(normalized)),
        "repeated_normalized_templates": len(repeated_templates),
        "max_template_repetition": max_template_repetition,
        "domains": dict(domain_counts),
        "difficulty": dict(difficulty_counts),
        "topics": {
            f"{d}::{t}": c
            for (d, t), c in sorted(topic_counts.items())
        },
        "validation_errors": len(errors),
        "sample_errors": errors[:20],
        "status": (
            "PASS"
            if (
                len(questions) == 5000
                and len(set(fingerprints)) == 5000
                and not errors
                and max_template_repetition <= 30
            )
            else "REVIEW"
        ),
    }

    with REPORT.open("w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)

    return report


# ============================================================
# CLI
# ============================================================

if __name__ == "__main__":

    print("=" * 70)
    print("GENERAL ACADEMIC QUESTION FACTORY v2")
    print("=" * 70)

    questions, templates, concept_counts = generate_bank(
        total=5000,
        seed=20260915,
    )

    report = run_qa(
        questions,
        templates,
        concept_counts,
    )

    print()
    print("=" * 70)
    print("GENERATION COMPLETE")
    print("=" * 70)

    print(json.dumps(report, indent=2, ensure_ascii=False))

    print()
    print(f"Bank: {BANK}")
    print(f"QA report: {REPORT}")
    print(f"Unique templates: {report['unique_normalized_templates']}")
    print(f"Max template repetition: {report['max_template_repetition']}")

    if report["status"] != "PASS":
        raise SystemExit(
            "GENERAL ACADEMIC QA DID NOT PASS."
        )
