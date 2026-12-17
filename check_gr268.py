import sqlite3
conn = sqlite3.connect(r'C:\Users\srira\Downloads\graded_handwritten\data\database.sqlite')
cursor = conn.cursor()
cursor.execute('SELECT approach, transcription, marks, confidence_score FROM grading_runs WHERE submission_id = 268')
rows = cursor.fetchall()
for row in rows:
    print(f'Approach: {row[0]}')
    print(f'  Transcription (first 300): {row[1][:300] if row[1] else "None"}')
    print(f'  Marks: {row[2]}')
    print(f'  Confidence: {row[3]}')
    print()
conn.close()