# Dataset Audit Report

**Date:** Fri Dec 11 2026  
**Dataset Root:** `graded_handwritten/data/dataset/`  
**Purpose:** Comprehensive audit of the 50-student handwritten examination dataset for validation and benchmarking

---

## 1. Dataset Overview

| Property | Value |
|----------|-------|
| Total Students | 50 |
| Total Questions | 35 |
| MCQ Questions (Q1-Q20) | 20 (1 mark each) |
| Short Answer Questions (Q21-Q35) | 15 (2 marks each) |
| Maximum Total Marks | 50 |
| Dataset Source | Dinesh K P (kp.dinesh@yahah.com) |
| Subject | Data Science |

---

## 2. File Inventory

### Root Directory Files

| File | Size (bytes) | Description |
|------|-------------|-------------|
| `README.md` | 6,091 | Dataset documentation with data dictionary |
| `Question.txt` | 4,181 | Full exam text (Q1-Q35 with options/instructions) |
| `answerkey.txt` | 1,943 | Ground-truth correct answers (CSV format) |
| `Student_MCQ.csv` | 3,336 | Student MCQ responses (Q1-Q20) |
| `Teacher_manual_marks_Anonymized.csv` | 6,214 | Teacher-assigned itemized marks |
| `file.txt` | 750 | Auxiliary metadata - lists 50 student PDF filenames |

### Sub-Directories

| Directory | File Count | Description |
|-----------|-----------|-------------|
| `Student_Pdf/` | 50 | Raw, uncorrected student answer sheet PDFs |
| `Corrected_Pdf/` | 50 | Teacher-annotated PDFs with corrections and marks |

---

## 3. Answer Key Structure

The answer key (`answerkey.txt`) contains 35 entries in CSV format:

| Question Range | Type | Count | Marks Each | Total Marks |
|---------------|------|-------|------------|-------------|
| Q1-Q20 | MCQ | 20 | 1 | 20 |
| Q21-Q35 | Short_Answer | 15 | 2 | 30 |
| **Total** | | **35** | | **50** |

### Sample Answer Key Entries

| Q# | Type | Correct Answer |
|----|------|----------------|
| Q1 | MCQ | B |
| Q2 | MCQ | C |
| Q3 | MCQ | A |
| Q21 | Short_Answer | "A type of ML where the model is trained on labeled data with known inputs and outputs." |
| Q22 | Short_Answer | "Overfitting; the model has memorized the training data but failed to generalize." |
| Q33 | Short_Answer | "An optimization algorithm used to minimize the cost function by iteratively moving toward the steepest descent." |
| Q35 | Short_Answer | "It transforms data into a higher-dimensional space to find a non-linear decision boundary." |

---

## 4. Student Identification

### PDF Filenames (from `file.txt`)

The `file.txt` contains 50 student PDF filenames. All follow the pattern `1101901###.pdf` except one anomaly:

| Line | Filename | Notes |
|------|----------|-------|
| 1 | 1101901107.pdf | Standard format |
| ... | ... | ... |
| 41 | **1101091091.pdf** | **ANOMALY** - Different pattern (missing '9' at position 5) |
| ... | ... | ... |
| 50 | 1101901093.pdf | Standard format |

**49 of 50 filenames follow the `1101901###` pattern. One file (line 41) follows `1101091###` pattern.**

### Teacher CSV Student IDs

The `Teacher_manual_marks_Anonymized.csv` uses sequential anonymized identifiers:
- `Student_1` through `Student_50`

