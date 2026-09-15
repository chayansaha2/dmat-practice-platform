from pathlib import Path
import random
import html

from dmat_style_factory import generate_question


OUT = Path(__file__).parent / "preview.html"


QUESTIONS = [
    ("EASY", 2026091501),
    ("MEDIUM", 2026091502),
    ("HARD", 2026091503),
]


def card(svg):
    return f"""
    <div class="matrix">
        {svg}
    </div>
    """


sections = []


for difficulty, seed in QUESTIONS:

    q = generate_question(
        seed=seed,
        difficulty=difficulty.lower(),
    )

    observed = "".join(
        card(svg)
        for svg in q["observed_matrices"]
    )

    option_cards = []

    for letter, option in q["options"].items():

        option_cards.append(
            f"""
            <div class="option">
                <div class="option-title">
                    Option {letter}
                </div>

                <div class="pair">
                    {card(option["matrix_5"])}
                    <div class="arrow">→</div>
                    {card(option["matrix_6"])}
                </div>
            </div>
            """
        )

    rules = "<br>".join(
        f"Figure {i + 1}: "
        f"<strong>{html.escape(rule['kind'])}</strong>"
        for i, rule in enumerate(q["rules"])
    )

    sections.append(
        f"""
        <section>

            <div class="difficulty">
                {difficulty}
            </div>

            <h1>
                Continue the figure sequence
            </h1>

            <p class="instruction">
                Study the four matrices and determine
                what the next two matrices should look like.
            </p>

            <div class="sequence">
                {observed}

                <div class="big-arrow">→</div>

                <div class="question-mark">
                    ?
                </div>

                <div class="big-arrow">→</div>

                <div class="question-mark">
                    ?
                </div>
            </div>

            <div class="info">
                <span>
                    Figures: {q["figure_count"]}
                </span>

                <span>
                    Answer choices: 6
                </span>

                <span>
                    Correct: {q["correct_answer"]}
                </span>
            </div>

            <div class="rules">
                <strong>Generator rules used:</strong><br>
                {rules}
            </div>

            <h2>
                Choose the correct pair
            </h2>

            <div class="options">
                {"".join(option_cards)}
            </div>

        </section>
        """
    )


html_page = f"""
<!DOCTYPE html>
<html>
<head>

<meta charset="UTF-8">

<title>dMAT Figure Sequence Preview</title>

<style>

* {{
    box-sizing: border-box;
}}

body {{
    margin: 0;
    padding: 40px;

    font-family:
        Inter,
        Arial,
        sans-serif;

    background: #f3f4f6;
    color: #111827;
}}

header {{
    max-width: 1200px;
    margin: auto auto 40px auto;
}}

header h1 {{
    margin: 0 0 8px 0;
    font-size: 32px;
}}

header p {{
    color: #4b5563;
}}

section {{
    max-width: 1200px;
    margin: 0 auto 60px auto;

    background: white;

    padding: 35px;

    border-radius: 18px;

    box-shadow:
        0 8px 30px rgba(0,0,0,.08);
}}

.difficulty {{
    display: inline-block;

    padding: 7px 14px;

    border-radius: 999px;

    background: #111827;
    color: white;

    font-weight: 700;
    font-size: 13px;

    letter-spacing: .08em;
}}

h1 {{
    margin-top: 18px;
}}

.instruction {{
    color: #4b5563;
    font-size: 17px;
}}

.sequence {{
    display: flex;

    align-items: center;
    justify-content: center;

    gap: 12px;

    margin: 35px 0;

    overflow-x: auto;
}}

.matrix {{
    width: 130px;
    min-width: 130px;
    height: 130px;

    border: 2px solid #d1d5db;

    border-radius: 10px;

    background: white;

    display: flex;
    align-items: center;
    justify-content: center;
}}

.matrix svg {{
    width: 120px;
    height: 120px;
}}

.big-arrow {{
    font-size: 28px;
    color: #6b7280;
}}

.question-mark {{
    width: 130px;
    min-width: 130px;
    height: 130px;

    border: 2px dashed #9ca3af;

    border-radius: 10px;

    display: flex;
    align-items: center;
    justify-content: center;

    font-size: 50px;
    color: #6b7280;
}}

.info {{
    display: flex;
    gap: 25px;

    padding: 15px;

    background: #f9fafb;

    border-radius: 10px;

    color: #374151;

    margin-bottom: 20px;
}}

.rules {{
    padding: 15px;

    background: #f9fafb;

    border-left: 4px solid #111827;

    margin-bottom: 30px;

    line-height: 1.8;
}}

h2 {{
    margin-top: 30px;
}}

.options {{
    display: grid;

    grid-template-columns:
        repeat(2, minmax(0, 1fr));

    gap: 20px;
}}

.option {{
    border: 2px solid #e5e7eb;

    border-radius: 14px;

    padding: 18px;

    transition: .15s;
}}

.option:hover {{
    border-color: #111827;
}}

.option-title {{
    font-weight: 800;

    margin-bottom: 15px;
}}

.pair {{
    display: flex;

    align-items: center;
    justify-content: center;

    gap: 10px;
}}

.pair .matrix {{
    width: 120px;
    min-width: 120px;
    height: 120px;
}}

.pair .matrix svg {{
    width: 110px;
    height: 110px;
}}

.arrow {{
    color: #6b7280;
    font-size: 22px;
}}

@media(max-width: 800px) {{

    body {{
        padding: 15px;
    }}

    section {{
        padding: 20px;
    }}

    .options {{
        grid-template-columns: 1fr;
    }}

    .sequence {{
        justify-content: flex-start;
    }}

}}

</style>

</head>

<body>

<header>

<h1>
dMAT Figure Sequence — Pattern Preview
</h1>

<p>
Original generated reasoning questions.
This preview is for quality inspection before
production-bank generation.
</p>

</header>

{"".join(sections)}

</body>
</html>
"""


OUT.write_text(
    html_page,
    encoding="utf-8",
)

print()
print("=" * 70)
print("PREVIEW CREATED")
print("=" * 70)
print()
print(OUT)
print()
print("Open preview.html in your browser.")
print()
