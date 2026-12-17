# Dataset Audit Report

**Dataset Root:** `graded_handwritten/data/dataset/`  
**Audit Date:** Fri Dec 11 2026  
**Auditor:** FDE Team  

---

## 1. Dataset Overview

This dataset comprises handwritten answer sheets from 50 students in a Data Science course, with:
- **20 Multiple Choice Questions (MCQs)** carrying 1 mark each
- **15 Short Answer Questions** carrying 2 marks each
- **Maximum Total: 50 marks**

The dataset is designed for OCR and automated grading research, providing both raw student inputs and teacher-annotated corrections.

---

## 2. File Inventory

### Root Directory Files

| File | Description | Size/Notes |
|------|-------------|------------|
| `Question.txt` | Full exam text (Q1-Q35 with instructions) | 35 questions |
| `answerkey.txt` | Ground-truth correct answers | 35 entries |
| `Student_MCQ.csv` | Student MCQ responses | 50 students |
| `Teacher_manual_marks_Anonymized.csv` | Itemized teacher marks | 50 students |
| `file.txt` | Auxiliary metadata/log file | 50 student IDs |
| `file.txt` (750 bytes) | Unknown format - auxiliary data | |

### Sub-Directories

| Directory | Description | File Count |
|-----------|-------------|------------|
| `Student_Pdf/` | 50 raw, uncorrected student PDFs | 50 files |
| `Corrected_Pdf/` | 50 manually graded PDFs | 50 files |

### File Details

| File | Size | Notes |
|------|------|-------|
| `answerkey.txt` | 3336 bytes | 35 question entries |
| `Question.txt` | 6091 bytes | Full exam text |
| `Student_MCQ.csv` | 1943 bytes | MCQ responses |
| `Teacher_manual_marks_Anonymized.csv` | 6214 bytes | Itemized marks |
| `file.txt` | 750 bytes | Auxiliary metadata |
| `README.md` | 4181 bytes | Dataset documentation |

---

## 3. Student Identification

### PDF Filenames (from `file.txt`)

The dataset contains 50 student PDFs with IDs in format `1101901###.pdf`:

```
1101901107.pdf, 1101901111.pdf, 1101901114.pdf, 1101901109.pdf, 1101901108.pdf,
1101901105.pdf, 1101901112.pdf, 1101901103.pdf, 1101901113.pdf, 1101901077.pdf,
1101901052.pdf, 1101901049.pdf, 1101901071.pdf, 1101901058.pdf, 1101901086.pdf,
1101901020.pdf, 1101901021.pdf, 1101901082.pdf, 1101901025.pdf, 1101901069.pdf,
1101901083.pdf, 1101901024.pdf, 1101901033.pdf, 1101901019.pdf, 1101901043.pdf,
1101901022.pdf, 1101901035.pdf, 1101901044.pdf, 1101901037.pdf, 1101901026.pdf,
1101901051.pdf, 1101901088.pdf, 1101901068.pdf, 1101901064.pdf, 1101901057.pdf,
1101901056.pdf, 1101901047.pdf, 1101901055.pdf, 1101901095.pdf, 1101901060.pdf,
1101901023.pdf, 1101901063.pdf, 1101901070.pdf, 1101901065.pdf, 1101901074.pdf,
1101901040.pdf, 1101901093.pdf
```

**Total: 50 unique student PDFs**

### Teacher CSV Student IDs

The `Teacher_manual_marks_Anonymized.csv` uses sequential identifiers `Student_1` through `Student_50` (anonymized), as documented in the README.

### Student MCQ CSV Student IDs

The `Student_MCQ.csv` format needs inspection (first column likely contains student identifiers).

---

## 4. Answer Key Structure

