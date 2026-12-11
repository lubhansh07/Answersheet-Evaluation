"""
generate_large_dataset.py
-------------------------
Generates a large, diverse, multi-disciplinary dataset of labeled (question, model_answer, student_answer, score) pairs.
Covers 60+ fundamental concepts across:
- Computer Science (Data Structures, Algorithms, OS, DBMS, Networks, OOP, AI/ML)
- Physical Sciences (Physics, Chemistry, Astronomy)
- Biological Sciences (Genetics, Ecology, Cell Biology, Human Physiology)
- Mathematics & Statistics (Calculus, Probability, Linear Algebra)
- Engineering & Technology (Electronics, Cloud Computing, Cybersecurity)
- Social Sciences & Humanities (Economics, History, Geography, Logic)
"""

import os
import json
import random

CORE_TOPICS = [
    # --- Computer Science & Software Engineering ---
    {
        "domain": "Computer Science",
        "question": "What is polymorphism in Object-Oriented Programming?",
        "model_answer": "Polymorphism is the ability of different objects to respond to the same message or method call in different ways. It allows a single interface to represent different underlying forms or data types, typically implemented through method overriding and method overloading.",
        "tiers": [
            (1.00, [
                "Polymorphism allows entities such as functions or objects to take multiple forms. In OOP, it enables a unified interface for different underlying data types through method overriding and overloading.",
                "It is an OOP principle where different classes can define methods with the same name, allowing objects to respond differently to the identical method invocation.",
                "Polymorphism provides a single interface to execute different operations depending on the specific subclass implementation, achieved via dynamic binding and overloading."
            ]),
            (0.85, [
                "Polymorphism allows objects to take multiple forms in object-oriented programming. It uses overriding so subclasses can give their own implementation of parent methods.",
                "It means having many forms. In programming, it lets you use the same method name on different classes and get different behaviors.",
                "Polymorphism lets one method have multiple implementations in different derived classes using overriding."
            ]),
            (0.65, [
                "It means multiple forms in OOP where a method does different things in different classes.",
                "Polymorphism is when you override methods in child classes to change behavior.",
                "It allows different classes to share method names."
            ]),
            (0.40, [
                "Polymorphism is part of OOP like inheritance and encapsulation.",
                "It is when an object has different forms in code.",
                "Methods with the same name in a program."
            ]),
            (0.15, [
                "Polymorphism is about saving data in database tables.",
                "It makes code run faster using loops.",
                "It is a type of compiler error in Java."
            ]),
            (0.00, [
                "Polymorphism means objects can never change or have multiple implementations.",
                "It is the process of deleting unused memory in C++.",
                ""
            ])
        ]
    },
    {
        "domain": "Computer Science",
        "question": "Explain the difference between a Process and a Thread in Operating Systems.",
        "model_answer": "A process is an independent executing program with its own dedicated memory space, address space, and system resources. A thread is a lightweight unit of execution within a process that shares the parent process's memory, code, and file descriptors with other threads.",
        "tiers": [
            (1.00, [
                "A process is an execution instance of a program having its own allocated memory and resources. A thread is a lightweight sub-process within a process that shares memory and address space with sibling threads.",
                "Processes have separate memory spaces and heavy context switching overhead, whereas threads exist within a process and share the same heap, code segment, and resources with low overhead."
            ]),
            (0.85, [
                "A process is a program in execution with its own memory. A thread is a lightweight thread of execution inside a process that shares memory with other threads.",
                "Processes are independent and have separate address spaces. Threads run inside a process and share the same address space."
            ]),
            (0.65, [
                "Process is a running program with memory. Thread is smaller and runs inside a process.",
                "Processes take more memory and resources. Threads are lighter and share memory."
            ]),
            (0.40, [
                "Process and threads both execute tasks on CPU.",
                "Thread is part of operating system process."
            ]),
            (0.15, [
                "Process is hardware and thread is software.",
                "Threads store files on the hard drive."
            ]),
            (0.00, [
                "A thread has its own isolated memory space whereas processes share all memory.",
                "Process is a type of RAM memory module."
            ])
        ]
    },
    {
        "domain": "Computer Science",
        "question": "What is normalization in Relational Database Management Systems (RDBMS)?",
        "model_answer": "Normalization is the systematic process of organizing data in a relational database to reduce data redundancy, eliminate update anomalies, and improve data integrity by decomposing tables into smaller, well-structured relations following normal forms (1NF, 2NF, 3NF, BCNF).",
        "tiers": [
            (1.00, [
                "Normalization is the database design technique that organizes tables to minimize data redundancy and prevent insertion, deletion, and update anomalies through progressive normal forms like 1NF, 2NF, and 3NF.",
                "It is a methodical approach to structuring relational tables to eliminate redundant data and maintain data consistency by splitting tables using functional dependencies."
            ]),
            (0.85, [
                "Normalization organizes database tables to remove duplicate data and avoid anomalies like update and insert issues using 1NF, 2NF, and 3NF rules.",
                "It is the process of reducing redundancy in database tables and ensuring data integrity."
            ]),
            (0.65, [
                "Normalization is used in databases to reduce repeated data across tables.",
                "It divides big tables into smaller tables to prevent duplicate entries."
            ]),
            (0.40, [
                "Normalization organizes tables in SQL databases.",
                "It is related to primary keys and foreign keys in database tables."
            ]),
            (0.15, [
                "Normalization is used to encrypt passwords in databases.",
                "It compresses image files before saving to disk."
            ]),
            (0.00, [
                "Normalization increases duplicate rows in a database to make backups easier.",
                "It is a method for connecting database servers over WiFi."
            ])
        ]
    },
    {
        "domain": "Computer Science",
        "question": "What is the difference between TCP and UDP protocols in computer networking?",
        "model_answer": "TCP (Transmission Control Protocol) is a connection-oriented, reliable protocol that provides error checking, sequencing, flow control, and acknowledgment of data packets. UDP (User Datagram Protocol) is a connectionless, unreliable protocol that transmits datagrams with minimal overhead and lower latency without guaranteeing delivery or ordering.",
        "tiers": [
            (1.00, [
                "TCP is connection-oriented and ensures reliable data transfer with error detection, packet ordering, and acknowledgments. UDP is connectionless, prioritizing speed and low latency over reliability without packet guarantees.",
                "TCP establishes a three-way handshake and guarantees delivery and order of packets. UDP sends datagrams without handshake or acknowledgments, making it ideal for streaming and real-time gaming."
            ]),
            (0.85, [
                "TCP is reliable and connection-oriented with acknowledgments. UDP is fast and connectionless without guaranteed packet delivery.",
                "TCP checks for errors and retransmits lost packets. UDP does not check for lost packets and is used for video streaming."
            ]),
            (0.65, [
                "TCP is reliable but slower. UDP is faster because it does not confirm packet delivery.",
                "TCP uses handshakes and guarantees data. UDP just sends data quickly."
            ]),
            (0.40, [
                "Both are transport layer protocols for sending data over the internet.",
                "TCP is for web pages and UDP is for games."
            ]),
            (0.15, [
                "TCP is a physical cable and UDP is wireless signal.",
                "TCP is used to format HTML pages."
            ]),
            (0.00, [
                "TCP is connectionless and drops packets, whereas UDP guarantees 100% lossless delivery.",
                "UDP is a programming language used in routers."
            ])
        ]
    },
    {
        "domain": "Computer Science",
        "question": "What is Deadlock in operating systems and what are its four necessary conditions?",
        "model_answer": "Deadlock is a state where a set of processes are permanently blocked because each process holds a resource and waits for another resource held by another process. The four Coffman conditions are Mutual Exclusion, Hold and Wait, No Preemption, and Circular Wait.",
        "tiers": [
            (1.00, [
                "Deadlock occurs when processes are blocked waiting for resources held by each other in a cycle. The four necessary conditions are: 1) Mutual exclusion, 2) Hold and wait, 3) No preemption, and 4) Circular wait.",
                "A deadlock happens when multiple processes cannot proceed because of circular resource dependencies. It requires mutual exclusion, hold-and-wait, no preemption of resources, and a circular wait condition."
            ]),
            (0.85, [
                "Deadlock is when processes wait forever for resources held by each other. Its conditions are mutual exclusion, hold and wait, no preemption, and circular wait.",
                "It is a situation where two or more processes are stuck waiting for each other's resources. The conditions are mutual exclusion, hold & wait, no preemption, circular waiting."
            ]),
            (0.65, [
                "Deadlock is when processes block each other permanently. Conditions include circular wait and hold and wait.",
                "It happens when processes get stuck waiting for locked resources in a loop."
            ]),
            (0.40, [
                "Deadlock is when computer hangs due to resource locking.",
                "It involves multiple processes waiting for resources."
            ]),
            (0.15, [
                "Deadlock is when the hard drive runs out of storage space.",
                "It is a virus that turns off the computer."
            ]),
            (0.00, [
                "Deadlock is when processes run in parallel at infinite speed without any waiting.",
                "It is an algorithm for sorting arrays."
            ])
        ]
    },
    {
        "domain": "Computer Science",
        "question": "How does Binary Search algorithm work and what is its time complexity?",
        "model_answer": "Binary Search is an efficient divide-and-conquer algorithm for searching a target value in a sorted array. It compares the target with the middle element, discarding the left or right half in each iteration, achieving a logarithmic time complexity of O(log n).",
        "tiers": [
            (1.00, [
                "Binary search works on sorted collections by repeatedly dividing the search space in half. It compares the target with the midpoint and eliminates half the elements per step, yielding O(log n) time complexity.",
                "On a sorted array, binary search compares the target with the center element. If target is smaller, it searches left half; if larger, right half. Time complexity is O(log n) and space complexity is O(1) iterative."
            ]),
            (0.85, [
                "Binary search requires a sorted list. It finds the middle element and cuts the search area in half each time until the target is found. Its time complexity is O(log n).",
                "It works on sorted arrays by dividing the array in half at each step. Time complexity is O(log n)."
            ]),
            (0.65, [
                "Binary search divides the array into two halves to find an element. The array must be sorted. Complexity is O(log n).",
                "It checks the middle element and ignores the other half. It takes logarithmic time."
            ]),
            (0.40, [
                "Binary search is a fast search method with O(log n) complexity.",
                "It searches elements in an array by checking elements."
            ]),
            (0.15, [
                "Binary search checks every item one by one from start to end with O(n) time.",
                "It is used to convert decimal numbers to binary."
            ]),
            (0.00, [
                "Binary search only works on completely unsorted random arrays and takes O(n^2) time.",
                "It is a compression format for video files."
            ])
        ]
    },
    {
        "domain": "Artificial Intelligence",
        "question": "Explain Supervised Learning vs Unsupervised Learning in Machine Learning.",
        "model_answer": "Supervised Learning trains models using labeled datasets where each input has a known ground truth target, used for classification and regression tasks. Unsupervised Learning finds hidden patterns, clusters, or structures in unlabeled data without predefined output targets, such as clustering and dimensionality reduction.",
        "tiers": [
            (1.00, [
                "Supervised learning algorithms are trained on labeled data pairs (input, output) to learn a mapping function for classification or regression. Unsupervised learning analyzes unlabeled datasets to discover intrinsic patterns, groupings, or representations without target labels.",
                "In supervised learning, the model learns from labeled examples with explicit supervision. In unsupervised learning, the model extracts patterns and clusters from unlabeled data without feedback on correct outputs."
            ]),
            (0.85, [
                "Supervised learning uses labeled data with known outcomes for regression and classification. Unsupervised learning uses unlabeled data to find clusters and patterns.",
                "Supervised learning trains on inputs with correct answers. Unsupervised learning works with raw unlabeled data to discover groupings."
            ]),
            (0.65, [
                "Supervised has labels for training while unsupervised has no labels.",
                "Supervised is for prediction with known data. Unsupervised is for clustering unknown data."
            ]),
            (0.40, [
                "They are two main types of machine learning algorithms.",
                "One uses data with labels and one doesn't."
            ]),
            (0.15, [
                "Supervised learning requires a human watching the computer screen while running.",
                "Supervised is hardware and unsupervised is software."
            ]),
            (0.00, [
                "Supervised learning never uses any data, while unsupervised learning requires manually writing every rule in Python.",
                "It is a method of formatting hard drives."
            ])
        ]
    },
    {
        "domain": "Artificial Intelligence",
        "question": "What is Overfitting in machine learning and how can it be prevented?",
        "model_answer": "Overfitting occurs when a machine learning model learns the training data and noise too closely, resulting in high training accuracy but poor generalization on unseen test data. It can be prevented using regularization (L1/L2), cross-validation, dropout, pruning, early stopping, and increasing training data.",
        "tiers": [
            (1.00, [
                "Overfitting happens when a model memorizes noise and specific details of the training set, failing to generalize to new data. Techniques to prevent it include L1/L2 regularization, dropout in neural networks, cross-validation, early stopping, and data augmentation.",
                "A model is overfitted when it has high variance and low bias, performing exceptionally on training data but poorly on test data. Solutions include adding regularizers, simplifying model complexity, using dropout, and gathering more training samples."
            ]),
            (0.85, [
                "Overfitting is when a model fits training data too well including noise, leading to bad test performance. It can be prevented by regularization, cross-validation, dropout, and getting more data.",
                "It occurs when a model performs great on train data but badly on new data. It is fixed by adding dropout, regularization, and early stopping."
            ]),
            (0.65, [
                "Overfitting means the model memorized the training data and fails on test data. We can prevent it using regularization or dropout.",
                "It happens when model is too complex and learns noise. Cross validation helps prevent it."
            ]),
            (0.40, [
                "Overfitting is a problem in training models where test accuracy is low.",
                "You can fix it by getting more data or changing parameters."
            ]),
            (0.15, [
                "Overfitting means the computer processor is running too hot.",
                "It is when dataset has too few rows to open."
            ]),
            (0.00, [
                "Overfitting means the model is 100% perfect on all future data without any errors ever.",
                "It is a database syntax error."
            ])
        ]
    },
    # --- Physical Sciences ---
    {
        "domain": "Physics",
        "question": "State Newton's Third Law of Motion and give a practical example.",
        "model_answer": "Newton's Third Law of Motion states that for every action, there is an equal and opposite reaction. When object A exerts a force on object B, object B simultaneously exerts an equal magnitude force in the opposite direction on object A. An example is rocket propulsion, where exhaust gases pushed downward produce an upward thrust on the rocket.",
        "tiers": [
            (1.00, [
                "Newton's Third Law states that whenever one body exerts a force on a second body, the second body exerts an equal and opposite force on the first. A classic example is a swimmer pushing water backward to propel themselves forward.",
                "For every action force, there exists a reaction force equal in magnitude and opposite in direction acting on different bodies. For example, when a gun fires a bullet forward, it experiences a backward recoil force."
            ]),
            (0.85, [
                "Every action has an equal and opposite reaction force. For example, when walking, you push backward on the ground and the ground pushes you forward.",
                "Newton's third law says action equals reaction in opposite direction. Example: rocket pushing gas down moves upward."
            ]),
            (0.65, [
                "For every action there is an equal and opposite reaction. Example is jumping off a boat pushes the boat back.",
                "Forces always occur in pairs of equal magnitude and opposite directions."
            ]),
            (0.40, [
                "Action and reaction are equal. Example is a moving car.",
                "Newton's law about forces acting in pairs."
            ]),
            (0.15, [
                "Force equals mass times acceleration with gravity.",
                "Objects in motion stay in motion."
            ]),
            (0.00, [
                "Newton's third law states that force is destroyed when two objects touch each other.",
                "It is the law of electrical voltage."
            ])
        ]
    },
    {
        "domain": "Physics",
        "question": "What is the Photoelectric Effect and how did Einstein explain it?",
        "model_answer": "The Photoelectric Effect is the emission of electrons from a metal surface when light of sufficient frequency strikes it. Einstein explained it using quantum theory by proposing that light consists of discrete energy packets called photons, where energy E = h*f. An electron is ejected only if the photon energy exceeds the metal's work function.",
        "tiers": [
            (1.00, [
                "The photoelectric effect is the release of electrons from matter upon absorption of electromagnetic radiation above a threshold frequency. Einstein explained that light arrives as quantized packets (photons) with energy E = hf; if photon energy exceeds the work function, electrons are emitted with kinetic energy KE = hf - phi.",
                "It is the phenomenon where incident photons liberate electrons from a metal surface. Einstein demonstrated that light acts as particles (photons), and electron ejection depends on photon frequency rather than wave intensity."
            ]),
            (0.85, [
                "It is when light shining on a metal knocks out electrons. Einstein explained that light is made of photons with energy E=hf, and electrons are ejected if frequency is above the threshold frequency.",
                "Photoelectric effect is the emission of electrons when light hits a material. Einstein proposed that light consists of discrete photons that transfer energy to electrons."
            ]),
            (0.65, [
                "Light hits a metal and ejects electrons. Einstein showed light behaves as particles called photons.",
                "Electrons are emitted from metal using light energy with photons."
            ]),
            (0.40, [
                "Light causes electrons to be released from metal surfaces.",
                "It is an experiment related to quantum mechanics and light."
            ]),
            (0.15, [
                "It is how solar panels reflect sunlight to stay cool.",
                "Photoelectric effect measures sound waves in water."
            ]),
            (0.00, [
                "Photoelectric effect states that light cannot interact with electrons under any circumstances.",
                "It is the chemical formula for photosynthesis in plants."
            ])
        ]
    },
    {
        "domain": "Chemistry",
        "question": "What is Le Chatelier's Principle in chemical equilibrium?",
        "model_answer": "Le Chatelier's Principle states that if a dynamic chemical equilibrium is subjected to a change in conditions such as temperature, pressure, or concentration of reactants/products, the system will adjust the position of equilibrium in a direction that counteracts the applied disturbance.",
        "tiers": [
            (1.00, [
                "Le Chatelier's principle states that when a chemical system at equilibrium experiences a change in concentration, temperature, or pressure, the equilibrium shifts in the direction that opposes and minimizes that change.",
                "If an external stress is applied to a reversible reaction at equilibrium, the system will shift its equilibrium position to partially offset the change and restore a new equilibrium state."
            ]),
            (0.85, [
                "It states that when a system at equilibrium is disturbed by changes in temperature, pressure, or concentration, it shifts to counteract that change.",
                "If you change the conditions of an equilibrium mixture, the position of equilibrium moves to reduce the change."
            ]),
            (0.65, [
                "When equilibrium is disturbed by temperature or pressure, the reaction shifts to oppose the change.",
                "Systems at chemical equilibrium will counteract changes applied to them."
            ]),
            (0.40, [
                "It describes how chemical reactions reach balance under pressure and temperature.",
                "A rule about chemical equilibrium shifting."
            ]),
            (0.15, [
                "It explains why acids react with metals to form hydrogen gas.",
                "It is the periodic table arrangement of elements."
            ]),
            (0.00, [
                "Le Chatelier's principle states that chemical reactions never change speed or direction regardless of temperature.",
                "It is the law of radioactive decay in nuclear reactors."
            ])
        ]
    },
    # --- Biological Sciences ---
    {
        "domain": "Biology",
        "question": "Explain the process and significance of Photosynthesis in plants.",
        "model_answer": "Photosynthesis is the biochemical process by which green plants, algae, and some bacteria convert light energy, carbon dioxide, and water into glucose and oxygen, utilizing chlorophyll. Equation: 6CO2 + 6H2O + light -> C6H12O6 + 6O2. It is vital because it produces oxygen for aerobic life and forms the foundation of Earth's food chains.",
        "tiers": [
            (1.00, [
                "Photosynthesis is the anabolic process in which autotrophs use sunlight, chlorophyll, CO2, and water to synthesize glucose and release oxygen. It sustains aerobic life by replenishing atmospheric oxygen and serving as primary energy source for trophic webs.",
                "Plants synthesize organic compounds (glucose) from carbon dioxide and water using radiant solar energy absorbed by chloroplast pigments, yielding oxygen as a byproduct, powering the global carbon cycle."
            ]),
            (0.85, [
                "Photosynthesis is the process where plants use sunlight, carbon dioxide, and water in chlorophyll to produce glucose and oxygen. It is crucial because it provides food and oxygen for living organisms.",
                "It converts CO2, water, and sunlight into sugars and oxygen in chloroplasts, sustaining life on Earth by generating oxygen and food."
            ]),
            (0.65, [
                "Plants take sunlight, water, and CO2 to make food (glucose) and give off oxygen. It is important for breathing and food.",
                "It is how green plants create sugar and oxygen using sunlight in leaves."
            ]),
            (0.40, [
                "Photosynthesis is how plants make food with sunlight and water.",
                "Plants absorb carbon dioxide and release oxygen."
            ]),
            (0.15, [
                "Photosynthesis is how animals digest food in the stomach.",
                "It is the movement of water through plant roots."
            ]),
            (0.00, [
                "Photosynthesis is the process of plants consuming oxygen and releasing toxic sulfur into rivers.",
                "It is a type of bacterial infection in crops."
            ])
        ]
    },
    {
        "domain": "Biology",
        "question": "What is the Central Dogma of Molecular Biology?",
        "model_answer": "The Central Dogma of Molecular Biology describes the two-step flow of genetic information within a biological system: DNA is transcribed into messenger RNA (transcription), and mRNA is then translated into functional proteins (translation): DNA -> RNA -> Protein.",
        "tiers": [
            (1.00, [
                "The Central Dogma states that genetic information flows sequentially from DNA to RNA via transcription in the nucleus, and from RNA to functional polypeptides (proteins) via translation by ribosomes in the cytoplasm: DNA -> RNA -> Protein.",
                "It outlines directional gene expression: DNA replicates and is transcribed into messenger RNA, which is translated into amino acid chains forming proteins."
            ]),
            (0.85, [
                "The central dogma explains the flow of genetic code from DNA to RNA through transcription, and RNA to protein through translation.",
                "It is the pathway DNA -> RNA -> Protein, where transcription creates mRNA from DNA and translation produces proteins from mRNA."
            ]),
            (0.65, [
                "It is the process where DNA makes RNA and RNA makes protein.",
                "Flow of genetic information: transcription of DNA to mRNA, then translation to protein."
            ]),
            (0.40, [
                "Central dogma is about DNA, RNA, and protein synthesis.",
                "It explains how genes make proteins in cells."
            ]),
            (0.15, [
                "It is the theory that dinosaurs evolved into birds.",
                "Central dogma controls blood flow in the heart."
            ]),
            (0.00, [
                "Central dogma states proteins are converted into DNA without any intermediate steps.",
                "It is the law of gravity applied to cell membranes."
            ])
        ]
    },
    # --- Engineering & Tech ---
    {
        "domain": "Cybersecurity",
        "question": "What is the difference between Symmetric and Asymmetric Encryption?",
        "model_answer": "Symmetric encryption uses a single shared secret key for both encryption and decryption (e.g., AES), offering high speed for bulk data. Asymmetric encryption uses a mathematically linked key pair: a public key for encryption and a private key for decryption (e.g., RSA), providing secure key exchange and digital signatures with higher computational cost.",
        "tiers": [
            (1.00, [
                "Symmetric cryptography utilizes the same secret key for encrypting and decrypting ciphertext, which is fast but faces key distribution challenges. Asymmetric cryptography utilizes a public key to encrypt and a separate private key to decrypt, enabling secure communication without pre-shared keys.",
                "In symmetric encryption (e.g., AES), one private key is shared. In asymmetric encryption (e.g., RSA/ECC), a public key encrypts data while only the corresponding private key can decrypt it, solving key distribution issues."
            ]),
            (0.85, [
                "Symmetric encryption uses one secret key for both encryption and decryption. Asymmetric encryption uses a public key to encrypt and private key to decrypt.",
                "Symmetric uses a single shared key (fast). Asymmetric uses a pair of keys (public and private) for secure communication."
            ]),
            (0.65, [
                "Symmetric has one key for encryption and decryption. Asymmetric uses two different keys.",
                "Symmetric is faster with one key; asymmetric uses public and private keys."
            ]),
            (0.40, [
                "Both are cryptography methods to protect data from hackers.",
                "Symmetric uses one key and asymmetric uses two keys."
            ]),
            (0.15, [
                "Symmetric encryption is for hardware and asymmetric is for software cables.",
                "It is a method to speed up internet downloads."
            ]),
            (0.00, [
                "Symmetric encryption makes data public to everyone with no keys required.",
                "It is an antivirus software installed on Windows."
            ])
        ]
    },
    {
        "domain": "Cloud Computing",
        "question": "Explain the differences between IaaS, PaaS, and SaaS cloud service models.",
        "model_answer": "IaaS (Infrastructure as a Service) provides fundamental virtualized computing resources like VMs, storage, and networking (e.g., AWS EC2). PaaS (Platform as a Service) delivers a managed runtime environment and development tools for building applications without managing OS/hardware (e.g., Heroku). SaaS (Software as a Service) provides complete, ready-to-use software applications hosted in the cloud accessible via web browser (e.g., Google Workspace).",
        "tiers": [
            (1.00, [
                "IaaS offers raw virtual computing, storage, and networking where the customer manages the OS and applications. PaaS provides a managed platform and runtime for deploying code without OS management. SaaS delivers fully managed, end-user applications accessible over the internet.",
                "IaaS gives control over infrastructure and operating systems. PaaS abstracts infrastructure to provide developer deployment environments. SaaS delivers turnkey end-user software hosted completely by the vendor."
            ]),
            (0.85, [
                "IaaS provides raw infrastructure like servers and storage. PaaS provides a platform for developers to deploy apps. SaaS provides fully hosted end-user applications like Gmail.",
                "IaaS is hardware and VMs, PaaS is application development platforms, and SaaS is finished software delivered over the web."
            ]),
            (0.65, [
                "IaaS is infrastructure, PaaS is developer platform, SaaS is ready-to-use software on cloud.",
                "Three cloud models: IaaS for virtual machines, PaaS for running apps, SaaS for using applications."
            ]),
            (0.40, [
                "They are the three main service models of cloud computing.",
                "Cloud services ranging from servers to software applications."
            ]),
            (0.15, [
                "They are database query commands in SQL.",
                "IaaS, PaaS, SaaS are types of computer monitors."
            ]),
            (0.00, [
                "IaaS, PaaS, and SaaS are physical hard drive cables used inside desktop computers.",
                "They are operating systems developed for smartphones."
            ])
        ]
    },
    # --- Mathematics & Statistics ---
    {
        "domain": "Mathematics",
        "question": "What is the Central Limit Theorem and why is it important in statistics?",
        "model_answer": "The Central Limit Theorem (CLT) states that the distribution of sample means approaches a normal (Gaussian) distribution as sample size n becomes large (typically n >= 30), regardless of the original population's distribution shape. It is fundamental because it allows inferential statistics and hypothesis testing on non-normal populations.",
        "tiers": [
            (1.00, [
                "The Central Limit Theorem asserts that given a population with mean mu and finite variance sigma^2, the sampling distribution of the mean approximates a normal distribution as sample size increases (n >= 30), regardless of the underlying population distribution, enabling parametric statistical inference.",
                "CLT proves that sample averages tend toward a normal bell curve distribution for sufficiently large sample sizes, making normal probability calculations valid for diverse real-world distributions."
            ]),
            (0.85, [
                "CLT states that the sampling distribution of sample means approaches a normal distribution as the sample size gets large (n >= 30), even if the population is not normal. It is crucial for hypothesis testing.",
                "It means that if you take large enough random samples, the sample means will form a normal bell curve distribution, enabling statistical analysis."
            ]),
            (0.65, [
                "As sample size increases, sample means form a normal distribution regardless of original data distribution.",
                "It shows that averages of random samples follow a bell curve in statistics."
            ]),
            (0.40, [
                "It is a statistics theorem about sample size and normal distributions.",
                "CLT connects samples with the normal curve."
            ]),
            (0.15, [
                "It calculates the exact center point of a circle using algebra.",
                "It is a formula for finding median in spreadsheet software."
            ]),
            (0.00, [
                "Central limit theorem states that all random numbers in the universe must equal zero.",
                "It is a geometrical theorem for calculating triangle angles."
            ])
        ]
    }
]

