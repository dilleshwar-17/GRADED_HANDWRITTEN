import csv
import os

# Read Student_MCQ.csv
print("=== Student_MCQ.csv ===")
with open(os.path.join('data', 'dataset', 'Student_MCQ.csv'), 'r') as f:
    reader = csv.reader(f)
    headers = next(reader)
    print(f"Headers: {headers}")
    for i, row in enumerate(reader):
        if i < 3:
            print(f"Row {i}: {row}")
        else:
            break

# Read Teacher_manual_marks_Anonymized.csv
print("\n=== Teacher_manual_marks_Anonymized.csv ===")
with open(os.path.join('data', 'dataset', 'Teacher_manual_marks_Anonymized.csv'), 'r') as f:
    reader = csv.reader(f)
    headers = next(reader)
    print(f"Headers: {headers}")
    for i, row in enumerate(reader):
        if i < 3:
            print(f"Row {i}: {row}")
        else:
            break

# Count files
student_pdf_dir = os.path.join('data', 'dataset', 'Student_Pdf')
corrected_pdf_dir = os.path.join('data', 'dataset', 'Corrected_Pdf')
print(f"\nStudent PDFs: {len(os.listdir(student_pdf_dir))}")
print(f"Corrected PDFs: {len(os.listdir(corrected_pdf_dir))}")

# Read answer key
print("\n=== Answer Key (first 5 lines) ===")
with open(os.path.join('data', 'dataset', 'answerkey.txt'), 'r') as f:
    for i, line in enumerate(f):
        if i < 5:
            print(line.strip())
        else:
            break
