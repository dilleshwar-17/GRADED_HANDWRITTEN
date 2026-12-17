import json
f=open('evaluation/ground_truth.json')
gt=json.load(f)
students=list(set(e['student_id'] for e in gt if e['question_type']=='MCQ'))
print('MCQ students:', len(students))
print('First 5:', students[:5])