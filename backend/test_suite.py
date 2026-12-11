"""
test_suite.py
-------------
Automated verification tests for all updated modules:
  - Computer Vision & Deskew enhancement
  - NLP Preprocessor & Synonym synsets
  - Similarity & Negation checks
  - Evaluator & Rubric weight customization
  - PDF Scorecard generation
  - CSV Gradebook generation
"""

import os
import sys
import unittest
import numpy as np
from PIL import Image

# Ensure backend root is on sys.path
sys.path.insert(0, os.path.dirname(__file__))

from modules.preprocessor import preprocess, get_keywords, get_synonyms, expand_contractions
from modules.similarity import (
    compute_synonym_keyword_coverage, compute_length_adequacy,
    compute_full_similarity, detect_negation_inconsistencies
)
from modules.evaluator import evaluate, batch_evaluate, get_grade, is_ml_model_ready
from modules.ocr import parse_qa_segments, extract_text_from_file
from modules.report_generator import generate_pdf_report_bytes, generate_csv_gradebook_text


class TestEvaluationPipeline(unittest.TestCase):

    def test_preprocessor_contractions_and_synonyms(self):
        text = "Students don't understand that machine learning is a subset of AI."
        expanded = expand_contractions(text)
        self.assertIn("not", expanded)

        # Test synonym retrieval
        syns = get_synonyms("fast")
        self.assertTrue(len(syns) >= 1)
        self.assertIn("fast", syns)

        # Preprocessed output
        processed = preprocess("Machine Learning algorithms learn from data.")
        self.assertIn("machine", processed)
        self.assertIn("learn", processed)

    def test_synonym_aware_similarity(self):
        model = "Supervised learning requires labeled training data to predict outcomes."
        student = "Supervised learning uses labeled training data to predict outcomes."
        
        sim = compute_full_similarity(model, student)
        self.assertTrue(sim['cosine_similarity'] > 0.5)
        self.assertTrue(sim['keyword_coverage'] > 0.5)
        self.assertTrue(len(sim['matched_keywords']) > 0)

    def test_negation_inconsistencies(self):
        model = "Python is an interpreted programming language."
        contradicting_student = "Python is not interpreted programming language."
        penalty = detect_negation_inconsistencies(model, contradicting_student)
        self.assertLess(penalty, 1.0)

    def test_evaluator_with_ml_and_custom_rubric(self):
        question = "What is Cloud Computing?"
        model_ans = "Cloud computing is on-demand delivery of computing services including servers, storage, databases, and networking over the internet."
        student_ans = "Cloud computing provides computing services and data storage over the internet on demand with servers."

        # Verify ML model readiness
        self.assertTrue(is_ml_model_ready())

        # Default evaluation
        res_default = evaluate(question, model_ans, student_ans, max_marks=10)
        self.assertIn('grade', res_default)
        self.assertIn('obtained_marks', res_default)
        self.assertTrue(res_default['obtained_marks'] >= 5.0)
        self.assertTrue(len(res_default['feedback_details']) > 0)

        # Custom rubric evaluation
        custom_weights = {
            'cosine_similarity': 0.60,
            'keyword_coverage': 0.25,
            'length_adequacy': 0.15
        }
        res_custom = evaluate(question, model_ans, student_ans, max_marks=10, custom_weights=custom_weights)
        self.assertTrue(res_custom['obtained_marks'] > 0)

    def test_qa_segmentation_parser(self):
        raw_ocr_text = """
Q1. What is polymorphism?
Polymorphism allows objects to take multiple forms in object-oriented programming.

Q2. Define recursion.
Recursion is when a function calls itself directly or indirectly.
        """
        segments = parse_qa_segments(raw_ocr_text)
        self.assertEqual(len(segments), 2)
        self.assertEqual(segments[0]['question_id'], 'Q1')
        self.assertEqual(segments[1]['question_id'], 'Q2')

    def test_pdf_report_and_csv_generation(self):
        question = "Explain DNS."
        model_ans = "Domain Name System translates domain names to IP addresses."
        student_ans = "DNS translates human friendly domain names to machine IP addresses."
        res = evaluate(question, model_ans, student_ans, max_marks=10)

        # Test PDF Report generation
        pdf_buf = generate_pdf_report_bytes(
            student_name="Alice Johnson",
            exam_title="Computer Networks",
            results=[res],
            summary={
                'total_obtained': res['obtained_marks'],
                'total_max': 10,
                'overall_percentage': res['percentage'],
                'overall_grade': res['grade'],
                'overall_category': res['category'],
                'overall_feedback': res['feedback'],
                'scoring_method': res['scoring_method']
            }
        )
        pdf_bytes = pdf_buf.getvalue()
        self.assertTrue(len(pdf_bytes) > 500)
        self.assertTrue(pdf_bytes.startswith(b'%PDF'))

        # Test CSV Gradebook generation
        csv_str = generate_csv_gradebook_text([{
            'student_name': 'Alice Johnson',
            'exam_title': 'Computer Networks',
            'total_obtained': 8.5,
            'total_max': 10.0,
            'percentage': 85.0,
            'grade': 'A',
            'category': 'Good',
            'num_questions': 1
        }])
        self.assertIn("Alice Johnson", csv_str)
        self.assertIn("Computer Networks", csv_str)

    def test_booklet_alignment_and_evaluation(self):
        master_model_booklet = """
Q1. Define supervised learning.
Supervised learning algorithm trains on labeled input and target output pairs.

Q2. Define unsupervised learning.
Unsupervised learning models discover hidden patterns in unlabeled data.

Q3. What is overfitting?
Overfitting occurs when a model learns noise in training data and fails to generalize.
        """

        student_booklet = """
Ans 1:
Supervised learning uses labeled training datasets to train predictive models.

Ans 3:
Overfitting happens when the machine learning model fits training noise and performs poorly on test data.
        """
        # Note: Student skipped Q2.
        from modules.ocr import align_and_match_booklets
        aligned = align_and_match_booklets(master_model_booklet, student_booklet, default_max_marks=10.0)

        self.assertEqual(len(aligned), 3)
        self.assertEqual(aligned[0]['question_id'], 'Q1')
        self.assertFalse(aligned[0]['is_unattempted'])
        self.assertEqual(aligned[1]['question_id'], 'Q2')
        self.assertTrue(aligned[1]['is_unattempted']) # Skipped question detected
        self.assertEqual(aligned[2]['question_id'], 'Q3')
        self.assertFalse(aligned[2]['is_unattempted'])

        # Run batch evaluation on aligned booklet
        eval_res = batch_evaluate(aligned)
        self.assertEqual(len(eval_res['results']), 3)
        self.assertTrue(eval_res['summary']['total_obtained'] > 0)
        self.assertEqual(eval_res['results'][1]['obtained_marks'], 0.0) # Unattempted Q2 gets 0

    def test_class_multi_student_batch(self):
        master_key = """
Q1. What is regression?
Regression is a technique to model and predict continuous numerical outcomes.

Q2. What is classification?
Classification assigns discrete class labels to inputs.
        """

        student_1_text = """
Ans 1: Regression predicts continuous numerical target variables based on features.
Ans 2: Classification predicts categorical class labels.
        """

        student_2_text = """
Ans 1: Regression is for predicting numbers.
Ans 2: 
        """

        from modules.ocr import align_and_match_booklets
        s1_aligned = align_and_match_booklets(master_key, student_1_text, default_max_marks=10.0)
        s2_aligned = align_and_match_booklets(master_key, student_2_text, default_max_marks=10.0)

        s1_eval = batch_evaluate(s1_aligned)
        s2_eval = batch_evaluate(s2_aligned)

        self.assertTrue(s1_eval['summary']['total_obtained'] > s2_eval['summary']['total_obtained'])
        self.assertEqual(len(s1_eval['results']), 2)
        self.assertEqual(len(s2_eval['results']), 2)


if __name__ == '__main__':
    unittest.main()
