"""
build_new_folder_dataset.py
---------------------------
Constructs the structured ground-truth dataset from Dataset_Train/New folder:
  - Authoritative Answer Key from Answerkey.pdf & answerkey...pdf
  - 12 Student Blue Book answer sheets (Big Data Analytics 17CS61, MSE-1)
  - Exact Page-2 Teacher Manual Marks per sub-question (variable marks: 8, 7, 6, 5, 3)
  - Transcribed student responses + optional OCR-extracted text for dual-mode training
    and live cross-check verification.
"""

import os
import json
import pymupdf

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
NEW_FOLDER_DIR = os.path.join(ROOT_DIR, 'Dataset_Train', 'New folder')
OUT_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'new_folder_dataset.json')


def extract_answer_keys_text():
    """Extract verbatim text from Answerkey.pdf and answerkey...pdf."""
    keys = {}
    for fn in ('Answerkey.pdf', 'answerkey...pdf'):
        p = os.path.join(NEW_FOLDER_DIR, fn)
        if os.path.exists(p):
            doc = pymupdf.open(p)
            keys[fn] = "\n".join(page.get_text() for page in doc)
    return keys


QUESTIONS_SCHEMA = [
    {
        "question_id": "Q1(a)",
        "norm_id": "1A",
        "max_marks": 8.0,
        "question": "Explain the evolution of data and classify digital data (Structured, Semi-Structured, and Unstructured Data) with examples and sources.",
        "model_answer": (
            "Data analytics has evolved from relational, structured records on mainframes before the 1980s and RDBMS reporting in the 1980s-1990s "
            "to massive semi-structured and unstructured data from the internet, social media, and sensors from the 2000s onwards, requiring distributed "
            "Big Data technologies like Hadoop, HDFS, MapReduce, and YARN. Digital data is classified into three types: "
            "1) Structured data: follows a predefined schema organized in rows, columns, attributes, and tuples, easily queried by SQL/computer programs; "
            "examples and sources include relational databases (MySQL, Oracle, DB2), spreadsheets (Excel), and OLTP systems. "
            "2) Semi-structured data: does not conform to a rigid tabular schema, but uses tags, keys, or metadata markers to separate elements; "
            "examples and sources include XML, HTML, JSON, and email headers. "
            "3) Unstructured data: has no predefined data model or fixed table structure (80-90% of organizational data) and requires specialized tools; "
            "examples include images, audio, video, text documents, social-media posts, chat messages, and presentations."
        )
    },
    {
        "question_id": "Q1(b)",
        "norm_id": "1B",
        "max_marks": 7.0,
        "question": "Explain Big Data Analytics, its benefits, and the four types of analytics (Descriptive, Diagnostic, Predictive, Prescriptive) with examples.",
        "model_answer": (
            "Big Data Analytics is the process of examining large, varied datasets (high Volume, Velocity, Variety, Veracity, Value) beyond traditional database "
            "capabilities to discover patterns, correlations, and insights. Benefits include faster processing, deeper customer and operational insights, "
            "competitive advantage, faster decision-making, and better risk assessment. "
            "The four types of analytics progress in value and complexity: "
            "1) Descriptive analytics ('What happened?'): summarizes historical data using reports, dashboards, and charts; example: Google Analytics tracking website visits and campaign results. "
            "2) Diagnostic analytics ('Why did it happen?'): investigates causes behind outcomes by analyzing past metrics; example: examining why social-media engagement or sales declined. "
            "3) Predictive analytics ('What is likely to happen?'): uses historical data and statistical/ML models to forecast future events; example: airline sensor predictive maintenance or forecasting customer churn/sales. "
            "4) Prescriptive analytics ('What should we do?'): recommends optimal actions based on predictions and constraints; example: Google self-driving cars deciding actions or optimizing marketing budget allocation."
        )
    },
    {
        "question_id": "Q2(a)",
        "norm_id": "2A",
        "max_marks": 7.0,
        "question": "Explain Hadoop core components (HDFS NameNode, DataNode, MapReduce JobTracker/TaskTracker) and the Hadoop ecosystem tools.",
        "model_answer": (
            "Hadoop consists of two core components: HDFS (Hadoop Distributed File System) for distributed fault-tolerant storage across commodity hardware, "
            "and MapReduce for parallel distributed data processing. In HDFS: files are split into large blocks (64MB/128MB) and replicated across nodes. "
            "The NameNode is the master node that maintains the filesystem namespace, directory tree, file-to-block mapping, and monitors DataNodes via periodic heartbeats and block reports. "
            "DataNodes are slave/worker nodes that store actual data blocks on local disks, serve read/write requests, and send heartbeats to the NameNode. "
            "In MapReduce: the JobTracker (master) schedules and monitors jobs across the cluster, while TaskTrackers (slaves) execute map and reduce tasks in parallel. "
            "Key Hadoop Ecosystem tools include Hive (SQL-like data warehousing), Pig (high-level data flow scripting), Sqoop (bulk transfer between RDBMS and Hadoop), "
            "HBase (distributed NoSQL column-family database), Flume (log/event ingestion), Oozie (workflow scheduler), and Mahout (scalable machine learning)."
        )
    },
    {
        "question_id": "Q2(b)",
        "norm_id": "2B",
        "max_marks": 3.0,
        "question": "Write a Scala program to sort an integer list in ascending and descending order and sort a string list.",
        "model_answer": (
            "In Scala, lists are immutable and provide built-in sorting methods. sorted returns a new list in ascending order, and Ordering[Int].reverse or sortWith(_ > _) sorts in descending order: "
            "val numbers = List(23, 4, -34, 78, 90, 23); "
            "val ascending = numbers.sorted; "
            "val descending = numbers.sorted(Ordering[Int].reverse); "
            "val names = List(\"Usha\", \"Asha\", \"Archana\"); "
            "val sortedNames = names.sorted; "
            "println(ascending); println(descending); println(sortedNames)."
        )
    },
    {
        "question_id": "Q2(c)",
        "norm_id": "2C",
        "max_marks": 5.0,
        "question": "Write a Scala object/program to search an element in a list (e.g. searching 'BDA') and sort a list of numbers.",
        "model_answer": (
            "In Scala, an object defines a main method to search and sort lists. Searching can use contains/indexOf or a recursive search function: "
            "object ListSearchSort { def main(args: Array[String]): Unit = { "
            "val nums = List(8, 5, 3, 6, 7); val subjects = List(\"APICD\", \"BDA\"); "
            "val found = subjects.contains(\"BDA\"); "
            "if (found) println(\"BDA found\") else println(\"Not found\"); "
            "val sortedNums = nums.sorted; println(sortedNums) } }."
        )
    },
    {
        "question_id": "Q3(a)",
        "norm_id": "3A",
        "max_marks": 6.0,
        "question": "Explain YARN architecture, its daemons/components (ResourceManager, NodeManager, ApplicationMaster, Container), and YARN application workflow.",
        "model_answer": (
            "YARN (Yet Another Resource Negotiator) manages cluster resources and schedules applications in Hadoop, decoupling resource management from MapReduce processing. "
            "Main YARN components: 1) ResourceManager (master daemon that allocates cluster resources via Scheduler and accepts job submissions via ApplicationsManager). "
            "2) NodeManager (worker daemon running on each node that manages local resources, containers, and reports heartbeats). "
            "3) ApplicationMaster (per-application coordinator that negotiates containers with ResourceManager and monitors task execution). "
            "4) Container (bundle of CPU, RAM, and disk resources where a task runs). "
            "Workflow: Client submits application to ResourceManager -> ResourceManager allocates a container to launch ApplicationMaster -> "
            "ApplicationMaster requests containers from ResourceManager -> NodeManagers launch tasks in containers -> ApplicationMaster monitors progress and unregisters on completion."
        )
    },
    {
        "question_id": "Q3(b)",
        "norm_id": "3B",
        "max_marks": 6.0,
        "question": "Explain mutable and immutable collections in Scala (Map, Array, ArrayBuffer, List, ListBuffer) with Scala examples.",
        "model_answer": (
            "In Scala, mutable collections can be updated in place (adding, deleting, modifying elements), whereas immutable collections cannot be modified after creation and operations return a new collection. "
            "1) Map: stores unique key-value pairs; default Map is immutable (val marks = Map(\"Ashok\" -> 30, \"Rani\" -> 25)), while scala.collection.mutable.Map supports += and -= updates. "
            "2) Array & ArrayBuffer: Array has fixed length with mutable elements (val sub = Array[String](\"BDA\", \"CG\", \"CNS\")); ArrayBuffer is a mutable sequence that grows or shrinks dynamically (+=, -=). "
            "3) List & ListBuffer: List is an immutable sequence of same-type elements; ListBuffer (scala.collection.mutable.ListBuffer) is mutable and supports adding/removing elements efficiently."
        )
    },
    {
        "question_id": "Q3(c)",
        "norm_id": "3C",
        "max_marks": 3.0,
        "question": "Explain the major challenges of Big Data and the 5 Vs (characteristics of Big Data).",
        "model_answer": (
            "Big Data refers to datasets too large and complex for traditional tools, characterized by the 5 Vs: Volume (massive data scale), Velocity (speed of generation/processing), "
            "Variety (structured, semi-structured, unstructured forms), Veracity (data quality, uncertainty, reliability), and Value (useful insights). "
            "Major challenges of Big Data include: Storage and curation of huge datasets, Scalability, fast Search and retrieval, Data Transfer across systems, "
            "Visualization, Privacy violations and security, and Data consistency."
        )
    }
]


