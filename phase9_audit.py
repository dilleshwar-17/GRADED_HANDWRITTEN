import json
import os

# Load ground truth
with open('evaluation/ground_truth.json') as f:
    data = json.load(f)

pending = [e for e in data if e.get('ground_truth_source') == 'pending_transcription']
print(f'Total entries: {len(data)}')
print(f'Pending transcription: {len(pending)}')
print(f'MCQ pending: {sum(1 for e in pending if e["question_type"] == "MCQ")}')
print(f'Short-answer pending: {sum(1 for e in pending if e["question_type"] == "Short_Answer")}')

# Check first few MCQ entries
print('\nFirst 3 MCQ entries:')
for e in data[:3]:
    if e['question_type'] == 'MCQ':
        print(f"  {e['student_id']} Q{e['question_id']}: correct={e['correct_answer']}, student={e['student_answer']}, teacher={e['teacher_marks']}, source={e['ground_truth_source']}")

# Check first few short-answer entries
print('\nFirst 3 Short_Answer entries:')
short_answers = [e for e in data if e['question_type'] == 'Short_Answer']
for e in short_answers[:3]:
    print(f"  {e['student_id']} Q{e['question_id']}: correct={e['correct_answer']}, student={e.get('student_answer','N/A')}, teacher={e['teacher_marks']}, source={e['ground_truth_source']}")

# Check tesseract results structure
tesseract_dir = 'evaluation/results/tesseract'
if os.path.exists(tesseract_dir):
    files = [f for f in os.listdir(tesseract_dir) if f.endswith('.json')]
    print(f'\nTesseract result files: {len(files)}')
    # Show first file
    if files:
        with open(os.path.join(tesseract_dir, files[0])) as f:
            result = json.load(f)
            print(f'  First result keys: {list(result.keys())}')
            print(f'  student_id: {result.get("student_id")}')
            print(f'  condition: {result.get("condition")}')
            print(f'  recognized_text length: {len(result.get("recognized_text", ""))}')
            print(f'  recognized_text preview: {repr(result.get("recognized_text", "")[:200])}')