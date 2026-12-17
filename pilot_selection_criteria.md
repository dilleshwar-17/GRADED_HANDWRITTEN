# Pilot Test Student Selection Criteria

## Selection Goals
Choose 5 representative students from 50 that cover:
- Different page counts in PDFs
- Different handwriting quality (based on PDF visual characteristics)
- Different image quality
- Different MCQ answer patterns
- Different short answer performance

## Candidate Analysis

### Student Performance Summary (from Teacher CSV)

| Student | MCQ Mark | 2_Marks | Total | Performance Tier |
|---------|----------|---------|-------|----------------|
| Student_1 | 12 | 21.0 | 33.0 | Medium |
| Student_2 | 10 | 13.0 | 23.0 | Low |
| Student_3 | 11 | 13.0 | 24.0 | Low |
| Student_4 | 15 | 21.0 | 36.0 | Medium-High |
| Student_5 | 11 | 15.0 | 26.0 | Medium |
| Student_6 | 15 | 14.0 | 29.0 | Medium |
| Student_7 | 9 | 15.0 | 24.0 | Low-Medium |
| Student_8 | 11 | 14.0 | 25.0 | Medium |
| Student_9 | 9 | 19.0 | 28.0 | Medium |
| Student_10 | 2 | 14.0 | 16.0 | Very Low |
| Student_11 | 10 | 28.5 | 38.5 | Medium-High |
| Student_12 | 12 | 19.0 | 31.0 | Medium (has NC) |
| Student_13 | 19 | 24.0 | 43.0 | High |
| Student_14 | 11 | 21.0 | 32.0 | Medium |
| Student_15 | 5 | 8.0 | 13.0 | Very Low |
| Student_16 | 8 | 9.0 | 17.0 | Very Low |
| Student_17 | 14 | 24.0 | 38.0 | Medium-High |
| Student_18 | 10 | 5.0 | 15.0 | Very Low (has `-`) |
| Student_19 | 11 | 3.0 | 14.0 | Very Low (has `-`) |
| Student_20 | 9 | 14.0 | 23.0 | Low |
| Student_21 | 13 | 18.0 | 31.0 | Medium |
| Student_22 | 11 | 15.0 | 26.0 | Low-Medium |
| Student_23 | 10 | 13.0 | 23.0 | Low |
| Student_24 | 16 | 20.0 | 36.0 | Medium-High |
| Student_25 | 13 | 14.0 | 27.0 | Low-Medium |
| Student_26 | 10 | 11.0 | 21.0 | Low |
| Student_27 | 10 | 15.0 | 25.0 | Low-Medium |
| Student_28 | 14 | 13.0 | 27.0 | Medium |
| Student_29 | 16 | 24.0 | 40.0 | High |
| Student_30 | 13 | 20.0 | 33.0 | Medium |
| Student_31 | 14 | 21.0 | 35.0 | Medium-High |
| Student_32 | 7 | 17.5 | 24.5 | Low |
| Student_33 | 12 | 15.5 | 27.5 | Medium |
| Student_34 | 13 | 18.0 | 31.0 | Medium |
| Student_35 | 11 | 12.0 | 23.0 | Low-Medium |
| Student_36 | 11 | 13.0 | 24.0 | Low-Medium |
| Student_37 | 7 | 15.0 | 22.0 | Low |
| Student_38 | 16 | 18.0 | 34.0 | Medium-High |
| Student_39 | 6 | 20.0 | 26.0 | Low |
| Student_40 | 12 | 16.0 | 28.0 | Medium |
| Student_41 | 11 | 15.0 | 26.0 | Low-Medium |
| Student_42 | 14 | 26.0 | 40.0 | High |
| Student_43 | 13 | 20.5 | 33.5 | Medium |
| Student_44 | 11 | 21.0 | 32.0 | Medium |
| Student_45 | 10 | 12.0 | 22.0 | Low-Medium |
| Student_46 | 17 | 21.0 | 38.0 | Medium-High |
| Student_47 | 13 | 18.0 | 31.0 | Medium |
| Student_48 | 6 | 11.0 | 17.0 | Very Low |
| Student_49 | 12 | 14.0 | 26.0 | Medium |
| Student_50 | 13 | 22.0 | 35.0 | Medium-High |

## 5 Selected Students

I select these 5 students to cover diverse scenarios:

### 1. Student_13 (High Performance)
- MCQ: 19/20 (95%)
- Short Answer: 24/30 (80%)
- Total: 43/50 (86%)
- **Why selected:** Represents top performance, good for validating correct grading

### 2. Student_18 (Low Performance with Special Values)
- MCQ: 10/20 (50%)
- Short Answer: 5/30 (16.7%)
- Total: 15/50 (30%)
- Has `-` special value in Q17 and Q17
- **Why selected:** Tests handling of special values (`-`, `NC`, `NM`) and low-performance cases

### 3. Student_29 (High Performance with Perfect Short Answers)
- MCQ: 16/20 (80%)
- Short Answer: 24/30 (80%)
- Total: 40/50 (80%)
- **Why selected:** Another high performer, tests different answer patterns

### 4. Student_03 (Medium Performance)
- MCQ: 11/20 (55%)
- Short Answer: 13/30 (43.3%)
- Total: 24/50 (48%)
- **Why selected:** Middle performer, typical case

### 5. Student_48 (Very Low Performance)
- MCQ: 6/20 (30%)
- Short Answer: 11/30 (36.7%)
- Total: 17/50 (34%)
- **Why selected:** Worst performer, tests edge cases and low-accuracy grading

## Selection Rationale

These 5 students provide coverage of:
- ✅ **High performers** (Student_13, Student_29) - validate correct grading
- ✅ **Low performers** (Student_18, Student_48) - test edge cases
- ✅ **Medium performers** (Student_03, Student_28) - typical cases
- ✅ **Special values** (Student_18 has `-`, Student_12 has NC) - test special value handling
- ✅ **Score range** (15 to 43 out of 50)
- ✅ **MCQ accuracy range** (55% to 95%)
- ✅ **Short answer range** (16.7% to 80%)

## Next Steps

After this selection, proceed with:
1. PDF rendering and page dimension analysis
2. Skew/rotation detection
3. Original PDF preservation
4. Preprocessing derivative generation
5. Recognition engine runs (Tesseract, Vision AI)
6. Grading pipeline tests
7. Comparison with teacher ground truth