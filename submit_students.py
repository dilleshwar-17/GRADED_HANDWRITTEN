import requests
import time

# Submit 8-10 students
student_files = [
    "Student_1.pdf", "Student_2.pdf", "Student_3.pdf", "Student_4.pdf",
    "Student_5.pdf", "Student_6.pdf", "Student_7.pdf", "Student_8.pdf",
    "Student_9.pdf", "Student_10.pdf"
]

submission_ids = []

for i, fname in enumerate(student_files):
    file_path = f"C:/Users/srira/Downloads/graded_handwritten/data/dataset/Student_Pdf/{fname}"
    with open(file_path, 'rb') as f:
        files = {'file': (fname, f, 'application/pdf')}
        data = {'exam_id': '235', 'student_id': fname.replace('.pdf', '')}
        resp = requests.post('http://localhost:8006/api/submissions', files=files, data=data)
        if resp.status_code == 200:
            sub = resp.json()
            submission_ids.append(sub['id'])
            print(f"Submitted {fname} -> ID {sub['id']}")
        else:
            print(f"Failed {fname}: {resp.status_code} - {resp.text}")

print(f"\nTotal submitted: {len(submission_ids)}")
print(f"Submission IDs: {submission_ids}")