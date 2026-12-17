"""Teacher workspace - guided examination workflow for non-technical users.

Flow: sign in -> examination (question paper + answer key) -> student scripts
(1-50) -> process -> compare -> score -> Excel -> visualization -> publish.

Every panel is driven by the real backend (in-process FastAPI). No fabricated
data: engines that are not set up are shown as "not set up", never as success.
Technical details are hidden behind expanders.
"""

from datetime import datetime
from pathlib import Path
import hashlib
import io
import sys

import pandas as pd
import streamlit as st

_PROJECT_ROOT = str(Path(__file__).resolve().parent.parent)
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

from fastapi.testclient import TestClient
from app.main import app as fastapi_app

st.set_page_config(
    page_title="Teacher Workspace - Handwritten Evaluation",
    page_icon="📝",
    layout="wide",
)


@st.cache_resource
def get_client():
    client = TestClient(fastapi_app)
    client.__enter__()
    return client


client = get_client()

# ── Friendly language helpers ───────────────────────────────────


def friendly_error(message) -> str:
    """Translate a raw technical error into plain language."""
    if not message:
        return ""
    text = str(message)
    low = text.lower()
    if "401" in text or "api key" in low or "authentication" in low:
        return "Vision AI is not set up on this computer yet. Those checks were skipped."
    if "poppler" in low:
        return "PDF page rendering is unavailable on this computer."
    if "tessdata" in low or "traineddata" in low:
        return "The text reader (OCR) could not find its language files."
    if "traineddata" in low or "could not initialize tesseract" in low:
        return "The text reader (OCR) is not configured correctly."
    if "timeout" in low:
        return "The operation took too long. Please try again."
    if len(text) > 160:
        return text[:157] + "..."
    return text


def engine_label(approach: str) -> str:
    a = str(approach)
    if a.startswith("A"):
        return "Text reader (OCR)"
    if a.startswith("B"):
        return "Handwriting reader"
    if a.startswith("C"):
        return "Vision AI (reading)"
    if a.startswith("D"):
        return "Vision AI (grading)"
    return a


def status_label(run) -> tuple[str, str]:
    """Return (friendly status, streamlit kind)."""
    status = str(run.get("status", "")).lower()
    error = (run.get("error_message") or "").lower()
    if "blocked" in error or "401" in error or "api key" in error:
        return "Not set up (skipped)", "info"
    if status == "completed":
        return "Done", "success"
    if status == "reviewed":
        return "Reviewed by you", "warning"
    if status == "failed":
        return "Could not run", "error"
    return status or "Unknown", "info"


def ensure_default_account() -> None:
    """Create the local default teacher account on first use (dev only)."""
    resp = client.post("/api/auth/login", data={"username": "teacher", "password": "teacher123"})
    if resp.status_code == 200:
        return
    client.post("/api/auth/register", data={
        "username": "teacher", "password": "teacher123", "role": "teacher",
        "display_name": "Teacher",
    })


# ── Session state ────────────────────────────────────────────────
defaults = {
    "token": None,
    "username": None,
    "exam_id": None,
    "exam_name": "",
    "subject": "",
    "question_paper": None,
    "questions": [],
    "pending_scripts": [],
    "results": {},
    "final_marks": {},
}
for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value
state = st.session_state


# ── Login gate ──────────────────────────────────────────────────
if not state.token:
    st.title("📝 Handwritten Answer-Sheet Evaluation")
    st.subheader("Sign in to continue")
    st.caption("Local test account: teacher / teacher123 (change it before real use).")

    ensure_default_account()

    with st.form("login"):
        username = st.text_input("Username", value="teacher")
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Sign in", type="primary")

    if submitted:
        resp = client.post("/api/auth/login", data={"username": username, "password": password})
        if resp.status_code == 200:
            body = resp.json()
            state.token = body["access_token"]
            state.username = body["username"]
            st.rerun()
        else:
            st.error("Wrong username or password.")

    st.stop()

