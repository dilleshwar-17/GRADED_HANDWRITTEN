import json

with open('evaluation/vision_ai_direct_grade_results.json', 'r', encoding='utf-8') as f:
    data = json.load(f)

print('Students processed:', data['students_processed'])
print('Failed:', len(data['failed_students']))

for r in data['results']:
    scores = r['scores']
    mcq_scores = {k: v for k, v in scores.items() if k.startswith('Q') and int(k[1:]) <= 20}
    sa_scores = {k: v for k, v in scores.items() if k.startswith('Q') and int(k[1:]) > 20}

    mcq_correct = sum(1 for v in mcq_scores.values() if v == 1.0)
    mcq_total = len(mcq_scores)
    mcq_np = sum(1 for v in mcq_scores.values() if v == 'not_present')

    sa_scored = sum(1 for v in sa_scores.values() if v not in ('not_present', None, ''))
    sa_total = len(sa_scores)
    sa_np = sum(1 for v in sa_scores.values() if v == 'not_present')
    sa_correct = sum(1 for v in sa_scores.values() if v == 2.0)
    sa_partial = sum(1 for v in sa_scores.values() if v == 1.0)
    sa_wrong = sum(1 for v in sa_scores.values() if v == 0.0)

    mcq_pct = mcq_correct / mcq_total * 100
    print(f"{r['student_id']}: MCQ={mcq_correct}/{mcq_total} ({mcq_pct:.0f}%) np={mcq_np} | SA scored={sa_scored}/{sa_total} np={sa_np} full={sa_correct} partial={sa_partial} wrong={sa_wrong}")

all_mcq_correct = sum(sum(1 for k, v in r['scores'].items() if k.startswith('Q') and int(k[1:]) <= 20 and v == 1.0) for r in data['results'])
all_mcq_total = sum(len([k for k in r['scores'] if k.startswith('Q') and int(k[1:]) <= 20]) for r in data['results'])
all_mcq_np = sum(sum(1 for k, v in r['scores'].items() if k.startswith('Q') and int(k[1:]) <= 20 and v == 'not_present') for r in data['results'])

all_sa_scored = sum(sum(1 for k, v in r['scores'].items() if k.startswith('Q') and int(k[1:]) > 20 and v not in ('not_present', None, '')) for r in data['results'])
all_sa_total = sum(len([k for k in r['scores'] if k.startswith('Q') and int(k[1:]) > 20]) for r in data['results'])
all_sa_np = sum(sum(1 for k, v in r['scores'].items() if k.startswith('Q') and int(k[1:]) > 20 and v == 'not_present') for r in data['results'])
all_sa_full = sum(sum(1 for k, v in r['scores'].items() if k.startswith('Q') and int(k[1:]) > 20 and v == 2.0) for r in data['results'])
all_sa_partial = sum(sum(1 for k, v in r['scores'].items() if k.startswith('Q') and int(k[1:]) > 20 and v == 1.0) for r in data['results'])
all_sa_wrong = sum(sum(1 for k, v in r['scores'].items() if k.startswith('Q') and int(k[1:]) > 20 and v == 0.0) for r in data['results'])

print(f'')
print(f'OVERALL (10 students):')
mcq_overall_pct = all_mcq_correct / all_mcq_total * 100
sa_overall_pct = all_sa_scored / all_sa_total * 100
print(f'MCQ: {all_mcq_correct}/{all_mcq_total} = {mcq_overall_pct:.1f}% (not_present: {all_mcq_np})')
print(f'SA: scored={all_sa_scored}/{all_sa_total} ({sa_overall_pct:.1f}%) not_present={all_sa_np} full={all_sa_full} partial={all_sa_partial} wrong={all_sa_wrong}')