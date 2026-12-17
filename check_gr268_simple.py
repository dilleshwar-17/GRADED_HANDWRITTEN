import sqlite3
conn = sqlite3.connect(r'C:\Users\srira\Downloads\graded_handwritten\data\database.sqlite')
cursor = conn.cursor()
cursor.execute('SELECT id, submission_id, run_number, approach, status, confidence_score, processing_time_ms, marks FROM grading_runs WHERE submission_id = 268')
rows = cursor.fetchall()
for row in rows:
    print(f"id={row[0]}, sub={row[1]}, run={row[2]}, approach={row[3]}, status={row[4]}, conf={row[5]}, time={row[6]}, marks={row[7]}")
conn.close()