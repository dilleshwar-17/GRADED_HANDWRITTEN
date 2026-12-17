import sqlite3
import json

conn = sqlite3.connect('data/app.db')
cursor = conn.cursor()
# Get the latest submissions
cursor.execute('SELECT id, student_id, examination_id, file_path, state, step, progress_percent, metadata FROM job WHERE examination_id = 247 ORDER BY id DESC LIMIT 5')
rows = cursor.fetchall()
for row in rows:
    print(f'Job ID: {row[0]}, Student: {row[1]}, Exam: {row[2]}, State: {row[3]}, Step: {row[4]}, Progress: {row[5]}')
    if row[7]:
        try:
            metadata = json.loads(row[7])
            print(f'  engines_run: {metadata.get("engines_run")}')
            print(f'  engines_complete: {metadata.get("engines_complete")}')
            print(f'  paths_run: {metadata.get("paths_run")}')
            print(f'  paths_complete: {metadata.get("paths_complete")}')
            # Check recognition results
            for k in ['recognition_A', 'recognition_B', 'recognition_C', 'recognition_D', 'grading_A', 'grading_B', 'grading_C', 'grading_D']:
                if k in metadata:
                    val = metadata[k]
                    if isinstance(val, dict):
                        marks = val.get("marks", val.get("total_marks", "N/A"))
                        transcription = val.get("transcription", "")
                        print(f'  {k}: marks={marks}, transcription_len={len(transcription)}')
                        if transcription:
                            print(f'    transcription preview: {transcription[:200]}')
                    else:
                        print(f'  {k}: {val}')
            print('---')
        except Exception as e:
            print(f'  metadata parse error: {e}')
conn.close()