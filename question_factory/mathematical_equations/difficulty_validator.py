def calculate_difficulty(question):
    coefficients = question["coefficients"]

    # Each row is:
    # [coefficient_1, coefficient_2, ..., coefficient_n, RHS]
    #
    # We exclude the final RHS value and evaluate
    # every variable coefficient.

    values = []

    for row in coefficients:
        if len(row) < 2:
            continue

        variable_coefficients = row[:-1]

        values.extend(
            abs(value)
            for value in variable_coefficients
        )

    if not values:
        raise ValueError(
            "No coefficient values found"
        )

    maximum = max(values)
    diversity = len(set(values))

    # Easy:
    # Small coefficients with limited variety.
    if maximum <= 3 and diversity <= 3:
        return "easy"

    # Medium:
    # Moderate coefficient size.
    if maximum <= 8:
        return "medium"

    # Hard:
    # Larger or more complex coefficients.
    return "hard"


def validate_difficulty(question):
    declared = question["difficulty"]
    calculated = calculate_difficulty(question)

    order = {
        "easy": 0,
        "medium": 1,
        "hard": 2
    }

    distance = abs(
        order[declared] - order[calculated]
    )

    return distance <= 1, calculated