# Logged in
header_left, header_right = st.columns([4, 1])
with header_left:
    st.title("📝 Handwritten Answer-Sheet Evaluation")
    st.caption(f"Signed in as **{state.username}** · {datetime.now().strftime('%Y-%m-%d %H:%M')}")
with header_right:
    if st.button("Sign out"):
        client.post("/api/auth/logout", headers={"Authorization": f"Bearer {state.token}"})
        state.token = None
        st.rerun()

STEP_LABELS = [
    "1 · Examination",
    "2 · Student Scripts",
    "3 · Process",
    "4 · Compare",
    "5 · Final Output & Scoring",
    "6 · Excel Sheet",
    "7 · Visualization",
    "8 · Publish",
]
step = st.radio("Workflow", STEP_LABELS, horizontal=True, label_visibility="collapsed")
st.divider()


# ── Helpers ─────────────────────────────────────────────────────
def parse_answer_key(raw_text: str):
    """Tolerant parser: CSV header or plain '1,B' lines."""
    questions = []
    for line in raw_text.splitlines():
        line = line.strip()
        if not line or line.lower().startswith("question"):
            continue
        parts = [p.strip().strip('"') for p in line.split(",")]
        if len(parts) >= 3:
            try:
                num = int(parts[0])
            except ValueError:
                continue
            questions.append({
                "question_number": num,
                "type": parts[1] or "MCQ",
                "answer_key": ",".join(parts[2:]).strip('"'),
            })
        elif len(parts) == 2:
            try:
                num = int(parts[0].rstrip("."))
            except ValueError:
                continue
            questions.append({"question_number": num, "type": "MCQ", "answer_key": parts[1]})
    return questions


def default_marks(qtype: str) -> float:
    return 1.0 if qtype.upper().startswith("MCQ") else 2.0


def save_upload(uploaded) -> str:
    out_dir = Path(_PROJECT_ROOT) / "data" / "uploads" / "pending"
    out_dir.mkdir(parents=True, exist_ok=True)
    data = uploaded.getvalue()
    digest = hashlib.sha256(data).hexdigest()[:16]
    out_path = out_dir / f"{digest}_{Path(uploaded.name).name}"
    if not out_path.exists():
        out_path.write_bytes(data)
    return str(out_path)


def runs_for(submission_id):
    resp = client.get(f"/api/submissions/{submission_id}/runs")
    return resp.json() if resp.status_code == 200 else []


