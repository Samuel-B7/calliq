
# Evaluation automatique de la qualite d'extraction de Claude sur un jeu de cas.
# Pour chaque champ suivi, la valeur predite est normalisee puis comparee au resultat attendu.
import json
from pathlib import Path

from app.services.llm_analysis import analyze_call


# Chemin du jeu de cas relatif a la racine depuis laquelle le script est execute.
DATASET_PATH = Path("data/evaluation/cases.json")

FIELDS_TO_EVALUATE = [
    "intent",
    "location",
    "budget",
    "currency",
    "callback_requested",
]


def normalize(value):
    """
    Normalise une valeur avant comparaison.

    Les chaines sont espacees proprement puis transformees en minuscules.
    Les valeurs numeriques ou autres restent inchangees.
    """
    if isinstance(value, str):
        return value.strip().lower()
    return value


def main():
    """
    Execute l'evaluation complete et affiche les resultats pour chaque champ.

    Les compteurs separent les predictions correctes du nombre total de predictions.
    L'exactitude globale est calculee a partir de toutes les predictions combinees.
    """
    cases = json.loads(
        DATASET_PATH.read_text(encoding="utf-8")
    )

    results = {
        field: {"correct": 0, "total": 0}
        for field in FIELDS_TO_EVALUATE
    }

    print("\n========== EXTRACTION EVALUATION ==========\n")

    for case in cases:
        print(f"Evaluating {case['id']}...")

        analysis = analyze_call(case["transcript"])
        actual = analysis.model_dump()

        for field in FIELDS_TO_EVALUATE:
            expected_value = case["expected"][field]
            actual_value = actual[field]

            is_correct = (
                normalize(actual_value)
                == normalize(expected_value)
            )

            results[field]["total"] += 1

            if is_correct:
                results[field]["correct"] += 1
            else:
                print(
                    f"  MISMATCH - {field}: "
                    f"expected={expected_value!r}, "
                    f"actual={actual_value!r}"
                )

    print("\n========== EVALUATION RESULTS ==========\n")

    total_correct = 0
    total_predictions = 0

    for field, metrics in results.items():
        correct = metrics["correct"]
        total = metrics["total"]
        accuracy = correct / total * 100

        total_correct += correct
        total_predictions += total

        print(
            f"{field:20} "
            f"{correct}/{total} "
            f"({accuracy:.1f}%)"
        )

    overall_accuracy = (
        total_correct / total_predictions * 100
    )

    print("\n----------------------------------------")
    print(f"Overall accuracy: {overall_accuracy:.1f}%")
    print("----------------------------------------")


if __name__ == "__main__":
    main()
