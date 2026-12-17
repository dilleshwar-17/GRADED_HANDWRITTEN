"""Test script to run the complete workflow via TestClient."""

import sys
sys.path.insert(0, r'C:\Users\srira\Downloads\graded_handwritten')

from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

print("=" * 60)
print("STEP 1: Login")
print("=" * 60)
resp = client.post('/api/auth/login', data={'username': 'teacher', 'password': 'teacher123'})
print(f'Login: {resp.status_code}')
if resp.status_code != 200:
    print(f"Error: {resp.text}")
    sys.exit(1)
data = resp.json()
print(f"Token: {data['access_token'][:20]}...")
token = data['access_token']
headers = {'Authorization': f'Bearer {token}'}

print("\n" + "=" * 60)
print("STEP 2: Create Examination")
print("=" * 60)
questions = []
with open(r'C:\Users\srira\Downloads\graded_handwritten\data\dataset\answerkey.txt', 'r') as f:
    lines = f.readlines()
    for line in lines[1:]:  # skip header
        parts = line.strip().split(',')
        if len(parts) >= 3:
            num = int(parts[0])
            qtype = parts[1]
            answer = ','.join(parts[2:]).strip('"')
            questions.append({
                'question_number': num,
                'text': f'Question {num} ({qtype})',
                'answer_key': answer,
                'max_marks': 1.0 if qtype == 'MCQ' else 2.0,
                'rubric': 'Grade strictly against the answer key.'
            })

print(f"Loaded {len(questions)} questions")

exam_payload = {
    'title': 'Data Science Examination',
    'description': 'Data Science',
    'languages': ['eng'],
    'max_marks': sum(q['max_marks'] for q in questions),
    'questions': questions
}

resp = client.post('/api/examinations', json=exam_payload, headers=headers)
print(f'Create exam: {resp.status_code}')
if resp.status_code != 200:
    print(f"Error: {resp.text}")
    sys.exit(1)
exam = resp.json()
exam_id = exam['id']
print(f"Exam ID: {exam_id}")
print(f"Max marks: {exam['max_marks']}")

print("\n" + "=" * 60)
print("STEP 3: Upload Student Script (Student_1.pdf)")
print("=" * 60)
student_file = r'C:\Users\srira\Downloads\graded_handwritten\data\dataset\Student_Pdf\Student_1.pdf'
with open(student_file, 'rb') as f:
    files = {'file': ('Student_1.pdf', f, 'application/pdf')}
    data = {'examination_id': exam_id, 'student_id': 'Student_1'}
    resp = client.post('/api/submissions', data=data, files=files, headers=headers)
    print(f'Upload: {resp.status_code}')
    if resp.status_code != 200:
        print(f"Error: {resp.text}")
    else:
        submission = resp.json()
        print(f"Submission ID: {submission['id']}")
        sub_id = submission['id']

        # Check job status
        import time
        for i in range(10):
            time.sleep(2)
            job_resp = client.get(f'/api/jobs/submission_{sub_id}', headers=headers)
            if job_resp.status_code == 200:
                job = job_resp.json()
                print(f"Job state: {job.get('state')}, step: {job.get('step')}, progress: {job.get('progress_percent')}%")
                if job.get('step') in ('grading_complete', 'validation_complete', 'review_complete', 'approved', 'published'):
                    break

        # Get grading runs
        runs_resp = client.get(f'/api/submissions/{sub_id}/runs', headers=headers)
        print(f"Runs: {runs_resp.status_code}")
        if runs_resp.status_code == 200:
            runs = runs_resp.json()
            for run in runs:
                print(f"  Approach: {run['approach']}, Status: {run['status']}, Marks: {run.get('marks')}, Error: {run.get('error_message')}")

print("\n" + "=" * 60)
print("STEP 4: List all examinations")
print("=" * 60)
resp = client.get('/api/examinations', headers=headers)
print(f'Exams: {resp.status_code}')
if resp.status_code == 200:
    for e in resp.json():
        print(f"  {e['id']}: {e['title']} - {e['max_marks']} marks")

print("\nDone!")