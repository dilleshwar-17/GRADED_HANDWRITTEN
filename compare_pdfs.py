import fitz  # PyMuPDF

# Compare first student's original and corrected PDFs
doc1 = fitz.open('data/dataset/Student_Pdf/1101901107.pdf')
doc2 = fitz.open('data/dataset/Corrected_Pdf/1101901107.pdf')

print('=== Original PDF (Student_Pdf) ===')
print(f'Pages: {doc1.page_count}')
first_text = doc1[0].get_text()
print(f'First page text (first 100 chars): {first_text[:100]}')

print('\n=== Corrected PDF ===')
print(f'Pages: {doc2.page_count}')
second_text = doc2[0].get_text()
print(f'First page text (first 100 chars): {second_text[:100]}')

# Check for differences
if first_text != second_text:
    print('\n✅ PDFs are different (as expected - corrections present)')
else:
    print('\n⚠️ PDFs are identical')

# Look for teacher annotations keywords
teacher_keywords = ['tick', 'correction', 'mark', 'grade', 'annotation']
for kw in teacher_keywords:
    count1 = first_text.lower().count(kw)
    count2 = second_text.lower().count(kw)
    print(f'Keyword \"{kw}\": Original={count1}, Corrected={count2}')

doc1.close()
doc2.close()