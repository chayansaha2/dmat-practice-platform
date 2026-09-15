from dataclasses import dataclass
from typing import Dict, List, Tuple


@dataclass
class EquationQuestion:
    difficulty: str
    equations: List[str]
    variables: List[str]
    solution: Dict[str, int]
    options: List[str]
    correct_answer: str


import random
import sympy as sp


class EquationFactory:

    def __init__(self, seed: int | None = None):
        self.random = random.Random(seed)

        self.variables = [
            sp.Symbol("A"),
            sp.Symbol("B"),
            sp.Symbol("C"),
        ]

    def solve_system(
        self,
        equations: List[sp.Eq],
    ) -> Dict[str, int]:
        solution = sp.solve(
            equations,
            self.variables,
            dict=True,
        )

        if len(solution) != 1:
            raise ValueError("System must have exactly one solution.")

        result = solution[0]

        values = {
            str(variable): int(result[variable])
            for variable in self.variables
            if variable in result
        }

        if len(values) != len(self.variables):
            raise ValueError("Not all variables have a solution.")

        if not all(1 <= value <= 20 for value in values.values()):
            raise ValueError("Solution must contain integers from 1 to 20.")

        return values
