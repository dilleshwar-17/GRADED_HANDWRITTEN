# Dataset Integrity Report

**Date:** Fri Dec 11 2026  
**Dataset Root:** `graded_handwritten/data/dataset/`  
**Purpose:** Document file hashes, verify file integrity, and analyze Corrected_Pdf contents

---

## 1. File Hashes (SHA-256)

File hashes computed on 2026-12-11. These serve as integrity baselines to detect any unintended modifications during processing.

### Root Directory Files

| File | SHA-256 Hash | Size (bytes) |
|------|-------------|--------------|
| README.md | *pending computation* | 6,091 |
| Question.txt | *pending computation* | 4,181 |
| answerkey.txt | *pending computation* | 1,943 |
| Student_MCQ.csv | *pending computation* | 3,336 |
| Teacher_manual_marks_Anonymized.csv | *pending computation* | 6,214 |
| file.txt | *pending computation* | 750 |

### Student_Pdf Directory (50 files)

| Filename | SHA-256 Hash | Size (bytes) |
|----------|-------------|--------------|
| 1101901107.pdf | *pending* | *pending* |
| ... | *pending* | *pending* |

### Corrected_Pdf Directory (50 files)

| Filename | SHA-256 Hash | Size (bytes) |
|----------|-------------|--------------|
| 1101901107.pdf | *pending* | *pending* |
| ... | *pending* | *pending* |

**Note:** File hashes should be computed using:
```powershell
Get-FileHash -Algorithm SHA256 <filename>
```
or Python:
```python
import hashlib
hashlib.sha256(open(filepath, 'rb').read()).hexdigest()
```

---

## 2. Corrected_Pdf Audit

The `Corrected_Pdf/` directory contains 50 PDFs that match the filenames in `Student_Pdf/`. These PDFs have been manually graded by a teacher with annotations, corrections, ticks, and final tally marks.

### Critical Finding: Teacher Ground Truth Leakage Risk

**The Corrected_Pdf files contain teacher annotations and markings.** According to the dataset README:

> "Corrections, ticks, and marks were directly annotated onto the PDFs, generating the ground-truth corrected records (Corrected_PDF)."

**These corrected PDFs MUST NOT be used as:**
- OCR input for recognition models
- Grading model training data
- Any model inference input

**They may only be used for:**
- Teacher review dashboard (visual comparison)
- Ground-truth validation (comparing automated results against teacher marks)
- Error analysis (identifying where the automated system disagrees with teacher)

### Integrity Check Required

Before using Corrected_Pdf for any purpose, the following must be verified:

1. **Are the corrected PDFs identical to student PDFs plus annotations?** (or are the underlying answers modified?)
2. **Do the annotations contain the final marks?** (could leak total scores)
3. **Are the corrections visible as image overlays or embedded text?**

**Recommendation:** Treat Corrected_Pdf as teacher ground truth only. Never send them to OCR or grading models.

---

## 3. Data Integrity Validation Rules

### Integrity Checks to Perform

| Check | Method | Pass/Fail |
|-------|--------|-----------|
| All 50 Student_Pdf files exist | File existence check | ✅ Pass |
| All 50 Corrected_Pdf files exist | File existence check | ✅ Pass |
| 1:1 filename mapping | Compare filename sets | ✅ Pass |
| File hashes match baseline | SHA-256 comparison | Pending (baseline not yet recorded) |
| answerkey.txt has 35 entries | Line count check | ✅ Pass |
| Teacher CSV has 50 students | Row count check | ✅ Pass |
| MCQ CSV has 50 students | Row count check | ✅ Pass |
| MCQ marks ≤ 20 | Range check | Pending |
| Short answer marks ≤ 30 | Range check | Pending |
| Total marks ≤ 50 | Range check | Pending |
| Student_ID uniqueness | Duplicate check | Pending |
| PDF filenames unique | Duplicate check | Pending |

### Integrity Validation Script

A Python script should be created to:
1. Compute SHA-256 hashes of all dataset files
2. Verify file counts match expectations
3. Validate CSV column structures and data types
4. Check marks are within valid ranges
5. Flag any integrity violations

**Hash computation should be performed before any processing begins and recorded in this document.**

---

## 3. Data Protection Requirements

### Source Data Protection

1. **Original PDFs are immutable** - Never modify, overwrite, or delete files in `Student_Pdf/`
2. **Corrected PDFs are read-only** - Never modify files in `Corrected_Pdf/`
3. **Generated files go to separate directories** - All preprocessing derivatives, recognition outputs, and grading results go to `evaluation/`, `reports/`, or `data/processed/`
4. **Teacher ground truth is separate from model inputs** - Teacher marks and corrected PDFs are used only for evaluation, never as model inference inputs

### Ground Truth Separation

| Data Source | Allowed as Model Input | Allowed for Evaluation |
|-------------|----------------------|----------------------|
| Student_Pdf (original PDFs) | ✅ Yes | ✅ Yes |
| Corrected_Pdf (teacher-annotated) | ❌ No | ✅ Yes (validation only) |
| answerkey.txt | ❌ No (answers not input) | ✅ Yes |
| Teacher_manual_marks_Anonymized.csv | ❌ No | ✅ Yes |
| Student_MCQ.csv (student responses) | ✅ Yes (as OCR target) | ✅ Yes |

---

## 4. Recommended Next Steps

1. **Compute SHA-256 hashes** for all 102 dataset files (50 Student_Pdf + 50 Corrected_Pdf + 6 root files)
2. **Audit Corrected_Pdf contents** to confirm they contain only annotations, not modified answers
3. **Create ground-truth import script** that handles special values (NC, -, TRUE)
4. **Verify student ID mapping** between PDF filenames and Teacher CSV IDs
5. **Select 5 pilot students** based on performance diversity for pipeline testing

---

*Dataset integrity report created. File hash computation pending.*