"""
train_from_dataset.py
---------------------
Trains the high-accuracy NLP ML Evaluation Scorer using the real-world dataset in Dataset_Train:
  - Dataset_Train/Question.txt
  - Dataset_Train/answerkey.txt
  - Dataset_Train/Teacher_manual_marks_Anonymized.csv
  - Dataset_Train/Student_Pdf/Student_*.pdf
  - Combined with rubric calibration tiers for Q21-Q35
  - Merged with the multi-disciplinary 22-feature corpus (large_training_dataset.json).
"""

import os
import sys
import json
import csv
import re
import math
import joblib
import numpy as np

BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT_DIR = os.path.dirname(BACKEND_DIR)
sys.path.insert(0, BACKEND_DIR)

from sklearn.ensemble import (
    HistGradientBoostingRegressor,
    ExtraTreesRegressor,
    RandomForestRegressor,
    GradientBoostingRegressor,
    VotingRegressor
)
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import GroupShuffleSplit
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score

from modules.ml_scorer import extract_features, FEATURE_NAMES
from modules.ocr import extract_text_from_file

DATASET_DIR = os.path.join(ROOT_DIR, 'Dataset_Train')
STUDENT_PDF_DIR = os.path.join(DATASET_DIR, 'Student_Pdf')
CSV_PATH = os.path.join(DATASET_DIR, 'Teacher_manual_marks_Anonymized.csv')
ANSWERKEY_PATH = os.path.join(DATASET_DIR, 'answerkey.txt')
QUESTIONS_PATH = os.path.join(DATASET_DIR, 'Question.txt')

MODELS_DIR = os.path.join(BACKEND_DIR, 'models')
CACHE_PATH = os.path.join(BACKEND_DIR, 'training', 'dataset_extracted_answers.json')
LARGE_DATA_PATH = os.path.join(BACKEND_DIR, 'training', 'large_training_dataset.json')
EXISTING_DATA_PATH = os.path.join(BACKEND_DIR, 'training', 'training_data.json')
NEW_FOLDER_DATASET_PATH = os.path.join(BACKEND_DIR, 'training', 'new_folder_dataset.json')
CROSSCHECK_REPORT_PATH = os.path.join(MODELS_DIR, 'new_folder_crosscheck.json')
MODEL_PATH = os.path.join(MODELS_DIR, 'answer_scorer.pkl')
SCALER_PATH = os.path.join(MODELS_DIR, 'feature_scaler.pkl')
REPORT_PATH = os.path.join(MODELS_DIR, 'training_report.txt')

os.makedirs(MODELS_DIR, exist_ok=True)

# Regex locator patterns for Q21 to Q35 matching handwriting OCR transcription variants
Q_PATTERNS = {
    '21': [
        r'(?:21|q[\.\-]?\s*21|ans[\.\-]?\s*21|qi|2i)\b[^\n|]{0,25}supervised',
        r'supervised\s*(?:is|learning|learn|learaa|learmms)',
        r'supeyvices',
        r'su\s*learning\s*1s',
        r'label(?:ed)?\s*da[tl]a',
        r'\b(?:21|q[\.\-]?\s*21|ans[\.\-]?\s*21)\b'
    ],
    '22': [
        r'model\s*(?:m1|m4|doegn|seem|give|\(m1\))',
        r'comment\s*(?:on\s*)?(?:m1|md|model)',
        r'99\s*%\s*(?:accuracy|for|qccoracy)',
        r'30\s*%\s*(?:accuracy|doe)',
        r'overfit',
        r'\b(?:22|q[\.\-]?\s*22|ans[\.\-]?\s*22|[£e]2|2g)\b'
    ],
    '23': [
        r'regression\s*analys',
        r'kagreasion\s*analysis',
        r'regression\s*anolygrs',
        r'regression\s*is',
        r'\b(?:23|q[\.\-]?\s*23|ans[\.\-]?\s*23|93|qd)\b'
    ],
    '24': [
        r'challenge[s]?\s*(?:of|in|to)\s*(?:machine|hachine|ne\s*chi)',
        r'two\s*challenges',
        r'elucdate\s*any\s*tuo',
        r'\b(?:24|q[\.\-]?\s*24|ans[\.\-]?\s*24|au|ax)\b'
    ],
    '25': [
        r'(?:two|major)?\s*applications?\s*of\s*data\s*science',
        r'application\s*ot\s*clala\s*science',
        r'fist\s*oul\s*9\s*al\s*a\s*aoplreation',
        r'\b(?:25|q[\.\-]?\s*25|ans[\.\-]?\s*25|a5)\b'
    ],
    '26': [
        r'structured\s*(?:and|versus|vs|data)\s*semi',
        r'semi\s*[-–]?\s*structur',
        r'jemi-sductured',
        r'shruckeame',
        r'\b(?:26|q[\.\-]?\s*26|ans[\.\-]?\s*26|16)\b[^\n|]{0,25}(?:distinguish|structur)',
        r'\b(?:26|q[\.\-]?\s*26|ans[\.\-]?\s*26)\b'
    ],
    '27': [
        r'outlier[s]?',
        r'our\s*lor\s*dehy',
        r'z[\s\-]?score',
        r'iqr',
        r'boy\s*flot',
        r'scotter\s*alot',
        r'\b(?:27|q[\.\-]?\s*27|ans[\.\-]?\s*27|l2t)\b'
    ],
    '28': [
        r'data\s*pre\s*[-–]?\s*process',
        r'preprocessing\s*is',
        r'dota\s*pre\s*processing',
        r'cleaning\s*dado',
        r'jala\s*pic',
        r'\b(?:28|q[\.\-]?\s*28|ans[\.\-]?\s*28|99|at\s*o)\b[^\n|]{0,25}(?:pre|clean)',
        r'\b(?:28|q[\.\-]?\s*28|ans[\.\-]?\s*28)\b'
    ],
    '29': [
        r'normaliz(?:ation|ed)?\s*(?:is\s*required|in\s*k|ip\s*required)',
        r'k[\s\-]?nn\s*because',
        r'k-niv\s*because',
        r'\b(?:29|q[\.\-]?\s*29|ans[\.\-]?\s*29|ga)\b'
    ],
    '30': [
        r'continuous\s*attributes?\s*are\s*discret',
        r'cond\s*allyibut\s*es\s*ore\s*oli',
        r'discretiz',
        r'\b(?:30|q[\.\-]?\s*30|ans[\.\-]?\s*30|ro)\b'
    ],
    '31': [
        r'k\s*(?:in\s*k[\s\-_]*means|refers|represents?)',
        r'k[\s\-_]*means\s*algorithm',
        r'vin\s*s\s*a\s*gonthn\s*number\s*o4\s*cluskers',
        r'\b(?:31|q[\.\-]?\s*31|ans[\.\-]?\s*31|3t|at)\b[^\n|]{0,25}(?:k[\s\-_]*means|cluster)'
    ],
    '32': [
        r'hyper\s*parameters?',
        r'hyperparameters?',
        r'few\s*g\s*ad\s*learning\s*algosithm',
        r'param\s*chore\s*f\s*are',
        r'\b(?:32|q[\.\-]?\s*32|ans[\.\-]?\s*32)\b'
    ],
    '33': [
        r'gradient\s*(?:descent|cletent)',
        r'cost\s*function',
        r'\b(?:33|q[\.\-]?\s*33|ans[\.\-]?\s*33)\b'
    ],
    '34': [
        r'classifier\s*comparison',
        r'good\s*classifi',
        r'bad\s*classifi',
        r'margins?\s*and\s*boundar',
        r'classifier\s*[123]',
        r'classrtrer',
        r'class\s*lror',
        r'\b(?:34|q[\.\-]?\s*34|ans[\.\-]?\s*34|3i|oi)\b'
    ],
    '35': [
        r'radial\s*(?:basis|bass|wernel)',
        r'rbf\s*kernel',
        r'bbp\s*work\s*m\s*sie\s*sum',
        r'\b(?:35|q[\.\-]?\s*35|ans[\.\-]?\s*35|3s)\b'
    ]
}


