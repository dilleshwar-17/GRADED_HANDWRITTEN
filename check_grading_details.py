import sqlite3
conn = sqlite3.connect('data/database.sqlite')
cursor = conn.cursor()

# Get grading runs for submission 265 with full details
print('Full grading runs for submission 265:')
cursor.execute('SELECT id, submission_id, approach, status, marks, confidence_score, error_message, transcription, raw_output, explanation FROM grading_runs WHERE submission_id = 265 ORDER BY run_number')
runs = cursor.fetchall()
for r in runs:
    print(f'\n=== Run {r[0]}: {r[2]} ===')
    print(f'  Status: {r[3]}')
    print(f'  Marks: {r[4]}')
    print(f'  Confidence: {r[5]}')
    if r[6]:
        print(f'  Error: {r[6]}')
    if r[7]:
        print(f'  Transcription (first 500 chars): {r[7][:500]}')
    if r[8]:
        import json
        try:
            raw = json.loads(r[8])
            print(f'  Raw output: {json.dumps(raw, indent=2)[:1000]}')
        except:
            print(f'  Raw output (raw): {r[8][:500]}')
    if r[9]:
        print(f'  Explanation: {r[9]}')

conn.close()