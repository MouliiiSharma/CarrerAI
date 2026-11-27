# skillgap/src/roadmap_engine.py
"""
Career Roadmap Generator — CareerAI (Enhanced v2)
--------------------------------------------------
Generates a step-by-step skill prerequisite learning path for all 22 target roles,
paired with:
  1. Targeted Free Certifications (AWS Skill Builder, Microsoft Learn, Google Cloud Skills Boost)
  2. Curated YouTube Courses & Playlists (freeCodeCamp, Andrej Karpathy, Krish Naik, etc.)

Corresponds to Report Section 3.2 (Module 5), FR-06, and Listing 3.1.
"""

from __future__ import annotations
from typing import List, Dict, Any

# ── OFFICIAL CLOUD CERTIFICATIONS REPOSITORY ───────────────────────────────────
CLOUD_CERTIFICATIONS: Dict[str, Dict[str, str]] = {
    "AWS_CLOUD_PRACTITIONER": {
        "title": "AWS Certified Cloud Practitioner (CLF-C02)",
        "provider": "AWS",
        "url": "https://aws.amazon.com/certification/certified-cloud-practitioner/",
    },
    "AWS_SOLUTIONS_ARCHITECT": {
        "title": "AWS Certified Solutions Architect – Associate",
        "provider": "AWS",
        "url": "https://aws.amazon.com/certification/certified-solutions-architect-associate/",
    },
    "AWS_ML_SPECIALTY": {
        "title": "AWS Certified Machine Learning – Specialty",
        "provider": "AWS",
        "url": "https://aws.amazon.com/certification/certified-machine-learning-specialty/",
    },
    "AWS_DEVELOPER": {
        "title": "AWS Certified Developer – Associate",
        "provider": "AWS",
        "url": "https://aws.amazon.com/certification/certified-developer-associate/",
    },
    "AZURE_AI_FUNDAMENTALS": {
        "title": "Microsoft Certified: Azure AI Fundamentals (AI-900)",
        "provider": "Microsoft Azure",
        "url": "https://learn.microsoft.com/en-us/credentials/certifications/azure-ai-fundamentals/",
    },
    "AZURE_AI_ENGINEER": {
        "title": "Microsoft Certified: Azure AI Engineer Associate (AI-102)",
        "provider": "Microsoft Azure",
        "url": "https://learn.microsoft.com/en-us/credentials/certifications/azure-ai-engineer/",
    },
    "AZURE_DATA_FUNDAMENTALS": {
        "title": "Microsoft Certified: Azure Data Fundamentals (DP-900)",
        "provider": "Microsoft Azure",
        "url": "https://learn.microsoft.com/en-us/credentials/certifications/azure-data-fundamentals/",
    },
    "AZURE_DEVELOPER": {
        "title": "Microsoft Certified: Azure Developer Associate (AZ-204)",
        "provider": "Microsoft Azure",
        "url": "https://learn.microsoft.com/en-us/credentials/certifications/azure-developer/",
    },
    "GCP_CLOUD_ENGINEER": {
        "title": "Google Cloud Associate Cloud Engineer",
        "provider": "Google Cloud",
        "url": "https://cloud.google.com/learn/certification/cloud-engineer",
    },
    "GCP_DATA_ENGINEER": {
        "title": "Google Cloud Professional Data Engineer",
        "provider": "Google Cloud",
        "url": "https://cloud.google.com/learn/certification/data-engineer",
    },
    "GCP_ML_ENGINEER": {
        "title": "Google Cloud Professional Machine Learning Engineer",
        "provider": "Google Cloud",
        "url": "https://cloud.google.com/learn/certification/machine-learning-engineer",
    },
}

