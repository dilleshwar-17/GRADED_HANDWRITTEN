"""
Pilot Test: Process 5 students with PDF rendering to images first.

This version renders PDF pages as images using PyMuPDF, then passes to Tesseract.
"""

import os, json, sys
from engines.tesseract import TesseractEngine
import fitz  # PyMuPDF

os.chdir("C:\\Users\\srira\\OneDrive\\Desktop\\aireadyschool\\graded_handwritten")

# PDFs are named Student_1.pdf through Student_50.pdf
pilot_students = [1, 2, 3, 4, 5]  # Student_1 through Student_5

engine = TesseractEngine()

print("=" * 70)
print("PILOT TEST: 5 STUDENT HANDWRITTEN EVALUATION (with PDF rendering)")
print("=" * 70)

results = []

for student_num in pilot_students:
    sid = f"Student_{student_num}"
    print("_" * 50)
    print(f"Processing student: {sid}")
    print("_" * 50)
    
    pdf_path = f"data/dataset/Student_Pdf/{sid}.pdf"
    
    if not os.path.exists(pdf_path):
        print(f"PDF not found: {pdf_path}")
        results.append({
            "student_id": sid,
            "status": "PDF_NOT_FOUND",
            "error": f"PDF {sid}.pdf not found"
        })
        continue
    
    # Render PDF page as image using PyMuPDF
    try:
        doc = fitz.open(pdf_path)
        page = doc[0]  # First page
        # Render page at 150 DPI (good balance for OCR)
        pix = page.get_pixmap(dpi=150)
        img_data = pix.tobytes("png")
        
        # Save temp image for Tesseract
        import tempfile
        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
            tmp.write(img_data)
            temp_img_path = tmp.name
        
        # Now run Tesseract on the image
        run_results = {
            "student_id": sid,
            "page_count": doc.page_count,
            "outputs": {},
            "grading": {"status": "pending"},
            "errors": []
        }
        
        for lang in ["en", "tam", "ben", "hin", "tel"]:
            try:
                result = engine.process_image(temp_img_path, languages=[lang])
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
        
        doc.close()
        
        # Print summary
        langs_with_text = [l for l, o in run_results["outputs"].items() if o["transcription"]]
        print(f"  Page count: {run_results['page_count']}")
        if langs_with_text:
            print(f"  Languages with text: {', '.join(langs_with_text)}")
            best_conf = max([run_results["outputs"][l]["confidence"] for l in langs_with_text])
            print(f"  Best confidence: {best_conf:.2f}")
            print(f"  Sample transcription (en): {run_results['outputs']['en']['transcription'][:50]}")
        else:
            print(f"  No text detected in any of 5 languages")
        if run_results["errors"]:
            print(f"  Errors: {run_results['errors'][:2]}")  # Show first 2 errors
            
    except Exception as e:
        print(f"  Error processing PDF: {type(e).__name__}: {str(e)[:100]}")
        results.append({
            "student_id": sid,
            "status": "ERROR",
            "error": str(e)
        })

# Summary
print("\n" + "=" * 70)
print("PILOT TEST SUMMARY")
print("=" * 70)
processed = [r for r in results if r.get("status") not in ["PDF_NOT_FOUND", "ERROR"]]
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