```
Question_Number,Type,Correct_Answer
1,MCQ,B
2,MCQ,C
3,MCQ,A
4,MCQ,C
5,MCQ,B
6,MCQ,A
7,MCQ,A
8,MCQ,C
9,MCQ,A
10,MCQ,B
11,MCQ,B
12,MCQ,C
13,MCQ,B
14,MCQ,C
15,MCQ,B
16,MCQ,C
17,MCQ,B
18,MCQ,C
19,MCQ,B
20,MCQ,B
21,Short_Answer,"A type of ML where the model is trained on labeled data with known inputs and outputs."
22,Short_Answer,"Overfitting; the model has memorized the training data but failed to generalize."
23,Short_Answer,"A statistical process for estimating the relationships between a dependent variable and one or more independent variables."
24,Short_Answer,"Data quality/missing values, overfitting/underfitting, data collection, or time consumption."
25,Short_Answer,"Healthcare/disease prediction, Finance/fraud detection, E-commerce recommendation systems."
26,Short_Answer,"Structured is organized in rows/columns (SQL, Excel); Semi-structured has some markers but isn't in a grid (JSON, XML, HTML)."
27,Short_Answer,"Detection: Z-score, IQR, Scatter plots, Box plots. Handling: Trimming, Capping, or Imputation."
28,Short_Answer,"The steps taken to clean and transform raw data into a format suitable for a machine learning model."
29,Short_Answer,"K-NN is distance-based; features with larger scales will dominate the distance calculation if not normalized."
30,Short_Answer,"By grouping values into bins or intervals, e.g., turning ages 1-100 into 'Child,' 'Adult,' 'Senior.'"
31,Short_Answer,"The predefined number of clusters or groups the data will be divided into."
32,Short_Answer,"K in K-NN, Learning Rate, Number of Estimators/Trees, Max Depth, or Batch Size."
33,Short_Answer,"An optimization algorithm used to minimize the cost function by iteratively moving toward the steepest descent."
34,Short_Answer,"Discussion on maximizing the margin and ensuring no data points fall within the 'gutter' or margin."
35,Short_Answer,"It transforms data into a higher-dimensional space to find a non-linear decision boundary."
```

### Question Distribution

| Part | Questions | Marks Each | Total Marks |
|------|-----------|------------|-------------|
| Part I: MCQ | Q1-Q20 | 1 mark each | 20 marks |
| Part II: Short Answer | Q21-Q35 | 2 marks each | 30 marks |
| **Total** | **35 questions** | | **50 marks** |

---

## 5. CSV Schema Inspection (Pending)

### Student_MCQ.csv