# ── CURATED YOUTUBE PLAYLISTS ──────────────────────────────────────────────────
YOUTUBE_COURSES: Dict[str, Dict[str, str]] = {
    "PYTHON": {
        "title": "Python for Beginners – Full Course [12 Hours]",
        "channel": "freeCodeCamp.org",
        "url": "https://www.youtube.com/watch?v=rfscVS0vtbw",
    },
    "DATA_STRUCTURES": {
        "title": "Data Structures & Algorithms in Python – Full Course",
        "channel": "freeCodeCamp.org",
        "url": "https://www.youtube.com/watch?v=pkYVOmU3MgA",
    },
    "SQL": {
        "title": "SQL Tutorial – Full Database Course for Beginners",
        "channel": "freeCodeCamp.org",
        "url": "https://www.youtube.com/watch?v=HXV3zeRR3h4",
    },
    "MACHINE_LEARNING": {
        "title": "Machine Learning Complete Playlist (Theory + Code)",
        "channel": "Krish Naik",
        "url": "https://www.youtube.com/playlist?list=PLZoTAELRMXVPBTrWtJkn3wVQxZkmTXGwe",
    },
    "DEEP_LEARNING": {
        "title": "Neural Networks: Zero to Hero Series",
        "channel": "Andrej Karpathy",
        "url": "https://www.youtube.com/playlist?list=PLAqhIrjkxbuWI23v9cThsA9GvCAUhRvKZ",
    },
    "LLM_GENAI": {
        "title": "Generative AI and LLMs – Complete Roadmap",
        "channel": "Krish Naik",
        "url": "https://www.youtube.com/playlist?list=PLZoTAELRMXVPCGq5pnhdpXfN_mFk_bY-s",
    },
    "DOCKER_K8S": {
        "title": "Docker and Kubernetes Tutorial for Beginners",
        "channel": "TechWorld with Nana",
        "url": "https://www.youtube.com/watch?v=Wf2eSG3owoA",
    },
    "FASTAPI": {
        "title": "FastAPI Full Course 2024 – Beginner to Pro",
        "channel": "freeCodeCamp.org",
        "url": "https://www.youtube.com/watch?v=tLKKmouU5OI",
    },
    "REACT": {
        "title": "React JS Full Course 2024 – Build Real Projects",
        "channel": "freeCodeCamp.org",
        "url": "https://www.youtube.com/watch?v=bMknfKXIFA8",
    },
    "FLUTTER": {
        "title": "Flutter Course for Beginners – 37-Hour Full Tutorial",
        "channel": "freeCodeCamp.org",
        "url": "https://www.youtube.com/watch?v=VPvVD8t02U8",
    },
    "AWS_CLOUD": {
        "title": "AWS Certified Cloud Practitioner Course – Pass Exam in 14 Hours",
        "channel": "freeCodeCamp.org",
        "url": "https://www.youtube.com/watch?v=SOTamWNgDKc",
    },
}


# ── STEP FACTORY HELPER ────────────────────────────────────────────────────────
def _step(
    step_num: int,
    title: str,
    desc: str,
    skills: List[str],
    res_name: str,
    res_url: str,
    cert_key: str,
    yt_key: str,
) -> Dict[str, Any]:
    cert = CLOUD_CERTIFICATIONS.get(cert_key, CLOUD_CERTIFICATIONS["AWS_CLOUD_PRACTITIONER"])
    yt = YOUTUBE_COURSES.get(yt_key, YOUTUBE_COURSES["PYTHON"])
    return {
        "step_number": step_num,
        "title": title,
        "description": desc,
        "skills": skills,
        "resource_name": res_name,
        "resource_url": res_url,
        "certification": cert,
        "youtube_course": yt,
    }