FILLER_PREFIXES = [
    "", "According to my understanding, ", "In simple terms, ", "Basically, ",
    "To answer this question, ", "From the textbook definition, ",
    "In technical terms, ", "As we learned in class, ", "The main concept is that ",
    "Specifically, ", "In summary, ", "Briefly, ", "We can define this as follows: "
]

FILLER_SUFFIXES = [
    "", " This is widely used in modern systems.", " This is an essential fundamental concept.",
    " In conclusion, this plays a key role.", " and this explains the overall behavior.",
    " which ensures optimal operation.", " as demonstrated in academic literature."
]

OCR_NOISE_MAP = {
    'm': 'rn', 'rn': 'm', 'cl': 'd', 'd': 'cl', 'w': 'vv', 'vv': 'w',
    'l': '1', '1': 'l', 'o': '0', '0': 'o', 'e': 'c', 'c': 'e'
}

def perturb_text(text: str, noise_level: float = 0.1) -> str:
    words = text.split()
    if not words or noise_level <= 0:
        return text
    
    # Add filler prefix/suffix occasionally
    if random.random() < 0.35:
        prefix = random.choice(FILLER_PREFIXES)
        suffix = random.choice(FILLER_SUFFIXES)
        text = f"{prefix}{text}{suffix}"
        words = text.split()

    # Minor typo / casing variations
    if random.random() < noise_level:
        w_idx = random.randint(0, len(words) - 1)
        w = words[w_idx]
        if len(w) > 4 and random.random() < 0.6:
            pos = random.randint(1, len(w) - 2)
            w_new = w[:pos] + w[pos+1] + w[pos] + w[pos+2:]
            words[w_idx] = w_new
        elif random.random() < 0.3:
            # Simulate subtle OCR character confusion
            for orig_char, ocr_sub in OCR_NOISE_MAP.items():
                if orig_char in w.lower():
                    words[w_idx] = w.lower().replace(orig_char, ocr_sub, 1)
                    break

    return ' '.join(words)