# =================================================================
# STEP 1 - Examination
# =================================================================
if step == STEP_LABELS[0]:
    st.header("Step 1 · Set up the examination")
    st.caption("Give the examination a name, then upload the question paper and the answer key.")

    col_left, col_right = st.columns(2)

    with col_left:
        exam_name = st.text_input("Examination name", value=state.exam_name,
                                  placeholder="e.g. Data Science Midterm")
        subject = st.text_input("Subject", value=state.subject,
                                placeholder="e.g. Data Science")
        question_paper = st.file_uploader(
            "Question paper (optional)", type=["pdf", "txt", "png", "jpg", "jpeg"],
            help="The exam questions the students saw.",
        )

    with col_right:
        key_file = st.file_uploader(
            "Answer key (required)", type=["csv", "txt"],
            help="A file listing each question number and its correct answer.",
        )
        st.caption("Accepted: CSV `Question_Number,Type,Correct_Answer` or simple lines like `1,B`.")
        if key_file is not None:
            parsed = parse_answer_key(key_file.getvalue().decode("utf-8", errors="replace"))
            st.write(f"We found **{len(parsed)}** questions:")
            st.dataframe(pd.DataFrame(parsed), use_container_width=True, hide_index=True)
            if st.button("Use this answer key", type="primary"):
                state.questions = parsed

                # Extract keywords for short answer questions
                from app.orchestrator.keyword_extractor import extract_sa_keywords
                sa_keywords = extract_sa_keywords(parsed)
                state.sa_keywords = sa_keywords

                st.success(f"Answer key saved ({len(parsed)} questions).")
                if sa_keywords:
                    st.info(f"Extracted keywords for {len(sa_keywords)} short-answer questions:")
                    for q_id, keywords in sa_keywords.items():
                        st.write(f"  **{q_id}**: {', '.join(keywords[:10])}{'...' if len(keywords) > 10 else ''}")

    with st.expander("Advanced options"):
        languages = st.multiselect(
            "Languages the text reader should try",
            ["eng"], default=["eng"],
            help="Only languages installed on this computer can be used. English is installed.",
        )

    if st.button("Create examination", type="primary",
                 disabled=not (exam_name and subject)):
        if not state.questions:
            st.error("Please upload and confirm an answer key first.")
        else:
            payload = {
                "title": exam_name,
                "description": subject,
                "languages": languages or ["eng"],
                "max_marks": sum(default_marks(q["type"]) for q in state.questions),
                "questions": [{
                    "question_number": q["question_number"],
                    "text": f"Question {q['question_number']} ({q['type']})",
                    "answer_key": q["answer_key"],
                    "max_marks": default_marks(q["type"]),
                    "rubric": "Grade strictly against the answer key.",
                } for q in state.questions],
            }
            resp = client.post("/api/examinations", json=payload)
            if resp.status_code == 200:
                exam = resp.json()
                state.exam_id = exam["id"]
                state.exam_name = exam_name
                state.subject = subject
                state.question_paper = question_paper.name if question_paper else None
                st.success(f"Examination created: **{exam_name}** ({subject}), "
                           f"maximum marks {exam['max_marks']}.")
            else:
                st.error(friendly_error(resp.text))

    if state.exam_id:
        st.info(f"Current examination: **{state.exam_name}** ({state.subject})")
        st.write("Next: open **2 · Student Scripts** to upload the students' answer sheets.")


# =================================================================
# STEP 2 - Student Scripts
# =================================================================
elif step == STEP_LABELS[1]:
    st.header("Step 2 · Upload student answer scripts")
    st.caption("Select 1 to 50 files. Each student's name is taken from the file name and can be edited.")

    uploads = st.file_uploader(
        "Student answer scripts",
        type=["pdf", "png", "jpg", "jpeg"],
        accept_multiple_files=True,
        help="PDF, PNG or JPG. You can upload up to 50 scripts at once.",
    )

    if uploads is not None and len(uploads) > 50:
        st.error(f"You selected {len(uploads)} files. The maximum is 50.")
    elif uploads:
        preview = pd.DataFrame([{
            "file": u.name,
            "student": Path(u.name).stem,
            "size_kb": round(len(u.getvalue()) / 1024),
        } for u in uploads])
        edited = st.data_editor(
            preview, use_container_width=True, hide_index=True,
            disabled=["file", "size_kb"],
            column_config={"student": st.column_config.TextColumn("student name")},
        )

        if st.button("Add these scripts", type="primary"):
            scripts = state.pending_scripts or []
            existing = {s["name"] for s in scripts}
            for upload, (_, row) in zip(uploads, edited.iterrows()):
                if upload.name in existing:
                    continue
                scripts.append({
                    "name": upload.name,
                    "path": save_upload(upload),
                    "student_id": str(row["student"]),
                })
            state.pending_scripts = scripts
            st.success(f"{len(state.pending_scripts)} script(s) ready to process (1-50 allowed).")

    if state.pending_scripts:
        st.divider()
        st.write(f"Scripts waiting: **{len(state.pending_scripts)}**")
        st.dataframe(pd.DataFrame([{
            "student": s["student_id"], "file": s["name"]
        } for s in state.pending_scripts]), use_container_width=True, hide_index=True)
        if st.button("Remove all scripts"):
            state.pending_scripts = []
            st.rerun()