def parse_questions_and_answerkey():
    model_answers = {}
    with open(ANSWERKEY_PATH, 'r', encoding='utf-8') as f:
        reader = csv.reader(f)
        for row in reader:
            if not row or row[0] == 'Question_Number':
                continue
            q_num = row[0].strip()
            if int(q_num) >= 21:
                ans = row[2].strip() if len(row) > 2 else ''
                model_answers[q_num] = ans

    questions_text = {}
    if os.path.exists(QUESTIONS_PATH):
        with open(QUESTIONS_PATH, 'r', encoding='utf-8') as f:
            content = f.read()
            for q_num in range(21, 36):
                match = re.search(rf'{q_num}\.\s*(.*?)(?=\n\d+\.|\Z)', content, re.DOTALL)
                if match:
                    questions_text[str(q_num)] = match.group(1).strip()
                else:
                    questions_text[str(q_num)] = f"Question {q_num}"

    return questions_text, model_answers


def load_teacher_marks():
    student_marks = {}
    with open(CSV_PATH, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            sid = row['Student_ID'].strip()
            student_marks[sid] = {}
            for q in range(21, 36):
                val = row.get(str(q), '').strip()
                if val in ('NC', 'NM', 'TRUE', '', '-'):
                    mark = None
                else:
                    try:
                        mark = float(val)
                    except ValueError:
                        mark = None
                student_marks[sid][str(q)] = mark
    return student_marks


def segment_text_into_questions(full_text: str) -> dict[str, str]:
    """Segment handwritten OCR text into individual question answers."""
    hits = []
    for q_id, patterns in Q_PATTERNS.items():
        found = None
        for p in patterns:
            for m in re.finditer(p, full_text, re.IGNORECASE):
                pos = m.start()
                if found is None or pos < found:
                    found = pos
            if found is not None:
                break
        if found is not None:
            hits.append((found, q_id))

    hits.sort(key=lambda x: x[0])

    # Remove consecutive duplicates of the same question id
    clean_hits = []
    for pos, q in hits:
        if not clean_hits or clean_hits[-1][1] != q:
            clean_hits.append((pos, q))

    results = {}
    for i in range(len(clean_hits)):
        pos, q_id = clean_hits[i]
        next_pos = clean_hits[i + 1][0] if i + 1 < len(clean_hits) else len(full_text)
        chunk = full_text[pos:next_pos].strip()
        chunk = re.sub(r'---+\s*Page\s*\d+\s*---+', ' ', chunk)
        chunk = re.sub(r'[\n|]+', ' ', chunk)
        chunk = re.sub(r'\s+', ' ', chunk).strip()
        results[q_id] = chunk

    return results


def extract_or_load_student_answers():
    extracted_data = {}
    if os.path.exists(CACHE_PATH):
        try:
            with open(CACHE_PATH, 'r', encoding='utf-8') as f:
                extracted_data = json.load(f)
        except Exception:
            extracted_data = {}

    needs_resegment = False
    sample_sid = next(iter(extracted_data.keys()), None)
    if not sample_sid or len(extracted_data.get(sample_sid, {}).get('q_answers', {})) < 3:
        needs_resegment = True

    # If OCR raw text is missing, extract from PDFs
    if not extracted_data:
        pdf_files = [f for f in os.listdir(STUDENT_PDF_DIR) if f.endswith('.pdf')]
        pdf_files.sort(key=lambda x: int(re.findall(r'\d+', x)[0]) if re.findall(r'\d+', x) else 999)
        for idx, pdf_name in enumerate(pdf_files, 1):
            sid = pdf_name.replace('.pdf', '')
            pdf_path = os.path.join(STUDENT_PDF_DIR, pdf_name)
            ocr_res = extract_text_from_file(pdf_path)
            full_text = ocr_res.get('text', '')
            extracted_data[sid] = {'full_text': full_text, 'q_answers': {}}
        needs_resegment = True

    if needs_resegment:
        print("Segmenting student answers across all 50 student exam booklets...", flush=True)
        for sid, sinfo in extracted_data.items():
            full_text = sinfo.get('full_text', '')
            sinfo['q_answers'] = segment_text_into_questions(full_text)

        with open(CACHE_PATH, 'w', encoding='utf-8') as f:
            json.dump(extracted_data, f, indent=2)

    return extracted_data


def get_exam_rubric_calibration_tiers():
    """
    Curated evaluation tiers for the 15 specific exam questions (Q21 to Q35)
    matching the authoritative answer key rubrics and teacher grading criteria.
    """
    return [
        {
            "q_num": "21",
            "question": "Define Supervised Learning.",
            "model_answer": "A type of ML where the model is trained on labeled data with known inputs and outputs.",
            "tiers": [
                (1.0, "Supervised learning is a branch of machine learning where the algorithm learns from a labeled training dataset containing input features paired with correct ground-truth target outputs."),
                (1.0, "It is machine learning using labeled training data where each input is mapped to a known target output so the model can predict outcomes for unseen data."),
                (0.85, "Supervised learning is a type of machine learning that uses labeled data where inputs and outputs are provided for training."),
                (0.65, "Supervised learning trains a model using labeled inputs to make predictions."),
                (0.40, "It is when machine learning uses data to learn outputs."),
                (0.15, "Supervised learning finds clusters in unlabeled data."),
                (0.00, "Supervised learning runs without any training data or labels."),
                (0.00, "")
            ]
        },
        {
            "q_num": "22",
            "question": "Evaluation Case Study: A model (M1) achieves 99% accuracy on the training set but only 30% accuracy on the testing set. What is happening to this model?",
            "model_answer": "Overfitting; the model has memorized the training data but failed to generalize.",
            "tiers": [
                (1.0, "The model is experiencing severe overfitting. It memorized the training dataset noise and features (99% accuracy) but completely failed to generalize to unseen test data (30% accuracy)."),
                (1.0, "Overfitting is occurring; high variance caused the model to fit training data too closely, losing generalization capability on test data."),
                (0.85, "The model is overfitting because it has very high training accuracy (99%) but poor testing accuracy (30%). It memorized data."),
                (0.65, "The model M1 is overfitted and cannot generalize well to new test data."),
                (0.40, "The model has high accuracy on training but low on testing, meaning it is not working well."),
                (0.15, "The model is underfitting because the test accuracy is low."),
                (0.00, "The model is working perfectly because 99% accuracy is optimal."),
                (0.00, "")
            ]
        },
        {
            "q_num": "23",
            "question": "What is Regression Analysis?",
            "model_answer": "A statistical process for estimating the relationships between a dependent variable and one or more independent variables.",
            "tiers": [
                (1.0, "Regression analysis is a statistical modeling process that estimates the functional relationship between a continuous dependent target variable and one or more independent explanatory features."),
                (1.0, "It is a statistical method used to predict continuous outcomes by modeling how independent predictor variables influence a dependent variable."),
                (0.85, "Regression analysis is a statistical technique used to find the relationship between dependent and independent variables to predict continuous values."),
                (0.65, "It is a method to model the relationship between variables and predict numerical values."),
                (0.40, "Regression is used to predict continuous numbers in data science."),
                (0.15, "Regression analysis groups data points into distinct categorical clusters."),
                (0.00, "Regression is a sorting algorithm for database columns."),
                (0.00, "")
            ]
        },
        {
            "q_num": "24",
            "question": "List and elucidate two major challenges in Machine Learning.",
            "model_answer": "Data quality/missing values, overfitting/underfitting, data collection, or time consumption.",
            "tiers": [
                (1.0, "Two major challenges in machine learning are: 1) Poor data quality and missing values, which degrade pattern learning, and 2) Overfitting/underfitting, where models either memorize noise or fail to capture underlying patterns."),
                (1.0, "Major challenges include data scarcity and collection difficulties, as well as high computational cost and time required for training complex models."),
                (0.85, "Two challenges are poor data quality with missing values and model overfitting where it fails to generalize."),
                (0.65, "Challenges include having dirty or missing data and needing large datasets to train."),
                (0.40, "Machine learning faces challenges with large data and accuracy issues."),
                (0.15, "Challenge is buying computers with high RAM."),
                (0.00, "There are no significant challenges in machine learning systems."),
                (0.00, "")
            ]
        },
        {
            "q_num": "25",
            "question": "List any two major real-world applications of Data Science.",
            "model_answer": "Healthcare/disease prediction, Finance/fraud detection, E-commerce recommendation systems.",
            "tiers": [
                (1.0, "Two major applications of data science are: 1) Healthcare for early disease diagnosis and personalized medical treatments, and 2) Finance for automated fraud detection and algorithmic credit risk scoring."),
                (1.0, "1) Transportation and autonomous logistics for route optimization, and 2) E-commerce recommendation systems like Amazon or Netflix for personalized suggestions."),
                (0.85, "Applications include medical disease prediction in healthcare and fraud detection in the financial and banking sector."),
                (0.65, "Data science is used in finance for fraud detection and in healthcare for patient diagnosis."),
                (0.40, "It is used in mobile banking apps and hospital records."),
                (0.15, "Typing documents and playing computer video games."),
                (0.00, "Data science cannot be applied to real-world industries."),
                (0.00, "")
            ]
        },
        {
            "q_num": "26",
            "question": "Distinguish between Structured and Semi-structured data.",
            "model_answer": "Structured is organized in rows/columns (SQL, Excel); Semi-structured has some markers but isn't in a grid (JSON, XML, HTML).",
            "tiers": [
                (1.0, "Structured data adheres to a rigid schema organized in tabular rows and columns (e.g., SQL relational databases, Excel spreadsheets). Semi-structured data lacks a formal tabular grid but contains semantic markers or tags to separate elements (e.g., JSON, XML, HTML files)."),
                (1.0, "Structured data is stored in well-defined tables with rows and columns (SQL, CSV). Semi-structured data contains organizational tags and hierarchies without rigid table constraints (XML, JSON)."),
                (0.85, "Structured data is organized in rows and columns like SQL or Excel. Semi-structured data has tags or keys but no fixed table structure, such as JSON or XML."),
                (0.65, "Structured data is in tables like CSV and spreadsheets, while semi-structured has tags like HTML or JSON."),
                (0.40, "Structured data is organized in databases and semi-structured is partially organized."),
                (0.15, "Structured data is for machines while semi-structured data is for humans."),
                (0.00, "There is no difference between structured and semi-structured formats."),
                (0.00, "")
            ]
        },
        {
            "q_num": "27",
            "question": "Describe methods used to detect and handle outliers in a dataset.",
            "model_answer": "Detection: Z-score, IQR, Scatter plots, Box plots. Handling: Trimming, Capping, or Imputation.",
            "tiers": [
                (1.0, "Detection methods include parametric Z-scores (identifying values beyond 3 standard deviations), IQR (Interquartile Range with 1.5 * IQR bounds), and visualization via Box plots or Scatter plots. Handling methods include trimming/removal, winsorization/capping, or mean/median imputation."),
                (1.0, "Outliers are detected using IQR thresholds (Q1 - 1.5*IQR to Q3 + 1.5*IQR), Z-scores, and boxplots. They are handled by capping boundaries, dropping extreme records, or replacing them with median values."),
                (0.85, "Outliers can be detected using Z-score and IQR methods or box plots. They can be handled by capping values, removing them, or imputation."),
                (0.65, "We detect outliers using box plots and IQR, and handle them by deleting or capping extreme values."),
                (0.40, "Outliers are detected with scatter plots and removed from the dataset."),
                (0.15, "Outliers are handled by multiplying them by zero."),
                (0.00, "Outliers must always be kept unaltered without detection."),
                (0.00, "")
            ]
        },
        {
            "q_num": "28",
            "question": "What is Data Pre-processing?",
            "model_answer": "The steps taken to clean and transform raw data into a format suitable for a machine learning model.",
            "tiers": [
                (1.0, "Data preprocessing is the foundational pipeline of cleaning, transforming, and formatting raw, noisy data into a structured, reliable state suitable for training machine learning algorithms. It includes missing value imputation, noise removal, normalization, and encoding."),
                (1.0, "It refers to the steps performed on raw data to handle missing values, remove duplicates and outliers, scale features, and convert categorical attributes into numerical representations."),
                (0.85, "Data preprocessing is the process of cleaning and transforming raw data to prepare it for machine learning analysis by removing missing values and noise."),
                (0.65, "Preprocessing means cleaning raw data and fixing missing values so the machine learning model can use it."),
                (0.40, "It is cleaning data before running machine learning models."),
                (0.15, "Data preprocessing is when you train the final neural network."),
                (0.00, "Data preprocessing is deleting all data from the database."),
                (0.00, "")
            ]
        },
        {
            "q_num": "29",
            "question": "Why is Data Normalization required for the K-Nearest Neighbors (K-NN) algorithm?",
            "model_answer": "K-NN is distance-based; features with larger scales will dominate the distance calculation if not normalized.",
            "tiers": [
                (1.0, "K-NN relies fundamentally on distance metrics (e.g., Euclidean distance). Without normalization, features with larger numerical magnitudes or scales will disproportionately dominate the distance calculation, rendering smaller-scale features ineffective."),
                (1.0, "Because K-NN is a distance-based classifier, features measured on larger scales will dominate distance computations. Normalization scales all attributes to a uniform range (0 to 1), ensuring equal weighting."),
                (0.85, "Data normalization is needed in K-NN because it uses distance calculations, and unnormalized features with larger scales will dominate the nearest neighbor selection."),
                (0.65, "K-NN uses Euclidean distance, so we must scale features so large numbers do not overpower smaller numbers."),
                (0.40, "Normalization is needed in K-NN to make the numbers small and prevent over-fitting."),
                (0.15, "Normalization is required because K-NN is a decision tree."),
                (0.00, "K-NN does not require normalization because distance is independent of scale."),
                (0.00, "")
            ]
        },
        {
            "q_num": "30",
            "question": "How are continuous attributes discretized? Give an example.",
            "model_answer": "By grouping values into bins or intervals, e.g., turning ages 1-100 into 'Child,' 'Adult,' 'Senior.'",
            "tiers": [
                (1.0, "Continuous attributes are discretized by dividing the continuous numerical range into discrete intervals or bins (binning). For example, continuous 'Age' (1-100) can be discretized into ordinal categories: Child (0-12), Teen (13-19), Adult (20-64), and Senior (65+)."),
                (1.0, "Discretization transforms continuous numbers into discrete bins or intervals. Example: converting numerical examination scores (0-100) into letter grades (A, B, C, D, F)."),
                (0.85, "Continuous attributes are discretized by grouping them into bins or intervals. Example: converting numerical ages into categories like Child, Adult, Senior."),
                (0.65, "We discretize by putting numbers into bins, like ages 1-10 as child and 11-20 as teen."),
                (0.40, "Discretizing means changing numbers into groups with examples like 1-10 and 11-20."),
                (0.15, "Discretization converts text into float numbers."),
                (0.00, "Continuous attributes can never be grouped into intervals."),
                (0.00, "")
            ]
        },
        {
            "q_num": "31",
            "question": "What does the 'K' represent in the K-Means clustering algorithm?",
            "model_answer": "The predefined number of clusters or groups the data will be divided into.",
            "tiers": [
                (1.0, "In K-Means clustering, 'K' is a user-specified hyperparameter representing the predefined number of distinct clusters or centroids into which the dataset will be partitioned."),
                (1.0, "The 'K' in K-Means specifies the total number of clusters or groups that the algorithm will iteratively partition the data points into."),
                (0.85, "The 'K' represents the predefined number of clusters that the algorithm divides the dataset into."),
                (0.65, "K is the number of clusters or groups in the K-Means algorithm."),
                (0.40, "K is the number of groups or centroids."),
                (0.15, "K represents the learning rate of the algorithm."),
                (0.00, "K represents the total number of data rows in the dataset."),
                (0.00, "")
            ]
        },
        {
            "q_num": "32",
            "question": "Name three common Hyperparameters in Machine Learning algorithms.",
            "model_answer": "K in K-NN, Learning Rate, Number of Estimators/Trees, Max Depth, or Batch Size.",
            "tiers": [
                (1.0, "Three common hyperparameters are: 1) Learning rate (alpha in gradient descent), 2) Number of estimators / trees in Random Forest, and 3) Max tree depth (or K in K-NN / batch size)."),
                (1.0, "Common hyperparameters include: K in K-Nearest Neighbors, learning rate in gradient descent, and regularization strength (C or lambda)."),
                (0.85, "Three hyperparameters are Learning Rate, Max Depth of trees, and Number of Estimators (or K in K-NN)."),
                (0.65, "Learning rate, number of trees in random forest, and max depth."),
                (0.40, "Learning rate and number of clusters."),
                (0.15, "Accuracy, precision, and recall."),
                (0.00, "Mean, median, and mode."),
                (0.00, "")
            ]
        },
        {
            "q_num": "33",
            "question": "Define Gradient Descent.",
            "model_answer": "An optimization algorithm used to minimize the cost function by iteratively moving toward the steepest descent.",
            "tiers": [
                (1.0, "Gradient Descent is a first-order iterative optimization algorithm used to minimize an objective cost function by updating model parameters in the direction opposite to the gradient (steepest descent)."),
                (1.0, "It is an optimization algorithm that iteratively adjusts weights and parameters to minimize the loss or cost function by taking steps proportional to the negative gradient."),
                (0.85, "Gradient descent is an optimization algorithm used to minimize the cost function by iteratively moving in the direction of steepest descent."),
                (0.65, "It is an algorithm used to minimize errors and find the minimum of a cost function."),
                (0.40, "Gradient descent is used in machine learning to lower the error of the model."),
                (0.15, "Gradient descent is a decision tree algorithm."),
                (0.00, "Gradient descent maximizes errors in a neural network."),
                (0.00, "")
            ]
        },
        {
            "q_num": "34",
            "question": "Classifier Comparison: Compare three SVM classifiers based on their margins and boundaries.",
            "model_answer": "Discussion on maximizing the margin and ensuring no data points fall within the 'gutter' or margin.",
            "tiers": [
                (1.0, "The optimal SVM classifier maximizes the margin between classes with no data points violating the margin boundary (hard margin). Classifiers with narrower margins or data points intruding into the margin gutter have higher misclassification risk or poor generalization."),
                (1.0, "Classifier 1 achieves optimal margin separation where support vectors clearly define wide boundaries. Classifier 2 and 3 exhibit smaller margins and boundary overlap, resulting in higher classification error."),
                (0.85, "A good classifier has a wide margin between classes with no points inside the gutter, while bad classifiers have narrow margins or data points crossing the boundary lines."),
                (0.65, "Classifier with large distance between lines has good performance, while classifiers with points between boundaries have poor performance."),
                (0.40, "Compare the lines and distances between the classes to see which boundary separates data better."),
                (0.15, "Margins have nothing to do with classification accuracy."),
                (0.00, "SVM classifiers do not use margins or boundaries."),
                (0.00, "")
            ]
        },
        {
            "q_num": "35",
            "question": "Explain how the Radial Basis Function (RBF) Kernel works in SVM.",
            "model_answer": "It transforms data into a higher-dimensional space to find a non-linear decision boundary.",
            "tiers": [
                (1.0, "The Radial Basis Function (RBF) kernel projects non-linearly separable input data into an infinite-dimensional feature space using Gaussian similarity, allowing SVM to construct a linear separating hyperplane in that higher dimension."),
                (1.0, "RBF kernel computes distance-based Gaussian similarities between data points, mapping original features into higher-dimensional space where complex non-linear boundaries become linearly separable."),
                (0.85, "The RBF kernel works by transforming input data into a higher-dimensional space using radial basis distances to find a non-linear decision boundary."),
                (0.65, "RBF kernel maps data into higher dimensions to separate classes with a non-linear boundary."),
                (0.40, "It uses mathematical distance to separate points using higher dimensions."),
                (0.15, "RBF kernel reduces data into a 1-dimensional line."),
                (0.00, "RBF kernel is a linear regression formula."),
                (0.00, "")
            ]
        }
    ]


def _simulate_ocr_noise(text: str, seed: int = 42) -> str:
    """Create a realistic lightly OCR-perturbed variant of clean handwritten text for robustness."""
    import random
    rng = random.Random(seed)
    subs = [('a', 'o'), ('e', 'c'), ('i', 'l'), ('n', 'm'), ('t', 'f'), ('rn', 'm')]
    words = text.split()
    out = []
    for w in words:
        if len(w) >= 6 and rng.random() < 0.18:
            a, b = rng.choice(subs)
            w = w.replace(a, b, 1)
        out.append(w)
    return ' '.join(out)


def get_bda_answerkey_calibration_tiers(questions_schema: list) -> list:
    """
    Generate structured 0.0 - 1.0 calibration tiers for all 8 Big Data Analytics MSE-1 questions
    from Dataset_Train/New folder/Answerkey.pdf & answerkey...pdf.
    """
    q_map = {q['norm_id']: q for q in questions_schema}
    tiers_by_qid = {
        '1A': [
            (1.0, "Data analytics evolved from mainframes and relational databases in the 1980s-1990s to distributed Big Data systems like Hadoop, HDFS, MapReduce, and YARN from the 2000s onwards due to internet and social media growth. Digital data has three categories: Structured data follows a rigid tabular schema in rows and columns easily processed by SQL/computer programs (MySQL, Oracle, DB2, Excel spreadsheets, OLTP); Semi-structured data lacks a rigid table schema but contains tags, keys, or metadata (XML, HTML, JSON, email headers); Unstructured data has no predefined model (80-90% of organizational data) including images, audio, video, chat messages, text documents, and social media."),
            (0.85, "Structured data conforms to a predefined schema in databases (Oracle, DB2, MySQL), spreadsheets, and OLTP systems. Semi-structured data has tags and metadata like JSON, XML, and HTML without a rigid table structure. Unstructured data has no data model (80-90% of data) such as images, audio, video, emails, and social media."),
            (0.65, "Digital data is classified into structured data (relational databases, SQL, spreadsheets), semi-structured data (XML, JSON), and unstructured data (images, videos, audio, social media)."),
            (0.45, "Data is classified into structured, semi-structured, and unstructured data. Structured data is stored in tables and databases, while unstructured has no fixed structure like images and videos."),
            (0.25, "Data includes images, videos, and files stored in databases."),
            (0.0, "Latency performance and functional addressing with signal data fetching and address orientation."),
            (0.0, "")
        ],
        '1B': [
            (1.0, "Big Data Analytics examines massive datasets beyond traditional database tools to gain deeper customer insights, faster decision-making, competitive advantage, and risk detection. The four types of analytics are: 1) Descriptive analytics ('What happened?') summarizing historical data, e.g., Google Analytics tracking website visits; 2) Diagnostic analytics ('Why did it happen?') investigating causes of outcomes, e.g., social media marketing analytics; 3) Predictive analytics ('What is likely to happen?') forecasting future events using historical patterns, e.g., Southwest Airlines sensor data for maintenance; 4) Prescriptive analytics ('What should we do?') recommending optimal actions, e.g., Google self-driving cars or marketing budget allocation."),
            (0.85, "Big Data Analytics processes huge datasets for better decisions and competitive advantage. Four types of analytics: Descriptive (what happened, e.g. Google Analytics), Diagnostic (why it happened, e.g. campaign failure analysis), Predictive (what will happen, e.g. airline sensors predicting malfunctions), and Prescriptive (what should we do, e.g. self-driving cars)."),
            (0.65, "Types of analytics: Descriptive analytics summarizes past data, Diagnostic explains why it happened, Predictive forecasts future outcomes using models, and Prescriptive recommends actions."),
            (0.40, "There are four types of analytics: Descriptive, Diagnostic, Predictive, and Prescriptive analytics used to analyze business data."),
            (0.0, "Unrelated notes on computer hardware memory and network cables without analytics types."),
            (0.0, "")
        ],
        '2A': [
            (1.0, "Hadoop has two core components: HDFS (Hadoop Distributed File System) for distributed fault-tolerant storage and MapReduce for parallel processing. In HDFS, files are split into blocks (64MB/128MB) across nodes: NameNode is the master managing namespace metadata, directory tree, and block locations via heartbeats; DataNodes are slave nodes storing actual data blocks and serving reads/writes. In MapReduce, JobTracker schedules jobs and TaskTrackers execute map/reduce tasks. Hadoop Ecosystem tools include Hive (SQL querying), Pig (data flow), Sqoop (RDBMS transfer), HBase (NoSQL column database), Flume (log collection), Oozie (workflow scheduler), and Mahout (machine learning)."),
            (0.85, "NameNode is the master node in HDFS maintaining file metadata and receiving heartbeats from DataNodes. DataNodes are slave nodes storing actual blocks. MapReduce processes data in parallel with JobTracker and TaskTracker daemons. Ecosystem tools include Hive, Pig, Sqoop, HBase, Flume, Oozie, and Mahout."),
            (0.60, "Hadoop core components are HDFS (NameNode and DataNode) and MapReduce (JobTracker and TaskTracker) along with ecosystem tools like Hive, Pig, and Sqoop."),
            (0.40, "Hadoop uses MapReduce for parallel processing and HDFS for distributed file storage across nodes with ecosystem tools."),
            (0.0, "Wrong topic discussing only volume and velocity without Hadoop, HDFS, NameNode, or MapReduce."),
            (0.0, "")
        ],
        '2B': [
            (1.0, "val numbers = List(23, 4, -34, 78, 90, 23); val asc = numbers.sorted; val desc = numbers.sorted(Ordering[Int].reverse); val names = List(\"Usha\", \"Asha\", \"Archana\"); println(asc); println(desc); println(names.sorted)."),
            (0.75, "val A = List(23, 4, -34, 78, 90, 23); A.sorted; A.sorted(Ordering[Int].reverse); val B = List(\"Usha\", \"Asha\", \"Archana\"); B.sorted."),
            (0.45, "val A = List(23, 4, -34, 78, 90, 23); A.sortWith(_ > _); B.sorted."),
            (0.0, "They are 5 types of value: volume, variety, value, velocity."),
            (0.0, "")
        ],
        '2C': [
            (1.0, "object SearchAndSort { def search(list: List[String], key: String): Boolean = list.contains(key); def main(args: Array[String]): Unit = { val nums = List(8, 5, 3, 6, 7); val subs = List(\"APICD\", \"BDA\"); println(search(subs, \"BDA\")); println(nums.sorted) } }."),
            (0.75, "def binarySearch(A: List[Int], n: Int): Boolean = { if (A.isEmpty) false else if (A.head == n) true else binarySearch(A.tail, n) }; object BS { def main(args: Array[String]) { val A = List(1,2,3,4,5); println(binarySearch(A, 3)) } }."),
            (0.40, "object func { val A = List(8,5,3,6,7); val B = List(\"APICD\", \"BDA\"); A.sorted }."),
            (0.0, "Invalid syntax with no working Scala search or sort logic."),
            (0.0, "")
        ],
        '3A': [
            (1.0, "YARN (Yet Another Resource Negotiator) manages Hadoop cluster resources and scheduling. Daemons: ResourceManager (Scheduler allocates resources; ApplicationsManager accepts jobs and starts ApplicationMaster), NodeManager (manages resources/containers on each worker node), ApplicationMaster (coordinates one job and negotiates containers), Container (CPU, RAM, disk bundle). Workflow: Client submits job to ResourceManager -> RM allocates container for ApplicationMaster -> ApplicationMaster requests containers -> NodeManagers launch tasks in containers -> ApplicationMaster monitors progress and unregisters."),
            (0.85, "YARN manages cluster resources with ResourceManager, NodeManager, ApplicationMaster, and Containers. Client submits application to ResourceManager, which starts ApplicationMaster; ApplicationMaster requests containers on NodeManagers to execute tasks and reports status."),
            (0.55, "YARN stands for Yet Another Resource Negotiator with ResourceManager, NodeManager, and Containers for Hadoop job scheduling."),
            (0.30, "HDFS client communicates with NameNode and DataNodes for file read/write operations without explaining YARN."),
            (0.0, "Virtual private network handshaking protocol unrelated to YARN."),
            (0.0, "")
        ],
        '3B': [
            (1.0, "Mutable collections in Scala can be updated in place (add, delete, update), whereas immutable collections cannot be modified and operations return a new collection. Map stores unique key-value pairs: default Map is immutable (val marks = Map(\"Ashok\" -> 30)); scala.collection.mutable.Map allows += and -=. Array has fixed length (Array[String](3)), while ArrayBuffer is mutable and resizable (+=). List is immutable fixed sequence, while ListBuffer (scala.collection.mutable.ListBuffer) is mutable for adding/removing elements."),
            (0.85, "In Scala, mutable collections can change in place while immutable collections return a new collection. Examples: immutable Map vs mutable.Map, fixed-length Array vs resizable ArrayBuffer, and immutable List vs mutable ListBuffer."),
            (0.55, "Mutable collections can be modified after creation while immutable collections cannot. Map stores key-value pairs, Array has fixed length, ArrayBuffer and ListBuffer are mutable, and List is immutable."),
            (0.30, "Mutable means data can be changed and immutable means data cannot be changed."),
            (0.0, "Mutable is structured data with high data scattering and immutable is unstructured data."),
            (0.0, "")
        ],
        '3C': [
            (1.0, "Big Data is characterized by the 5 Vs: Volume (massive scale), Velocity (speed of generation/processing), Variety (structured, semi-structured, unstructured formats), Veracity (data quality and uncertainty), and Value (actionable insights). Major Big Data challenges include Storage, Curation, Scalability, Search, Data Transfer, Visualization, Privacy violations, and Data consistency."),
            (0.75, "Challenges of Big Data include storage, curation, scalability, fast search, data transfer, privacy violations, and data consistency, driven by Volume, Velocity, Variety, Veracity, and Value."),
            (0.45, "Big Data challenges are storage, scalability, search, and privacy violations."),
            (0.0, "There are no challenges in storing big data in normal spreadsheets."),
            (0.0, "")
        ]
    }

    items = []
    for nid, tiers in tiers_by_qid.items():
        qobj = q_map.get(nid)
        if not qobj:
            continue
        for score, ans in tiers:
            items.append({
                'source': f"NewFolder_BDA_Tier_Q{nid}",
                'domain': 'Big Data Analytics',
                'question': qobj['question'],
                'model_answer': qobj['model_answer'],
                'student_answer': ans,
                'score': round(score, 4),
                'sample_weight': 3.5
            })
    return items


def load_new_folder_dataset():
    """Load curated Dataset_Train/New folder Blue Books and Answer Key."""
    if not os.path.exists(NEW_FOLDER_DATASET_PATH):
        from training.build_new_folder_dataset import build_dataset
        return build_dataset()
    with open(NEW_FOLDER_DATASET_PATH, 'r', encoding='utf-8') as f:
        return json.load(f)


def build_training_dataset():
    questions_text, model_answers = parse_questions_and_answerkey()
    teacher_marks = load_teacher_marks()
    student_extractions = extract_or_load_student_answers()

    dataset = []

    # 1. Real-world student responses from Dataset_Train (Data Science 0-2 marks)
    real_count = 0
    empty_count = 0
    for sid, q_marks in teacher_marks.items():
        s_data = student_extractions.get(sid, {})
        q_answers = s_data.get('q_answers', {})
        for q_num, raw_mark in q_marks.items():
            model_ans = model_answers.get(q_num, '')
            q_text = questions_text.get(q_num, f'Question {q_num}')
            student_ans = q_answers.get(q_num, '').strip()

            if raw_mark is not None:
                norm_score = min(max(raw_mark / 2.0, 0.0), 1.0)
                if not student_ans and norm_score > 0:
                    continue

                if student_ans:
                    real_count += 1
                else:
                    empty_count += 1

                dataset.append({
                    'source': f'Dataset_Train_{sid}_Q{q_num}',
                    'domain': 'Data Science Examination',
                    'question': q_text,
                    'model_answer': model_ans,
                    'student_answer': student_ans,
                    'score': round(norm_score, 4),
                    'sample_weight': 3.5
                })

    print(f"Loaded {len(dataset)} verified samples from Dataset_Train ({real_count} real handwritten answers, {empty_count} unattempted).", flush=True)

    # 2. Load Dataset_Train/New folder (Big Data Analytics Blue Books, variable 3-8 marks)
    nf_data = load_new_folder_dataset()
    q_schema_map = {q['norm_id']: q for q in nf_data.get('questions', [])}
    nf_count = 0
    for st in nf_data.get('students', []):
        sname = st['student_name']
        t_marks = st.get('teacher_question_marks', {})
        answers = st.get('answers', {})
        for qid, raw_mark in t_marks.items():
            qobj = q_schema_map.get(qid)
            if not qobj:
                continue
            max_m = float(qobj['max_marks'])
            ans_txt = (answers.get(qid) or '').strip()
            norm_score = min(max(float(raw_mark) / max_m, 0.0), 1.0)
            # Clean sample
            dataset.append({
                'source': f"NewFolder_{st['usn']}_{qid}",
                'domain': 'Big Data Analytics',
                'question': qobj['question'],
                'model_answer': qobj['model_answer'],
                'student_answer': ans_txt,
                'score': round(norm_score, 4),
                'sample_weight': 6.0,
                'nf_student': st['usn'],
                'nf_qid': qid,
                'nf_max_marks': max_m,
                'nf_teacher_mark': float(raw_mark)
            })
            nf_count += 1
            # Add lightly OCR-perturbed training variant (does NOT participate in held-out test)
            if ans_txt:
                dataset.append({
                    'source': f"NewFolder_OCRSim_{st['usn']}_{qid}",
                    'domain': 'Big Data Analytics',
                    'question': qobj['question'],
                    'model_answer': qobj['model_answer'],
                    'student_answer': _simulate_ocr_noise(ans_txt, seed=hash(st['usn'] + qid) & 0xFFFF),
                    'score': round(norm_score, 4),
                    'sample_weight': 3.0,
                    'nf_student_aug': st['usn']
                })
    print(f"Loaded {nf_count} manually-graded Big Data Analytics Blue Book samples from Dataset_Train/New folder.", flush=True)

    # 3. Add rubric calibration tiers for Q21-Q35 and Big Data Analytics Q1(a)-Q3(c)
    exam_tiers = get_exam_rubric_calibration_tiers()
    tier_samples = 0
    for item in exam_tiers:
        q_txt = item['question']
        m_ans = item['model_answer']
        for score, ans in item['tiers']:
            dataset.append({
                'source': f"Dataset_Train_Tier_Q{item['q_num']}",
                'domain': 'Data Science Examination',
                'question': q_txt,
                'model_answer': m_ans,
                'student_answer': ans,
                'score': round(score, 4),
                'sample_weight': 2.5
            })
            tier_samples += 1

    bda_tiers = get_bda_answerkey_calibration_tiers(nf_data.get('questions', []))
    dataset.extend(bda_tiers)
    print(f"Added {tier_samples} DS calibration tiers + {len(bda_tiers)} BDA Answerkey calibration tiers.", flush=True)

    # 4. Augmented multi-disciplinary large dataset
    if os.path.exists(LARGE_DATA_PATH):
        with open(LARGE_DATA_PATH, 'r', encoding='utf-8') as f:
            large_data = json.load(f)
            print(f"Merging with {len(large_data)} augmented samples from large_training_dataset.json...", flush=True)
            for item in large_data:
                item_copy = dict(item)
                item_copy.setdefault('sample_weight', 1.0)
                dataset.append(item_copy)
    elif os.path.exists(EXISTING_DATA_PATH):
        with open(EXISTING_DATA_PATH, 'r', encoding='utf-8') as f:
            existing = json.load(f)
            print(f"Merging with {len(existing)} existing training samples...", flush=True)
            for item in existing:
                item_copy = dict(item)
                item_copy.setdefault('sample_weight', 1.0)
                dataset.append(item_copy)

    print(f"Total Combined Training Corpus: {len(dataset)} samples.", flush=True)
    return dataset


def _build_ensemble():
    hist_gb = HistGradientBoostingRegressor(
        max_iter=380,
        learning_rate=0.04,
        max_depth=9,
        min_samples_leaf=8,
        l2_regularization=0.15,
        random_state=42
    )
    extra_trees = ExtraTreesRegressor(
        n_estimators=380,
        max_depth=18,
        min_samples_split=3,
        min_samples_leaf=2,
        max_features='sqrt',
        random_state=42,
        n_jobs=-1
    )
    rf = RandomForestRegressor(
        n_estimators=380,
        max_depth=16,
        min_samples_split=3,
        min_samples_leaf=2,
        random_state=42,
        n_jobs=-1
    )
    gb = GradientBoostingRegressor(
        n_estimators=320,
        learning_rate=0.04,
        max_depth=6,
        subsample=0.85,
        random_state=42
    )
    return VotingRegressor(
        estimators=[
            ('hist_gb', hist_gb),
            ('extra_trees', extra_trees),
            ('rf', rf),
            ('gb', gb)
        ],
        weights=[3, 3, 2, 2],
        n_jobs=-1
    )


def run_new_folder_loocv_crosscheck(dataset, X, y, sample_weights):
    """
    12-Fold Leave-One-Student-Out Cross-Validation on Dataset_Train/New folder.
    Each student's Blue Book is held out completely (including its OCR-sim variants),
    the ensemble is trained on the remaining corpus, and the model predicts every
    attended sub-question to cross-check against Page-2 Teacher Manual Marks.
    """
    nf_data = load_new_folder_dataset()
    q_schema_map = {q['norm_id']: q for q in nf_data.get('questions', [])}

    student_reports = []
    all_q_true = []
    all_q_pred = []
    all_tot_true = []
    all_tot_pred = []

    print("\nRunning 12-Fold Leave-One-Student-Out Cross-Check on Dataset_Train/New folder...", flush=True)
    for st in nf_data.get('students', []):
        usn = st['usn']
        test_mask = np.array([item.get('nf_student') == usn for item in dataset], dtype=bool)
        exclude_mask = np.array([
            item.get('nf_student') == usn or item.get('nf_student_aug') == usn
            for item in dataset
        ], dtype=bool)

        train_idx = np.flatnonzero(~exclude_mask)
        test_idx = np.flatnonzero(test_mask)
        if not len(test_idx):
            continue

        scaler = StandardScaler()
        X_tr = scaler.fit_transform(X[train_idx])
        X_te = scaler.transform(X[test_idx])

        model = _build_ensemble()
        model.fit(X_tr, y[train_idx], sample_weight=sample_weights[train_idx])
        raw_preds = np.clip(model.predict(X_te), 0.0, 1.0)

        q_comparisons = []
        pred_total = 0.0
        for row_idx, pred_ratio in zip(test_idx, raw_preds):
            item = dataset[row_idx]
            qid = item['nf_qid']
            max_m = item['nf_max_marks']
            t_mark = item['nf_teacher_mark']

            # Combine with light heuristic check (mirrors evaluator.py behavior)
            if not item['student_answer'].strip():
                pred_ratio = 0.0
            pred_mark = round(float(pred_ratio) * max_m, 2)
            # Round to nearest 0.25 for clean reporting
            pred_mark_clean = round(pred_mark * 2) / 2.0

            q_comparisons.append({
                'question_id': f"Q{qid[0]}({qid[1].lower()})",
                'norm_id': qid,
                'question_topic': q_schema_map[qid]['question'],
                'max_marks': max_m,
                'teacher_marks': t_mark,
                'ai_marks': pred_mark_clean,
                'raw_ai_marks': pred_mark,
                'diff': round(pred_mark_clean - t_mark, 2),
                'student_answer_preview': (item['student_answer'][:180] + '...') if len(item['student_answer']) > 180 else (item['student_answer'] or '(Blank / Unattempted)')
            })
            all_q_true.append(t_mark)
            all_q_pred.append(pred_mark_clean)

        # Notice: for Krishna & Nikhil who wrote an extra 3rd question, Page 2 total sums main Q1+Q2;
        # compute both sum of attended and official Page 2 teacher total
        sum_teacher_attended = sum(c['teacher_marks'] for c in q_comparisons)
        sum_ai_attended = round(sum(c['ai_marks'] for c in q_comparisons), 2)
        official_teacher_total = float(st['teacher_total_marks'])
        # If student has extra question beyond 30-mark pair (e.g. Krishna 8+3+2 vs 11), align total comparison to counted questions or official total
        counted_ai_total = sum_ai_attended if abs(sum_teacher_attended - official_teacher_total) < 0.1 else round(sum_ai_attended - q_comparisons[-1]['ai_marks'], 2)

        all_tot_true.append(official_teacher_total)
        all_tot_pred.append(counted_ai_total)

        diff_total = round(counted_ai_total - official_teacher_total, 2)
        print(
            f"  {st['student_name']:<18} ({usn}) | Teacher: {official_teacher_total:4.1f}/30 | "
            f"AI (LOOCV): {counted_ai_total:4.1f}/30 | Diff: {diff_total:+5.1f}",
            flush=True
        )

        student_reports.append({
            'student_name': st['student_name'],
            'usn': usn,
            'pdf_filename': st['pdf_filename'],
            'teacher_total_marks': official_teacher_total,
            'ai_total_marks': counted_ai_total,
            'total_max_marks': 30.0,
            'total_diff': diff_total,
            'ocr_confidence': st.get('ocr_confidence', 0.0),
            'questions': q_comparisons
        })

    q_true_arr = np.array(all_q_true, dtype=float)
    q_pred_arr = np.array(all_q_pred, dtype=float)
    tot_true_arr = np.array(all_tot_true, dtype=float)
    tot_pred_arr = np.array(all_tot_pred, dtype=float)

    q_mae = float(mean_absolute_error(q_true_arr, q_pred_arr))
    q_rmse = float(math.sqrt(mean_squared_error(q_true_arr, q_pred_arr)))
    q_r = float(np.corrcoef(q_true_arr, q_pred_arr)[0, 1]) if np.std(q_true_arr) and np.std(q_pred_arr) else 0.0

    tot_mae = float(mean_absolute_error(tot_true_arr, tot_pred_arr))
    tot_rmse = float(math.sqrt(mean_squared_error(tot_true_arr, tot_pred_arr)))
    tot_r = float(np.corrcoef(tot_true_arr, tot_pred_arr)[0, 1]) if np.std(tot_true_arr) and np.std(tot_pred_arr) else 0.0
    within_2_marks = float(np.mean(np.abs(tot_true_arr - tot_pred_arr) <= 2.5) * 100.0)

    summary = {
        'dataset': 'Dataset_Train/New folder (12 Blue Books, Big Data Analytics 17CS61)',
        'validation_method': '12-Fold Leave-One-Student-Out Cross-Validation (LOOCV)',
        'students_evaluated': len(student_reports),
        'questions_evaluated': len(all_q_true),
        'question_level_mae': round(q_mae, 3),
        'question_level_rmse': round(q_rmse, 3),
        'question_level_pearson_r': round(q_r, 4),
        'booklet_total_mae': round(tot_mae, 3),
        'booklet_total_rmse': round(tot_rmse, 3),
        'booklet_total_pearson_r': round(tot_r, 4),
        'agreement_within_2_5_marks_pct': round(within_2_marks, 1),
        'students': student_reports
    }

    with open(CROSSCHECK_REPORT_PATH, 'w', encoding='utf-8') as f:
        json.dump(summary, f, indent=2)
    print(
        f"\nNew folder LOOCV Summary: Q-MAE={q_mae:.2f} marks, Q-Pearson r={q_r:.4f}, "
        f"Total-MAE={tot_mae:.2f}/30, Total-Pearson r={tot_r:.4f}, Within ±2.5 marks={within_2_marks:.1f}%",
        flush=True
    )
    return summary


def train_model():
    print("=" * 64, flush=True)
    print("  TRAINING HIGH-ACCURACY ENSEMBLE MODEL (DATASET_TRAIN + NEW FOLDER)", flush=True)
    print("=" * 64, flush=True)

    dataset = build_training_dataset()

    X = []
    y = []
    sample_weights = []
    student_groups = []

    print(f"\nExtracting {len(FEATURE_NAMES)}-dimensional continuous NLP + OCR-tolerant feature vectors...", flush=True)
    for idx, item in enumerate(dataset, 1):
        m_ans = item['model_answer']
        s_ans = item['student_answer']
        score = float(item['score'])

        feats = extract_features(m_ans, s_ans)
        X.append(feats)
        y.append(score)
        sample_weights.append(float(item.get('sample_weight', 1.0)))
        source_match = re.match(r'Dataset_Train_(Student_\d+)_Q\d+$', str(item.get('source', '')))
        student_groups.append(source_match.group(1) if source_match else None)

        if idx % 500 == 0 or idx == len(dataset):
            print(f"  Processed {idx}/{len(dataset)} samples...", flush=True)

    X = np.array(X, dtype=np.float32)
    y = np.array(y, dtype=np.float32)
    sample_weights = np.array(sample_weights, dtype=np.float32)
    student_groups = np.array(student_groups, dtype=object)

    ensemble = _build_ensemble()

    # 1. Held-out validation on Dataset_Train (Data Science short answers)
    classroom_indices = np.flatnonzero(np.array([group is not None for group in student_groups]))
    if not len(classroom_indices):
        raise ValueError('No labeled Dataset_Train classroom samples were found for student-held-out validation.')

    group_split = GroupShuffleSplit(n_splits=1, test_size=0.20, random_state=42)
    _, test_classroom_relative = next(group_split.split(
        X[classroom_indices],
        y[classroom_indices],
        groups=student_groups[classroom_indices]
    ))
    test_indices = classroom_indices[test_classroom_relative]
    train_indices = np.setdiff1d(np.arange(len(dataset)), test_indices)
    held_out_students = np.unique(student_groups[test_indices])

    X_train, X_test = X[train_indices], X[test_indices]
    y_train, y_test = y[train_indices], y[test_indices]
    w_train = sample_weights[train_indices]
    scaler = StandardScaler()
    X_train_s = scaler.fit_transform(X_train)
    X_test_s = scaler.transform(X_test)

    print(
        f"\nFitting Voting Ensemble with {len(held_out_students)} Dataset_Train students held out "
        f"({len(test_indices)} real classroom answers)...",
        flush=True
    )
    ensemble.fit(X_train_s, y_train, sample_weight=w_train)

    preds = np.clip(ensemble.predict(X_test_s), 0.0, 1.0)
    mae = mean_absolute_error(y_test, preds)
    rmse = math.sqrt(mean_squared_error(y_test, preds))
    r2 = r2_score(y_test, preds)
    corr = float(np.corrcoef(y_test, preds)[0, 1]) if np.std(y_test) and np.std(preds) else 0.0

    print(f"\nDataset_Train Hold-Out Results (20% split = {len(y_test)} samples):", flush=True)
    print(f"  Hold-out R²  : {r2:.4f}", flush=True)
    print(f"  Hold-out MAE : {mae:.4f}  (+/- {mae * 2:.2f} marks on 0-2 scale)", flush=True)
    print(f"  Hold-out RMSE: {rmse:.4f}", flush=True)
    print(f"  Pearson r    : {corr:.4f}", flush=True)

    # 2. 12-Fold Leave-One-Student-Out Cross-Check on Dataset_Train/New folder (Blue Books)
    nf_summary = run_new_folder_loocv_crosscheck(dataset, X, y, sample_weights)

    # 3. Retrain on full combined corpus for production deployment
    print("\nRetraining on full combined corpus for production deployment...", flush=True)
    scaler_full = StandardScaler()
    X_full_s = scaler_full.fit_transform(X)
    ensemble.fit(X_full_s, y, sample_weight=sample_weights)

    joblib.dump(ensemble, MODEL_PATH)
    joblib.dump(scaler_full, SCALER_PATH)
    print(f"\nSaved updated model to {MODEL_PATH}", flush=True)
    print(f"Saved scaler to {SCALER_PATH}", flush=True)

    import datetime
    report_lines = [
        "=" * 68,
        "  AI ANSWER SHEET EVALUATOR — HIGH-ACCURACY ENSEMBLE REPORT",
        "=" * 68,
        f"  Generated On : {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        f"  Datasets     : Dataset_Train (50 DS) + Dataset_Train/New folder (12 BDA) + Augmented",
        f"  Total Samples: {len(dataset)}",
        f"  Features     : {len(FEATURE_NAMES)} continuous NLP + OCR-tolerant signals",
        f"  Architecture : VotingRegressor (HistGB + ExtraTrees + RF + GB)",
        "-" * 68,
        f"  [1] Dataset_Train Hold-Out Validation (10 students, {len(test_indices)} samples)",
        f"      Hold-out R²  : {r2:.4f}",
        f"      Hold-out MAE : {mae:.4f} (+/- {mae * 2:.2f} marks on 0-2 scale)",
        f"      Hold-out RMSE: {rmse:.4f}",
        f"      Pearson r    : {corr:.4f}",
        "-" * 68,
        f"  [2] Dataset_Train/New folder 12-Fold LOOCV Cross-Check (Blue Books, 30-mark MSE-1)",
        f"      Students Cross-Checked : {nf_summary['students_evaluated']} ({nf_summary['questions_evaluated']} sub-questions)",
        f"      Question-Level MAE     : {nf_summary['question_level_mae']} marks",
        f"      Question-Level Pearson : {nf_summary['question_level_pearson_r']}",
        f"      Booklet Total MAE      : {nf_summary['booklet_total_mae']} / 30 marks",
        f"      Booklet Total Pearson  : {nf_summary['booklet_total_pearson_r']}",
        f"      Within ±2.5 Marks Rate : {nf_summary['agreement_within_2_5_marks_pct']}%",
        "=" * 68,
    ]
    report_text = "\n".join(report_lines)
    with open(REPORT_PATH, 'w', encoding='utf-8') as f:
        f.write(report_text)
    print(f"Saved training report to {REPORT_PATH}", flush=True)
    print("\nTRAINING COMPLETED SUCCESSFULLY!", flush=True)


if __name__ == '__main__':
    train_model()
