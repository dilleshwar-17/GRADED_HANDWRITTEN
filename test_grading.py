import sys
sys.path.insert(0, r'C:\Users\srira\Downloads\graded_handwritten')

from services.grading import GradingService

# Test with Tesseract transcription (Approach A)
tesseract_transcription = """a 7
)
eS xt eos
b VP PRP7RF FPF PF O

S
=
ore ep OPO PF oe
ai, Supervised leomning is a machine Leorning algorith
which we give lobeled dala as input omnol expect
output os prediclfon we wont,

tokal 3
26.
Distinguish between structured andl semi - Structured date,
_ structured dala ove the well organ ized data suck os
CSN file , excel file .
_ semi-structural date ove the dola whrch ore lal
organized such as son, html file.
29. Iola pic - processing ts the process fox vemoving i"""

# Test with Vision AI transcription (Approach C) - partial
vision_transcription = """1. D
2. C
3. B
4. A
5. B
6. B
7. B
8. D
9. D
10. D
11. B
12. C
13. B
14. C
15. B
16. C
17. B
18. C
19. B
20. C
21. Supervised learning is a machine learning algorithm which we give labeled data as input and expect output as prediction we want.
N/total 3
26. Distinguish between structured and semi-structured data.
- Structured data are the well-organized data such as csv f"""

# Test question: Q21 (Supervised learning definition)
question_21 = "Define Supervised Learning"
answer_key_21 = "Supervised learning is a machine learning algorithm which we give labeled data as input and expect output as prediction"
max_marks_21 = 1.0

# Test question: Q26 (Structured vs semi-structured)
question_26 = "Distinguish between structured and semi-structured data"
answer_key_26 = "Structured data are the well-organized data such as csv file, excel file. Semi-structured data are the data which are not fully organized such as json, html file."
max_marks_26 = 2.0

grading_service = GradingService()

print("=== Testing with Tesseract transcription ===")
result_a = grading_service.grade_transcription(tesseract_transcription, question_21, answer_key_21, max_marks_21)
print(f"Q21 (Tesseract): marks={result_a['marks']}, explanation={result_a['explanation']}")

result_a2 = grading_service.grade_transcription(tesseract_transcription, question_26, answer_key_26, max_marks_26)
print(f"Q26 (Tesseract): marks={result_a2['marks']}, explanation={result_a2['explanation']}")

print("\n=== Testing with Vision AI transcription ===")
result_c = grading_service.grade_transcription(vision_transcription, question_21, answer_key_21, max_marks_21)
print(f"Q21 (Vision): marks={result_c['marks']}, explanation={result_c['explanation']}")

result_c2 = grading_service.grade_transcription(vision_transcription, question_26, answer_key_26, max_marks_26)
print(f"Q26 (Vision): marks={result_c2['marks']}, explanation={result_c2['explanation']}")