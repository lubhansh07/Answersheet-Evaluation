"""
Test suite for Auth, SQLite Storage, and Multi-Subject Evaluation Endpoints.
"""
import sys
import os
import json
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))
from app import app
from modules.db import init_db, get_student_multi_subject_report, get_all_evaluations

class TestAuthAndStorage(unittest.TestCase):
    def setUp(self):
        init_db()
        self.client = app.test_client()

    def test_01_teacher_login_success(self):
        res = self.client.post('/api/auth/login', json={
            'identifier': 'teacher',
            'password': 'admin123'
        })
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertTrue(data['success'])
        self.assertEqual(data['user']['role'], 'teacher')
        self.assertEqual(data['user']['full_name'], 'Dr. Alok Verma')

    def test_02_student_login_success(self):
        res = self.client.post('/api/auth/login', json={
            'identifier': 'CS101',
            'password': 'student123'
        })
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertTrue(data['success'])
        self.assertEqual(data['user']['role'], 'student')
        self.assertEqual(data['user']['student_id'], 'CS101')
        self.assertEqual(data['user']['full_name'], 'Aryan Sharma')

    def test_03_invalid_login(self):
        res = self.client.post('/api/auth/login', json={
            'identifier': 'CS101',
            'password': 'wrongpassword'
        })
        self.assertEqual(res.status_code, 401)

    def test_04_student_multi_subject_report_shows_all_subjects(self):
        res = self.client.get('/api/evaluations/student/CS101')
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertTrue(data['success'])
        self.assertEqual(data['student_name'], 'Aryan Sharma')
        self.assertEqual(data['student_id'], 'CS101')
        # All 4 subjects must be present at once!
        self.assertGreaterEqual(data['total_subjects_count'], 4)
        self.assertGreaterEqual(len(data['records']), 4)
        subjects = [r['subject_name'] for r in data['records']]
        self.assertIn('Machine Learning', subjects)
        self.assertIn('Data Structures & Algorithms', subjects)
        self.assertIn('Operating Systems', subjects)
        self.assertIn('Computer Networks', subjects)

    def test_05_save_and_retrieve_evaluation(self):
        payload = {
            'student_name': 'Ananya Iyer',
            'student_id': 'CS104',
            'subject_name': 'Cloud Computing',
            'exam_title': 'Cloud Architecture Midterm',
            'total_obtained': 9.5,
            'total_max': 10.0,
            'percentage': 95.0,
            'grade': 'A+',
            'category': 'Excellent',
            'feedback': 'Exceptional understanding of AWS and microservices architecture.',
            'scoring_method': 'ML Ensemble',
            'detailed_results': [
                {
                    'question_id': 'Q1',
                    'question': 'Explain the CAP theorem in distributed systems.',
                    'model_answer': 'CAP theorem states that a distributed system can deliver at most two of Consistency, Availability, and Partition tolerance.',
                    'student_answer': 'CAP theorem proves that distributed databases can guarantee only two out of consistency, availability, and partition tolerance simultaneously.',
                    'obtained_marks': 9.5,
                    'max_marks': 10.0,
                    'percentage': 95.0,
                    'grade': 'A+',
                    'feedback': 'Accurate statement of CAP tradeoffs.'
                }
            ],
            'summary': {
                'total_obtained': 9.5,
                'total_max': 10.0,
                'overall_percentage': 95.0,
                'overall_grade': 'A+',
                'overall_category': 'Excellent'
            }
        }
        save_res = self.client.post('/api/evaluations/save', json=payload)
        self.assertEqual(save_res.status_code, 201)
        save_data = save_res.get_json()
        self.assertTrue(save_data['success'])
        rec_id = save_data['record_id']
        self.assertIsNotNone(rec_id)

        # Check in student portal for Ananya Iyer
        st_res = self.client.get('/api/evaluations/student/CS104')
        self.assertEqual(st_res.status_code, 200)
        st_data = st_res.get_json()
        self.assertEqual(st_data['student_name'], 'Ananya Iyer')
        self.assertEqual(st_data['records'][0]['subject_name'], 'Cloud Computing')

        # Check in teacher gradebook records
        gb_res = self.client.get('/api/evaluations/records?search=Cloud')
        self.assertEqual(gb_res.status_code, 200)
        gb_data = gb_res.get_json()
        self.assertGreaterEqual(gb_data['count'], 1)

    def test_06_summary_stats(self):
        res = self.client.get('/api/evaluations/summary-stats')
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertTrue(data['success'])
        self.assertGreaterEqual(data['total_evaluations'], 7)
        self.assertGreaterEqual(data['total_students'], 3)
        self.assertGreaterEqual(data['total_subjects'], 4)

if __name__ == '__main__':
    unittest.main()