# =================================================================
# STEP 3 - Process
# =================================================================
elif step == STEP_LABELS[2]:
    st.header("Step 3 · Process the scripts")
    st.caption(
        "The computer reads each script, grades the answers and checks the results. "
        "It works through the scripts one at a time - please keep this page open."
    )

    if not state.exam_id:
        st.warning("Please complete Step 1 first.")
    elif not state.pending_scripts:
        st.warning("Please upload student scripts in Step 2 first.")
    else:
        n = len(state.pending_scripts)
        st.info(f"{n} script(s) ready. On this computer expect roughly 1-5 minutes per script.")

        if st.button(f"Start processing {n} script(s)", type="primary"):
            progress = st.progress(0.0)
            status_area = st.empty()
            results = state.results or {}

            for index, script in enumerate(state.pending_scripts, start=1):
                status_area.write(f"Working on **{script['student_id']}** ({index} of {n})...")
                try:
                    with open(script["path"], "rb") as fh:
                        resp = client.post(
                            "/api/submissions",
                            data={"examination_id": state.exam_id,
                                  "student_id": script["student_id"]},
                            files={"file": (script["name"], fh, "application/octet-stream")},
                        )
                    if resp.status_code == 200:
                        sub = resp.json()
                        job = client.get(f"/api/jobs/submission_{sub['id']}").json()
                        results[script["student_id"]] = {
                            "submission_id": sub["id"],
                            "state": job.get("state"),
                            "step": job.get("step"),
                            "runs": runs_for(sub["id"]),
                            "published": bool(sub.get("is_published")),
                            "final_marks": sub.get("final_marks"),
                        }
                    else:
                        results[script["student_id"]] = {
                            "submission_id": None, "state": "NOT PROCESSED",
                            "step": friendly_error(resp.text), "runs": [],
                        }
                except Exception as exc:
                    results[script["student_id"]] = {
                        "submission_id": None, "state": "ERROR",
                        "step": friendly_error(f"{type(exc).__name__}: {exc}"),
                        "runs": [],
                    }
                progress.progress(index / n)

            state.results = results
            status_area.empty()
            st.success(f"Finished processing {n} script(s). Continue to Step 4 to review.")

        if state.results:
            st.divider()
            st.write(f"Processed so far: **{len(state.results)}** script(s)")
            st.dataframe(pd.DataFrame([{
                "student": sid,
                "status": "Processed" if r.get("submission_id") else "Not processed",
                "note": r.get("step"),
                "results found": len(r.get("runs") or []),
            } for sid, r in state.results.items()]),
                use_container_width=True, hide_index=True)


# =================================================================
# STEP 4 - Compare
# =================================================================
elif step == STEP_LABELS[3]:
    st.header("Step 4 · Review what the computer read")
    st.caption("For each student you can see what each reader produced, and whether they agree.")

    if not state.results:
        st.warning("Please process the scripts in Step 3 first.")
    else:
        for student_id, result in state.results.items():
            runs = result.get("runs") or []
            with st.expander(f"👤 {student_id}", expanded=False):
                if not runs:
                    st.info("No results were saved for this student.")
                    continue

                groups = {"A": [], "B": [], "C": [], "D": []}
                for run in runs:
                    letter = str(run.get("approach", ""))[:1]
                    if letter in groups:
                        groups[letter].append(run)

                cols = st.columns(4)
                for col, letter in zip(cols, "ABCD"):
                    entries = groups[letter]
                    with col:
                        st.markdown(f"**{engine_label(letter)}**")
                        if not entries:
                            st.caption("not used for this script")
                            continue
                        run = entries[0]
                        label, kind = status_label(run)
                        getattr(st, kind)(label)
                        if run.get("marks") is not None and "blocked" not in label.lower():
                            st.caption(f"Marks: {run['marks']}")
                        text = (run.get("transcription") or "").strip()
                        st.text_area(
                            "what was read", value=text or "(nothing)",
                            height=130, key=f"cmp_{student_id}_{letter}_{run['id']}",
                            disabled=True,
                        )
                        if run.get("error_message"):
                            with st.expander("Technical details"):
                                st.code(run["error_message"])

                marks = {
                    k: v[0].get("marks") for k, v in groups.items()
                    if v and v[0].get("marks") is not None
                }
                if len(set(marks.values())) > 1:
                    st.warning(f"The readers disagree on the marks: {marks}")


