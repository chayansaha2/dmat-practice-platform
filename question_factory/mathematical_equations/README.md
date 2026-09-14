# Mathematical Equation Question Factory

Deterministic generator for original dMAT-style mathematical equation questions.

Pipeline:

Generation
→ SymPy verification
→ Correctness validation
→ Difficulty validation
→ Option generation
→ Uniqueness
→ JSONL storage

Source constraints used:

- systems of equations
- unique solution
- integer solution values
- values from 1–20

This project does not copy official questions or diagrams.
