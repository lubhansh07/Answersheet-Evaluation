"""
db.py
-----
MongoDB persistent storage module for EvalAI Answer Sheet Evaluation System.
Supports:
  - Live MongoDB Server (Local localhost:27017 or Cloud MongoDB Atlas via MONGODB_URI)
  - Persistent Disk-Backed Document Store (backend/mongodb_store.json) for instant,
    zero-setup offline persistence across restarts and reboots.
"""

import os
import json
import re
import hashlib
import datetime
from typing import Dict, List, Optional, Any

try:
    import pymongo
    from bson import ObjectId
    PYMONGO_AVAILABLE = True
except ImportError:
    PYMONGO_AVAILABLE = False

try:
    import mongomock
    MONGOMOCK_AVAILABLE = True
except ImportError:
    MONGOMOCK_AVAILABLE = False

# MongoDB Connection Configuration
MONGODB_URI = os.environ.get('MONGODB_URI', 'mongodb://localhost:27017')
DB_NAME = os.environ.get('MONGODB_DB_NAME', 'evalai_academic_db')
STORE_FILE = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'mongodb_store.json')

_mongo_client = None
_mongo_db = None
_is_using_mock = False


def _save_store_to_disk():
    """Persist all collections from MongoDB/MongoMock to disk file for persistent offline storage."""
    global _mongo_db, _is_using_mock
    if _mongo_db is None:
        return
    try:
        users = list(_mongo_db.users.find({}))
        evaluations = list(_mongo_db.evaluations.find({}))
        review_requests = list(_mongo_db.review_requests.find({}))

        def _clean_docs(docs):
            out = []
            for d in docs:
                item = dict(d)
                if '_id' in item:
                    item['_id'] = str(item['_id'])
                out.append(item)
            return out

        data = {
            "version": "2.1",
            "last_updated": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "users": _clean_docs(users),
            "evaluations": _clean_docs(evaluations),
            "review_requests": _clean_docs(review_requests)
        }
        with open(STORE_FILE, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    except Exception as e:
        print(f"[MongoDB Store] Warning saving store to disk: {e}")


def _load_store_from_disk(db) -> bool:
    """Load persistent users and evaluations from disk into database."""
    if not os.path.exists(STORE_FILE):
        return False
    try:
        with open(STORE_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)
        users = data.get('users', [])
        evaluations = data.get('evaluations', [])
        review_requests = data.get('review_requests', [])

        if users:
            for u in users:
                if '_id' in u and isinstance(u['_id'], str):
                    try:
                        u['_id'] = ObjectId(u['_id'])
                    except Exception:
                        pass
            db.users.drop()
            db.users.insert_many(users)

        if evaluations:
            for e in evaluations:
                if '_id' in e and isinstance(e['_id'], str):
                    try:
                        e['_id'] = ObjectId(e['_id'])
                    except Exception:
                        pass
            db.evaluations.drop()
            db.evaluations.insert_many(evaluations)

        if review_requests:
            for r in review_requests:
                if '_id' in r and isinstance(r['_id'], str):
                    try:
                        r['_id'] = ObjectId(r['_id'])
                    except Exception:
                        pass
            db.review_requests.drop()
            db.review_requests.insert_many(review_requests)

        print(f"[MongoDB Store] Loaded {len(users)} users and {len(evaluations)} evaluations from persistent disk file.")
        return True
    except Exception as e:
        print(f"[MongoDB Store] Notice loading disk file: {e}")
        return False


def get_mongo_db():
    """
    Connect to MongoDB.
    Tries live MongoDB instance first; falls back to persistent MongoMock if server is offline.
    """
    global _mongo_client, _mongo_db, _is_using_mock
    if _mongo_db is not None:
        return _mongo_db

    if PYMONGO_AVAILABLE:
        try:
            client = pymongo.MongoClient(MONGODB_URI, serverSelectionTimeoutMS=1000)
            client.admin.command('ping')
            _mongo_client = client
            _mongo_db = client[DB_NAME]
            _is_using_mock = False
            safe_uri = MONGODB_URI.split('@')[-1] if '@' in MONGODB_URI else MONGODB_URI
            print(f"[MongoDB] Connected successfully to Live MongoDB ({safe_uri}/{DB_NAME})")
            return _mongo_db
        except Exception:
            pass

    if MONGOMOCK_AVAILABLE:
        print("[MongoDB] Initializing High-Performance Persistent MongoDB Engine...")
        _mongo_client = mongomock.MongoClient()
        _mongo_db = _mongo_client[DB_NAME]
        _is_using_mock = True
        return _mongo_db

    raise RuntimeError("Neither pymongo nor mongomock is available. Please run: pip install pymongo mongomock")


def hash_password(password: str) -> str:
    """SHA-256 password hash with salt."""
    salt = "evalai_secure_salt_2026"
    return hashlib.sha256((salt + password).encode('utf-8')).hexdigest()


def _format_doc(doc: Dict[str, Any]) -> Dict[str, Any]:
    """Helper to convert MongoDB _id to JSON-serializable string/int for Flask."""
    if not doc:
        return {}
    res = dict(doc)
    if '_id' in res:
        res['mongo_id'] = str(res['_id'])
        res['id'] = str(res['_id'])
        if 'numeric_id' in res:
            res['id'] = res['numeric_id']
        res.pop('_id', None)
    return res


def init_db():
    """Initialize MongoDB collections, indexes, load persistent disk data, or seed initial demo data."""
    db = get_mongo_db()

    try:
        db.users.create_index('username', unique=True)
        db.users.create_index('student_id')
        db.evaluations.create_index([('student_id', pymongo.ASCENDING), ('subject_name', pymongo.ASCENDING)])
        db.evaluations.create_index('subject_name')
        db.evaluations.create_index('created_at')
    except Exception:
        pass

    # Load from disk only if collection is empty
    if db.users.count_documents({}) == 0:
        loaded = _load_store_from_disk(db)
        if not loaded or db.users.count_documents({}) == 0:
            _seed_demo_data(db)
            _save_store_to_disk()



def _seed_demo_data(db):
    """Seed demo faculty and student accounts with rich multi-subject evaluations in MongoDB."""
    print("[MongoDB] Seeding MongoDB collections with demo teachers, students, and multi-subject records...")

    # 1. Teachers Collection
    demo_teachers = [
        {
            "numeric_id": 1,
            "username": "teacher",
            "password_hash": hash_password("admin123"),
            "full_name": "Dr. Alok Verma",
            "role": "teacher",
            "student_id": None,
            "email": "alok.verma@university.edu",
            "department": "Computer Science & Engineering",
            "created_at": "2026-08-01 10:00:00"
        },
        {
            "numeric_id": 2,
            "username": "prof_sharma",
            "password_hash": hash_password("admin123"),
            "full_name": "Prof. Sunita Sharma",
            "role": "teacher",
            "student_id": None,
            "email": "s.sharma@university.edu",
            "department": "Artificial Intelligence",
            "created_at": "2026-08-01 10:00:00"
        }
    ]
    db.users.insert_many(demo_teachers)

    # 2. Students Collection
    demo_students = [
        {
            "numeric_id": 3,
            "username": "CS101",
            "password_hash": hash_password("student123"),
            "full_name": "Aryan Sharma",
            "role": "student",
            "student_id": "CS101",
            "email": "aryan.sharma@student.edu",
            "department": "Computer Science & Engineering",
            "created_at": "2026-08-05 09:30:00"
        },
        {
            "numeric_id": 4,
            "username": "CS102",
            "password_hash": hash_password("student123"),
            "full_name": "Priya Patel",
            "role": "student",
            "student_id": "CS102",
            "email": "priya.patel@student.edu",
            "department": "Computer Science & Engineering",
            "created_at": "2026-08-05 09:30:00"
        },
        {
            "numeric_id": 5,
            "username": "CS103",
            "password_hash": hash_password("student123"),
            "full_name": "Rahul Verma",
            "role": "student",
            "student_id": "CS103",
            "email": "rahul.verma@student.edu",
            "department": "Computer Science & Engineering",
            "created_at": "2026-08-05 09:30:00"
        },
        {
            "numeric_id": 6,
            "username": "CS104",
            "password_hash": hash_password("student123"),
            "full_name": "Ananya Iyer",
            "role": "student",
            "student_id": "CS104",
            "email": "ananya.iyer@student.edu",
            "department": "Computer Science & Engineering",
            "created_at": "2026-08-05 09:30:00"
        }
    ]
    db.users.insert_many(demo_students)

    # 3. Multi-Subject Evaluations (MongoDB Documents)
    demo_evaluations = [
        # Student 1: Aryan Sharma (CS101) - 4 Subjects
        {
            "numeric_id": 1,
            "student_id": "CS101",
            "student_name": "Aryan Sharma",
            "subject_name": "Machine Learning",
            "exam_title": "Mid-Term Examination 2026",
            "total_obtained": 18.0,
            "total_max": 20.0,
            "percentage": 90.0,
            "grade": "A+",
            "category": "Excellent",
            "feedback": "Outstanding comprehension of gradient descent, loss functions, and bias-variance tradeoff.",
            "scoring_method": "Stacking ML Ensemble",
            "detailed_results": [
                {
                    "question_id": "Q1",
                    "question": "What is gradient descent and how does learning rate affect optimization?",
                    "model_answer": "Gradient descent is a first-order iterative optimization algorithm for finding a local minimum of a differentiable function. The learning rate determines the step size taken towards the minimum.",
                    "student_answer": "Gradient descent is an optimization algorithm used to minimize the cost function by iteratively moving in the direction of steepest descent. Learning rate controls the size of steps.",
                    "obtained_marks": 9.2,
                    "max_marks": 10.0,
                    "percentage": 92.0,
                    "grade": "A+",
                    "feedback": "Clear explanation of optimization principles and learning rate dynamics.",
                    "breakdown": {"cosine_similarity": 94.2, "keyword_coverage": 90.0, "length_adequacy": 95.0},
                    "keywords": {"matched": ["gradient descent", "optimization", "minimize", "cost function", "steepest descent", "learning rate"], "missing": ["first-order", "differentiable function"]}
                },
                {
                    "question_id": "Q2",
                    "question": "Explain the bias-variance tradeoff in machine learning.",
                    "model_answer": "Bias is error from erroneous assumptions in the learning algorithm, leading to underfitting. Variance is error from sensitivity to small fluctuations in the training set, causing overfitting.",
                    "student_answer": "Bias is error caused by oversimplifying the model leading to underfitting. Variance is error from model complexity causing overfitting on training data.",
                    "obtained_marks": 8.8,
                    "max_marks": 10.0,
                    "percentage": 88.0,
                    "grade": "A",
                    "feedback": "Strong understanding of underfitting and overfitting tradeoffs.",
                    "breakdown": {"cosine_similarity": 91.5, "keyword_coverage": 85.0, "length_adequacy": 90.0},
                    "keywords": {"matched": ["bias", "variance", "underfitting", "overfitting", "training data", "complexity"], "missing": ["sensitivity to fluctuations"]}
                }
            ],
            "summary": {
                "total_obtained": 18.0,
                "total_max": 20.0,
                "overall_percentage": 90.0,
                "overall_grade": "A+",
                "overall_category": "Excellent",
                "overall_feedback": "Outstanding comprehension of gradient descent and model generalization."
            },
            "teacher_username": "teacher",
            "created_at": "2026-08-18 14:30:00"
        },
        {
            "numeric_id": 2,
            "student_id": "CS101",
            "student_name": "Aryan Sharma",
            "subject_name": "Data Structures & Algorithms",
            "exam_title": "DSA Practical Assessment",
            "total_obtained": 9.0,
            "total_max": 10.0,
            "percentage": 90.0,
            "grade": "A+",
            "category": "Excellent",
            "feedback": "Superb asymptotic complexity derivation and tree traversal formulation.",
            "scoring_method": "Semantic ML Model",
            "detailed_results": [
                {
                    "question_id": "Q1",
                    "question": "Compare QuickSort and MergeSort in terms of time complexity and space complexity.",
                    "model_answer": "MergeSort has O(n log n) time complexity in worst, average, and best cases, but requires O(n) auxiliary space. QuickSort has average O(n log n) and worst-case O(n^2), but operates in-place with O(log n) space.",
                    "student_answer": "MergeSort guarantees O(n log n) worst-case time with O(n) memory. QuickSort achieves O(n log n) average time in-place, but can degrade to O(n^2) if pivot is chosen poorly.",
                    "obtained_marks": 9.0,
                    "max_marks": 10.0,
                    "percentage": 90.0,
                    "grade": "A+",
                    "feedback": "Flawless comparison of algorithmic complexity and memory tradeoffs.",
                    "breakdown": {"cosine_similarity": 93.0, "keyword_coverage": 90.0, "length_adequacy": 95.0},
                    "keywords": {"matched": ["MergeSort", "QuickSort", "time complexity", "worst-case", "in-place", "auxiliary space"], "missing": []}
                }
            ],
            "summary": {
                "total_obtained": 9.0,
                "total_max": 10.0,
                "overall_percentage": 90.0,
                "overall_grade": "A+",
                "overall_category": "Excellent"
            },
            "teacher_username": "teacher",
            "created_at": "2026-08-22 11:15:00"
        },
        {
            "numeric_id": 3,
            "student_id": "CS101",
            "student_name": "Aryan Sharma",
            "subject_name": "Operating Systems",
            "exam_title": "OS Unit Assessment 2026",
            "total_obtained": 8.5,
            "total_max": 10.0,
            "percentage": 85.0,
            "grade": "A",
            "category": "Very Good",
            "feedback": "Thorough understanding of process synchronization and deadlock handling.",
            "scoring_method": "NLP Ensemble",
            "detailed_results": [
                {
                    "question_id": "Q1",
                    "question": "What are the four necessary conditions for a deadlock to occur in an operating system?",
                    "model_answer": "The four conditions are Mutual Exclusion, Hold and Wait, No Preemption, and Circular Wait.",
                    "student_answer": "Four deadlock conditions are mutual exclusion where resources cannot be shared, hold and wait, no preemption of allocated resources, and circular wait between processes.",
                    "obtained_marks": 8.5,
                    "max_marks": 10.0,
                    "percentage": 85.0,
                    "grade": "A",
                    "feedback": "Accurate identification and explanation of all Coffman conditions.",
                    "breakdown": {"cosine_similarity": 90.0, "keyword_coverage": 85.0, "length_adequacy": 88.0},
                    "keywords": {"matched": ["mutual exclusion", "hold and wait", "no preemption", "circular wait"], "missing": ["Coffman"]}
                }
            ],
            "summary": {
                "total_obtained": 8.5,
                "total_max": 10.0,
                "overall_percentage": 85.0,
                "overall_grade": "A",
                "overall_category": "Very Good"
            },
            "teacher_username": "teacher",
            "created_at": "2026-08-26 15:45:00"
        },
        {
            "numeric_id": 4,
            "student_id": "CS101",
            "student_name": "Aryan Sharma",
            "subject_name": "Computer Networks",
            "exam_title": "Networks Final Evaluation",
            "total_obtained": 9.4,
            "total_max": 10.0,
            "percentage": 94.0,
            "grade": "A+",
            "category": "Excellent",
            "feedback": "Precise analysis of TCP 3-way handshake and congestion control mechanisms.",
            "scoring_method": "Stacking ML Model",
            "detailed_results": [
                {
                    "question_id": "Q1",
                    "question": "Explain the TCP 3-way handshake process for establishing a connection.",
                    "model_answer": "Client sends SYN packet to server. Server responds with SYN-ACK. Client replies with ACK packet, completing connection setup.",
                    "student_answer": "TCP handshake begins when client transmits a SYN segment. Server acknowledges with SYN-ACK packet. Client sends final ACK to complete connection.",
                    "obtained_marks": 9.4,
                    "max_marks": 10.0,
                    "percentage": 94.0,
                    "grade": "A+",
                    "feedback": "Accurate description of SYN, SYN-ACK, and ACK packets.",
                    "breakdown": {"cosine_similarity": 96.0, "keyword_coverage": 95.0, "length_adequacy": 95.0},
                    "keywords": {"matched": ["SYN", "SYN-ACK", "ACK", "client", "server", "connection"], "missing": []}
                }
            ],
            "summary": {
                "total_obtained": 9.4,
                "total_max": 10.0,
                "overall_percentage": 94.0,
                "overall_grade": "A+",
                "overall_category": "Excellent"
            },
            "teacher_username": "prof_sharma",
            "created_at": "2026-08-29 16:00:00"
        },

        # Student 2: Priya Patel (CS102) - 2 Subjects
        {
            "numeric_id": 5,
            "student_id": "CS102",
            "student_name": "Priya Patel",
            "subject_name": "Database Management Systems",
            "exam_title": "DBMS Mid-Term Exam",
            "total_obtained": 19.0,
            "total_max": 20.0,
            "percentage": 95.0,
            "grade": "A+",
            "category": "Excellent",
            "feedback": "Flawless explanation of ACID properties and normalization (1NF to BCNF).",
            "scoring_method": "ML Ensemble",
            "detailed_results": [
                {
                    "question_id": "Q1",
                    "question": "Define ACID properties in database transactions.",
                    "model_answer": "ACID stands for Atomicity, Consistency, Isolation, and Durability.",
                    "student_answer": "ACID properties are Atomicity (all or nothing), Consistency (preserves database rules), Isolation (independent concurrent execution), and Durability (permanent committed changes).",
                    "obtained_marks": 9.8,
                    "max_marks": 10.0,
                    "percentage": 98.0,
                    "grade": "A+",
                    "feedback": "Comprehensive definition of all ACID guarantees.",
                    "breakdown": {"cosine_similarity": 98.0, "keyword_coverage": 100.0, "length_adequacy": 95.0},
                    "keywords": {"matched": ["Atomicity", "Consistency", "Isolation", "Durability", "transactions"], "missing": []}
                }
            ],
            "summary": {
                "total_obtained": 19.0,
                "total_max": 20.0,
                "overall_percentage": 95.0,
                "overall_grade": "A+",
                "overall_category": "Excellent"
            },
            "teacher_username": "teacher",
            "created_at": "2026-08-23 10:30:00"
        },
        {
            "numeric_id": 6,
            "student_id": "CS102",
            "student_name": "Priya Patel",
            "subject_name": "Machine Learning",
            "exam_title": "Mid-Term Examination 2026",
            "total_obtained": 18.5,
            "total_max": 20.0,
            "percentage": 92.5,
            "grade": "A+",
            "category": "Excellent",
            "feedback": "Excellent intuition on regularization techniques and SVM margins.",
            "scoring_method": "ML Ensemble",
            "detailed_results": [
                {
                    "question_id": "Q1",
                    "question": "Explain the difference between L1 (Lasso) and L2 (Ridge) regularization.",
                    "model_answer": "L1 regularization adds absolute weight penalty promoting sparsity. L2 adds squared weight penalty preventing large weights.",
                    "student_answer": "L1 Lasso regularization adds absolute values of coefficients causing feature selection. L2 Ridge adds squared penalty to shrink weights smoothly.",
                    "obtained_marks": 9.5,
                    "max_marks": 10.0,
                    "percentage": 95.0,
                    "grade": "A+",
                    "feedback": "Clear explanation of sparsity vs shrinkage.",
                    "breakdown": {"cosine_similarity": 95.0, "keyword_coverage": 90.0, "length_adequacy": 95.0},
                    "keywords": {"matched": ["L1", "L2", "Lasso", "Ridge", "penalty", "weights"], "missing": []}
                }
            ],
            "summary": {
                "total_obtained": 18.5,
                "total_max": 20.0,
                "overall_percentage": 92.5,
                "overall_grade": "A+",
                "overall_category": "Excellent"
            },
            "teacher_username": "teacher",
            "created_at": "2026-08-25 14:10:00"
        },

        # Student 3: Rahul Verma (CS103) - 1 Subject
        {
            "numeric_id": 7,
            "student_id": "CS103",
            "student_name": "Rahul Verma",
            "subject_name": "Data Structures & Algorithms",
            "exam_title": "DSA Midterm Assessment",
            "total_obtained": 7.8,
            "total_max": 10.0,
            "percentage": 78.0,
            "grade": "B",
            "category": "Good",
            "feedback": "Good understanding of hash tables; review collision resolution techniques.",
            "scoring_method": "Semantic Scorer",
            "detailed_results": [
                {
                    "question_id": "Q1",
                    "question": "What is a hash collision and name two methods to resolve it?",
                    "model_answer": "A hash collision occurs when two keys hash to the same index. Methods to resolve collisions are Open Addressing (linear probing) and Separate Chaining.",
                    "student_answer": "Hash collision happens when different items map to the same bucket in table. We can resolve using chaining or linear probing.",
                    "obtained_marks": 7.8,
                    "max_marks": 10.0,
                    "percentage": 78.0,
                    "grade": "B",
                    "feedback": "Good answer. Mention quadratic probing or double hashing for extra depth.",
                    "breakdown": {"cosine_similarity": 82.0, "keyword_coverage": 80.0, "length_adequacy": 80.0},
                    "keywords": {"matched": ["hash collision", "chaining", "linear probing", "table"], "missing": ["Open Addressing"]}
                }
            ],
            "summary": {
                "total_obtained": 7.8,
                "total_max": 10.0,
                "overall_percentage": 78.0,
                "overall_grade": "B",
                "overall_category": "Good"
            },
            "teacher_username": "teacher",
            "created_at": "2026-08-27 12:00:00"
        }
    ]
    db.evaluations.insert_many(demo_evaluations)
    print("[MongoDB] Seed completed successfully.")


# ================================================================
# USER AUTHENTICATION & CRUD METHODS (MongoDB)
# ================================================================

def authenticate_user(identifier: str, password: str) -> Optional[Dict[str, Any]]:
    """
    Authenticate teacher or student by username/roll number/email and password.
    Supports case-insensitive identifier matching.
    """
    db = get_mongo_db()
    if _is_using_mock:
        _load_store_from_disk(db)

    clean_id = str(identifier).strip()
    pwd_hash = hash_password(str(password).strip())

    # Case-insensitive match on username, student_id, or email
    escaped_id = re.escape(clean_id)
    user = db.users.find_one({
        "$or": [
            {"username": {"$regex": f"^{escaped_id}$", "$options": "i"}},
            {"student_id": {"$regex": f"^{escaped_id}$", "$options": "i"}},
            {"email": {"$regex": f"^{escaped_id}$", "$options": "i"}}
        ],
        "password_hash": pwd_hash
    })

    if not user:
        return None

    res = _format_doc(user)
    res.pop('password_hash', None)
    return res


def register_user(*args, **kwargs) -> Dict[str, Any]:
    """Register a new teacher or student account in MongoDB and sync to persistent store."""
    db = get_mongo_db()
    if args and isinstance(args[0], dict):
        user_data = args[0]
    else:
        user_data = kwargs

    username = str(user_data.get('username') or '').strip()
    password = str(user_data.get('password') or '').strip()
    full_name = str(user_data.get('full_name') or '').strip()
    role = str(user_data.get('role') or 'student').strip().lower()
    
    raw_student_id = user_data.get('student_id')
    student_id = str(raw_student_id).strip() if raw_student_id else None

    raw_email = user_data.get('email')
    email = str(raw_email).strip() if raw_email else None

    raw_dept = user_data.get('department')
    department = str(raw_dept).strip() if raw_dept else 'Computer Science & Engineering'

    if not username or not password or not full_name:
        raise ValueError("Username, password, and full name are required.")

    if role not in ('teacher', 'student'):
        role = 'student'

    if role == 'student' and not student_id:
        student_id = username

    # Case-insensitive duplicate check
    escaped_user = re.escape(username)
    check_conditions = [{"username": {"$regex": f"^{escaped_user}$", "$options": "i"}}]
    if student_id:
        escaped_st = re.escape(student_id)
        check_conditions.append({"student_id": {"$regex": f"^{escaped_st}$", "$options": "i"}})
    
    existing = db.users.find_one({"$or": check_conditions})
    if existing:
        raise ValueError(f"Username '{username}' or Roll Number '{student_id}' is already registered. Please log in.")

    # Generate sequential numeric_id
    max_user = db.users.find_one(sort=[("numeric_id", -1)])
    next_id = (max_user.get("numeric_id", 0) if max_user else 0) + 1

    doc = {
        "numeric_id": next_id,
        "username": username,
        "password_hash": hash_password(password),
        "full_name": full_name,
        "role": role,
        "student_id": student_id,
        "email": email,
        "department": department,
        "created_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }

    insert_res = db.users.insert_one(doc)
    _save_store_to_disk()

    doc['id'] = next_id
    doc['mongo_id'] = str(insert_res.inserted_id)
    doc.pop('password_hash', None)
    doc.pop('_id', None)
    return doc


def get_user_by_id(user_id: Any) -> Optional[Dict[str, Any]]:
    """Retrieve user details by ID."""
    db = get_mongo_db()
    query = {"numeric_id": int(user_id)} if str(user_id).isdigit() else {"_id": ObjectId(str(user_id))}
    user = db.users.find_one(query)
    if not user:
        return None
    res = _format_doc(user)
    res.pop('password_hash', None)
    return res


def get_all_students_roster() -> List[Dict[str, Any]]:
    """
    Retrieve all registered student accounts with their evaluation count,
    average marks percentage, and latest evaluated subject.
    """
    db = get_mongo_db()
    if _is_using_mock:
        _load_store_from_disk(db)
    students = list(db.users.find({"role": "student"}).sort("created_at", pymongo.DESCENDING))
    roster = []


    for st in students:
        doc = _format_doc(st)
        st_id = str(doc.get('student_id') or doc.get('username') or '')
        st_name = doc.get('full_name', 'Student')

        escaped_id = re.escape(st_id)
        escaped_name = re.escape(st_name)
        evals = list(db.evaluations.find({
            "$or": [
                {"student_id": {"$regex": f"^{escaped_id}$", "$options": "i"}},
                {"student_name": {"$regex": f"^{escaped_name}$", "$options": "i"}}
            ]
        }))

        total_evals = len(evals)
        avg_pct = round(sum(e.get('percentage', 0.0) for e in evals) / total_evals, 1) if total_evals else 0.0
        latest_subj = evals[0].get('subject_name', 'None yet') if evals else 'None yet'

        doc['total_evaluations'] = total_evals
        doc['average_percentage'] = avg_pct
        doc['latest_subject'] = latest_subj
        doc['status'] = 'Evaluated' if total_evals > 0 else 'Registered (Ready for Evaluation)'
        roster.append(doc)

    return roster



# ================================================================
# EVALUATION RECORDS & MULTI-SUBJECT CRUD (MongoDB)
# ================================================================

def save_evaluation(*args, **kwargs) -> Any:
    """Save an evaluated answer sheet document into MongoDB and sync to persistent store."""
    db = get_mongo_db()
    if args and isinstance(args[0], dict):
        eval_data = args[0]
    else:
        eval_data = kwargs

    student_id = eval_data.get('student_id') or eval_data.get('student_name', 'Student_01')
    student_name = eval_data.get('student_name', 'Student')
    subject_name = eval_data.get('subject_name', 'General Assessment').strip()
    exam_title = eval_data.get('exam_title', 'Examination').strip()
    total_obtained = float(eval_data.get('total_obtained', 0.0))
    total_max = float(eval_data.get('total_max', 10.0))
    percentage = float(eval_data.get('percentage', 0.0))
    grade = eval_data.get('grade', 'A')
    category = eval_data.get('category', 'Evaluated')
    feedback = eval_data.get('feedback', '')
    scoring_method = eval_data.get('scoring_method', 'ML Ensemble')
    detailed_results = eval_data.get('detailed_results', [])
    summary = eval_data.get('summary', {})
    teacher_username = eval_data.get('teacher_username', 'teacher')

    max_eval = db.evaluations.find_one(sort=[("numeric_id", -1)])
    next_id = (max_eval.get("numeric_id", 0) if max_eval else 0) + 1

    doc = {
        "numeric_id": next_id,
        "student_id": str(student_id),
        "student_name": student_name,
        "subject_name": subject_name,
        "exam_title": exam_title,
        "total_obtained": round(total_obtained, 2),
        "total_max": round(total_max, 2),
        "percentage": round(percentage, 1),
        "grade": grade,
        "category": category,
        "feedback": feedback,
        "scoring_method": scoring_method,
        "detailed_results": detailed_results,
        "summary": summary,
        "teacher_username": teacher_username,
        "created_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }

    insert_res = db.evaluations.insert_one(doc)
    _save_store_to_disk()
    return next_id


def save_batch_evaluations(batch_data: Dict[str, Any]) -> Dict[str, Any]:
    """Save multiple student evaluations from classroom batch ingestion into MongoDB."""
    students = batch_data.get('students', [])
    subject_name = batch_data.get('subject_name', 'Class Assessment')
    exam_title = batch_data.get('exam_title', 'Class Batch Evaluation')
    teacher_username = batch_data.get('teacher_username', 'teacher')

    saved_ids = []
    for st in students:
        eval_item = {
            "student_id": st.get('student_id') or st.get('filename') or 'STD',
            "student_name": st.get('student_name') or st.get('filename') or 'Student',
            "subject_name": subject_name,
            "exam_title": exam_title,
            "total_obtained": st.get('total_obtained', 0.0),
            "total_max": st.get('total_max', 10.0),
            "percentage": st.get('percentage', 0.0),
            "grade": st.get('grade', 'A'),
            "category": st.get('category', 'Evaluated'),
            "feedback": st.get('feedback', ''),
            "scoring_method": st.get('scoring_method', 'ML Ensemble'),
            "detailed_results": st.get('results', []),
            "summary": {
                "total_obtained": st.get('total_obtained', 0.0),
                "total_max": st.get('total_max', 10.0),
                "overall_percentage": st.get('percentage', 0.0),
                "overall_grade": st.get('grade', 'A'),
                "overall_category": st.get('category', 'Evaluated')
            },
            "teacher_username": teacher_username
        }
        res_id = save_evaluation(eval_item)
        saved_ids.append(res_id)

    return {
        "success": True,
        "saved_count": len(saved_ids),
        "record_ids": saved_ids
    }


def get_all_evaluations(filters: Optional[Dict[str, Any]] = None, **kwargs) -> List[Dict[str, Any]]:
    """
    Fetch all evaluation records matching search or subject filter.
    Includes newly registered students so teachers see all student accounts in the gradebook.
    """
    db = get_mongo_db()
    if _is_using_mock:
        _load_store_from_disk(db)
    query = {}
    params = {}
    if filters and isinstance(filters, dict):
        params.update(filters)
    params.update(kwargs)

    if params.get('subject') and params['subject'] != 'all':
        query['subject_name'] = params['subject']
    if params.get('student_id'):
        query['student_id'] = params['student_id']
    if params.get('search'):
        term = params['search'].strip()
        regex = {"$regex": term, "$options": "i"}
        query["$or"] = [
            {"student_name": regex},
            {"student_id": regex},
            {"subject_name": regex},
            {"exam_title": regex}
        ]

    limit = int(params.get('limit', 200))
    cursor = db.evaluations.find(query).sort("created_at", pymongo.DESCENDING).limit(limit)
    results = []
    evaluated_student_ids = set()

    for doc in cursor:
        formatted = _format_doc(doc)
        results.append(formatted)
        if formatted.get('student_id'):
            evaluated_student_ids.add(str(formatted['student_id']).lower())
        if formatted.get('student_name'):
            evaluated_student_ids.add(str(formatted['student_name']).lower())

    # Include registered students who haven't been evaluated yet (if no subject filter is active)
    if not params.get('subject') or params.get('subject') == 'all':
        all_students = list(db.users.find({"role": "student"}).sort("created_at", pymongo.DESCENDING))
        for st in all_students:
            st_doc = _format_doc(st)
            st_id = str(st_doc.get('student_id') or st_doc.get('username') or '')
            st_name = st_doc.get('full_name', 'Student')

            if st_id.lower() not in evaluated_student_ids and st_name.lower() not in evaluated_student_ids:
                if params.get('search'):
                    term = params['search'].strip().lower()
                    if term not in st_name.lower() and term not in st_id.lower():
                        continue

                results.append({
                    "id": f"reg_{st_doc.get('id', st_doc.get('numeric_id', 999))}",
                    "is_pending": True,
                    "student_id": st_id,
                    "student_name": st_name,
                    "subject_name": "Ready for Assessment",
                    "exam_title": "Registered Student Account",
                    "total_obtained": "—",
                    "total_max": "10",
                    "percentage": 0.0,
                    "grade": "NEW",
                    "category": "Pending",
                    "feedback": "Student registered. Click Evaluate to grade an answer sheet.",
                    "scoring_method": "Pending",
                    "detailed_results": [],
                    "created_at": st_doc.get('created_at', 'Just now')
                })

    return results


def get_student_multi_subject_report(student_identifier: str) -> Dict[str, Any]:
    """
    Fetch all evaluations across EVERY subject for a given student at once.
    Calculates overall CGPA / Average, total marks, and subject breakdown cards.
    """
    db = get_mongo_db()
    clean_id = student_identifier.strip()
    escaped_id = re.escape(clean_id)

    # 1. Fetch Student Profile
    user = db.users.find_one({
        "$or": [
            {"student_id": {"$regex": f"^{escaped_id}$", "$options": "i"}},
            {"username": {"$regex": f"^{escaped_id}$", "$options": "i"}},
            {"full_name": {"$regex": f"^{escaped_id}$", "$options": "i"}}
        ]
    })

    student_name = user.get('full_name', clean_id) if user else clean_id
    student_id = user.get('student_id', clean_id) if user else clean_id
    department = user.get('department', 'Computer Science & Engineering') if user else 'Computer Science & Engineering'
    email = user.get('email') if user else f"{clean_id.lower()}@student.edu"

    # 2. Query MongoDB for all subject evaluations for this student
    escaped_name = re.escape(student_name)
    cursor = db.evaluations.find({
        "$or": [
            {"student_id": {"$regex": f"^{re.escape(str(student_id))}$", "$options": "i"}},
            {"student_name": {"$regex": f"^{escaped_name}$", "$options": "i"}},
            {"student_id": {"$regex": f"^{escaped_id}$", "$options": "i"}}
        ]
    }).sort("created_at", pymongo.DESCENDING)

    records = [_format_doc(d) for d in cursor]

    if not records:
        return {
            "success": True,
            "student_name": student_name,
            "student_id": student_id,
            "department": department,
            "email": email,
            "total_subjects_count": 0,
            "total_obtained_sum": 0.0,
            "total_max_sum": 0.0,
            "overall_average_pct": 0.0,
            "overall_grade": "N/A",
            "top_subject": "N/A",
            "records": []
        }

    # Deduplicate by subject name (keep most recent)
    unique_subjects: Dict[str, Dict[str, Any]] = {}
    for r in records:
        subj = r['subject_name']
        if subj not in unique_subjects:
            unique_subjects[subj] = r

    distinct_records = list(unique_subjects.values())
    total_obtained_sum = sum(r['total_obtained'] for r in distinct_records)
    total_max_sum = sum(r['total_max'] for r in distinct_records)
    avg_pct = sum(r['percentage'] for r in distinct_records) / len(distinct_records) if distinct_records else 0.0

    # Letter grade determination
    if avg_pct >= 90:
        overall_grade = "A+"
    elif avg_pct >= 80:
        overall_grade = "A"
    elif avg_pct >= 70:
        overall_grade = "B"
    elif avg_pct >= 60:
        overall_grade = "C"
    elif avg_pct >= 40:
        overall_grade = "D"
    else:
        overall_grade = "F"

    top_record = max(distinct_records, key=lambda x: x['percentage']) if distinct_records else None
    top_subject = f"{top_record['subject_name']} ({top_record['percentage']}%)" if top_record else "N/A"

    return {
        "success": True,
        "student_name": student_name,
        "student_id": student_id,
        "department": department,
        "email": email,
        "total_subjects_count": len(distinct_records),
        "total_obtained_sum": round(total_obtained_sum, 2),
        "total_max_sum": round(total_max_sum, 2),
        "overall_average_pct": round(avg_pct, 2),
        "overall_grade": overall_grade,
        "top_subject": top_subject,
        "records": distinct_records
    }


def delete_evaluation(eval_id: Any) -> bool:
    """Delete an evaluation record from MongoDB and sync to persistent store."""
    db = get_mongo_db()
    query = {"numeric_id": int(eval_id)} if str(eval_id).isdigit() else {"_id": ObjectId(str(eval_id))}
    res = db.evaluations.delete_one(query)
    _save_store_to_disk()
    return res.deleted_count > 0


def get_dashboard_summary_stats() -> Dict[str, Any]:
    """Calculate system-wide statistics across all evaluation documents and registered users."""
    db = get_mongo_db()
    evals = list(db.evaluations.find({}))
    all_student_users = list(db.users.find({"role": "student"}))
    subjects_distinct = db.evaluations.distinct("subject_name")

    total_evals = len(evals)
    avg_pct = (sum(e.get('percentage', 0.0) for e in evals) / total_evals) if total_evals else 0.0

    return {
        "success": True,
        "total_evaluations": total_evals,
        "total_students": len(all_student_users),
        "total_subjects": len(subjects_distinct),
        "overall_average_percentage": round(avg_pct, 2),
        "subjects_list": sorted(subjects_distinct)
    }


# -------------------------------------------------------------------------
# Student Review & Re-evaluation Requests
# -------------------------------------------------------------------------

def create_review_request(
    student_id: str,
    student_name: str,
    subject_name: str,
    record_id: Optional[int] = None,
    question_no: str = "All",
    current_marks: float = 0.0,
    max_marks: float = 100.0,
    student_remarks: str = ""
) -> Dict[str, Any]:
    """Submit a re-evaluation review request from a student."""
    db = get_mongo_db()
    existing_requests = list(db.review_requests.find({}))
    numeric_id = max([r.get('numeric_id', 0) for r in existing_requests] + [0]) + 1

    doc = {
        "numeric_id": numeric_id,
        "student_id": student_id.strip(),
        "student_name": student_name.strip(),
        "subject_name": subject_name.strip(),
        "record_id": record_id,
        "question_no": str(question_no).strip(),
        "current_marks": float(current_marks),
        "max_marks": float(max_marks),
        "student_remarks": student_remarks.strip(),
        "status": "Pending",  # Pending | Under Review | Resolved
        "updated_marks": None,
        "teacher_remarks": None,
        "resolved_by": None,
        "resolved_at": None,
        "created_at": datetime.datetime.utcnow().isoformat()
    }

    res = db.review_requests.insert_one(doc)
    doc["_id"] = str(res.inserted_id)
    _save_store_to_disk()
    return doc


def get_student_review_requests(student_id: str) -> List[Dict[str, Any]]:
    """Fetch all review requests submitted by a specific student."""
    db = get_mongo_db()
    clean_id = student_id.strip().lower()
    regex = re.compile(f"^{re.escape(clean_id)}$", re.IGNORECASE)
    requests = list(db.review_requests.find({"student_id": regex}).sort("numeric_id", -1))
    for r in requests:
        if "_id" in r:
            r["_id"] = str(r["_id"])
    return requests


def get_all_review_requests(status_filter: Optional[str] = None) -> List[Dict[str, Any]]:
    """Fetch all student review requests for faculty review queue."""
    db = get_mongo_db()
    query = {}
    if status_filter and status_filter.lower() != 'all':
        query["status"] = status_filter

    requests = list(db.review_requests.find(query).sort("numeric_id", -1))
    for r in requests:
        if "_id" in r:
            r["_id"] = str(r["_id"])
    return requests


def resolve_review_request(
    request_id: int,
    status: str = "Resolved",
    updated_marks: Optional[float] = None,
    teacher_remarks: str = "",
    teacher_name: str = "Faculty"
) -> Optional[Dict[str, Any]]:
    """Update and resolve a student review request with teacher feedback."""
    db = get_mongo_db()
    req = db.review_requests.find_one({"numeric_id": int(request_id)})
    if not req:
        return None

    update_fields = {
        "status": status,
        "teacher_remarks": teacher_remarks.strip(),
        "resolved_by": teacher_name.strip(),
        "resolved_at": datetime.datetime.utcnow().isoformat()
    }
    if updated_marks is not None:
        update_fields["updated_marks"] = float(updated_marks)

        # Also update corresponding evaluation record if record_id exists
        if req.get("record_id"):
            eval_rec = db.evaluations.find_one({"numeric_id": req["record_id"]})
            if eval_rec:
                max_m = eval_rec.get("total_max", 100.0)
                new_pct = round((float(updated_marks) / max_m) * 100.0, 2) if max_m else 0.0
                if new_pct >= 90:
                    new_grade = "A+"
                elif new_pct >= 80:
                    new_grade = "A"
                elif new_pct >= 70:
                    new_grade = "B"
                elif new_pct >= 60:
                    new_grade = "C"
                elif new_pct >= 40:
                    new_grade = "D"
                else:
                    new_grade = "F"

                db.evaluations.update_one(
                    {"numeric_id": req["record_id"]},
                    {"$set": {
                        "total_obtained": float(updated_marks),
                        "percentage": new_pct,
                        "grade": new_grade
                    }}
                )

    db.review_requests.update_one({"numeric_id": int(request_id)}, {"$set": update_fields})
    _save_store_to_disk()
    updated_req = db.review_requests.find_one({"numeric_id": int(request_id)})
    if updated_req and "_id" in updated_req:
        updated_req["_id"] = str(updated_req["_id"])
    return updated_req