# =================================================================
# STEP 5 - Final output & individual scoring
# =================================================================
elif step == STEP_LABELS[4]:
    st.header("Step 5 · Check and adjust marks")
    st.caption("We suggest a mark from the automatic grading. You can change it for each student.")

    if not state.results:
        st.warning("Please process the scripts in Step 3 first.")
    else:
        # Student selector for detailed per-question view
        student_ids = list(state.results.keys())
        selected_student = st.selectbox(
            "Select student for detailed per-question scoring",
            student_ids,
            format_func=lambda x: f"👤 {x}",
            key="scoring_student_select",
        )

        result = state.results.get(selected_student, {})
        runs = result.get("runs") or []

        # Get score comparison data from job metadata
        score_comparison = result.get("score_comparison", {})
        per_question = score_comparison.get("per_question", [])
        approach_scores = score_comparison.get("approach_scores", {})
        total_best = score_comparison.get("total_marks", 0.0)

        # Overall marks section
        st.subheader(f"Overall Score for {selected_student}")

        # Compute suggested mark from best approach
        suggested = 0.0
        for run in runs:
            if str(run.get("approach", "")).startswith("A") and run.get("marks") is not None:
                suggested = float(run["marks"])
                break

        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Best Total (Auto-Selected)", f"{total_best:.1f} / {sum(q.get('max_marks', 1) for q in state.questions)}")
        with col2:
            st.metric("Approach A (Tesseract) Total", f"{suggested:.1f}")
        with col3:
            st.metric("Teacher Final", f"{state.final_marks.get(selected_student, result.get('final_marks') or suggested):.1f}")

        # Per-question breakdown
        if per_question:
            st.subheader("Per-Question Score Comparison")
            st.caption("🟢 = Selected best score  |  Scores from each approach shown")

            for pq in per_question:
                q_id = pq["question_id"]
                q_type = pq["type"]
                max_m = pq["max_marks"]
                best_score = pq["best_score"]
                best_approach = pq["best_approach"]
                all_scores = pq["all_scores"]
                selection_reason = pq["selection_reason"]

                with st.expander(f"{q_id} ({q_type}, max={max_m}) — Best: {best_score:.2f} via {best_approach}", expanded=False):
                    cols = st.columns([1, 1, 1, 2])

                    with cols[0]:
                        st.write("**Approach Scores**")
                        for appr, score in all_scores.items():
                            label = engine_label(appr)
                            marker = " 🟢" if appr == best_approach else ""
                            st.write(f"  {label}: **{score:.2f}**{marker}")

                    with cols[1]:
                        st.write("**Details**")
                        st.write(f"Type: {q_type}")
                        st.write(f"Max Marks: {max_m}")
                        st.write(f"Selected: {best_approach}")

                    with cols[2]:
                        st.write("**Confidences**")
                        for appr, score in all_scores.items():
                            conf = score_comparison.get("confidences", {}).get(appr, 0.0)
                            st.write(f"  {engine_label(appr)}: {conf:.2f}")

                    with cols[3]:
                        st.write("**Selection Reason**")
                        st.info(selection_reason)

        st.divider()

        # Bulk scoring editor
        st.subheader("Bulk Score Adjustment")
        rows = []
        for student_id, result in state.results.items():
            runs = result.get("runs") or []
            suggested = 0.0
            for run in runs:
                if str(run.get("approach", "")).startswith("A") and run.get("marks") is not None:
                    suggested = float(run["marks"])
                    break
            # Use best total if available
            sc = result.get("score_comparison", {})
            total_best = sc.get("total_marks", suggested)
            rows.append({
                "student": student_id,
                "submission": result.get("submission_id"),
                "suggested": total_best,
                "final": state.final_marks.get(student_id, result.get("final_marks") or total_best),
                "published": result.get("published", False),
            })

        edited = st.data_editor(
            pd.DataFrame(rows), use_container_width=True, hide_index=True,
            disabled=["student", "submission", "suggested", "published"],
            column_config={
                "final": st.column_config.NumberColumn("your mark", min_value=0.0, step=0.5),
            },
            key="scoring_editor",
        )

        notes = st.text_area("Notes for the students (optional)", key="scoring_notes")

        if st.button("Save marks", type="primary"):
            saved, failed = 0, []
            for _, row in edited.iterrows():
                if row["submission"] is None:
                    continue
                resp = client.post(
                    f"/api/submissions/{row['submission']}/approve",
                    params={"final_marks": float(row["final"]), "teacher_notes": notes or ""},
                )
                if resp.status_code == 200:
                    saved += 1
                    state.final_marks[row["student"]] = float(row["final"])
                else:
                    failed.append((row["student"], friendly_error(resp.text)))
            st.success(f"Saved marks for {saved} student(s).")
            for student, msg in failed:
                st.error(f"{student}: {msg}")


