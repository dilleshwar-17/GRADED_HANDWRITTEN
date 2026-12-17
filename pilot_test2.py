"""
Pilot Test: Process 5 representative students from the dataset.

Uses absolute paths to avoid working directory issues.
"""

import os, json, csv
from engines.tesseract import TesseractEngine

# Absolute paths
STUDENT_PDF_DIR = r"C:\Users\srira\OneDrive\Desktop\aireadyschool\graded_handwritten\data\dataset\Student_Pdf"

engine = TesseractEngine()

print("=" * 70)
print("PILOT TEST: 5 STUDENT HANDWRITTEN EVALUATION")
print("=" * 70)

results = []

# Selected PDF IDs from file.txt
pilot_students = [
    "1101901107",
    "1101901111",
    "1101901114",
    "1101901109",
    "1101901108",
]

for sid in pilot_students:
    pdf_path = os.path.join(STUDENT_PDF_DIR, f"{sid}.pdf")
    print("_" * 50)
    print(f"Processing student: {sid}")
    print("_" * 50)
    
    if not os.path.exists(pdf_path):
        print(f"PDF not found: {pdf_path}")
        results.append({
            "student_id": sid,
            "status": "PDF_NOT_FOUND",
            "error": f"PDF {sid}.pdf not found"
        })
        continue
    
    run_results = {
        "student_id": sid,
        "page_count": 0,
        "languages_tested": ["en", "tam", "ben", "hin", "tel"],
        "outputs": {},
        "grading": {"status": "pending"},
        "errors": []
    }
    
    for lang in ["en", "tam", "ben", "hin", "tel"]:
        try:
            result = engine.process_image(pdf_path, languages=[lang])
            run_results["outputs"][lang] = {
                "transcription": result.transcription,
                "confidence": result.confidence_score,
                "processing_time_ms": result.processing_time_ms,
                "language": result.language,
                "error": result.error
            }
            if result.error:
                run_results["errors"].append(f"{lang}: {result.error}")
        except Exception as e:
            run_results["outputs"][lang] = {
                "transcription": "",
                "confidence": 0.0,
                "processing_time_ms": 0,
                "language": lang,
                "error": str(e)
            }
            run_results["errors"].append(f"{lang}: {str(e)}")
    
    try:
        import fitz as fitz_tmp
        doc = fitz_tmp.open(pdf_path)
        run_results["page_count"] = doc.page_count
        doc.close()
    except Exception:
        run_results["page_count"] = "unknown"
    
    results.append(run_results)
    
    langs_with_text = [l for l, o in run_results["outputs"].items() if o["transcription"]]
    print(f"  Page count: {run_results['page_count']}")
    if langs_with_text:
        print(f"  Languages with text: {', '.join(langs_with_text)}")
        best_conf = max([run_results["outputs"][l]["confidence"] for l in langs_with_text])
        print(f"  Best confidence: {best_conf:.2f}")
    else:
        print(f"  No text detected in any of 5 languages")
    if run_results["errors"]:
        print(f"  Errors: {run_results['errors']}")

print("\n" + "=" * 70)
print("PILOT TEST SUMMARY")
print("=" * 70)
processed = [r for r in results if r["status"] != "PDF_NOT_FOUND"]
print(f"Students processed: {len(processed)}")
for r in processed:
    langs_with_text = [l for l, o in r["outputs"].items() if o["transcription"]]
    if langs_with_text:
        print(f"  {r['student_id']}: {len(langs_with_text)}/5 languages had text, best confidence: {max([r['outputs'][l]['confidence'] for l in langs_with_text]):.2f}")
    else:
        print(f"  {r['student_id']}: no text detected in any language")

with open("evaluation\\pilot_results.json", "w") as f:
    json.dump(results, f, indent=2)

print(f"\nPilot results saved to evaluation\\pilot_results.json")