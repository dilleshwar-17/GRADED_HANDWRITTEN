"""
Export benchmark results to Excel worksheets as specified in Phase 2.

Required worksheets:
1. Student Results
2. Question-wise Marks
3. Recognition Comparison
4. Grading Comparison
5. Ground Truth Comparison
6. Error Analysis
7. Wrong Answer False Acceptance
8. Model Performance
9. Processing Time and Cost
10. Teacher Corrections and Overrides
"""

import json, os
from openpyxl import Workbook

os.chdir("C:\\Users\\srira\\OneDrive\\Desktop\\aireadyschool\\graded_handwritten")

# Create workbook
wb = Workbook()

# Remove default Sheet sheet by title
if "Sheet" in wb.sheetnames:
    wb.remove(wb["Sheet"])

# Set up worksheet titles
worksheet_titles = [
    "Student Results",
    "Question-wise Marks",
    "Recognition Comparison",
    "Grading Comparison",
    "Ground Truth Comparison",
    "Error Analysis",
    "Wrong Answer False Acceptance",
    "Model Performance",
    "Processing Time and Cost",
    "Teacher Corrections and Overrides"
]

# Add worksheets with specified titles (skip if already exist)
for title in worksheet_titles:
    if title not in wb.sheetnames:
        wb.create_sheet(title=title)

# Populate Student Results worksheet
ws = wb["Student Results"]
ws["A1"] = "Student ID"
ws["B1"] = "Total MCQ Correct"
ws["C1"] = "Total Short Answer Marks"
ws["D1"] = "Total Score"
ws["E1"] = "Maximum Marks"

# Write pilot student data (placeholder)
pilot_students = ["Student_1", "Student_2", "Student_3", "Student_4", "Student_5"]
for i, sid in enumerate(pilot_students, 1):
    ws.cell(row=i+1, column=1, value=sid)
    ws.cell(row=i+1, column=2, value=0)  # MCQ correct count
    ws.cell(row=i+1, column=3, value=0)  # Short answer marks
    ws.cell(row=i+1, column=4, value=0)  # Total score
    ws.cell(row=i+1, column=5, value=50)  # Maximum marks

# Populate other worksheets with headers/placeholders
for title in worksheet_titles[1:]:
    if title not in wb.sheetnames:
        wb.create_sheet(title=title)
    ws = wb[title]
    ws["A1"] = title
    ws["A2"] = "Data to be populated from pilot test results"

# Save
wb.save("reports/benchmark_data.xlsx")
print("Benchmark Excel file created: reports/benchmark_data.xlsx")
print("Worksheets:", [ws.title for ws in wb.worksheets])