STUDENTS_GROUND_TRUTH = [
    {
        "student_name": "R. Chandrika",
        "usn": "1NT17CS138",
        "pdf_filename": "CSE -B Internal Marks.pdf",
        "teacher_total_marks": 26.0,
        "total_max_marks": 30.0,
        "attended_questions": ["1A", "1B", "3A", "3B", "3C"],
        "teacher_question_marks": {"1A": 7.0, "1B": 5.0, "3A": 6.0, "3B": 6.0, "3C": 2.0},
        "answers": {
            "1A": (
                "Data is raw material processed into information. Digital data is classified into Structured data (10%), Semi-structured data (10%), and Unstructured data (80%). "
                "Structured data conforms to a data model and can be easily used by a computer program; relations exist between entities such as classes and objects; stored in relational databases like Oracle, DB2, MySQL, spreadsheets, and OLTP systems. "
                "Ease with structured data: storage, scalability, indexing and searching, transaction processing. "
                "Semi-structured data does not belong to a rigid data model but has some structure with tags/metadata, though metadata is insufficient for easy program processing. Examples: JSON (JavaScript Object Notation) employee record, XML, HTML, emails. "
                "Unstructured data does not conform to a data model and cannot be easily used by a computer program; 80-90% of organizational data is unstructured. Examples and sources: images, audio, video, chat rooms, text messages, PPTs, body of emails, web data, and social media."
            ),
            "1B": (
                "Big Data Analytics works with huge amounts of datasets beyond the storage and processing capabilities of typical database software. "
                "It moves code to data for greater speed and efficiency, provides deeper insights into customers, partners, and business, competitive advantage, faster and better decision making, and better sense of risk. "
                "Types of analytics (plotted against value vs difficulty): "
                "(i) Descriptive analytics answers 'What has happened?'. Example: Google Analytics tool analyzing web server pageviews and whether a campaign was successful. "
                "(ii) Diagnostic analytics answers 'Why did it happen?'. Example: social media marketing analytics assessing posts, views, likes to determine success or failure rates. "
                "(iii) Predictive analytics predicts future occurrences. Example: Southwest Airlines collecting plane sensor data to identify malfunction patterns and perform repairs before schedule. "
                "(iv) Prescriptive analytics answers 'What should we do / How can we make it happen?'. Example: Google's self-driving cars analyzing environment data to decide direction."
            ),
            "3A": (
                "YARN stands for Yet Another Resource Negotiator. YARN solves single NameNode bottlenecks, cluster node tracking, failure detection, and cluster-level security so MapReduce tasks execute across applications with YARN. "
                "YARN Daemons: 1) ResourceManager: (a) Scheduler allocates resources to applications; (b) ApplicationsManager accepts job submissions and negotiates the first container for ApplicationMaster. "
                "2) NodeManager: manages individual slave nodes in the Hadoop cluster. "
                "3) ApplicationMaster: coordinates an application's execution within the Hadoop cluster. "
                "4) Container: collection of physical resources such as CPU, RAM, disks. "
                "YARN Workflow Diagram and Description: Client submits application to ResourceManager -> creates ApplicationMaster and registers with RM -> ApplicationMaster requests and receives containers -> delivers containers to NodeManagers -> reports heartbeat and status to RM -> unregisters application."
            ),
            "3B": (
                "Scala has many types of collections, both mutable and immutable. A mutable collection can be updated (add, delete, or change items). An immutable collection can never change; operations produce a new collection leaving the old one unchanged. "
                "(i) Map: data structure with key-value pairs. By default Maps are immutable: var marks = Map(\"Ashok\" -> 30, \"Rani\" -> 25, \"Manoj\" -> 15) creates an immutable Map (updating with += throws an error). Mutable Map: var marks1 = scala.collection.mutable.Map(\"Suresh\" -> 26, \"Keerthi\" -> 19); updating marks1 += (\"Hemanth\" -> 10), deleting marks1 -= (\"Suresh\" -> 26), accessing marks1(\"Keerthi\") and contains. "
                "(ii) Arrays and ArrayBuffer: Array has fixed length, mutable values: var sub = Array[String](3); sub(0)=\"BDA\"; sub(1)=\"CG\"; sub(2)=\"CNS\". ArrayBuffer is variable length mutable: var animals = scala.collection.mutable.ArrayBuffer(\"Pig\"); animals += \"Deer\"; animals += \"Tiger\"; animals.foreach(println). "
                "(iii) Lists and ListBuffer: Lists are immutable, fixed length collections of same type: var sub = List(\"BDA\", \"CNS\", \"CA\"). ListBuffer is a mutable collection: var colors = scala.collection.mutable.ListBuffer(\"Blue\", \"Black\"); colors -= \"Black\"."
            ),
            "3C": (
                "Challenges of Big Data: Big Data refers to collections of datasets so large and complex it becomes difficult to process using on-hand database tools. "
                "Challenges: (i) Storage, (ii) Curation (process of selecting, organizing, and analyzing items in a collection), (iii) Scalability, (iv) Search, (v) Transfer, (vi) Privacy violations, (vii) Data consistency. "
                "(Note: brief bullet list for last points without detailed description.)"
            )
        }
    },
    {
        "student_name": "Shivani R",
        "usn": "1NT18CS424",
        "pdf_filename": "Assignment Submission.pdf",
        "teacher_total_marks": 20.0,
        "total_max_marks": 30.0,
        "attended_questions": ["1A", "1B", "2A", "2B", "2C"],
        "teacher_question_marks": {"1A": 7.0, "1B": 7.0, "2A": 6.0, "2B": 0.0, "2C": 0.0},
        "answers": {
            "1A": (
                "Big data is a collection of high volume, high variety, high velocity, and high value data growing since the advent of computers and the internet. "
                "Different kinds of data are: Structured data, Semi-structured data, and Unstructured data. "
                "Structured data follows a specific structure and context model and can be executed easily by a computer program. Sources of structured data (with diagram): Databases (MySQL, RDBMS, Oracle, PostgreSQL), Spreadsheets (Excel), and OLTP (Online Transaction Processing) data, with sample table (Slno, Empno, Emphame, Phno) showing predefined schema. "
                "Unstructured data does not conform to a data model and is not easily used by a computer program; has no specified structure. Sources and examples: images, audio, video, social media (Facebook), and email body. "
                "Semi-structured data does not conform to a rigid model and is not easily used by a computer, but metadata is available though not sufficient. Sources: XML (Extensible Markup Language for web services/SOAP), JSON (JavaScript Object Notation), and HTML markup example."
            ),
            "1B": (
                "Big Data Analytics is the analytics of data with high variety, volume, and veracity, representing human and technical analysis for storing and processing data. "
                "Two schools of thought for types of analytics: "
                "1) First school of thought: Basic analytics (based on type of data), Competized analytics (based on usage and frequent use), Monetized analytics (based on user needs and state of data), and Advanced analytics (based on future needs of data). "
                "2) Second school of thought: Analytics 1.0 (descriptive/prescriptive: what happened / what will happen), Analytics 2.0 (descriptive and predictive: what happened, why will it happen), Analytics 3.0 (prescriptive, descriptive, and predictive: what will happen, why will it happen, and what to do to make it happen)."
            ),
            "2A": (
                "NameNode is the master node in Hadoop. When a file enters Hadoop, it is divided into different blocks referred by rack ID. NameNode receives heartbeat signals from DataNodes; if it stops receiving heartbeats, it replicates and places data in different DataNodes. "
                "DataNode is a slave node that sends heartbeat signals to NameNode indicating it is alive in executing tasks and contains the actual data. "
                "MapReduce is a core component of Hadoop that gathers/collects available data, maps it, and later reduces it. MapReduce daemons are JobTracker (assigns jobs/tasks to TaskTracker) and TaskTracker (executes the task). "
                "Other Hadoop ecosystem components include: HIVE (used to query datasets), PIG, SQOOP, HBASE (Hadoop-based database), FLUME, OOZIE, and MAHOUT."
            ),
            "2B": (
                "Sorted is used to sort a list in Scala. Val A = List(23, 4, -34, 78, 90, 23); val B = List(\"Usha\", \"Asha\", \"Archana\"). "
                "List A in descending: A.sorted(EX, 1) -> incorrect syntax; B.sorted. Incorrect Scala descending sorting syntax."
            ),
            "2C": (
                "Object func { val A = List(\"8, 5, 3, 6, 7\"); val B = List(\"APICD\", \"BCD\"); print(\"Search\"); B.search(\"BDA\"); print(\"Sort\"); A.sorted }. "
                "Uses invalid List.search method and stores numbers as a single string instead of integers."
            )
        }
    },
    {
        "student_name": "Punnya K A",
        "usn": "1NT17CS137",
        "pdf_filename": "Student's Attendance Record.pdf",
        "teacher_total_marks": 18.0,
        "total_max_marks": 30.0,
        "attended_questions": ["1A", "1B", "2A", "2B", "2C"],
        "teacher_question_marks": {"1A": 4.0, "1B": 5.0, "2A": 2.0, "2B": 2.0, "2C": 5.0},
        "answers": {
            "1A": (
                "The various kinds of data contributing towards the growth of data are images, audios, videos, document files, social media, log files, etc. "
                "Example: Google is the best example for data growing at exponential acceleration with structured, semi-structured, and unstructured data, high volume (EB, ZB, YB), and high velocity (batch processing, near real-time, and real-time streaming). "
                "Gmail, YouTube, Google Search, Google Maps contain different varieties of data; 80-90% of data is from the past 2 years. "
                "Data from online transactions comes from ERP, CRM, legacy systems, and third-party apps, integrated, cleaned, transformed, and stored via ETL (Extraction, Transformation, Loading). "
                "(Note: lacked detailed breakdown of structured, semi-structured, and unstructured data types.)"
            ),
            "1B": (
                "Big Data Analytics examines massive datasets for business value. Covers descriptive, diagnostic, predictive, and prescriptive analytics concepts with examples of analytical tools and decision-making."
            ),
            "2A": (
                "Brief mention of HDFS and MapReduce components with JobTracker and TaskTracker roles (if TaskTracker is free it is assigned to other jobs); missing NameNode, DataNode, and Hadoop ecosystem details."
            ),
            "2B": (
                "val A = List(23, 4, -34, 78, 90, 23); val B = List(\"Usha\", \"Asha\", \"Archana\"); A.sortDesc (non-standard method) and B.sorted."
            ),
            "2C": (
                "val A = List(1, 2, 3, 4, 5); var i = 0; val n = 3; def binarySearch(A: List, n: Int): Bool = { if A(i) == n TRUE else i += 1; if i < A.length binarySearch(A, n) else FALSE }; "
                "object BS { def main(args: Array[String]) { if (binarySearch(A, n)) println(\"The number found\") else println(\"The number not found\") } }. "
                "Working recursive Scala search program structure with main object."
            )
        }
    },
    {
        "student_name": "Arun Naik",
        "usn": "1NT18CS404",
        "pdf_filename": "Student's Marks Sheet.pdf",
        "teacher_total_marks": 16.0,
        "total_max_marks": 30.0,
        "attended_questions": ["1A", "1B", "2A", "2B"],
        "teacher_question_marks": {"1A": 6.0, "1B": 6.0, "2A": 4.0, "2B": 0.0},
        "answers": {
            "1A": (
                "Evolution of data started since 1970s and development took place over the years. Three main types of data: "
                "1) Structured data: organized form easily used by computer programs, stored in relational databases (MySQL, Oracle, DB2), spreadsheets, and OLTP. "
                "2) Semi-structured data: has some tags/markers like XML and JSON but not in rigid tabular format. "
                "3) Unstructured data: no predefined model; includes images, audio, video, social media, and email text."
            ),
            "1B": (
                "Big Data Analytics and four types of analytics: Descriptive analytics (what happened), Diagnostic analytics (why it happened), "
                "Predictive analytics (what will happen in future, e.g., Southwest Airlines sensor data for aircraft maintenance), and "
                "Prescriptive analytics (what actions to take based on analytics)."
            ),
            "2A": (
                "Core components of Hadoop: HDFS (NameNode, DataNode) and MapReduce programming model (Map and Reduce phases, JobTracker and TaskTracker) along with ecosystem tools like Hive, Pig, Sqoop."
            ),
            "2B": (
                "Incomplete/incorrect Scala sorting attempt without valid sorted or reverse ordering syntax."
            )
        }
    },
    {
        "student_name": "R. Pannaga",
        "usn": "1NT17CS139",
        "pdf_filename": "Student's Character & Unity.pdf",
        "teacher_total_marks": 16.0,
        "total_max_marks": 30.0,
        "attended_questions": ["1A", "1B", "2A"],
        "teacher_question_marks": {"1A": 7.0, "1B": 5.0, "2A": 4.0},
        "answers": {
            "1A": (
                "Different types of digital data: Structured data (organized in relational tables, spreadsheets, OLTP), Semi-structured data (XML, JSON, HTML with tags and metadata), "
                "and Unstructured data (does not conform to a data model; images, videos, presentations, chat rooms, email bodies, social media) with source diagrams."
            ),
            "1B": (
                "Different types of analytics: 1) Descriptive Analytics (takes data to process and analyze what has happened; Google Analytics tool analyzing survey/campaign success from web browser). "
                "2) Predictive Analytics (predicts future using patterns from available data; Southwest Airlines sensor data on planes to predict malfunctions). "
                "3) Prescriptive Analytics and 4) Diagnostic Analytics."
            ),
            "2A": (
                "Hadoop considerations: capability to handle large amounts of data, inherent data protection, storage flexibility, redundant storage on commodity hardware, distributes files during load time. "
                "Hadoop Ecosystem diagram (Flume, Oozie, Mahout, Pig, Sqoop) and Hadoop Core Components diagram (MapReduce - data processing using programming; HDFS - Hadoop Distributed File System with larger block size 64MB, file read using HDFS)."
            )
        }
    },
    {
        "student_name": "Mahesh",
        "usn": "1NT18CS414",
        "pdf_filename": "Institute of Technology Marks.pdf",
        "teacher_total_marks": 14.0,
        "total_max_marks": 30.0,
        "attended_questions": ["1A", "1B", "3A", "3C"],
        "teacher_question_marks": {"1A": 3.0, "1B": 6.0, "3A": 2.0, "3C": 3.0},
        "answers": {
            "1A": (
                "Data contributing towards growth with types: 1) Structured data (organized in form easily used by computer programs, relationship between entities, stored in database like Oracle, DB2, MySQL), "
                "2) Semi-structured, 3) Unstructured. Brief mention without detailed semi-structured/unstructured examples."
            ),
            "1B": (
                "Big Data Analytics and types of analytics: Descriptive, Diagnostic, Predictive, and Prescriptive analytics with explanations and examples."
            ),
            "3A": (
                "HDFS read/write operations diagram showing HDFS Client, NameNode, and DataNodes (read, open, close). Very brief descriptions for HDFS client, NameNode, and DataNode without YARN architecture details."
            ),
            "3C": (
                "5 Vs of Big Data: 1) Volume (huge amount of data), 2) Variety (different types of data), 3) Value (useful insights collected from data), "
                "4) Velocity (how fast data is generated), 5) Veracity (uncertainty and messy data)."
            )
        }
    },
    {
        "student_name": "Harish Kumar G A",
        "usn": "1NT17CS064",
        "pdf_filename": "Student's Grade Report.pdf",
        "teacher_total_marks": 12.0,
        "total_max_marks": 30.0,
        "attended_questions": ["1A", "1B", "2A"],
        "teacher_question_marks": {"1A": 4.0, "1B": 5.0, "2A": 3.0},
        "answers": {
            "1A": (
                "Classification of data into Structured, Semi-structured, and Unstructured data; unstructured data does not conform to any model and cannot be used easily by computer programs (e.g. images, audio, video, text documents)."
            ),
            "1B": (
                "Different forms of Analytics: 1) Descriptive, 2) Predictive, 3) Prescriptive, 4) Diagnostic. Descriptive analysis checks whether data is suitable, cleaned, and useful in long-term storage; Predictive analysis gets better business insights."
            ),
            "2A": (
                "Core components of Hadoop: (i) HDFS and (ii) MapReduce. Explained JobTracker (keeps track of tasks done by TaskTracker slave nodes, scheduling and monitoring) and TaskTracker (performs tasks in parallel), though confused HDFS daemons with MapReduce daemons (missed NameNode/DataNode)."
            )
        }
    },
    {
        "student_name": "Krishna",
        "usn": "1NT18CS413",
        "pdf_filename": "Big Data Dualytics 17C561.pdf",
        "teacher_total_marks": 11.0,
        "total_max_marks": 30.0,
        "attended_questions": ["1A", "1B", "2A", "3B"],
        "teacher_question_marks": {"1A": 4.0, "1B": 4.0, "2A": 3.0, "3B": 2.0},
        "answers": {
            "1A": (
                "Classification of Data: 1) Structured Data (organized and easily used by computer programs; e.g. SQL, spreadsheets), "
                "2) Semi-structured Data (data which conforms partially to organization but cannot be easily used by computer programs), "
                "3) Unstructured Data (does not conform to organized structure; confused XML under unstructured)."
            ),
            "1B": (
                "Big Data Analytics concepts and two schools of thought on analytics (basic, monetized, advanced; Analytics 1.0, 2.0, 3.0) with brief definitions."
            ),
            "2A": (
                "NameNode (master node to DataNodes, handles primary metadata and distributes data across DataNodes), DataNode (slave node that receives and processes data from NameNode and stores files), "
                "and MapReduce programming diagram with JobTracker (and incorrectly wrote MapTracker instead of TaskTracker)."
            ),
            "3B": (
                "Brief incomplete notes on Scala mutable and immutable collections."
            )
        }
    },
    {
        "student_name": "Nikhil R",
        "usn": "1NT18CS420",
        "pdf_filename": "Student Mark Certificate.pdf",
        "teacher_total_marks": 11.0,
        "total_max_marks": 30.0,
        "attended_questions": ["1A", "1B", "2A", "3C"],
        "teacher_question_marks": {"1A": 4.0, "1B": 4.0, "2A": 3.0, "3C": 3.0},
        "answers": {
            "1A": (
                "Growth of data chart (structured, semi-structured, multimedia/unstructured). Structured data is organized and easy to use by a computer program, relations between entities in class of objects; sources: database, spreadsheet, OLTP system."
            ),
            "1B": (
                "Brief explanation of Big Data Analytics and analytics types (Descriptive, Diagnostic, Predictive, Prescriptive)."
            ),
            "2A": (
                "Core components of Hadoop are 1) MapReduce programming (faster process, splits data across system, runs in parallel) and 2) Distributed File System (Hadoop stores data natively redundant). "
                "Diagram of Secondary NameNode, NameNode, and DataNodes (DataNodes store actual data sent by NameNode). Missed MapReduce daemons."
            ),
            "3C": (
                "Big Data challenges and 5 Vs (Volume, Velocity, Variety, Veracity, Value) covering storage, scalability, and processing."
            )
        }
    },
    {
        "student_name": "Mamata H C",
        "usn": "1NT18CS416",
        "pdf_filename": "Big Data Analytics Assignment.pdf",
        "teacher_total_marks": 8.0,
        "total_max_marks": 30.0,
        "attended_questions": ["1A", "1B", "2A", "2B", "3A", "3B"],
        "teacher_question_marks": {"1A": 5.0, "1B": 0.0, "2A": 0.0, "2B": 0.0, "3A": 0.0, "3B": 3.0},
        "answers": {
            "1A": (
                "Growth of data exponential acceleration diagram (1970s-1980s, 1980s-1990s, 1990s-2010, 2010-present: Variety, Velocity, Reliability, Big Data). "
                "Kinds of data categorized into Structured, Semi-structured, and Unstructured data with brief database/text examples."
            ),
            "1B": (
                "Incorrect/off-topic brief note failing to explain Big Data Analytics or the four types of analytics."
            ),
            "2A": (
                "Very incomplete/incorrect notes on Hadoop blocks and rack awareness without explaining NameNode, DataNode, MapReduce, or ecosystem tools."
            ),
            "2B": (
                "Incomplete fragment: val A = List(23, 4, -34, 78, 90, 23); val B = List(...) with no valid sorting logic."
            ),
            "3A": (
                "Incorrect/irrelevant note on MapReduce without YARN ResourceManager, NodeManager, ApplicationMaster, or workflow."
            ),
            "3B": (
                "Mutable means data can be changed/modified and immutable means data cannot be changed, with brief Map example."
            )
        }
    },
    {
        "student_name": "Mohammed Arif",
        "usn": "1NT18CS418",
        "pdf_filename": "Blue Book Assignment.pdf",
        "teacher_total_marks": 3.0,
        "total_max_marks": 30.0,
        "attended_questions": ["1A", "1B", "2A", "2B", "3B"],
        "teacher_question_marks": {"1A": 0.0, "1B": 0.0, "2A": 3.0, "2B": 0.0, "3B": 0.0},
        "answers": {
            "1A": "",
            "1B": "",
            "2A": (
                "Hadoop Ecosystem diagram (Flume, Oozie, Mahout, Hive, Pig, Sqoop, HBase) and Core components (MapReduce programming and Hadoop Distributed File System HDFS). "
                "MapReduce programming divides into small programs and executes; HDFS distributes and divides files/data across nodes."
            ),
            "2B": (
                "Wrong answer for Scala sorting: wrote about 5 Vs (volume, variety, value, velocity) instead of Scala List sorting program."
            ),
            "3B": ""
        }
    },
    {
        "student_name": "J. Lohith",
        "usn": "1NT18CS411",
        "pdf_filename": "Student's Information Sheet.pdf",
        "teacher_total_marks": 3.0,
        "total_max_marks": 30.0,
        "attended_questions": ["1A", "1B", "3A", "3B", "3C"],
        "teacher_question_marks": {"1A": 0.0, "1B": 0.0, "3A": 0.0, "3B": 0.0, "3C": 3.0},
        "answers": {
            "1A": (
                "Off-topic answer: wrote about latency performance, functional addressing, signal data fetching, and address orientation instead of structured, semi-structured, and unstructured data."
            ),
            "1B": (
                "Off-topic/irrelevant content without mentioning Descriptive, Diagnostic, Predictive, or Prescriptive analytics."
            ),
            "3A": (
                "Off-topic handshaking/virtual private network notes unrelated to YARN architecture or MapReduce."
            ),
            "3B": (
                "Incorrect comparison: claimed mutable is structured data with high data scattering and immutable is unstructured data with low data scattering; invalid Map syntax."
            ),
            "3C": (
                "Listed Big Data challenges including storage, scalability, data transfer, and 5 Vs."
            )
        }
    }
]


