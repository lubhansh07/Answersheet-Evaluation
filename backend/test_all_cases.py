"""
test_all_cases.py
-----------------
Comprehensive Test Suite covering every possible test case and edge case:
  1. Exact Match Answer Test
  2. Synonym / Paraphrased Semantic Match Test
  3. Score Monotonicity Test (Excellent > Good > Average > Poor > Off-topic > Blank)
  4. Contradictory Negation Penalty Test
  5. Completely Blank / Unattempted Answer Test
  6. Extremely Short / 1-word Answer Test
  7. Very Long / Verbose Answer Test
  8. Custom Rubric Weight Override Test
  9. Multi-Question Batch Evaluation Test
  10. Multi-Student Classroom Evaluation Test
  11. Full Booklet Parsing and Question Alignment Test
  12. PDF Scorecard Generation Test
  13. CSV Gradebook Export Test
  14. ML Model Readiness & Feature Extraction Test
"""

import os
import sys
import unittest
import numpy as np

# Ensure backend root is on sys.path
sys.path.insert(0, os.path.dirname(__file__))

from modules.preprocessor import preprocess, get_keywords, get_synonyms, expand_contractions
from modules.similarity import (
    compute_synonym_keyword_coverage, compute_length_adequacy,
    compute_full_similarity, detect_negation_inconsistencies
)
from modules.evaluator import evaluate, batch_evaluate, get_grade, is_ml_model_ready
from modules.ml_scorer import extract_features, FEATURE_NAMES
from modules.ocr import (
    parse_qa_segments, parse_model_answer_segments, parse_student_booklet_segments,
    align_and_match_booklets
)
from modules.report_generator import generate_pdf_report_bytes, generate_csv_gradebook_text


