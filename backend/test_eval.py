from modules.preprocessor import preprocess, get_keywords
from modules.evaluator import evaluate

# Test preprocessing
raw = 'Machine learning is a subset of artificial intelligence that enables systems to learn from data'
cleaned = preprocess(raw)
print('Preprocessed:', cleaned)
print('Keywords:', get_keywords(raw))

# Test evaluation
result = evaluate(
    question='What is machine learning?',
    model_answer='Machine learning is a subset of artificial intelligence that enables systems to learn and improve from experience without being explicitly programmed.',
    student_answer='Machine learning is a type of AI that allows computers to learn from data and make decisions without being explicitly programmed.',
    max_marks=10
)

print()
print('=== EVALUATION RESULT ===')
print(f'Obtained Marks : {result["obtained_marks"]} / {result["max_marks"]}')
print(f'Percentage     : {result["percentage"]}%')
print(f'Grade          : {result["grade"]} ({result["category"]})')
print(f'Feedback       : {result["feedback"]}')
print()
print('Score Breakdown:')
for k, v in result['breakdown'].items():
    print(f'  {k}: {v}%')
print()
print('Matched keywords:', result['keywords']['matched'])
print('Missing keywords:', result['keywords']['missing'])
print()
print('TEST PASSED')
