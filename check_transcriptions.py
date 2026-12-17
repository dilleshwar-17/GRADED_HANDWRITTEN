import sqlite3
conn = sqlite3.connect(r'C:\Users\srira\Downloads\graded_handwritten\data\database.sqlite')
cursor = conn.cursor()
cursor.execute('SELECT approach, transcription FROM grading_runs WHERE submission_id = 268')
rows = cursor.fetchall()
for row in rows:
    print(f"=== {row[0]} ===")
    if row[1]:
        print(row[1][:500])
    else:
        print("(empty)")
    print()
conn.close()