# ── ROADMAP ONTOLOGY (22 ROLES) ────────────────────────────────────────────────
ROADMAP_DB: Dict[str, List[Dict[str, Any]]] = {

    "Data Scientist": [
        _step(1, "Python & Data Handling Foundations",
              "Master Python, Pandas, and NumPy for exploratory data analysis.",
              ["Python", "Pandas", "NumPy", "Jupyter"],
              "Python for Everybody – Coursera (Free)", "https://www.coursera.org/specializations/python",
              "AZURE_DATA_FUNDAMENTALS", "PYTHON"),
        _step(2, "Mathematical & Statistical Rigor",
              "Probability, linear algebra, and hypothesis testing for ML modeling.",
              ["Statistics", "Linear Algebra", "Probability", "Calculus"],
              "NPTEL Statistics for Data Science (Free)", "https://nptel.ac.in/courses/110106072",
              "AZURE_AI_FUNDAMENTALS", "DATA_STRUCTURES"),
        _step(3, "Relational Databases & SQL Analytics",
              "Write complex SQL queries, window functions, and data transformations.",
              ["SQL", "PostgreSQL", "Data Wrangling"],
              "SQL for Data Science – Coursera", "https://www.coursera.org/learn/sql-for-data-science",
              "GCP_DATA_ENGINEER", "SQL"),
        _step(4, "Supervised & Unsupervised Machine Learning",
              "Train Scikit-Learn models, tune hyperparameters, and evaluate performance.",
              ["Scikit-learn", "Machine Learning", "Feature Engineering", "XGBoost"],
              "Machine Learning Specialization – Andrew Ng", "https://www.coursera.org/specializations/machine-learning-introduction",
              "AWS_ML_SPECIALTY", "MACHINE_LEARNING"),
        _step(5, "Deep Learning, NLP & LLMs (Advanced)",
              "Build neural networks, transfer learning models, and LLM pipelines.",
              ["Deep Learning", "TensorFlow", "PyTorch", "Hugging Face"],
              "Deep Learning Specialization – DeepLearning.AI", "https://www.coursera.org/specializations/deep-learning",
              "AZURE_AI_ENGINEER", "DEEP_LEARNING"),
    ],

    "Machine Learning Engineer": [
        _step(1, "Software Engineering & Clean Python",
              "OOP, modular code design, Git version control, and unit testing.",
              ["Python", "OOP", "Git", "Unit Testing"],
              "CS50P – Python (Harvard)", "https://cs50.harvard.edu/python/",
              "AZURE_DEVELOPER", "PYTHON"),
        _step(2, "Applied Machine Learning Systems",
              "Algorithms, feature pipelines, regression, classification, and ensembles.",
              ["Scikit-learn", "XGBoost", "LightGBM", "Statistics"],
              "Machine Learning – Andrew Ng", "https://www.coursera.org/specializations/machine-learning-introduction",
              "AWS_ML_SPECIALTY", "MACHINE_LEARNING"),
        _step(3, "Deep Learning with PyTorch & TensorFlow",
              "CNNs, RNNs, and Transformer architectures trained on GPU clusters.",
              ["PyTorch", "TensorFlow", "Transformers", "CUDA"],
              "Deep Learning Specialization (Coursera)", "https://www.coursera.org/specializations/deep-learning",
              "GCP_ML_ENGINEER", "DEEP_LEARNING"),
        _step(4, "MLOps, Containerization & Model Serving",
              "Package models with Docker, serve via FastAPI, and monitor drift.",
              ["Docker", "FastAPI", "MLOps", "Kubernetes", "CI/CD"],
              "MLOps Engineering for Production – DeepLearning.AI", "https://www.coursera.org/specializations/machine-learning-engineering-for-production-mlops",
              "AWS_SOLUTIONS_ARCHITECT", "DOCKER_K8S"),
    ],

    "AI Engineer": [
        _step(1, "Modern Python & API Development",
              "Async Python, API development with FastAPI, and token-based security.",
              ["Python", "FastAPI", "REST API", "Pydantic"],
              "FastAPI Tutorial – Tiangolo", "https://fastapi.tiangolo.com/tutorial/",
              "AZURE_DEVELOPER", "FASTAPI"),
        _step(2, "Foundational Machine Learning",
              "Supervised algorithms, evaluation metrics, and vector representations.",
              ["Machine Learning", "Embeddings", "Cosine Similarity", "NumPy"],
              "Machine Learning Crash Course – Google", "https://developers.google.com/machine-learning/crash-course",
              "AZURE_AI_FUNDAMENTALS", "MACHINE_LEARNING"),
        _step(3, "Large Language Models & Prompt Engineering",
              "LangChain, LlamaIndex, OpenAI API, and Retrieval-Augmented Generation (RAG).",
              ["LLMs", "LangChain", "RAG", "Vector Databases", "ChromaDB"],
              "Prompt Engineering for Developers – DeepLearning.AI", "https://www.deeplearning.ai/short-courses/chatgpt-prompt-engineering-for-developers/",
              "AZURE_AI_ENGINEER", "LLM_GENAI"),
        _step(4, "Production AI Deployment & Cloud Scaling",
              "Deploying Generative AI applications with Docker on AWS/GCP.",
              ["Docker", "AWS SageMaker", "Kubernetes", "Monitoring"],
              "Generative AI on AWS Specialization", "https://www.coursera.org/learn/generative-ai-with-llms",
              "AWS_ML_SPECIALTY", "DOCKER_K8S"),
    ],

    "NLP Engineer": [
        _step(1, "Python & Text Preprocessing Foundations",
              "Tokenization, lemmatization, regex, and linguistic parsing.",
              ["Python", "spaCy", "NLTK", "Regex"],
              "Natural Language Processing with Python", "https://www.nltk.org/book/",
              "AZURE_AI_FUNDAMENTALS", "PYTHON"),
        _step(2, "Classical NLP & Feature Extraction",
              "TF-IDF, Bag-of-Words, Word2Vec, and sentiment analysis.",
              ["TF-IDF", "Word2Vec", "Scikit-learn", "Cosine Similarity"],
              "NLP Specialization – DeepLearning.AI", "https://www.coursera.org/specializations/natural-language-processing",
              "AZURE_AI_ENGINEER", "MACHINE_LEARNING"),
        _step(3, "Transformers & Dense Embeddings",
              "BERT, Sentence-BERT, RoBERTa, and fine-tuning on custom corpora.",
              ["Sentence-BERT", "Transformers", "PyTorch", "Hugging Face"],
              "Hugging Face NLP Course (Free)", "https://huggingface.co/learn/nlp-course/",
              "GCP_ML_ENGINEER", "DEEP_LEARNING"),
        _step(4, "Generative AI, LLMs & Instruction Tuning",
              "LoRA, QLoRA, RAG pipelines, and conversational agents.",
              ["LLMs", "RAG", "Fine-Tuning", "LangChain"],
              "Generative AI with LLMs – DeepLearning.AI", "https://www.coursera.org/learn/generative-ai-with-llms",
              "AWS_ML_SPECIALTY", "LLM_GENAI"),
    ],

    "Cloud Engineer": [
        _step(1, "Networking & Linux System Administration",
              "TCP/IP, DNS, VPC subnets, firewall rules, and Linux CLI administration.",
              ["Linux", "Bash", "Networking", "Security"],
              "Linux Foundation – Intro to Linux (Free)", "https://www.edx.org/course/introduction-to-linux",
              "AWS_CLOUD_PRACTITIONER", "AWS_CLOUD"),
        _step(2, "AWS Core Infrastructure Services",
              "EC2, S3, RDS, IAM roles, and cloud cost management.",
              ["AWS", "EC2", "S3", "IAM", "VPC"],
              "AWS Skill Builder – Cloud Essentials (Free)", "https://explore.skillbuilder.aws/",
              "AWS_SOLUTIONS_ARCHITECT", "AWS_CLOUD"),
        _step(3, "Infrastructure as Code (IaC) & Automation",
              "Terraform scripts, CloudFormation templates, and automated deployments.",
              ["Terraform", "Ansible", "CloudFormation", "Git"],
              "Terraform on AWS – freeCodeCamp", "https://www.freecodecamp.org/news/learn-terraform-basics-and-best-practices/",
              "GCP_CLOUD_ENGINEER", "DOCKER_K8S"),
        _step(4, "Container Orchestration & Multi-Cloud",
              "Kubernetes (EKS/GKE), Docker containers, and CI/CD automation.",
              ["Docker", "Kubernetes", "CI/CD", "GitHub Actions"],
              "Kubernetes for Developers – edX", "https://www.edx.org/learn/kubernetes",
              "AZURE_DEVELOPER", "DOCKER_K8S"),
    ],

    "DevOps Engineer": [
        _step(1, "Linux & Scripting Mastery",
              "Bash automation, system monitoring, and Linux process management.",
              ["Linux", "Bash", "Git", "Networking"],
              "Linux Essentials – Cisco Academy", "https://www.netacad.com/courses/os-it/ndg-linux-essentials",
              "AWS_CLOUD_PRACTITIONER", "PYTHON"),
        _step(2, "Containerization with Docker",
              "Dockerfile optimization, multi-stage builds, and Docker Compose networking.",
              ["Docker", "Docker Compose", "Microservices"],
              "Docker Tutorial – freeCodeCamp", "https://www.youtube.com/watch?v=fqMOX6JJhGo",
              "GCP_CLOUD_ENGINEER", "DOCKER_K8S"),
        _step(3, "CI/CD Pipeline Automation",
              "Automated testing, building, and deployment using GitHub Actions and Jenkins.",
              ["CI/CD", "GitHub Actions", "Jenkins", "SonarQube"],
              "Continuous Delivery – Coursera", "https://www.coursera.org/learn/continuous-delivery",
              "AWS_DEVELOPER", "DOCKER_K8S"),
        _step(4, "Kubernetes & Infrastructure as Code",
              "Production Kubernetes clusters, Helm charts, and Terraform provisioning.",
              ["Kubernetes", "Helm", "Terraform", "Prometheus", "Grafana"],
              "Certified Kubernetes Administrator (CKA) prep", "https://kubernetes.io/training/",
              "AWS_SOLUTIONS_ARCHITECT", "DOCKER_K8S"),
    ],

    "Full Stack Developer": [
        _step(1, "Modern Frontend with React & TypeScript",
              "Component architecture, hooks, responsive styling, and state management.",
              ["React", "TypeScript", "JavaScript", "HTML", "CSS"],
              "The Modern React Bootcamp – Udemy / freeCodeCamp", "https://www.freecodecamp.org/news/learn-react-by-building-10-projects/",
              "AZURE_DEVELOPER", "REACT"),
        _step(2, "Backend Development with Node or FastAPI",
              "REST APIs, JWT authentication, input validation, and asynchronous handlers.",
              ["Node.js", "FastAPI", "REST API", "JWT", "Express.js"],
              "Full Stack Open – University of Helsinki (Free)", "https://fullstackopen.com/en/",
              "AWS_DEVELOPER", "FASTAPI"),
        _step(3, "Databases & ORM Design",
              "Relational (PostgreSQL) and NoSQL (MongoDB) schemas, migrations, and queries.",
              ["PostgreSQL", "MongoDB", "SQLAlchemy", "Prisma"],
              "Databases – freeCodeCamp", "https://www.freecodecamp.org/learn/relational-database/",
              "AZURE_DATA_FUNDAMENTALS", "SQL"),
        _step(4, "Deployment & Cloud Hosting",
              "Docker containerization, CI/CD pipelines, and deploying on AWS/Vercel.",
              ["Docker", "AWS", "CI/CD", "Git"],
              "DevOps for Developers – edX", "https://www.edx.org/course/devops-for-developers",
              "AWS_SOLUTIONS_ARCHITECT", "DOCKER_K8S"),
    ],

    "Frontend Developer": [
        _step(1, "HTML5, Modern CSS & Responsive Web Design",
              "Flexbox, CSS Grid, media queries, accessibility (a11y), and Tailwind CSS.",
              ["HTML5", "CSS3", "Tailwind CSS", "Responsive Design"],
              "Responsive Web Design Certification – freeCodeCamp (Free)", "https://www.freecodecamp.org/learn/2022/responsive-web-design/",
              "AZURE_DEVELOPER", "REACT"),
        _step(2, "JavaScript (ES6+) & TypeScript",
              "Closures, promises, async/await, DOM manipulation, and strong typing.",
              ["JavaScript", "TypeScript", "ES6+"],
              "JavaScript Algorithms and Data Structures – freeCodeCamp", "https://www.freecodecamp.org/learn/javascript-algorithms-and-data-structures/",
              "AZURE_DEVELOPER", "REACT"),
        _step(3, "React.js Ecosystem & Next.js",
              "Hooks, Context API, Redux/Zustand, Server-Side Rendering (SSR).",
              ["React", "Next.js", "Redux", "REST API"],
              "Next.js Official Learn Tutorial (Free)", "https://nextjs.org/learn",
              "AWS_DEVELOPER", "REACT"),
        _step(4, "Testing, Performance & Deployment",
              "Jest, React Testing Library, Core Web Vitals, and Vercel/AWS deployment.",
              ["Jest", "Web Performance", "Git", "CI/CD"],
              "Testing React with Jest and Testing Library", "https://testingjavascript.com/",
              "AWS_CLOUD_PRACTITIONER", "REACT"),
    ],

    "Backend Developer": [
        _step(1, "Core Programming Language & CS Fundamentals",
              "Master Python or Java with OOP, data structures, algorithms, and Git.",
              ["Python", "Java", "Data Structures", "Algorithms", "Git"],
              "CS50 – Computer Science (Harvard, Free)", "https://cs50.harvard.edu/x/",
              "AZURE_DEVELOPER", "PYTHON"),
        _step(2, "RESTful API Architecture & Authentication",
              "Build secure APIs with FastAPI or Spring Boot, JWT, OAuth2, and rate-limiting.",
              ["FastAPI", "Spring Boot", "REST API", "JWT", "OAuth2"],
              "Building REST APIs – freeCodeCamp", "https://www.youtube.com/watch?v=tLKKmouU5OI",
              "AWS_DEVELOPER", "FASTAPI"),
        _step(3, "Database Design & High-Performance Querying",
              "Database normalization, indexes, transactions, connection pooling.",
              ["PostgreSQL", "SQL", "Redis", "SQLAlchemy", "ORM"],
              "SQL Mastery – Stanford Lagunita (Free)", "https://online.stanford.edu/courses/soe-ydatabases-databases-relational-databases-and-sql",
              "AZURE_DATA_FUNDAMENTALS", "SQL"),
        _step(4, "Microservices, Message Queues & Docker",
              "Asynchronous processing with Celery/RabbitMQ, Docker containers, and cloud deployment.",
              ["Docker", "RabbitMQ", "Kafka", "Microservices", "AWS"],
              "Microservices with Node and React – Udemy", "https://www.freecodecamp.org/news/learn-microservices-by-building-a-project/",
              "AWS_SOLUTIONS_ARCHITECT", "DOCKER_K8S"),
    ],

    "Data Analyst": [
        _step(1, "Spreadsheets & Business Analysis Foundations",
              "Advanced Excel, formulas, pivot tables, VLOOKUP/XLOOKUP, and business math.",
              ["Excel", "Google Sheets", "Data Cleaning", "Business Analysis"],
              "Excel Skills for Business – Coursera (Free Audit)", "https://www.coursera.org/specializations/excel",
              "AZURE_DATA_FUNDAMENTALS", "PYTHON"),
        _step(2, "SQL Queries & Relational Data Wrangling",
              "Aggregate functions, JOINs, subqueries, CTEs, and window functions.",
              ["SQL", "PostgreSQL", "MySQL", "Data Wrangling"],
              "SQL for Data Analysis – Udacity (Free)", "https://www.udacity.com/course/sql-for-data-analysis--ud198",
              "GCP_DATA_ENGINEER", "SQL"),
        _step(3, "Business Intelligence & Interactive Dashboards",
              "Build decision-support dashboards with Power BI and Tableau.",
              ["Power BI", "Tableau", "DAX", "Data Modeling"],
              "Microsoft Power BI Data Analyst (PL-300 prep)", "https://learn.microsoft.com/en-us/credentials/certifications/data-analyst-associate/",
              "AZURE_DATA_FUNDAMENTALS", "SQL"),
        _step(4, "Python for Automated Data Analysis",
              "Pandas dataframes, Matplotlib/Seaborn visualizations, and statistical summaries.",
              ["Python", "Pandas", "NumPy", "Matplotlib", "Seaborn"],
              "Data Analysis with Python – freeCodeCamp (Free)", "https://www.freecodecamp.org/learn/data-analysis-with-python/",
              "AWS_ML_SPECIALTY", "PYTHON"),
    ],

    "Mobile App Developer": [
        _step(1, "Dart & Flutter Cross-Platform Foundations",
              "Dart OOP, asynchronous programming, widget trees, and Material Design.",
              ["Dart", "Flutter", "OOP", "Git"],
              "Flutter Documentation & Codelabs (Free)", "https://docs.flutter.dev/codelabs",
              "AZURE_DEVELOPER", "FLUTTER"),
        _step(2, "State Management & Architecture",
              "Provider, Riverpod, BLoC pattern, and clean folder structures.",
              ["Provider", "BLoC", "Riverpod", "Clean Architecture"],
              "Flutter State Management Guide", "https://docs.flutter.dev/data-and-backend/state-mgmt/intro",
              "AWS_DEVELOPER", "FLUTTER"),
        _step(3, "REST API Integration & Local Storage",
              "Dio/HTTP networking, JSON serialization, SQLite/Hive offline storage.",
              ["REST API", "Dio", "SQLite", "Shared Preferences"],
              "Flutter Networking Tutorial – freeCodeCamp", "https://www.freecodecamp.org/news/flutter-http-networking-tutorial/",
              "AZURE_DEVELOPER", "FASTAPI"),
        _step(4, "Native Features, App Store & Play Store Deployment",
              "Camera, GPS permissions, push notifications, and release builds.",
              ["Android SDK", "iOS", "Firebase", "App Store Deployment"],
              "Flutter Build and Release Guide", "https://docs.flutter.dev/deployment",
              "AWS_CLOUD_PRACTITIONER", "FLUTTER"),
    ],

    "Cybersecurity Analyst": [
        _step(1, "Networking & OS Security Fundamentals",
              "OSI model, TCP/IP packets, Wireshark packet analysis, and Linux administration.",
              ["Networking", "Wireshark", "Linux", "TCP/IP"],
              "Introduction to Cybersecurity – Cisco (Free)", "https://www.netacad.com/courses/cybersecurity/introduction-cybersecurity",
              "AWS_CLOUD_PRACTITIONER", "PYTHON"),
        _step(2, "Vulnerability Assessment & Penetration Testing",
              "OWASP Top 10, Nmap port scanning, Metasploit, and Burp Suite basics.",
              ["Penetration Testing", "Nmap", "Burp Suite", "OWASP"],
              "TryHackMe – Pre-Security Learning Path (Free)", "https://tryhackme.com/path/outline/pre-security",
              "AZURE_DEVELOPER", "PYTHON"),
        _step(3, "Security Operations & SIEM Analytics",
              "Splunk, log analysis, threat intelligence, and incident response.",
              ["SIEM", "Splunk", "Incident Response", "Threat Intelligence"],
              "SC-200 Microsoft Security Operations – Microsoft Learn (Free)", "https://learn.microsoft.com/en-us/credentials/certifications/security-operations-analyst/",
              "GCP_CLOUD_ENGINEER", "DOCKER_K8S"),
        _step(4, "Cloud Security & Identity Management",
              "AWS IAM, zero-trust architectures, encryption (KMS), and compliance.",
              ["Cloud Security", "AWS IAM", "Encryption", "Zero Trust"],
              "AWS Security Fundamentals (Free)", "https://explore.skillbuilder.aws/",
              "AWS_SOLUTIONS_ARCHITECT", "AWS_CLOUD"),
    ],
}