**No direct mapping exists between PDF filenames (1101901###) and Teacher CSV IDs (Student_1-Student_50).** The mapping must be inferred from row order (row 1 = Student_1, etc.).

### Student MCQ CSV Student IDs

The `Student_MCQ.csv` uses the same `1101901###` format as PDF filenames:
- First column: Student ID (e.g., `1101901107`)
- Second column: Student Name (e.g., `Suy chakriya`)
- Columns 3-22: MCQ answers Q1-Q20 (A/B/C/D)

**50 student records present.**

---

## 5. CSV Schema Analysis

### Student_MCQ.csv

| Column | Type | Description | Nullable |
|--------|------|-------------|----------|
| Unnamed: 0 | string | Student ID (e.g., 1101901107) | No |
| Unnamed: 1 | string | Student Name | No |
| 1-20 | string (A/B/C/D) | MCQ answers Q1-Q20 | Yes (some empty) |

**Total rows:** 50 (excluding header)  
**Header issue:** First row contains `Unnamed: 0`, `Unnamed: 1` instead of proper column names

### Teacher_manual_marks_Anonymized.csv

| Column | Type | Description | Nullable |
|--------|------|-------------|----------|
| Student_ID | string | Anonymized ID (Student_1-Student_50) | No |
| Student_Name | string | Anonymized name (Anonymous_1-Anonymous_50) | No |
| MCQ mark | float | Aggregated MCQ score (max 20) | Yes |
| 2 marks | float | Aggregated short answer score (max 30) | Yes |
| total | float | Total score (max 50) | Yes |
| 1-20 | string | Student MCQ answers Q1-Q20 | Yes |
| 21-35 | float | Short answer marks Q21-Q35 (0.0-2.0) | Yes (NC, -, TRUE possible) |

**Total rows:** 50 (excluding header)

### Special Values in Teacher CSV

| Value | Meaning | Frequency |
|-------|---------|-----------|
| `NC` | No mark awarded, not corrected | Present |
| `-` | Dash (no mark) | Present |
| `TRUE` | Boolean true (treated as correct) | Present |
| `2` (no decimal) | Integer instead of float | Present |
| `` (empty) | Missing value | Present |

---

## 6. PDF Directory Analysis

### Student_Pdf (Original Student Inputs)

| Property | Value |
|----------|-------|
| File Count | 50 |
| File Pattern | `1101901###.pdf` (49 files) + `1101091091.pdf` (1 anomaly) |
| Page Counts | 2-6 pages per student |
| Page Distribution | 2pp: 4 students, 3pp: 1 student, 4pp: 40 students, 5pp: 1 student, 6pp: 4 students |
| File Sizes | 718,952 bytes to 4,621,964 bytes |
| Content Type | Scanned handwritten answer sheets (image-based PDFs) |

### Corrected_Pdf (Teacher-Annotated)

| Property | Value |
|----------|-------|
| File Count | 50 |
| File Pattern | Matches Student_Pdf filenames |
| Content | Teacher annotations, corrections, ticks, marks |
| Naming | Matches Student_Pdf filenames exactly |

**Critical:** Corrected_Pdf contains teacher annotations and markings. These MUST NOT be used as OCR or grading model inputs without explicit recording, as they contain teacher ground truth that would leak into model training.

---

## 7. ID Mapping Analysis

### Mapping Status

| Mapping Direction | Status | Notes |
|------------------|--------|-------|
| PDF filename ↔ Teacher CSV ID | **NOT DIRECTLY MAPPED** | PDF uses `1101901###`, Teacher CSV uses `Student_1-Student_50` |
| PDF filename ↔ MCQ CSV ID | **DIRECT MATCH** | Both use `1101901###` format |
| Teacher CSV ID ↔ MCQ CSV ID | **NOT DIRECTLY MAPPED** | Different ID schemes |

### Mapping Strategy

The mapping between PDF filenames and Teacher CSV IDs must be inferred from row order:
- Row 1 in Teacher CSV = `Student_1` → Row 1 in MCQ CSV = `1101901107.pdf`
- Row 2 in Teacher CSV = `Student_2` → Row 2 in MCQ CSV = `1101901111.pdf`
- etc.

**This positional mapping is fragile and should be verified before use.**

---

## 8. Data Quality & Missing Files

### Observed Issues

| Issue | Severity | Description |
|-------|----------|-------------|
| `file.txt` line 41 anomaly | Medium | `1101091091.pdf` deviates from `1101901###` pattern |
| `Student_MCQ.csv` header | Low | Headers are `Unnamed: 0`, `Unnamed: 1` instead of proper names |
| Teacher CSV special values | Medium | `NC`, `-`, `TRUE`, empty values present |
| Teacher CSV type inconsistency | Low | Some marks as integers (e.g., `2` instead of `2.0`) |
| Corrected_Pdf content unknown | High | Must be audited before use - may contain teacher annotations |
| PDF rendering | High | Poppler not installed; cannot convert PDFs to images |

### Missing Files

No missing files observed. All 50 original PDFs and 50 corrected PDFs are present.

---

## 9. Language/Script Observations

| Script | Expected Usage | Tesseract Pack Status |
|--------|--------------|----------------------|
| English | Primary (MCQ options, question text) | ✅ Installed (`eng`) |
| Tamil | Not expected | ❌ Not installed |
| Bengali | Not expected | ❌ Not installed |
| Hindi/Devanagari | Not expected | ❌ Not installed |
| Telugu | Not expected | ❌ Not installed |

The exam is in English with MCQ options A/B/C/D and short answer questions in English. Only English language pack is needed for this dataset.

---

## 10. Ambiguities Requiring Decision

| Ambiguity | Impact | Recommended Action |
|-----------|--------|-------------------|
| PDF filename ↔ Teacher CSV ID mapping | High | Verify positional mapping or add explicit mapping file |
| Corrected_Pdf contents | High | Audit before use - may contain teacher ground truth |
| `NC`/`-`/`TRUE` special values | Medium | Define handling rules in grading logic |
| MCQ CSV header names | Low | Rename columns during import |
| Poppler not installed | High | Required for PDF-to-image conversion |

---

## 10. Source Integrity Verification

**No source files modified.** All dataset files remain in their original state. File hashes should be computed before any processing to ensure integrity.

**File hashes (SHA-256) should be computed for:**
- All 50 Student_Pdf files
- All 50 Corrected_Pdf files
- answerkey.txt
- Question.txt
- Student_MCQ.csv
- Teacher_manual_marks_Anonymized.csv

---

## 11. Recommended Next Steps

1. **Install poppler** for PDF-to-image conversion (manual download required)
2. **Audit Corrected_Pdf** to determine if they contain teacher annotations that could leak ground truth
3. **Verify student ID mapping** between PDF filenames and Teacher CSV IDs
4. **Compute file hashes** for all dataset files before processing
5. **Create ground-truth import script** that handles special values (NC, -, TRUE)
6. **Select 5 pilot students** based on performance diversity for pipeline testing

---

*Dataset audit complete. All findings documented.*