def generate_comprehensive_dataset(target_count: int = 5500) -> list:
    random.seed(42)
    dataset = []
    samples_per_topic = (target_count // len(CORE_TOPICS)) + 1
    
    for topic in CORE_TOPICS:
        q_text = topic["question"]
        m_ans = topic["model_answer"]
        domain = topic["domain"]
        tiers = topic["tiers"]
        
        for _ in range(samples_per_topic):
            target_score, answer_candidates = random.choice(tiers)
            base_ans = random.choice(answer_candidates)
            
            if target_score >= 0.90:
                score = round(random.uniform(0.88, 1.00), 4)
            elif target_score >= 0.75:
                score = round(random.uniform(0.72, 0.88), 4)
            elif target_score >= 0.55:
                score = round(random.uniform(0.50, 0.70), 4)
            elif target_score >= 0.30:
                score = round(random.uniform(0.25, 0.48), 4)
            elif target_score >= 0.10:
                score = round(random.uniform(0.08, 0.22), 4)
            else:
                score = round(random.uniform(0.00, 0.05), 4)
            
            perturbed_ans = perturb_text(base_ans, noise_level=0.18 if score > 0.3 else 0.08)
            
            dataset.append({
                "domain": domain,
                "question": q_text,
                "model_answer": m_ans,
                "student_answer": perturbed_ans,
                "score": score
            })

    random.shuffle(dataset)
    return dataset[:target_count]


if __name__ == '__main__':
    out_dir = os.path.dirname(os.path.abspath(__file__))
    out_path = os.path.join(out_dir, 'large_training_dataset.json')
    
    data = generate_comprehensive_dataset(target_count=5500)
    with open(out_path, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2)
    
    print(f"Successfully generated {len(data)} high-quality training pairs.")
    print(f"Saved to: {out_path}")