# ── FALLBACK ROADMAP GENERATOR FOR REMAINING ROLES ────────────────────────────
def _generate_generic_roadmap(role: str) -> List[Dict[str, Any]]:
    return [
        _step(1, f"Core Technical Foundations for {role}",
              f"Master essential programming, data structures, and foundational tools for {role}.",
              ["Python", "Git", "Problem Solving", "Linux"],
              "CS50 – Introduction to Computer Science (Harvard)", "https://cs50.harvard.edu/x/",
              "AWS_CLOUD_PRACTITIONER", "PYTHON"),
        _step(2, f"Domain-Specific Technologies for {role}",
              f"Learn the primary frameworks, databases, and workflow practices required in {role} postings.",
              ["REST API", "SQL", "Domain Frameworks"],
              "freeCodeCamp Technical Certifications (Free)", "https://www.freecodecamp.org/",
              "AZURE_AI_FUNDAMENTALS", "SQL"),
        _step(3, f"Production Deployments & Cloud Fundamentals",
              "Containerize applications and deploy them to cloud infrastructure with CI/CD.",
              ["Docker", "Cloud Basics", "CI/CD", "Monitoring"],
              "AWS Cloud Practitioner Essentials (Free)", "https://explore.skillbuilder.aws/",
              "AWS_SOLUTIONS_ARCHITECT", "DOCKER_K8S"),
        _step(4, f"Capstone Portfolio Projects & Portfolio Review",
              "Build 2–3 end-to-end projects demonstrating your practical competence on GitHub.",
              ["GitHub", "Documentation", "README", "Testing"],
              "GitHub Student Developer Pack (Free Tools)", "https://education.github.com/pack",
              "AZURE_DEVELOPER", "PYTHON"),
    ]


