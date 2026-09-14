from build_general_academic import generate_bank, run_qa


if __name__ == "__main__":
    questions, templates, concept_counts = generate_bank(
        total=5000,
        seed=20260915,
    )

    report = run_qa(
        questions,
        templates,
        concept_counts,
    )

    print("\n" + "=" * 70)
    print("GENERAL ACADEMIC BANK")
    print("=" * 70)
    print(f"Total questions       : {report['total']}")
    print(f"Exact unique          : {report['exact_unique']}")
    print(f"Exact duplicates      : {report['exact_duplicates']}")
    print(f"Unique templates      : {report['unique_normalized_templates']}")
    print(f"Repeated templates    : {report['repeated_normalized_templates']}")
    print(f"Max template repeat   : {report['max_template_repetition']}")
    print(f"Validation errors     : {report['validation_errors']}")
    print(f"STATUS                : {report['status']}")

    print("\nDifficulty:")
    for k, v in report["difficulty"].items():
        print(f"  {k}: {v}")

    print("\nDomains:")
    for k, v in report["domains"].items():
        print(f"  {k}: {v}")

    print("\nBank generated successfully.")