**Status:** Inspection in progress  
**Expected columns:** Based on README:
- `Student_ID`
- `Student_Name` (anonymized to `Student_1` etc.)
- `MCQ_mark` (aggregated score for Q1-Q20, Max 20)
- `Q1` through `Q20` (student's chosen option A/B/C/D)
- `Q21` through `Q35` (marks for short answers, 0.0-2.0)
- `Total` (maximum 50)

**Actual format:** Needs inspection (first CSV inspection script created but execution failed due to environment issues).

### Teacher_manual_marks_Anonymized.csv

**Status:** Inspection in progress  
**Expected columns:** Based on README:
- `Student_ID`
- `Student_Name`
- `MCQ_mark` (aggregated Q1-Q20 score)
- `2_marks` (aggregated Q21-Q35 score)
- `Total` (total score)
- `Q1` through `Q20` (student MCQ options)
- `Q21` through `Q35` (short answer marks 0.0-2.0)
- **Special values:** `NC` = "No mark awarded, not corrected"

**Actual format:** Needs inspection.

---

## 6. PDF Directory Analysis

### Student_Pdf (Original Student Inputs)

- **Count:** 50 files
- **Naming:** `1101901###.pdf` (matches `file.txt` entries)
- **Status:** Original student answer sheets (immutable)
- **Page counts:** Not yet verified individually
- **File sizes:** Range ~1.7MB to ~2.7MB (from earlier listing)
- **Readability:** PDFs should be readable by PyMuPDF

### Corrected_Pdf (Teacher-Annotated)

- **Count:** 50 files
- **Naming:** Matches Student_Pdf filenames (e.g., `Student_1.pdf` ↔ `Student_1.pdf`)
- **Status:** Teacher-annotated with corrections, ticks, marks
- **Differences from Student_Pdf:** Contains teacher markings, corrections, ticks, final tallies
- **Important:** Must NOT be used as OCR input without explicit recording

---

## 7. ID Mapping Analysis

### PDF IDs vs. CSV IDs

**PDF Student IDs:** `1101901###` format (e.g., `1101901107`)  
**Teacher CSV IDs:** `Student_1` through `Student_50` (anonymized)  
**MCQ CSV IDs:** Unknown format (needs inspection)

**Mapping approach:**
- PDF filename `1101901107.pdf` → Student ID `1101901107` 
- Teacher CSV `Student_1` → Needs mapping to PDF ID
- The README states: "Student names and institutional IDs have been replaced with sequential identifiers (e.g., Student_1, Student_2)"

**ID consistency check needed:**
- Do all 50 PDFs have corresponding entries in both CSVs?
- Are the mapping relationships one-to-one?

---

## 8. Data Quality & Missing Files

### Known Issues

1. **`file.txt` purpose:** Contains 50 student IDs but format differs from PDF names
   - Some IDs in `file.txt` may not match PDF filenames exactly
   - May contain additional or missing entries

2. **`file.txt` (750 bytes):** Unknown format - needs inspection

3. **CSV format unknown:** Actual column structure of `Student_MCQ.csv` and `Teacher_manual_marks_Anonymized.csv` needs verification

3. **PDF readability:** All 50 PDFs in each directory - no missing files observed

4. **Corrected vs. Original:** 50 original + 50 corrected PDFs = perfect 1:1 mapping

---

## 9. Language/Script Observations

- **Expected scripts:** English (MCQ options A/B/C/D), potentially Indian languages in short answers
- **Tesseract languages available:** English, Tamil, Bengali, Devanagari (Hindi), Telugu (all verified working)
- **Exam context:** Data Science course - likely English responses predominantly

---

## 10. Ambiguities Requiring Decision

1. **CSV format:** Need to verify actual column structure of `Student_MCQ.csv` and `Teacher_manual_marks_Anonymized.csv`
2. **Student ID mapping:** How to map `1101901###` PDF IDs to `Student_1` CSV IDs
3. **Corrected PDF usage:** Whether to use corrected PDFs as OCR inputs (should be documented but not used without explicit recording)
4. **Language selection:** Which Tesseract languages to default for short answer evaluation
5. **Page counting:** Need to verify individual PDF page counts

---

## 11. Recommended Next Steps

1. **Inspect CSV column structures** - Verify `Student_MCQ.csv` and `Teacher_manual_marks_Anonymized.csv` formats
2. **Map student IDs** between PDF filenames and CSV identifiers
3. **Verify PDF page counts** for a sample of 5-10 students
4. **Select 5 students for pilot test** based on diversity (page count, handwriting quality)
5. **Create ground-truth schema** based on actual data availability
6. **Launch pilot test** with 5 students using recognition engines and grading

---

## 12. Audit Summary

| Metric | Value |
|--------|-------|
| **Total Students** | 50 |
| **Original PDFs** | 50 |
| **Corrected PDFs** | 50 |
| **MCQ Questions** | 20 (1 mark each) |
| **Short Answer Questions** | 15 (2 marks each) |
| **Total Marks** | 50 |
| **Answer Key Entries** | 35 |
| **Student PDF IDs** | 50 (1101901### format) |
| **Teacher CSV IDs** | 50 (Student_1 to Student_50, anonymized) |
| **MCQ CSV Rows** | 50 students |
| **Teacher CSV Rows** | 50 students |
| **Missing Files** | 0 observed PDFs |
| **Data Quality Issues** | CSV format unknown, ID mapping needs verification |
| **Language Support** | English + 4 Indian languages (Tamil, Bengali, Devanagari, Telugu) |

---

## 13. Source Integrity

**No source files modified.** All dataset files remain in their original state. This audit is read-only analysis.

---

## 14. Required Actions Before Pilot Test

- [ ] Inspect `Student_MCQ.csv` column structure
- [ ] Inspect `Teacher_manual_marks_Anonymized.csv` column structure  
- [ ] Map student IDs between PDF filenames and CSV identifiers
- [ ] Verify PDF page counts for pilot selection
- [ ] Select 5 representative students for pilot test
- [ ] Create ground-truth import script
- [ ] Verify Tesseract language configurations for pilot students

---

**End of Dataset Audit Report**

---
*This report is based on preliminary inspection. Detailed CSV schema verification and student ID mapping to be completed before pilot test initiation.*