
# Script manuel permettant de tester l'analyse Claude sur un appel echantillon.
# Il execute l'extraction structuree puis applique les regles de score commerciales.
from pathlib import Path

from app.services.llm_analysis import analyze_call
from app.services.lead_scoring import calculate_lead_score


# Le fichier est lu depuis la racine du projet en encodage UTF-8.
transcript_path = Path("data/samples/call_001.txt")
transcript = transcript_path.read_text(encoding="utf-8")

# Step 1: Extract structured information with Claude
analysis = analyze_call(transcript)

# Step 2: Calculate the lead score with Python
lead_score = calculate_lead_score(analysis)

print("\n========== CALL ANALYSIS ==========\n")
print(analysis.model_dump_json(indent=2))

print("\n========== LEAD SCORE ==========\n")
print(lead_score.model_dump_json(indent=2))
