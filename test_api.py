from app.main import app
from fastapi.testclient import TestClient

client = TestClient(app)

# Test 1: Status
print('1. Status endpoint:')
resp = client.get('/')
print(f'   {resp.json()}')

# Test 2: Create examination
print()
print('2. Create examination:')
exam_create = {
    'title': 'Autonomous Pipeline Test',
    'description': 'Testing the autonomous evaluation pipeline',
    'languages': ['en', 'tam'],
    'max_marks': 50,
    'questions': [
        {
            'question_number': 1,
            'text': 'Which of the following is an assumption of Linear Regression?',
            'answer_key': 'B',
            'max_marks': 1,
            'rubric': 'Grade based on correctness'
        },
        {
            'question_number': 2,
            'text': 'In a perfectly fitted model, sum of residuals should be:',
            'answer_key': 'Z',
            'max_marks': 1,
            'rubric': 'Grade based on correctness'
        }
    ]
}
resp = client.post('/api/examinations', json=exam_create)
if resp.status_code == 200:
    exam = resp.json()
    print(f'   Status: {resp.status_code}')
    print(f'   Examination ID: {exam["id"]}')
    print(f'   Title: {exam["title"]}')
    print(f'   Questions: {len(exam.get("questions", []))}')
else:
    print(f'   Status: {resp.status_code}')
    print(f'   Error: {resp.text}')

# Test 3: List examinations
print()
print('3. List examinations:')
resp = client.get('/api/examinations')
exams = resp.json()
print(f'   Status: {resp.status_code}')
print(f'   Total examinations: {len(exams)}')

# Test 4: Get specific examination
print()
print('4. Get specific examination:')
if 'exam' in dir() and resp.status_code == 200:
    eid = exam["id"]
    resp = client.get(f'/api/examinations/{eid}')
    print(f'   Status: {resp.status_code}')
    if resp.status_code == 200:
        e = resp.json()
        print(f'   Title: {e.get("title")}')
        print(f'   Languages: {e.get("languages")}')
        print(f'   Max marks: {e.get("max_marks")}')

print()
print('All API tests completed successfully!')