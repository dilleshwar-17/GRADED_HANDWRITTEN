"""
Pilot Test: Process 5 representative students from the dataset.

PDFs are named Student_1.pdf through Student_50.pdf (anonymized names matching Teacher CSV).
"""

import os, json, csv
from engines.tesseract import TesseractEngine

os.chdir("C:\\Users\\srira\\OneDrive\\Desktop\\aireadyschool\\graded_handwritten")

# PDFs are named Student_1.pdf through Student_50.pdf (matching Teacher CSV)
pilot_students = [1, 2, 3, 4, 5]  # Student_1 through Student_5

engine = TesseractEngine()

print("=" * 70)
print("PILOT TEST: 5 STUDENT HANDWRITTEN EVALUATION")
print("=" * 70)

results = []

for student_num in pilot_students:
    sid = f"Student_{student_num}"
    print("_" * 50)
    print(f"Processing student: {sid}")
    print("_" * 50)
    
    # Construct PDF path
    pdf_path = f"data/dataset/Student_Pdf/{sid}.pdf"
    
    if not os.path.exists(pdf_path):
        print(f"PDF not found: {pdf_path}")
        results.append({
            "student_id": sid,
            "status": "PDF_NOT_FOUND",
            "error": f"PDF {sid}.pdf not found"
        })
        continue
    
    # Run Tesseract OCR with all 5 languages
    run_results = {
        "student_id": sid,
        "page_count": 0,
        "languages_tested": ["en", "tam", "ben", "hin", "tel"],
        "outputs": {},
        "grading": {"status": "pending"},
        "errors": []
    }
    
    # Run OCR for each language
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
    
    # Determine page count
    try:
        import fitz as fitz_tmp
        doc = fitz_tmp.open(pdf_path)
        run_results["page_count"] = doc.page_count
        doc.close()
    except Exception:
        run_results["page_count"] = "unknown"
    
    results.append(run_results)
    
    # Print summary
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

# Summary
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