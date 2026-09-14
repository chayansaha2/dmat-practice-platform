def calculate_difficulty(question):
    coefficients = question["coefficients"]

    values = []

    for a, b, _ in coefficients:
        values.extend([abs(a), abs(b)])

    maximum = max(values)
    diversity = len(set(values))

    if maximum <= 3 and diversity <= 3:
        return "easy"

    if maximum <= 8:
        return "medium"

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
