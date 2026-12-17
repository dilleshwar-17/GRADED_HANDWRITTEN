import csv, os

os.chdir("C:\\Users\\srira\\OneDrive\\Desktop\\aireadyschool\\graded_handwritten")

# Inspect Student_MCQ.csv
print("=== Student_MCQ.csv ===")
with open("data\\dataset\\Student_MCQ.csv", "r") as f:
    reader = csv.reader(f)
    headers = next(reader)
    print(f"Headers: {headers}")
    rows = list(reader)
    print(f"Total rows: {len(rows)}")
    for i, row in enumerate(rows[:5]):
        print(f"Row {i}: {row}")

# Inspect Teacher_manual_marks_Anonymized.csv
print("\n=== Teacher_manual_marks_Anonymized.csv ===")
with open("data\\dataset\\Teacher_manual_marks_Anonymized.csv", "r") as f:
    reader = csv.reader(f)
    headers = next(reader)
    print(f"Headers: {headers}")
    rows = list(reader)
    print(f"Total rows: {len(rows)}")
    for i, row in enumerate(rows[:5]):
        print(f"Row {i}: {row}")

# Count files in PDF directories
student_pdf_dir = "data\\dataset\\Student_Pdf"
corrected_pdf_dir = "data\\dataset\\Corrected_Pdf"
print(f"\nStudent PDFs: {len(os.listdir(student_pdf_dir))}")
print(f"Corrected PDFs: {len(os.listdir(corrected_pdf_dir))}")

# Check for matching IDs between PDFs and CSVs
student_pdf_files = [f.replace(".pdf", "") for f in os.listdir(student_pdf_dir)]
corrected_pdf_files = [f.replace(".pdf", "") for f in os.listdir(corrected_pdf_dir)]

# Student_MCQ.csv student IDs (first column)
with open("data\\dataset\\Student_MCQ.csv", "r") as f:
    reader = csv.reader(f)
    next(reader)  # skip header
    mcq_student_ids = [row[0] for row in reader]

print(f"\nMCQ Student IDs (first 5): {mcq_student_ids[:5]}")
print(f"PDF Student IDs (first 5): {student_pdf_files[:5]}")

# Check overlapping IDs
overlap = set(mcq_student_ids) & set(student_pdf_files)
print(f"Overlap between MCQ IDs and PDF IDs: {len(overlap)}")