# =================================================================
# STEP 6 - Excel
# =================================================================
elif step == STEP_LABELS[5]:
    st.header("Step 6 · Download the results table (Excel)")

    if not state.results:
        st.warning("Please process the scripts in Step 3 first.")
    else:
        from openpyxl import Workbook

        wb = Workbook()

        # Sheet 1: Student Summary
        ws = wb.active
        ws.title = "Student Summary"
        ws.append(["Student", "Submission", "Final Marks", "Best Total (Auto)", "Status", "Published"])

        # Sheet 2: Per-Question Breakdown (All Approaches)
        ws_q = wb.create_sheet("Per Question Scores")
        headers = ["Student", "Question", "Type", "Max Marks", "Best Score", "Best Approach", "Selection Reason"]
        # Add columns for each approach
        for appr in ["A", "B", "C", "D"]:
            headers.append(f"Approach {appr} Score")
        ws_q.append(headers)

        # Sheet 3: Reader Results (detailed runs)
        ws_runs = wb.create_sheet("Reader Results")
        ws_runs.append(["Student", "Reader", "Status", "Marks", "Confidence", "Time (ms)", "Error"])

        for student_id, result in state.results.items():
            # Student summary row
            final_marks = state.final_marks.get(student_id, result.get("final_marks"))
            score_comp = result.get("score_comparison", {})
            total_best = score_comp.get("total_marks", 0.0)
            ws.append([
                student_id, result.get("submission_id"),
                final_marks, total_best,
                result.get("state"), bool(result.get("published")),
            ])

            # Per-question breakdown
            per_question = score_comp.get("per_question", [])
            approach_scores = score_comp.get("approach_scores", {})

            for pq in per_question:
                q_id = pq["question_id"]
                q_num = pq["question_number"]
                q_type = pq["type"]
                max_m = pq["max_marks"]
                best_score = pq["best_score"]
                best_approach = pq["best_approach"]
                reason = pq["selection_reason"]
                all_scores = pq.get("all_scores", {})

                row = [
                    student_id, q_id, q_type, max_m,
                    best_score, best_approach, reason,
                    all_scores.get("A", ""),
                    all_scores.get("B", ""),
                    all_scores.get("C", ""),
                    all_scores.get("D", ""),
                ]
                ws_q.append(row)

            # Reader results
            for run in result.get("runs") or []:
                ws_runs.append([
                    student_id, engine_label(run.get("approach")),
                    str(run.get("status")), run.get("marks"),
                    run.get("confidence_score"), run.get("processing_time_ms"),
                    run.get("error_message"),
                ])

        buffer = io.BytesIO()
        wb.save(buffer)
        buffer.seek(0)

        out_dir = Path(_PROJECT_ROOT) / "reports"
        out_dir.mkdir(exist_ok=True)
        out_file = out_dir / f"teacher_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        out_file.write_bytes(buffer.getvalue())

        st.success(f"Saved: {out_file.name}")
        st.download_button(
            "Download Excel file", data=buffer.getvalue(), file_name=out_file.name,
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )

        # Preview tabs
        tab1, tab2, tab3 = st.tabs(["Student Summary", "Per Question Scores", "Reader Results"])
        with tab1:
            st.dataframe(
                pd.read_excel(io.BytesIO(buffer.getvalue()), sheet_name="Student Summary"),
                use_container_width=True, hide_index=True,
            )
        with tab2:
            st.dataframe(
                pd.read_excel(io.BytesIO(buffer.getvalue()), sheet_name="Per Question Scores"),
                use_container_width=True, hide_index=True,
            )
        with tab3:
            st.dataframe(
                pd.read_excel(io.BytesIO(buffer.getvalue()), sheet_name="Reader Results"),
                use_container_width=True, hide_index=True,
            )


