import sqlite3
conn = sqlite3.connect(r'C:\Users\srira\Downloads\graded_handwritten\data\database.sqlite')
cursor = conn.cursor()
cursor.execute('SELECT id, submission_id, approach_name, status, transcription, confidence_score, processing_time_ms, marks FROM grading_runs WHERE submission_id = 268')
rows = cursor.fetchall()
for row in rows:
    print(f"id={row[0]}, sub={row[1]}, approach={row[2]}, status={row[3]}, conf={row[6]}, marks={row[7]}")
    if row[4]:
        print(f"  transcription preview: {row[4][:200]}")
    print()
conn.close()