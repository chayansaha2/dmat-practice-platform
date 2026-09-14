from pathlib import Path

files = [
    "README.md",
    "latin_generator.py",
    "latin_solver.py",
    "latin_validator.py",
    "option_generator.py",
    "uniqueness.py",
    "difficulty_validator.py",
    "pipeline.py",
    "bank_generator.py",
    "bank_analyzer.py",
    "latin_master_qa.py",
]

print("Latin Square Factory files:")
for file in files:
    path = Path(file)
    print(
        f"{'[OK]' if path.exists() else '[MISSING]'} "
        f"{path}"
    )