# =================================================================
# STEP 7 - Visualization
# =================================================================
elif step == STEP_LABELS[6]:
    st.header("Step 7 · See the results at a glance")

    if not state.results:
        st.warning("Please process the scripts in Step 3 first.")
    else:
        # Overall marks chart
        chart_rows = []
        for student_id, result in state.results.items():
            chart_rows.append({
                "student": student_id,
                "final": state.final_marks.get(student_id, result.get("final_marks") or 0.0),
            })
        chart_df = pd.DataFrame(chart_rows).set_index("student")

        st.subheader("Marks per student")
        st.bar_chart(chart_df["final"])

        st.divider()

        # Per-question comparison chart
        st.subheader("Per-Question Score Comparison by Approach")

        # Collect per-question data across all students
        question_data = {}
        for student_id, result in state.results.items():
            score_comp = result.get("score_comparison", {})
            per_question = score_comp.get("per_question", [])
            for pq in per_question:
                q_id = pq["question_id"]
                if q_id not in question_data:
                    question_data[q_id] = {
                        "type": pq["type"],
                        "max_marks": pq["max_marks"],
                        "students": {},
                    }
                question_data[q_id]["students"][student_id] = {
                    "best_score": pq["best_score"],
                    "best_approach": pq["best_approach"],
                    "all_scores": pq.get("all_scores", {}),
                }

        if question_data:
            # Question selector
            question_ids = sorted(question_data.keys(), key=lambda x: int(x[1:]) if x[1:].isdigit() else 999)
            selected_q = st.selectbox(
                "Select question to compare approaches",
                question_ids,
                format_func=lambda x: f"{x} ({question_data[x]['type']}, max={question_data[x]['max_marks']})",
                key="viz_question_select",
            )

            q_info = question_data[selected_q]
            students = list(q_info["students"].keys())

            # Create comparison dataframe
            comparison_rows = []
            for student_id in students:
                s_data = q_info["students"][student_id]
                row = {"student": student_id}
                row["Best"] = s_data["best_score"]
                row["Best Approach"] = s_data["best_approach"]
                for appr in ["A", "B", "C", "D"]:
                    row[appr] = s_data["all_scores"].get(appr, None)
                comparison_rows.append(row)

            if comparison_rows:
                comp_df = pd.DataFrame(comparison_rows)

                # Chart: Stacked bar or grouped bar
                chart_cols = [c for c in ["A", "B", "C", "D"] if c in comp_df.columns and comp_df[c].notna().any()]
                if chart_cols:
                    st.write("**Scores by Approach**")
                    # Prepare for bar chart - melt to long format
                    melt_df = comp_df.melt(
                        id_vars=["student"],
                        value_vars=chart_cols,
                        var_name="Approach",
                        value_name="Score"
                    ).dropna()

                    if not melt_df.empty:
                        # Pivot for grouped bar chart
                        pivot_df = melt_df.pivot(index="student", columns="Approach", values="Score")
                        st.bar_chart(pivot_df)

                # Show table
                st.dataframe(
                    comp_df.style.format({c: "{:.2f}" for c in ["A", "B", "C", "D", "Best"] if c in comp_df.columns}),
                    use_container_width=True, hide_index=True,
                )

        st.divider()

        # Approach agreement heatmap/summary
        st.subheader("Approach Agreement Summary")

        # Calculate agreement rates
        agreement_data = []
        for student_id, result in state.results.items():
            score_comp = result.get("score_comparison", {})
            per_question = score_comp.get("per_question", [])
            for pq in per_question:
                all_scores = pq.get("all_scores", {})
                scores_list = list(all_scores.values())
                if len(scores_list) >= 2:
                    # Check if any two approaches agree (within 0.1)
                    agrees = False
                    for i, s1 in enumerate(scores_list):
                        for s2 in scores_list[i+1:]:
                            if abs(s1 - s2) <= 0.1:
                                agrees = True
                                break
                        if agrees:
                            break
                    agreement_data.append({
                        "student": student_id,
                        "question": pq["question_id"],
                        "type": pq["type"],
                        "agrees": agrees,
                        "approaches_count": len(all_scores),
                    })

        if agreement_data:
            agree_df = pd.DataFrame(agreement_data)

            col1, col2 = st.columns(2)
            with col1:
                st.write("**Agreement by Question Type**")
                type_agree = agree_df.groupby("type")["agrees"].mean().reset_index()
                type_agree.columns = ["Question Type", "Agreement Rate"]
                type_agree["Agreement Rate"] = type_agree["Agreement Rate"].apply(lambda x: f"{x*100:.1f}%")
                st.dataframe(type_agree, use_container_width=True, hide_index=True)

            with col2:
                st.write("**Agreement by Question**")
                q_agree = agree_df.groupby("question")["agrees"].mean().reset_index()
                q_agree.columns = ["Question", "Agreement Rate"]
                q_agree["Agreement Rate"] = q_agree["Agreement Rate"].apply(lambda x: f"{x*100:.1f}%")
                st.dataframe(q_agree, use_container_width=True, hide_index=True)

        st.divider()

        # Original marks table
        st.subheader("Marks table")
        st.dataframe(chart_df.reset_index(), use_container_width=True, hide_index=True)