def build_dataset():
    ocr_cache_path = r"C:\Users\Lubhansh\.gemini\antigravity\brain\7c58b131-c5a9-4e30-8feb-1af6f701384a\scratch\new_folder_ocr.json"
    ocr_cache = {}
    if os.path.exists(ocr_cache_path):
        try:
            with open(ocr_cache_path, 'r', encoding='utf-8') as f:
                ocr_cache = json.load(f)
        except Exception:
            ocr_cache = {}

    payload = {
        "exam_info": {
            "subject": "Big Data Analytics (17CS61)",
            "exam_title": "MSE-1 Blue Book Examination",
            "institution": "Nitte Meenakshi Institute of Technology",
            "department": "Computer Science & Engineering (6th Sem Sec B)",
            "faculty": "Ms. Archana Naik",
            "total_exam_marks": 30.0,
            "answer_key_files": ["Answerkey.pdf", "answerkey...pdf"]
        },
        "questions": QUESTIONS_SCHEMA,
        "students": []
    }

    for st in STUDENTS_GROUND_TRUTH:
        fn = st["pdf_filename"]
        ocr_info = ocr_cache.get(fn, {})
        entry = dict(st)
        entry["ocr_confidence"] = ocr_info.get("confidence", 0.0)
        entry["ocr_word_count"] = ocr_info.get("word_count", 0)
        entry["ocr_full_text"] = ocr_info.get("text", "")
        payload["students"].append(entry)

    with open(OUT_PATH, 'w', encoding='utf-8') as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)
    print(f"Saved New folder dataset ({len(payload['students'])} students, {len(QUESTIONS_SCHEMA)} questions) -> {OUT_PATH}")
    return payload


if __name__ == '__main__':
    build_dataset()