# ── HINDI TRANSLATIONS FOR ROADMAP STEP TITLES & DESCRIPTIONS ─────────────────
_HINDI_STEP_OVERRIDES: Dict[str, List[Dict[str, str]]] = {
    "Data Scientist": [
        {"title": "Python और डेटा हैंडलिंग की नींव", "description": "डेटा विश्लेषण के लिए Python, Pandas और NumPy सीखें।"},
        {"title": "गणितीय और सांख्यिकीय ज्ञान", "description": "ML मॉडलिंग के लिए Probability, Linear Algebra और Hypothesis Testing।"},
        {"title": "SQL डेटाबेस और Analytics", "description": "जटिल SQL क्वेरी, Window Functions और Data Transformations।"},
        {"title": "Supervised और Unsupervised Machine Learning", "description": "Scikit-Learn मॉडल, Hyperparameter Tuning और Performance Evaluation।"},
        {"title": "Deep Learning, NLP और LLMs (Advanced)", "description": "Neural Networks, Transfer Learning और LLM Pipeline बनाना।"},
    ],
    "Machine Learning Engineer": [
        {"title": "Software Engineering और Clean Python", "description": "OOP, Modular Code Design, Git Version Control और Unit Testing।"},
        {"title": "Applied Machine Learning Systems", "description": "Algorithms, Feature Pipelines, Regression, Classification और Ensembles।"},
        {"title": "PyTorch और TensorFlow के साथ Deep Learning", "description": "CNNs, RNNs और Transformer Architectures।"},
        {"title": "MLOps, Containerization और Model Serving", "description": "Docker से Models को Package करना, FastAPI से Serve करना।"},
    ],
    "AI Engineer": [
        {"title": "Modern Python और API Development", "description": "Async Python, FastAPI और Token-Based Security।"},
        {"title": "Machine Learning की नींव", "description": "Supervised Algorithms, Evaluation Metrics और Vector Representations।"},
        {"title": "LLMs और Prompt Engineering", "description": "LangChain, LlamaIndex, OpenAI API और RAG।"},
        {"title": "Production AI Deployment और Cloud Scaling", "description": "Generative AI Applications को Docker पर Deploy करना।"},
    ],
    "Full Stack Developer": [
        {"title": "Modern Frontend - React और TypeScript", "description": "Component Architecture, Hooks, Responsive Styling।"},
        {"title": "Backend - Node या FastAPI", "description": "REST APIs, JWT Authentication और Async Handlers।"},
        {"title": "Databases और ORM Design", "description": "PostgreSQL, MongoDB Schemas, Migrations और Queries।"},
        {"title": "Deployment और Cloud Hosting", "description": "Docker, CI/CD Pipelines और AWS/Vercel पर Deploy करना।"},
    ],
    "Data Analyst": [
        {"title": "Spreadsheets और Business Analysis", "description": "Advanced Excel, Pivot Tables और Business Math।"},
        {"title": "SQL Queries और Data Wrangling", "description": "Aggregate Functions, JOINs, CTEs और Window Functions।"},
        {"title": "Business Intelligence और Dashboards", "description": "Power BI और Tableau से Decision-Support Dashboards बनाना।"},
        {"title": "Python से Automated Data Analysis", "description": "Pandas, Matplotlib/Seaborn Visualizations।"},
    ],
    "DevOps Engineer": [
        {"title": "Linux और Scripting Mastery", "description": "Bash Automation, System Monitoring और Linux Process Management।"},
        {"title": "Docker से Containerization", "description": "Dockerfile Optimization, Multi-Stage Builds और Docker Compose।"},
        {"title": "CI/CD Pipeline Automation", "description": "GitHub Actions और Jenkins से Automated Testing और Deployment।"},
        {"title": "Kubernetes और Infrastructure as Code", "description": "Production Kubernetes Clusters, Helm Charts और Terraform।"},
    ],
    "Cloud Engineer": [
        {"title": "Networking और Linux System Administration", "description": "TCP/IP, DNS, VPC Subnets, Firewall Rules और Linux CLI।"},
        {"title": "AWS Core Infrastructure Services", "description": "EC2, S3, RDS, IAM Roles और Cloud Cost Management।"},
        {"title": "Infrastructure as Code (IaC) और Automation", "description": "Terraform Scripts और CloudFormation Templates।"},
        {"title": "Container Orchestration और Multi-Cloud", "description": "Kubernetes, Docker Containers और CI/CD Automation।"},
    ],
    "Backend Developer": [
        {"title": "Core Programming और CS Fundamentals", "description": "Python या Java OOP, Data Structures, Algorithms और Git।"},
        {"title": "RESTful API Architecture और Authentication", "description": "FastAPI या Spring Boot, JWT, OAuth2 और Rate-Limiting।"},
        {"title": "Database Design और High-Performance Querying", "description": "Database Normalization, Indexes, Transactions।"},
        {"title": "Microservices, Message Queues और Docker", "description": "Celery/RabbitMQ, Docker Containers और Cloud Deployment।"},
    ],
    "Frontend Developer": [
        {"title": "HTML5, Modern CSS और Responsive Web Design", "description": "Flexbox, CSS Grid, Media Queries और Tailwind CSS।"},
        {"title": "JavaScript (ES6+) और TypeScript", "description": "Closures, Promises, Async/Await, DOM Manipulation।"},
        {"title": "React.js Ecosystem और Next.js", "description": "Hooks, Context API, Redux/Zustand, Server-Side Rendering।"},
        {"title": "Testing, Performance और Deployment", "description": "Jest, React Testing Library, Core Web Vitals।"},
    ],
    "Mobile App Developer": [
        {"title": "Dart और Flutter Cross-Platform Foundations", "description": "Dart OOP, Async Programming, Widget Trees और Material Design।"},
        {"title": "State Management और Architecture", "description": "Provider, Riverpod, BLoC Pattern और Clean Architecture।"},
        {"title": "REST API Integration और Local Storage", "description": "Dio/HTTP Networking, JSON Serialization, SQLite/Hive Storage।"},
        {"title": "Native Features और App Store Deployment", "description": "Camera, GPS, Push Notifications और Release Builds।"},
    ],
    "Cybersecurity Analyst": [
        {"title": "Networking और OS Security Fundamentals", "description": "OSI Model, TCP/IP, Wireshark और Linux Administration।"},
        {"title": "Vulnerability Assessment और Penetration Testing", "description": "OWASP Top 10, Nmap, Metasploit और Burp Suite।"},
        {"title": "Security Operations और SIEM Analytics", "description": "Splunk, Log Analysis, Threat Intelligence और Incident Response।"},
        {"title": "Cloud Security और Identity Management", "description": "AWS IAM, Zero-Trust Architectures, Encryption और Compliance।"},
    ],
    "NLP Engineer": [
        {"title": "Python और Text Preprocessing", "description": "Tokenization, Lemmatization, Regex और Linguistic Parsing।"},
        {"title": "Classical NLP और Feature Extraction", "description": "TF-IDF, Word2Vec और Sentiment Analysis।"},
        {"title": "Transformers और Dense Embeddings", "description": "BERT, Sentence-BERT, RoBERTa और Fine-Tuning।"},
        {"title": "Generative AI, LLMs और Instruction Tuning", "description": "LoRA, QLoRA, RAG Pipelines और Conversational Agents।"},
    ],
}