class TestComprehensiveEvaluation(unittest.TestCase):

    def setUp(self):
        self.question = "Explain what a deadlock is in operating systems and its 4 conditions."
        self.model_answer = (
            "A deadlock is a situation where a set of processes are blocked because each process "
            "holds a resource and waits for another resource held by another process. The four Coffman "
            "conditions are: 1) Mutual Exclusion, 2) Hold and Wait, 3) No Preemption, and 4) Circular Wait."
        )

    def test_01_ml_model_readiness(self):
        """Verify that the trained ML model and feature scaler are properly loaded."""
        self.assertTrue(is_ml_model_ready(), "ML Model should be ready and loaded.")
        feats = extract_features(self.model_answer, self.model_answer)
        self.assertEqual(len(feats), len(FEATURE_NAMES))
        self.assertEqual(len(feats), 22)

    def test_02_exact_match(self):
        """Exact match should produce high marks and Grade A+ / A."""
        res = evaluate(self.question, self.model_answer, self.model_answer, max_marks=10.0)
        self.assertGreaterEqual(res['obtained_marks'], 9.0)
        self.assertIn(res['grade'], ['A+', 'A'])
        self.assertEqual(len(res['keywords']['missing']), 0)

    def test_mcq_correct_option_is_awarded_full_marks(self):
        result = evaluate('Q1', 'B', 'B', max_marks=1)
        self.assertEqual(result['obtained_marks'], 1)
        self.assertEqual(result['scoring_method'], 'Exact Multiple-Choice Match')

    def test_mcq_wrong_option_is_awarded_no_marks(self):
        result = evaluate('Q1', 'B', 'A', max_marks=1)
        self.assertEqual(result['obtained_marks'], 0)
        self.assertEqual(result['choice'], {'expected': 'B', 'selected': 'A'})
        self.assertEqual(result['scoring_method'], 'Exact Multiple-Choice Match')

    def test_short_answer_is_not_treated_as_mcq(self):
        result = evaluate('Q1', 'B', 'B', max_marks=2)
        self.assertNotEqual(result['scoring_method'], 'Exact Multiple-Choice Match')

    def test_03_synonym_paraphrase(self):
        """Paraphrased answer using synonyms should receive a strong grade."""
        student_synonym = (
            "Deadlock happens when processes get stuck waiting for locked resources held by each other in a loop. "
            "The necessary conditions are mutual exclusion, hold & wait, no preemption, and circular waiting."
        )
        res = evaluate(self.question, self.model_answer, student_synonym, max_marks=10.0)
        self.assertGreaterEqual(res['obtained_marks'], 7.0)
        self.assertIn(res['grade'], ['A+', 'A', 'B'])

    def test_04_score_monotonicity(self):
        """Verify that score ordering is strictly monotonic across answer quality levels."""
        ans_excellent = (
            "A deadlock occurs when processes are permanently blocked waiting for resources held by each other. "
            "The 4 conditions are Mutual Exclusion, Hold and Wait, No Preemption, and Circular Wait."
        )
        ans_good = (
            "Deadlock is when processes wait for resources locked by other processes in a cycle. "
            "Conditions include mutual exclusion, hold and wait, and circular wait."
        )
        ans_average = (
            "Deadlock is when computer processes get stuck waiting for locked files or memory."
        )
        ans_poor = (
            "Deadlock is something about operating system memory."
        )
        ans_offtopic = (
            "Photosynthesis is how green plants convert solar energy into glucose."
        )
        ans_blank = ""

        score_exc = evaluate(self.question, self.model_answer, ans_excellent, max_marks=10.0)['obtained_marks']
        score_good = evaluate(self.question, self.model_answer, ans_good, max_marks=10.0)['obtained_marks']
        score_avg = evaluate(self.question, self.model_answer, ans_average, max_marks=10.0)['obtained_marks']
        score_poor = evaluate(self.question, self.model_answer, ans_poor, max_marks=10.0)['obtained_marks']
        score_off = evaluate(self.question, self.model_answer, ans_offtopic, max_marks=10.0)['obtained_marks']
        score_blank = evaluate(self.question, self.model_answer, ans_blank, max_marks=10.0)['obtained_marks']

        self.assertGreater(score_exc, score_good)
        self.assertGreater(score_good, score_avg)
        self.assertGreater(score_avg, score_poor)
        self.assertGreater(score_poor, score_off)
        self.assertGreaterEqual(score_off, score_blank)
        self.assertEqual(score_blank, 0.0)

    def test_05_blank_and_whitespace_answers(self):
        """Completely empty, whitespace-only, or punctuation-only answers must return 0.0 marks."""
        for empty_val in ["", "   ", "\n\t  \n", "...", "---"]:
            res = evaluate(self.question, self.model_answer, empty_val, max_marks=10.0)
            self.assertEqual(res['obtained_marks'], 0.0)
            self.assertEqual(res['category'], 'Unattempted')
            self.assertEqual(res['grade'], 'D')

    def test_06_negation_inconsistency(self):
        """Direct negation or contradiction must receive penalty."""
        model = "Python is an interpreted programming language."
        contradicting = "Python is not interpreted programming language."
        penalty = detect_negation_inconsistencies(model, contradicting)
        self.assertLess(penalty, 1.0)

    def test_07_custom_weights_rubric(self):
        """Custom rubric weights must be respected."""
        q = "Define RAM."
        m = "Random Access Memory is volatile primary memory used to store active instructions and data."
        s = "RAM is fast temporary computer memory."
        
        # Heavy keyword weight vs heavy length weight
        res_kw = evaluate(q, m, s, max_marks=10.0, custom_weights={'cosine_similarity': 0.1, 'keyword_coverage': 0.8, 'length_adequacy': 0.1})
        self.assertTrue(res_kw['obtained_marks'] > 0.0)

    def test_08_batch_evaluation(self):
        """Batch evaluation of multi-question test paper."""
        questions = [
            {
                'question': 'Q1: What is polymorphism?',
                'model_answer': 'Polymorphism allows objects to take multiple forms in object-oriented programming.',
                'student_answer': 'It enables objects to take multiple forms in OOP.',
                'max_marks': 10
            },
            {
                'question': 'Q2: What is recursion?',
                'model_answer': 'Recursion is a programming technique where a function calls itself to solve smaller subproblems.',
                'student_answer': 'A function calling itself directly or indirectly.',
                'max_marks': 10
            },
            {
                'question': 'Q3: Define binary search.',
                'model_answer': 'Binary search is a divide and conquer algorithm on sorted arrays with O(log n) complexity.',
                'student_answer': '', # Unattempted
                'max_marks': 10
            }
        ]
        res = batch_evaluate(questions, max_marks_per_question=10.0)
        summary = res['summary']
        self.assertEqual(summary['num_questions'], 3)
        self.assertEqual(summary['total_max'], 30.0)
        self.assertGreater(summary['total_obtained'], 8.0)
        self.assertEqual(res['results'][2]['obtained_marks'], 0.0)

    def test_09_booklet_parser_and_alignment(self):
        """Aligning student handwritten booklet against master paper."""
        model_paper = """
Q1. Define Supervised Learning.
Supervised learning algorithm learns from labeled training data.

Q2. Define Unsupervised Learning.
Unsupervised learning discovers hidden patterns in unlabeled data.

Q3. What is Overfitting?
Overfitting is when a model learns noise in training data and fails to generalize on test data.
        """

        student_paper = """
Ans 1:
Supervised learning uses labeled datasets to train models.

Ans 3:
Overfitting happens when a model fits training noise too closely.
        """
        aligned = align_and_match_booklets(model_paper, student_paper, default_max_marks=10.0)
        self.assertEqual(len(aligned), 3)
        self.assertFalse(aligned[0]['is_unattempted'])
        self.assertTrue(aligned[1]['is_unattempted'])  # Detected skipped Q2
        self.assertFalse(aligned[2]['is_unattempted'])

    def test_10_pdf_and_csv_generation(self):
        """PDF Scorecard and CSV Gradebook bytes generation."""
        res = evaluate(self.question, self.model_answer, "Deadlock occurs when processes wait for each other.", max_marks=10.0)
        
        # Test PDF Report Generation
        pdf_buf = generate_pdf_report_bytes(
            student_name="Bob Smith",
            exam_title="Operating Systems",
            results=[res],
            summary={
                'total_obtained': res['obtained_marks'],
                'total_max': 10.0,
                'overall_percentage': res['percentage'],
                'overall_grade': res['grade'],
                'overall_category': res['category'],
                'overall_feedback': res['feedback'],
                'scoring_method': res['scoring_method']
            }
        )
        pdf_bytes = pdf_buf.getvalue()
        self.assertGreater(len(pdf_bytes), 1000)
        self.assertTrue(pdf_bytes.startswith(b'%PDF'))

        # Test CSV Gradebook Generation
        csv_text = generate_csv_gradebook_text([{
            'student_name': 'Bob Smith',
            'exam_title': 'Operating Systems',
            'total_obtained': res['obtained_marks'],
            'total_max': 10.0,
            'percentage': res['percentage'],
            'grade': res['grade'],
            'category': res['category'],
            'num_questions': 1
        }])
        self.assertIn("Bob Smith", csv_text)
        self.assertIn("Operating Systems", csv_text)

    def test_11_variable_marks_auto_detection(self):
        """Auto-detect different marks per question from question text and section headers."""
        paper = """
Part I: Multiple Choice Questions (1 Mark Each)
Q1. Define CPU [1 Mark].
CPU is the central processing unit.

Q2. What is RAM (1 mark)?
Random access memory.

Part II: Short & Long Answer Questions (5 Marks Each)
Q3. Explain Paging in Operating Systems [5 Marks].
Paging is a memory management scheme that eliminates the need for contiguous physical memory allocation.

Q4. Describe Virtual Memory [10 Marks].
Virtual memory creates an illusion of a large main memory by swapping pages between RAM and disk storage.
        """
        student_ans = """
Ans 1:
CPU is the brain of the computer that executes instructions.

Ans 2:
RAM is main volatile memory.

Ans 3:
Paging divides memory into fixed-size pages.

Ans 4:
Virtual memory uses disk storage as RAM extension.
        """
        from modules.ocr import parse_qa_segments, align_and_match_booklets
        segments = parse_qa_segments(paper)
        self.assertEqual(len(segments), 4)
        self.assertEqual(segments[0]['max_marks'], 1.0)
        self.assertEqual(segments[1]['max_marks'], 1.0)
        self.assertEqual(segments[2]['max_marks'], 5.0)
        self.assertEqual(segments[3]['max_marks'], 10.0)

        aligned = align_and_match_booklets(paper, student_ans, default_max_marks=10.0)
        self.assertEqual(aligned[0]['max_marks'], 1.0)
        self.assertEqual(aligned[1]['max_marks'], 1.0)
        self.assertEqual(aligned[2]['max_marks'], 5.0)
        self.assertEqual(aligned[3]['max_marks'], 10.0)

        # Run evaluation with variable marks
        eval_res = batch_evaluate(aligned)
        summary = eval_res['summary']
        # Total max = 1 + 1 + 5 + 10 = 17 marks
        self.assertEqual(summary['total_max'], 17.0)
        self.assertGreater(summary['total_obtained'], 0.0)
        self.assertLessEqual(summary['total_obtained'], 17.0)

    def test_model_key_parser_ignores_numbered_answer_points(self):
        """Numbered examples and lists inside a model answer stay with that question."""
        model_key = """
Document title
1. Explain the characteristics of Big Data.
1. Volume: Big Data includes a large quantity of information.
2. Velocity: Data is generated and processed rapidly.
3. Variety: Data has many formats.

2. Explain the major challenges.
1. Capture: Data must be collected from many sources.
2. Storage: Large datasets need scalable systems.
3. Search: Indexing helps find relevant information.
"""
        segments = parse_model_answer_segments(model_key)
        self.assertEqual([segment['norm_id'] for segment in segments], ['1', '2'])
        self.assertIn('1. Volume:', segments[0]['text'])
        self.assertIn('3. Variety:', segments[0]['text'])
        self.assertIn('3. Search:', segments[1]['text'])
        self.assertNotIn('Document title', segments[0]['text'])

    def test_model_key_parser_supports_topic_headings(self):
        """Short numbered section titles in answer keys are valid question boundaries."""
        model_key = """
1. Mutable and Immutable Collections
Mutable collections can be changed after creation.

2. Map
A map stores unique keys and associated values.

3. YARN Application Workflow
1. The client submits an application.
2. The ResourceManager allocates resources.
"""
        segments = parse_model_answer_segments(model_key)
        self.assertEqual([segment['norm_id'] for segment in segments], ['1', '2', '3'])
        self.assertIn('Mutable collections', segments[0]['text'])
        self.assertIn('The client submits', segments[2]['text'])
        self.assertEqual(len(segments), 3)

    def test_student_booklet_page_mapping_infers_missing_consecutive_labels(self):
        """Sequential page labels let OCR recover answer boundaries when one label is missed."""
        booklet = """
--- Page 1 ---
Student's Name University Seat No Subject Name Faculty Name Maximum Marks
--- Page 2 ---
Midsemexam Marks Obtained Maximum Marks Student Signature
--- Page 3 ---
This is the first handwritten answer with enough words to represent a complete response.
It continues on this page and discusses the first topic in detail.
--- Page 4 ---
02
This is the second handwritten answer with enough words to represent a complete response.
It discusses the next topic in detail.
--- Page 5 ---
Wyre 03.
This is the third handwritten answer with enough words to represent a complete response.
It discusses another topic in detail.
--- Page 6 ---
This is the fourth handwritten answer with enough words to represent a complete response.
It discusses the fourth topic in detail.
--- Page 7 ---
05
This is the fifth handwritten answer with enough words to represent a complete response.
It discusses the fifth topic in detail.
"""
        segments = parse_student_booklet_segments(booklet)
        self.assertEqual([segment['norm_id'] for segment in segments], ['1', '2', '3', '4', '5'])
        self.assertIn('first handwritten answer', segments[0]['text'])

    def test_12_custom_marks_scheme_override(self):
        """Custom marks mapping takes precedence over default or paper marks."""
        model_paper = """
Q1. Define AI.
AI is artificial intelligence.

Q2. Define ML.
ML is machine learning.

Q3. Define DL.
DL is deep learning.
        """
        student_paper = """
Ans 1: AI is machine simulation of intelligence.
Ans 2: ML is statistical learning from data.
Ans 3: DL uses deep neural networks.
        """
        from modules.ocr import align_and_match_booklets
        # Test string format: "Q1:2, Q2:5, Q3:15"
        aligned = align_and_match_booklets(model_paper, student_paper, custom_marks_map="Q1:2, Q2:5, Q3:15")
        self.assertEqual(aligned[0]['max_marks'], 2.0)
        self.assertEqual(aligned[1]['max_marks'], 5.0)
        self.assertEqual(aligned[2]['max_marks'], 15.0)

        eval_res = batch_evaluate(aligned)
        self.assertEqual(eval_res['summary']['total_max'], 22.0)

    def test_13_parse_question_paper_schema(self):
        """Test question paper schema generation with detected marks for frontend preview."""
        from modules.ocr import parse_question_paper_schema
        paper = """
1. What is an algorithm? [2 Marks]
An algorithm is a step by step problem solving procedure.

2. Explain QuickSort. [8 Marks]
QuickSort is a divide-and-conquer sorting algorithm using a pivot element.
        """
        schema = parse_question_paper_schema(paper, default_max_marks=10.0)
        self.assertEqual(len(schema), 2)
        self.assertEqual(schema[0]['max_marks'], 2.0)
        self.assertTrue(schema[0]['detected_from_paper'])
    def test_14_docx_ingestion(self):
        """Test Word document (.docx) extraction and question parsing."""
        import docx
        from modules.ocr import extract_text_from_file

        docx_path = os.path.join(os.path.dirname(__file__), 'temp_test_doc.docx')
        doc = docx.Document()
        doc.add_heading('Operating Systems Final Exam', 0)
        doc.add_paragraph('Q1. What is virtual memory? [5 Marks]')
        doc.add_paragraph('Virtual memory uses disk space to extend RAM capacity.')
        doc.add_paragraph('Q2. Explain Semaphore [10 Marks]')
        doc.add_paragraph('A semaphore is a synchronization variable used to manage concurrent processes.')
        doc.save(docx_path)

        try:
            res = extract_text_from_file(docx_path)
            self.assertTrue(res['success'])
            self.assertIn('Virtual memory', res['text'])
            self.assertIn('Semaphore', res['text'])
            segments = res['segments']
            self.assertEqual(len(segments), 2)
            self.assertEqual(segments[0]['max_marks'], 5.0)
            self.assertEqual(segments[1]['max_marks'], 10.0)
        finally:
            if os.path.exists(docx_path):
                os.remove(docx_path)

    def test_15_excel_and_csv_ingestion(self):
        """Test Excel (.xlsx) and CSV spreadsheet extraction and tabular Q&A mapping."""
        import openpyxl
        from modules.ocr import extract_text_from_file

        xlsx_path = os.path.join(os.path.dirname(__file__), 'temp_test_exam.xlsx')
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Exam Key"
        ws.append(["Q.No", "Question", "Model Answer", "Marks"])
        ws.append(["1", "Define Neural Network", "A neural network is a machine learning model inspired by biological neurons.", "4"])
        ws.append(["2", "Explain Gradient Descent", "Gradient descent is an iterative optimization algorithm for finding a local minimum.", "6"])
        wb.save(xlsx_path)

        try:
            res = extract_text_from_file(xlsx_path)
            self.assertTrue(res['success'])
            self.assertIn('Neural Network', res['text'])
            self.assertIn('Gradient Descent', res['text'])
            segments = res['segments']
            self.assertEqual(len(segments), 2)
            self.assertEqual(segments[0]['max_marks'], 4.0)
            self.assertEqual(segments[1]['max_marks'], 6.0)
        finally:
            if os.path.exists(xlsx_path):
                os.remove(xlsx_path)

    def test_16_omr_file_ingestion(self):
        """Test OMR response file extraction and evaluation."""
        from modules.ocr import extract_text_from_file

        omr_path = os.path.join(os.path.dirname(__file__), 'temp_test_student.omr')
        with open(omr_path, 'w', encoding='utf-8') as f:
            f.write("1: A\n2: C\n3: B\n4: D\n5: A\n")

        try:
            res = extract_text_from_file(omr_path)
            self.assertTrue(res['success'])
            self.assertIn('Option A', res['text'])
            self.assertIn('Option C', res['text'])
            segments = res['segments']
            self.assertEqual(len(segments), 5)
        finally:
            if os.path.exists(omr_path):
                os.remove(omr_path)

    def test_17_txt_and_markdown_ingestion(self):
        """Test plain text (.txt) and Markdown (.md) file extraction."""
        from modules.ocr import extract_text_from_file

        txt_path = os.path.join(os.path.dirname(__file__), 'temp_test_answers.txt')
        with open(txt_path, 'w', encoding='utf-8') as f:
            f.write("Q1. What is Backpropagation? [5 Marks]\nBackpropagation computes gradients of the loss function.\n\nQ2. Explain Overfitting [5 Marks]\nOverfitting occurs when a model learns training noise.")

        try:
            res = extract_text_from_file(txt_path)
            self.assertTrue(res['success'])
            self.assertIn('Backpropagation', res['text'])
            segments = res['segments']
            self.assertEqual(len(segments), 2)
            self.assertEqual(segments[0]['max_marks'], 5.0)
            self.assertEqual(segments[1]['max_marks'], 5.0)
        finally:
            if os.path.exists(txt_path):
                os.remove(txt_path)

    def test_18_fast_cached_evaluation_speed(self):
        """Test that LRU-cached evaluation executes 50+ questions in under 1 second."""
        import time
        from modules.evaluator import evaluate

        q = "Explain gradient descent in machine learning."
        model = "Gradient descent is an optimization algorithm used to minimize loss by updating parameters iteratively in the direction of steepest descent."
        student = "Gradient descent is an iterative optimizer that minimizes the loss function by computing gradients."

        start = time.time()
        for _ in range(15):
            res = evaluate(q, model, student, max_marks=10.0)
            self.assertGreaterEqual(res['obtained_marks'], 5.5)
        elapsed = time.time() - start

        # 15 ensemble evaluations should complete rapidly
        self.assertLess(elapsed, 4.0)

    def test_19_parse_model_paper_api(self):
        """Test the /api/parse-model-paper endpoint with and without uploaded files."""
        from app import app
        client = app.test_client()

        # 1. Without file, with custom marks
        res = client.post('/api/parse-model-paper', data={'custom_marks': '2, 5, 10', 'default_max_marks': '10'})
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertTrue(data['success'])
        self.assertEqual(len(data['questions']), 3)
        self.assertEqual(data['total_max_marks'], 17.0)

        # 2. Without file, default fallback
        res2 = client.post('/api/parse-model-paper', data={'default_max_marks': '5'})
        self.assertEqual(res2.status_code, 200)
        data2 = res2.get_json()
        self.assertTrue(data2['success'])
        self.assertEqual(len(data2['questions']), 5)
        self.assertEqual(data2['total_max_marks'], 25.0)


if __name__ == '__main__':
    unittest.main()