# =================================================================
# STEP 8 - Publish
# =================================================================
elif step == STEP_LABELS[7]:
    st.header("Step 8 · Publish results")
    st.caption("Nothing is visible to students until you publish here.")

    if not state.results:
        st.warning("Please process the scripts in Step 3 first.")
    else:
        st.dataframe(pd.DataFrame([{
            "student": sid,
            "final marks": state.final_marks.get(sid, r.get("final_marks")),
            "published": r.get("published", False),
        } for sid, r in state.results.items()]),
            use_container_width=True, hide_index=True)

        confirm = st.checkbox("I have reviewed the marks and want to publish them to the students")

        if st.button("Publish all results", type="primary", disabled=not confirm):
            published, failed = 0, []
            for student_id, result in state.results.items():
                sub_id = result.get("submission_id")
                if sub_id is None:
                    continue
                marks = state.final_marks.get(student_id, result.get("final_marks"))
                client.post(f"/api/submissions/{sub_id}/approve",
                            params={"final_marks": marks if marks is not None else 0.0})
                resp = client.post(f"/api/submissions/{sub_id}/publish")
                if resp.status_code == 200:
                    result["published"] = True
                    published += 1
                else:
                    failed.append(student_id)
            st.success(f"Published {published} result(s). Students can now see their own marks.")
            for student in failed:
                st.error(f"Could not publish {student}.")