_GENERIC_HINDI_STEPS = [
    {"title": "{role} की Core Technical Foundations", "description": "Essential Programming, Data Structures और {role} के लिए Foundational Tools।"},
    {"title": "{role} के Domain-Specific Technologies", "description": "Primary Frameworks, Databases और Workflow Practices।"},
    {"title": "Production Deployment और Cloud Fundamentals", "description": "Docker Containers को Cloud Infrastructure पर CI/CD के साथ Deploy करना।"},
    {"title": "Capstone Portfolio Projects", "description": "GitHub पर 2–3 End-to-End Projects बनाएं जो Practical Competence दिखाएं।"},
]


def _translate_steps_to_hindi(role: str, steps: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Applies Hindi title/description overrides where available; keeps all other fields unchanged."""
    overrides = _HINDI_STEP_OVERRIDES.get(role)
    result = []
    for i, step in enumerate(steps):
        s = dict(step)
        if overrides and i < len(overrides):
            s["title"] = overrides[i]["title"]
            s["description"] = overrides[i]["description"]
        else:
            g = _GENERIC_HINDI_STEPS[i] if i < len(_GENERIC_HINDI_STEPS) else _GENERIC_HINDI_STEPS[-1]
            s["title"] = g["title"].format(role=role)
            s["description"] = g["description"].format(role=role)
        result.append(s)
    return result


# ── PUBLIC INTERFACE ──────────────────────────────────────────────────────────
def generate_roadmap(role: str, lang: str = "en") -> Dict[str, Any]:
    """
    Returns the learning roadmap for the given job role.
    Includes official AWS/Azure/GCP certification paths and curated YouTube courses.
    Pass lang='hi' to receive step titles and descriptions in Hindi.
    """
    steps = ROADMAP_DB.get(role) or _generate_generic_roadmap(role)
    if lang == "hi":
        steps = _translate_steps_to_hindi(role, steps)
    return {
        "role": role,
        "total_steps": len(steps),
        "steps": steps,
    }
