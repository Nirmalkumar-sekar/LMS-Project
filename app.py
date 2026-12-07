import sqlite3
import hashlib
import os
import uuid
from datetime import datetime, timedelta
from uuid import uuid4

import streamlit as st
import pandas as pd

import streamlit.components.v1 as components

UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)


# =========================
# PAGE CONFIGURATION
# =========================

st.set_page_config(
    page_title="NEXUS LMS",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded"
)


# =========================
# DATABASE SETUP
# =========================

DB_FILE = "nexus_lms.db"


def get_connection():
    connection = sqlite3.connect(DB_FILE)
    connection.row_factory = sqlite3.Row
    return connection


def create_database():
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'student',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS courses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT NOT NULL,
            category TEXT DEFAULT 'General',
            difficulty TEXT DEFAULT 'Beginner',
            instructor_id INTEGER NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (instructor_id) REFERENCES users(id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS lessons (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            course_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            content TEXT DEFAULT '',
            duration_minutes INTEGER DEFAULT 15,
            FOREIGN KEY (course_id) REFERENCES courses(id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS enrollments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            course_id INTEGER NOT NULL,
            progress INTEGER DEFAULT 0,
            enrolled_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (student_id) REFERENCES users(id),
            FOREIGN KEY (course_id) REFERENCES courses(id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS quizzes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            course_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            FOREIGN KEY (course_id) REFERENCES courses(id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS quiz_questions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            quiz_id INTEGER NOT NULL,
            question TEXT NOT NULL,
            option_a TEXT NOT NULL,
            option_b TEXT NOT NULL,
            option_c TEXT NOT NULL,
            option_d TEXT NOT NULL,
            correct_option TEXT NOT NULL,
            explanation TEXT DEFAULT '',
            FOREIGN KEY (quiz_id) REFERENCES quizzes(id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS quiz_attempts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            quiz_id INTEGER NOT NULL,
            student_id INTEGER NOT NULL,
            score INTEGER DEFAULT 0,
            total_questions INTEGER DEFAULT 0,
            submitted_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (quiz_id) REFERENCES quizzes(id),
            FOREIGN KEY (student_id) REFERENCES users(id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS assignments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            course_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            description TEXT DEFAULT '',
            due_date TEXT DEFAULT '',
            points INTEGER DEFAULT 100,
            FOREIGN KEY (course_id) REFERENCES courses(id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS live_classes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            course_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            instructor_name TEXT NOT NULL,
            scheduled_at TEXT NOT NULL,
            meeting_link TEXT DEFAULT '',
            FOREIGN KEY (course_id) REFERENCES courses(id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS certificates (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            course_id INTEGER NOT NULL,
            credential_id TEXT UNIQUE NOT NULL,
            grade TEXT DEFAULT 'Completed',
            issued_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (student_id) REFERENCES users(id),
            FOREIGN KEY (course_id) REFERENCES courses(id)
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS live_class_recordings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            live_class_id INTEGER NOT NULL,
            instructor_id INTEGER NOT NULL,
            filename TEXT NOT NULL,
            recorded_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (live_class_id) REFERENCES live_classes(id),
            FOREIGN KEY (instructor_id) REFERENCES users(id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS live_class_status (
            live_class_id INTEGER PRIMARY KEY,
            status TEXT DEFAULT 'scheduled',
            started_at TEXT,
            ended_at TEXT,
            FOREIGN KEY (live_class_id) REFERENCES live_classes(id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS live_class_participants (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            live_class_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            role TEXT NOT NULL,
            joined_at TEXT DEFAULT CURRENT_TIMESTAMP,
            left_at TEXT,
            FOREIGN KEY (live_class_id) REFERENCES live_classes(id),
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS live_class_recordings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            live_class_id INTEGER NOT NULL,
            instructor_id INTEGER NOT NULL,
            filename TEXT NOT NULL,
            recorded_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (live_class_id) REFERENCES live_classes(id),
            FOREIGN KEY (instructor_id) REFERENCES users(id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS assignment_submissions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            assignment_id INTEGER NOT NULL,
            student_id INTEGER NOT NULL,
            filename TEXT NOT NULL,
            submitted_at TEXT DEFAULT CURRENT_TIMESTAMP,
            grade INTEGER,
            feedback TEXT DEFAULT '',
            graded_at TEXT,
            FOREIGN KEY (assignment_id) REFERENCES assignments(id),
            FOREIGN KEY (student_id) REFERENCES users(id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS lesson_completions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            lesson_id INTEGER NOT NULL,
            completed_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (student_id) REFERENCES users(id),
            FOREIGN KEY (lesson_id) REFERENCES lessons(id),
            UNIQUE(student_id, lesson_id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS notifications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            message TEXT NOT NULL,
            notification_type TEXT DEFAULT 'info',
            is_read INTEGER DEFAULT 0,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS follow_up_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            instructor_id INTEGER NOT NULL,
            student_id INTEGER NOT NULL,
            course_id INTEGER,
            message TEXT NOT NULL,
            sent_at TEXT DEFAULT CURRENT_TIMESTAMP,
            read_at TEXT,
            FOREIGN KEY (instructor_id) REFERENCES users(id),
            FOREIGN KEY (student_id) REFERENCES users(id),
            FOREIGN KEY (course_id) REFERENCES courses(id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS quiz_questions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            quiz_id INTEGER NOT NULL,
            question_text TEXT NOT NULL,
            option_a TEXT NOT NULL,
            option_b TEXT NOT NULL,
            option_c TEXT NOT NULL,
            option_d TEXT NOT NULL,
            correct_option TEXT NOT NULL,
            FOREIGN KEY (quiz_id) REFERENCES quizzes(id)
        )
    """)

    connection.commit()
    connection.close()


def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()


def seed_database():
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("SELECT COUNT(*) FROM users")
    user_count = cursor.fetchone()[0]

    if user_count > 0:
        connection.close()
        return

    users = [
        ("Aarav Sharma", "student@nexus.io", hash_password("student123"), "student"),
        ("Dr. Elena Rostova", "instructor@nexus.io", hash_password("instructor123"), "instructor"),
        ("Vikram Patel", "admin@nexus.io", hash_password("admin123"), "admin")
    ]

    cursor.executemany(
        """
        INSERT INTO users (full_name, email, password_hash, role)
        VALUES (?, ?, ?, ?)
        """,
        users
    )

    cursor.execute(
        """
        INSERT INTO courses
        (title, description, category, difficulty, instructor_id)
        VALUES (?, ?, ?, ?, ?)
        """,
        (
            "Machine Learning Foundations",
            "Learn neural networks, optimization, backpropagation, and model evaluation.",
            "AI & ML",
            "Intermediate",
            2
        )
    )

    course_id = cursor.lastrowid

    cursor.execute(
        """
        INSERT INTO lessons (course_id, title, content, duration_minutes)
        VALUES (?, ?, ?, ?)
        """,
        (
            course_id,
            "1.1 Backpropagation & Gradient Descent",
            "Backpropagation applies the multivariable chain rule backward through a neural network to calculate gradients.",
            30
        )
    )

    cursor.execute(
        """
        INSERT INTO enrollments (student_id, course_id, progress)
        VALUES (?, ?, ?)
        """,
        (1, course_id, 25)
    )

    cursor.execute(
        """
        INSERT INTO quizzes (course_id, title)
        VALUES (?, ?)
        """,
        (course_id, "Neural Networks & Backpropagation")
    )

    quiz_id = cursor.lastrowid

    cursor.execute(
        """
        INSERT INTO quiz_questions
        (quiz_id, question, option_a, option_b, option_c, option_d, correct_option, explanation)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            quiz_id,
            "Which rule is used to compute gradients during backpropagation?",
            "Bayes’ theorem",
            "Multivariable chain rule",
            "Cramer’s rule",
            "Lagrangian multipliers",
            "B",
            "Backpropagation applies the multivariable chain rule backward through the network."
        )
    )

    cursor.execute(
        """
        INSERT INTO assignments
        (course_id, title, description, due_date, points)
        VALUES (?, ?, ?, ?, ?)
        """,
        (
            course_id,
            "Lab 03: Build a 2-Layer MLP",
            "Implement forward propagation, backpropagation, and training using NumPy.",
            "Nov 24, 2026",
            100
        )
    )

    cursor.execute(
        """
        INSERT INTO live_classes
        (course_id, title, instructor_name, scheduled_at, meeting_link)
        VALUES (?, ?, ?, ?, ?)
        """,
        (
            course_id,
            "Debugging Vanishing Gradients",
            "Dr. Elena Rostova",
            "Today · 4:00 PM IST",
            "https://meet.nexus.io/nexus-ml"
        )
    )

    cursor.execute(
        """
        INSERT INTO certificates
        (student_id, course_id, credential_id, grade)
        VALUES (?, ?, ?, ?)
        """,
        (1, course_id, "NXS-2026-ML-001", "Distinction")
    )

    connection.commit()
    connection.close()


create_database()
seed_database()

# =========================
# ADDITIONAL COURSE CONTENT
# =========================

def add_learning_content():
    """
    Add demo courses, lessons, deadlines, and sessions.
    Existing matching records are preserved.
    """
    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(
            """
            SELECT id, full_name
            FROM users
            WHERE role = 'instructor'
            ORDER BY id
            LIMIT 1
            """
        )

        instructor = cursor.fetchone()

        if instructor is None:
            return

        catalog = [
            {
                "title": "Python for AI and Data Science",
                "category": "Programming",
                "difficulty": "Beginner",
                "description": (
                    "Build a practical foundation in Python, NumPy, pandas, "
                    "and preparing data for AI applications."
                ),
                "lessons": [
                    (
                        "1. Python Foundations",
                        "Learn variables, lists, dictionaries, loops, and "
                        "functions. Practice writing small reusable functions "
                        "before moving into data processing."
                    ),
                    (
                        "2. Working with NumPy and pandas",
                        "Explore arrays and DataFrames. Practice selecting "
                        "columns, filtering rows, handling missing values, "
                        "and aggregating datasets."
                    ),
                    (
                        "3. Preparing Data for AI",
                        "Inspect a dataset, separate features from targets, "
                        "and prepare a reproducible preprocessing workflow."
                    )
                ],
                "assignment": "Python Lab: Clean and Explore a Dataset",
                "task": (
                    "Load a CSV dataset, handle missing values, summarize "
                    "its columns, and describe three observations."
                ),
                "session": "Python Workshop: From CSV to AI-Ready Data"
            },
            {
                "title": "Large Language Models: Foundations",
                "category": "LLMs",
                "difficulty": "Intermediate",
                "description": (
                    "Explore tokenization, transformer concepts, prompting, "
                    "and the workflow of an LLM application."
                ),
                "lessons": [
                    (
                        "1. Tokens and Model Inputs",
                        "Explore how text is represented as tokens and how "
                        "input length affects application design."
                    ),
                    (
                        "2. Transformer Concepts",
                        "Study embeddings, attention, and the distinction "
                        "between training a model and running inference."
                    ),
                    (
                        "3. Building an LLM Application",
                        "Design a request-response workflow with a prompt, "
                        "model call, validation, and error handling."
                    )
                ],
                "assignment": "LLM Lab: Design a Document Assistant",
                "task": (
                    "Describe the inputs, prompt, expected output, validation "
                    "rules, and failure cases for a document assistant."
                ),
                "session": "LLM Workshop: Designing Reliable Applications"
            },
            {
                "title": "RAG: Retrieval-Augmented Generation",
                "category": "RAG",
                "difficulty": "Intermediate",
                "description": (
                    "Design document ingestion, chunking, retrieval, "
                    "and answer-generation workflows."
                ),
                "lessons": [
                    (
                        "1. Document Ingestion and Chunking",
                        "Plan a pipeline for loading documents, extracting "
                        "text, splitting content, and preserving metadata."
                    ),
                    (
                        "2. Embeddings and Retrieval",
                        "Explore embedding-based search and inspect retrieved "
                        "passages before sending them to a model."
                    ),
                    (
                        "3. Grounded Answer Generation",
                        "Build a prompt that uses retrieved context, identifies "
                        "sources, and handles insufficient evidence."
                    )
                ],
                "assignment": "RAG Lab: Design a PDF Question-Answering Pipeline",
                "task": (
                    "Prepare sample documents and describe your chunking, "
                    "retrieval, citation, and evaluation strategy."
                ),
                "session": "RAG Workshop: Documents to Grounded Answers"
            },
            {
                "title": "Advanced RAG and Multi-Hop Retrieval",
                "category": "RAG",
                "difficulty": "Advanced",
                "description": (
                    "Explore query decomposition, hybrid retrieval, "
                    "reranking, and multi-step evidence collection."
                ),
                "lessons": [
                    (
                        "1. Hybrid Retrieval",
                        "Compare keyword and semantic retrieval. Inspect how "
                        "combining search results changes the evidence set."
                    ),
                    (
                        "2. Query Decomposition and Multi-Hop Search",
                        "Break a complex question into dependent subquestions "
                        "and track the evidence gathered at each step."
                    ),
                    (
                        "3. Reranking and Evaluation",
                        "Evaluate whether retrieved passages support the "
                        "answer and inspect unsupported claims."
                    )
                ],
                "assignment": "Advanced RAG Project: Multi-Hop Research Assistant",
                "task": (
                    "Design an assistant that answers a question requiring "
                    "evidence from multiple documents. Record retrieval "
                    "steps and explain how you would evaluate the result."
                ),
                "session": "Advanced RAG Workshop: Multi-Hop Retrieval"
            },
            {
                "title": "AI Agents and Tool Calling",
                "category": "AI Agents",
                "difficulty": "Advanced",
                "description": (
                    "Design tool-using workflows with explicit permissions, "
                    "structured inputs, and human approval."
                ),
                "lessons": [
                    (
                        "1. Tools and Structured Inputs",
                        "Define a tool interface with validated arguments "
                        "and predictable return values."
                    ),
                    (
                        "2. Agent Workflow Design",
                        "Separate planning, tool execution, observation, "
                        "and stopping conditions."
                    ),
                    (
                        "3. Permissions and Human Approval",
                        "Design approval steps for external actions and "
                        "restrict tools to the permissions they need."
                    )
                ],
                "assignment": "Agent Lab: Design a Tool-Using Research Workflow",
                "task": (
                    "Define two read-only tools, their inputs and outputs, "
                    "and a workflow that handles failures safely."
                ),
                "session": "Agent Workshop: Tools, State, and Approvals"
            },
            {
                "title": "Prompt Engineering and LLM Evaluation",
                "category": "LLMs",
                "difficulty": "Beginner",
                "description": (
                    "Create reusable prompts, structured outputs, "
                    "and practical evaluation datasets."
                ),
                "lessons": [
                    (
                        "1. Clear Instructions and Examples",
                        "Write prompts with an explicit task, relevant context, "
                        "constraints, and examples of the desired output."
                    ),
                    (
                        "2. Structured Outputs",
                        "Define an output schema and validate generated "
                        "responses before using them in an application."
                    ),
                    (
                        "3. Evaluation and Regression Testing",
                        "Create representative test cases and compare prompt "
                        "changes using consistent evaluation criteria."
                    )
                ],
                "assignment": "Evaluation Lab: Build a Prompt Test Dataset",
                "task": (
                    "Create ten test cases, expected response properties, "
                    "and a scoring rubric for your assistant."
                ),
                "session": "Evaluation Workshop: Testing LLM Applications"
            }
        ]

        # Dates are generated only when each record is first created.
        # Streamlit reruns will not keep moving the deadlines.
        anchor = datetime.now().replace(
            hour=18, minute=0, second=0, microsecond=0
        )

        for index, item in enumerate(catalog):
            cursor.execute(
                "SELECT id FROM courses WHERE title = ? LIMIT 1",
                (item["title"],)
            )
            existing_course = cursor.fetchone()

            if existing_course:
                course_id = existing_course["id"]
            else:
                cursor.execute(
                    """
                    INSERT INTO courses
                    (title, description, category, difficulty, instructor_id)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        item["title"],
                        item["description"],
                        item["category"],
                        item["difficulty"],
                        instructor["id"]
                    )
                )
                course_id = cursor.lastrowid

            for position, (title, content) in enumerate(
                item["lessons"], start=1
            ):
                cursor.execute(
                    """
                    SELECT id FROM lessons
                    WHERE course_id = ? AND title = ?
                    """,
                    (course_id, title)
                )

                if cursor.fetchone() is None:
                    cursor.execute(
                        """
                        INSERT INTO lessons
                        (course_id, title, content, duration_minutes)
                        VALUES (?, ?, ?, ?)
                        """,
                        (course_id, title, content, 15 + position * 5)
                    )

            cursor.execute(
                """
                SELECT id FROM assignments
                WHERE course_id = ? AND title = ?
                """,
                (course_id, item["assignment"])
            )

            if cursor.fetchone() is None:
                deadline = anchor + timedelta(days=3 + index)

                cursor.execute(
                    """
                    INSERT INTO assignments
                    (course_id, title, description, due_date, points)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        course_id,
                        item["assignment"],
                        item["task"],
                        deadline.isoformat(timespec="minutes"),
                        100
                    )
                )

            cursor.execute(
                """
                SELECT id FROM live_classes
                WHERE course_id = ? AND title = ?
                """,
                (course_id, item["session"])
            )

            if cursor.fetchone() is None:
                session_time = anchor + timedelta(days=1 + index)

                cursor.execute(
                    """
                    INSERT INTO live_classes
                    (
                        course_id, title, instructor_name,
                        scheduled_at, meeting_link
                    )
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        course_id,
                        item["session"],
                        instructor["full_name"],
                        session_time.isoformat(timespec="minutes"),
                        ""
                    )
                )

        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


add_learning_content()

# =========================
# SESSION STATE
# =========================

if "user" not in st.session_state:
    st.session_state.user = None

if "page" not in st.session_state:
    st.session_state.page = "dashboard"

if "selected_course_id" not in st.session_state:
    st.session_state.selected_course_id = None

if "selected_quiz_id" not in st.session_state:
    st.session_state.selected_quiz_id = None

if "quiz_submitted" not in st.session_state:
    st.session_state.quiz_submitted = False

if "quiz_score" not in st.session_state:
    st.session_state.quiz_score = 0

if "ai_messages" not in st.session_state:
    st.session_state.ai_messages = [
        {
            "role": "assistant",
            "content": "Welcome to NEXUS AI Tutor. Ask about a lesson, concept, or assessment."
        }
    ]


# =========================
# CUSTOM STYLING
# =========================

st.markdown(
    """
    <style>
      .stApp {
        background:
          radial-gradient(circle at 10% 10%, rgba(108,76,241,.18), transparent 40%),
          radial-gradient(circle at 90% 85%, rgba(34,211,238,.12), transparent 40%),
          #0B1020;
        color: #F8FAFC;
      }

      section[data-testid="stSidebar"] {
        background: #0B1020;
        border-right: 1px solid rgba(255,255,255,.08);
      }

      div[data-testid="stMetric"] {
        background: rgba(17,24,46,.85);
        border: 1px solid rgba(255,255,255,.08);
        border-radius: 18px;
        padding: 18px;
      }

      div[data-testid="stDataFrame"] {
        border-radius: 18px;
        overflow: hidden;
      }

      .nexus-card {
        background: rgba(17,24,46,.82);
        border: 1px solid rgba(255,255,255,.08);
        border-radius: 22px;
        padding: 24px;
      }

      .nexus-title {
        font-family: 'Plus Jakarta Sans', sans-serif;
        font-weight: 800;
      }

      .ai-glow {
        border: 1px solid rgba(139,92,246,.35);
        box-shadow: 0 0 35px -10px rgba(108,76,241,.45);
      }
    </style>
    """,
    unsafe_allow_html=True
)


# =========================
# AUTHENTICATION
# =========================

def login_user(email, password):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        "SELECT * FROM users WHERE email = ?",
        (email.lower(),)
    )

    user = cursor.fetchone()
    connection.close()

    if user and user["password_hash"] == hash_password(password):
        st.session_state.user = dict(user)
        return True

    return False


def register_user(full_name, email, password, role):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        "SELECT id FROM users WHERE email = ?",
        (email.lower(),)
    )

    if cursor.fetchone():
        connection.close()
        return False, "This email is already registered."

    cursor.execute(
        """
        INSERT INTO users (full_name, email, password_hash, role)
        VALUES (?, ?, ?, ?)
        """,
        (
            full_name,
            email.lower(),
            hash_password(password),
            role
        )
    )

    connection.commit()
    connection.close()

    return True, "Account created successfully."


def authentication_page():
    st.markdown(
        """
        <div style='text-align:center; padding: 1rem 0 2rem 0;'>
          <h1 class='nexus-title' style='font-size: 3rem; margin-bottom: 0.2rem;'>
            NEXUS <span style='color:#22D3EE;'>LMS</span>
          </h1>
          <p style='color:#94A3B8;'>
            The intelligent learning workspace for students, instructors, and institutions.
          </p>
        </div>
        """,
        unsafe_allow_html=True
    )

    left, right = st.columns([1, 1.2])

    with left:
        st.markdown(
            """
            <div class='nexus-card ai-glow'>
              <h2 class='nexus-title'>Learn faster with AI</h2>
              <p style='color:#94A3B8;'>
                NEXUS LMS unifies courses, assessments, live classes, AI tutoring,
                analytics, and credentialing in one premium platform.
              </p>
              <br>
              <p>🧠 Context-aware AI Tutor</p>
              <p>📈 Adaptive learning paths</p>
              <p>🎓 Instructor and admin controls</p>
            </div>
            """,
            unsafe_allow_html=True
        )

    with right:
        tab1, tab2 = st.tabs(["Sign In", "Create Account"])

        with tab1:
            with st.form("login_form"):
                email = st.text_input("Email", value="student@nexus.io")
                password = st.text_input("Password", type="password", value="student123")
                submitted = st.form_submit_button("Sign in to NEXUS LMS", use_container_width=True)

            if submitted:
                if login_user(email, password):
                    st.session_state.page = "dashboard"
                    st.rerun()
                else:
                    st.error("Invalid email or password.")

        with tab2:
            with st.form("register_form"):
                full_name = st.text_input("Full name")
                email = st.text_input("Email")
                password = st.text_input("Password", type="password")
                role = st.selectbox("Role", ["student", "instructor"])
                submitted = st.form_submit_button("Create account", use_container_width=True)

            if submitted:
                success, message = register_user(full_name, email, password, role)

                if success:
                    st.success(message)
                else:
                    st.error(message)


# =========================
# AI SERVICE
# =========================

def generate_ai_response(question):
    question = question.lower()

    if "backpropagation" in question:
        return (
            "Backpropagation calculates gradients by applying the multivariable "
            "chain rule backward through the network. It starts from the loss "
            "and updates earlier weights to reduce prediction error."
        )

    if "gradient descent" in question:
        return (
            "Gradient descent updates model parameters in the direction that "
            "reduces the loss function. A learning rate that is too high can "
            "cause oscillation or divergence."
        )

    if "normalization" in question or "bcnf" in question:
        return (
            "Normalization reduces redundancy and improves database integrity. "
            "BCNF is stricter than 3NF because every determinant in a non-trivial "
            "functional dependency must be a superkey."
        )

    if "transformer" in question or "attention" in question:
        return (
            "Transformers use self-attention to determine how much each token "
            "should attend to every other token in a sequence."
        )

    if "python" in question:
        return (
            "Python is widely used in AI because of libraries such as NumPy, "
            "pandas, PyTorch, TensorFlow, and FastAPI."
        )

    return (
        "I can explain this concept, create a practice quiz, summarize the "
        "lesson, or identify likely knowledge gaps."
    )

def notifications_page():
    user = st.session_state.user

    st.title("Notifications")
    st.caption("Your latest learning updates, live classes, grades, and certificates.")

    connection = get_connection()

    try:
        notifications = pd.read_sql_query(
            """
            SELECT
                id,
                title,
                message,
                notification_type,
                is_read,
                created_at
            FROM notifications
            WHERE user_id = ?
            ORDER BY created_at DESC
            """,
            connection,
            params=(user["id"],)
        )

        unread_count = connection.execute(
            """
            SELECT COUNT(*) AS unread_count
            FROM notifications
            WHERE user_id = ?
              AND is_read = 0
            """,
            (user["id"],)
        ).fetchone()["unread_count"]
    finally:
        connection.close()

    if unread_count > 0:
        st.warning(f"You have {unread_count} unread notifications.")
    else:
        st.info("You have no unread notifications.")

    if notifications.empty:
        st.info("No notifications yet.")
        return

    for _, notification in notifications.iterrows():
        with st.container(border=True):
            notification_icon = {
                "live_class": "🔴",
                "recording": "🎥",
                "grade": "✅",
                "certificate": "🎓",
                "info": "🔔"
            }.get(
                notification["notification_type"],
                "🔔"
            )

            read_label = "Unread" if notification["is_read"] == 0 else "Read"

            st.markdown(
                f"{notification_icon} "
                f"**{notification['title']}**"
            )

            st.write(notification["message"])

            col1, col2 = st.columns([2, 1])

            with col1:
                st.caption(notification["created_at"])

            with col2:
                st.caption(read_label)

    connection = get_connection()

    try:
        connection.execute(
            """
            UPDATE follow_up_history
            SET read_at = CURRENT_TIMESTAMP
            WHERE student_id = ?
              AND read_at IS NULL
            """,
            (user["id"],)
        )
        connection.commit()
    finally:
        connection.close()

    if st.button("Mark all as read", use_container_width=True):
        connection = get_connection()
        connection.execute(
            """
            UPDATE notifications
            SET is_read = 1
            WHERE user_id = ?
            """,
            (user["id"],)
        )
        connection.commit()
        connection.close()

        st.success("All notifications marked as read.")
        st.rerun()

def progress_report_page():
    user = st.session_state.user

    st.title("Progress report")
    st.caption("Track your learning activity, assessments, attendance, and achievements.")

    connection = get_connection()

    try:
        course_progress = pd.read_sql_query(
            """
            SELECT
                c.id,
                c.title,
                c.category,
                e.progress
            FROM enrollments e
            JOIN courses c ON c.id = e.course_id
            WHERE e.student_id = ?
            ORDER BY c.title
            """,
            connection,
            params=(user["id"],)
        )

        lesson_completions = pd.read_sql_query(
            """
            SELECT
                c.title AS course,
                COUNT(lc.id) AS lessons_completed
            FROM lesson_completions lc
            JOIN lessons l ON l.id = lc.lesson_id
            JOIN courses c ON c.id = l.course_id
            WHERE lc.student_id = ?
            GROUP BY c.id, c.title
            ORDER BY c.title
            """,
            connection,
            params=(user["id"],)
        )

        assignments = pd.read_sql_query(
            """
            SELECT
                a.title,
                c.title AS course,
                a.due_date,
                a.points,
                s.status,
                s.grade
            FROM assignments a
            JOIN courses c ON c.id = a.course_id
            LEFT JOIN assignment_submissions s
                ON s.assignment_id = a.id
                AND s.student_id = ?
            WHERE EXISTS (
                SELECT 1
                FROM enrollments e
                WHERE e.course_id = a.course_id
                  AND e.student_id = ?
            )
            ORDER BY a.due_date ASC
            """,
            connection,
            params=(user["id"], user["id"])
        )

        quiz_attempts = pd.read_sql_query(
            """
            SELECT
                score,
                total_questions,
                completed_at
            FROM quiz_attempts
            WHERE student_id = ?
              AND total_questions > 0
            ORDER BY completed_at DESC
            """,
            connection,
            params=(user["id"],)
        )

        attendance = pd.read_sql_query(
            """
            SELECT
                lc.title,
                lcp.joined_at
            FROM live_class_participants lcp
            JOIN live_classes lc ON lc.id = lcp.live_class_id
            WHERE lcp.student_id = ?
            ORDER BY lcp.joined_at DESC
            """,
            connection,
            params=(user["id"],)
        )

        certificates = pd.read_sql_query(
            """
            SELECT
                c.title,
                cert.credential_id,
                cert.grade,
                cert.issued_at
            FROM certificates cert
            JOIN courses c ON c.id = cert.course_id
            WHERE cert.student_id = ?
            ORDER BY cert.issued_at DESC
            """,
            connection,
            params=(user["id"],)
        )
    finally:
        connection.close()

    average_score = None

    if not quiz_attempts.empty:
        average_score = round(
            (
                quiz_attempts["score"]
                / quiz_attempts["total_questions"]
                * 100
            ).mean()
        )

    report1, report2, report3, report4 = st.columns(4)

    report1.metric(
        "Enrolled courses",
        len(course_progress)
    )

    report2.metric(
        "Lessons completed",
        int(lesson_completions["lessons_completed"].sum())
        if not lesson_completions.empty
        else 0
    )

    report3.metric(
        "Assignments submitted",
        int((assignments["status"] == "submitted").sum())
    )

    report4.metric(
        "Average quiz score",
        f"{average_score}%" if average_score is not None else "Not taken"
    )

    st.divider()
    st.subheader("Course progress")

    if course_progress.empty:
        st.info("Enroll in a course to see your progress.")
    else:
        for _, course in course_progress.iterrows():
            with st.container(border=True):
                st.markdown(f"**{course['title']}**")
                st.caption(course["category"])

                progress = max(
                    0,
                    min(100, int(course["progress"]))
                )

                st.progress(progress / 100)
                st.caption(f"{progress}% complete")

    st.divider()
    st.subheader("Assignments")

    if assignments.empty:
        st.info("No assignments available for your enrolled courses.")
    else:
        for _, assignment in assignments.iterrows():
            with st.container(border=True):
                st.markdown(f"**{assignment['title']}**")
                st.caption(assignment["course"])

                status = assignment["status"] or "Not submitted"

                st.write(f"Status: **{status.title()}**")
                st.caption(f"Due: {assignment['due_date']}")
                st.caption(f"Points: {assignment['points']}")

                if assignment["grade"] is not None:
                    st.success(f"Grade: {assignment['grade']}")

    st.divider()
    st.subheader("Live class attendance")

    if attendance.empty:
        st.info("You have not joined any live classes yet.")
    else:
        for _, class_attendance in attendance.iterrows():
            with st.container(border=True):
                st.markdown(f"🎥 **{class_attendance['title']}**")
                st.caption(
                    f"Joined: {class_attendance['joined_at']}"
                )

    st.divider()
    st.subheader("Certificates")

    if certificates.empty:
        st.info("No certificates earned yet.")
    else:
        for _, certificate in certificates.iterrows():
            with st.container(border=True):
                st.markdown(f"🎓 **{certificate['title']}**")
                st.caption(
                    f"Credential: {certificate['credential_id']}"
                )
                st.caption(f"Grade: {certificate['grade']}")
                st.caption(f"Issued: {certificate['issued_at']}")

def instructor_analytics_page():
    user = st.session_state.user

    st.title("Instructor analytics")
    st.caption("Track student progress, submissions, quiz performance, and live-class attendance.")

    connection = get_connection()

    try:
        courses = pd.read_sql_query(
            """
            SELECT
                id,
                title,
                category
            FROM courses
            WHERE instructor_id = ?
            ORDER BY title
            """,
            connection,
            params=(user["id"],)
        )

        enrollments = pd.read_sql_query(
            """
            SELECT
                c.title AS course,
                e.progress,
                e.enrolled_at
            FROM enrollments e
            JOIN courses c ON c.id = e.course_id
            WHERE c.instructor_id = ?
            ORDER BY c.title, e.progress DESC
            """,
            connection,
            params=(user["id"],)
        )

        submissions = pd.read_sql_query(
            """
            SELECT
                c.title AS course,
                a.title AS assignment,
                s.grade,
                s.submitted_at,
                CASE
                    WHEN s.submitted_at IS NOT NULL
                    THEN 'submitted'
                    ELSE 'not_submitted'
                END AS status
            FROM assignment_submissions s
            JOIN assignments a ON a.id = s.assignment_id
            JOIN courses c ON c.id = a.course_id
            WHERE c.instructor_id = ?
            ORDER BY s.submitted_at DESC
            """,
            connection,
            params=(user["id"],)
        )

        quiz_attempts = pd.read_sql_query(
            """
            SELECT
                c.title AS course,
                qa.score,
                qa.total_questions,
                qa.submitted_at
            FROM quiz_attempts qa
            JOIN quizzes q ON q.id = qa.quiz_id
            JOIN courses c ON c.id = q.course_id
            WHERE c.instructor_id = ?
              AND qa.total_questions > 0
            ORDER BY qa.id DESC
            """,
            connection,
            params=(user["id"],)
        )

        lesson_insights = pd.read_sql_query(
            """
            SELECT
                c.id AS course_id,
                COUNT(lc.id) AS lessons_completed
            FROM lesson_completions lc
            JOIN lessons l ON l.id = lc.lesson_id
            JOIN courses c ON c.id = l.course_id
            WHERE c.instructor_id = ?
            GROUP BY c.id
            """,
            connection,
            params=(user["id"],)
        )

        assignment_insights = pd.read_sql_query(
            """
            SELECT
                c.id AS course_id,
                COUNT(s.id) AS total_submissions,
                AVG(s.grade) AS average_grade
            FROM assignment_submissions s
            JOIN assignments a ON a.id = s.assignment_id
            JOIN courses c ON c.id = a.course_id
            WHERE c.instructor_id = ?
              AND s.submitted_at IS NOT NULL
            GROUP BY c.id
            """,
            connection,
            params=(user["id"],)
        )

        quiz_insights = pd.read_sql_query(
            """
            SELECT
                c.id AS course_id,
                COUNT(qa.id) AS total_attempts,
                SUM(
                    CASE
                        WHEN qa.score >= qa.total_questions * 0.6
                        THEN 1
                        ELSE 0
                    END
                ) AS passed_attempts
            FROM quiz_attempts qa
            JOIN quizzes q ON q.id = qa.quiz_id
            JOIN courses c ON c.id = q.course_id
            WHERE c.instructor_id = ?
              AND qa.total_questions > 0
            GROUP BY c.id
            """,
            connection,
            params=(user["id"],)
        )

        attendance = pd.read_sql_query(
            """
            SELECT
                c.title AS course,
                lc.title AS live_class,
                lcp.user_id,
                u.full_name AS student_name,
                lcp.role,
                lcp.joined_at,
                lcp.left_at
            FROM live_class_participants lcp
            JOIN live_classes lc ON lc.id = lcp.live_class_id
            JOIN courses c ON c.id = lc.course_id
            JOIN users u ON u.id = lcp.user_id
            WHERE c.instructor_id = ?
            ORDER BY lcp.joined_at DESC
            """,
            connection,
            params=(user["id"],)
        )

    finally:
        connection.close()

    total_students = enrollments["course"].nunique()
    average_progress = 0

    if not enrollments.empty:
        average_progress = round(enrollments["progress"].mean())

    submitted_count = int(
        submissions["submitted_at"].notna().sum()
    )

    average_quiz_score = None

    if not quiz_attempts.empty:
        average_quiz_score = round(
            (
                quiz_attempts["score"]
                / quiz_attempts["total_questions"]
                * 100
            ).mean()
        )

    analytics1, analytics2, analytics3, analytics4 = st.columns(4)

    analytics1.metric(
        "Enrolled students",
        len(enrollments)
    )

    analytics2.metric(
        "Average progress",
        f"{average_progress}%"
    )

    analytics3.metric(
        "Assignment submissions",
        submitted_count
    )

    analytics4.metric(
        "Average quiz score",
        f"{average_quiz_score}%"
        if average_quiz_score is not None
        else "No quiz attempts"
    )

    st.divider()
    st.subheader("Course performance")

    if courses.empty:
        st.info("Create a course to see analytics.")
        return

    for _, course in courses.iterrows():
        course_enrollments = enrollments[
            enrollments["course"] == course["title"]
        ]

        course_average_progress = 0

        if not course_enrollments.empty:
            course_average_progress = round(
                course_enrollments["progress"].mean()
            )

        course_lessons = lesson_insights[
            lesson_insights["course_id"] == course["id"]
        ]

        course_assignments = assignment_insights[
            assignment_insights["course_id"] == course["id"]
        ]

        course_quizzes = quiz_insights[
            quiz_insights["course_id"] == course["id"]
        ]

        lessons_completed = (
            int(course_lessons["lessons_completed"].iloc[0])
            if not course_lessons.empty
            else 0
        )

        total_submissions = (
            int(course_assignments["total_submissions"].iloc[0])
            if not course_assignments.empty
            else 0
        )

        average_grade = (
            round(course_assignments["average_grade"].iloc[0])
            if not course_assignments.empty
            and course_assignments["average_grade"].iloc[0] is not None
            else None
        )

        total_attempts = (
            int(course_quizzes["total_attempts"].iloc[0])
            if not course_quizzes.empty
            else 0
        )

        passed_attempts = (
            int(course_quizzes["passed_attempts"].iloc[0])
            if not course_quizzes.empty
            else 0
        )

        quiz_pass_rate = (
            round(passed_attempts / total_attempts * 100)
            if total_attempts > 0
            else None
        )

        with st.container(border=True):
            st.markdown(f"**{course['title']}**")
            st.caption(course["category"])

            st.progress(course_average_progress / 100)
            st.caption(
                f"{course_average_progress}% average completion"
            )

            insight1, insight2, insight3, insight4 = st.columns(4)

            insight1.metric(
                "Lessons completed",
                lessons_completed
            )

            insight2.metric(
                "Submissions",
                total_submissions
            )

            insight3.metric(
                "Average grade",
                average_grade if average_grade is not None else "Not graded"
            )

            insight4.metric(
                "Quiz pass rate",
                f"{quiz_pass_rate}%" if quiz_pass_rate is not None else "No attempts"
            )

            st.caption(
                f"{len(course_enrollments)} enrolled students"
            )

            if course_average_progress < 50:
                st.warning(
                    "Students may need follow-up: average completion is below 50%."
                )

    st.divider()
    st.subheader("Recent submissions")

    if submissions.empty:
        st.info("No assignment submissions yet.")
    else:
        for _, submission in submissions.head(10).iterrows():
            with st.container(border=True):
                st.markdown(f"**{submission['assignment']}**")
                st.caption(submission["course"])

                status = (
                    "Submitted"
                    if submission["submitted_at"] is not None
                    else "Not submitted"
                )

                st.write(f"Status: **{status}**")

                if submission["grade"] is not None:
                    st.success(
                        f"Grade: {submission['grade']}"
                    )

                st.caption(
                    f"Submitted: {submission['submitted_at']}"
                )

    st.divider()
    st.subheader("Live class attendance")

    if attendance.empty:
        st.info("No live-class attendance recorded yet.")
    else:
        for _, attendance_record in attendance.head(10).iterrows():
            with st.container(border=True):
                st.markdown(
                    f"🎥 **{attendance_record['live_class']}**"
                )
                st.caption(attendance_record["course"])
                st.caption(
                    f"Student: {attendance_record['student_name']}"
                )
                st.caption(
                    f"Role: {attendance_record['role'].title()}"
                )
                st.caption(
                    f"Joined: {attendance_record['joined_at']}"
                )

                if attendance_record["left_at"] is not None:
                    st.caption(
                        f"Left: {attendance_record['left_at']}"
                    )
    st.divider()
    st.subheader("Students needing follow-up")
    st.caption(
        "Students with low progress, missing submissions, or low quiz scores."
    )

    connection = get_connection()

    try:
        follow_up_students = pd.read_sql_query(
            """
            SELECT DISTINCT
                u.id AS student_id,
                u.full_name AS student_name,
                c.id AS course_id,
                c.title AS course,
                e.progress
            FROM enrollments e
            JOIN users u ON u.id = e.student_id
            JOIN courses c ON c.id = e.course_id
            WHERE c.instructor_id = ?
              AND e.progress < 50
            ORDER BY e.progress ASC
            """,
            connection,
            params=(user["id"],)
        )

        missing_submissions = pd.read_sql_query(
            """
            SELECT
                u.full_name AS student_name,
                c.title AS course,
                a.title AS assignment,
                a.due_date
            FROM assignments a
            JOIN courses c ON c.id = a.course_id
            JOIN enrollments e ON e.course_id = a.course_id
            JOIN users u ON u.id = e.student_id
            LEFT JOIN assignment_submissions s
                ON s.assignment_id = a.id
                AND s.student_id = e.student_id
            WHERE c.instructor_id = ?
              AND s.id IS NULL
            ORDER BY u.full_name, a.due_date
            """,
            connection,
            params=(user["id"],)
        )

        low_quiz_scores = pd.read_sql_query(
            """
            SELECT
                u.full_name AS student_name,
                c.title AS course,
                q.title AS quiz,
                qa.score,
                qa.total_questions
            FROM quiz_attempts qa
            JOIN quizzes q ON q.id = qa.quiz_id
            JOIN courses c ON c.id = q.course_id
            JOIN users u ON u.id = qa.student_id
            WHERE c.instructor_id = ?
              AND qa.total_questions > 0
              AND qa.score < qa.total_questions * 0.6
            ORDER BY qa.score ASC
            """,
            connection,
            params=(user["id"],)
        )
    finally:
        connection.close()

    if (
        follow_up_students.empty
        and missing_submissions.empty
        and low_quiz_scores.empty
    ):
        st.success("No students currently need follow-up.")
        return

    follow_up_column, missing_column = st.columns(2)

    with follow_up_column:
        st.caption("Low course progress")

        if follow_up_students.empty:
            st.info("No students have low progress.")
        else:
            for _, student in follow_up_students.iterrows():
                with st.container(border=True):
                    st.markdown(
                        f"**{student['student_name']}**"
                    )
                    st.caption(student["course"])

                    progress = max(
                        0,
                        min(100, int(student["progress"]))
                    )

                    st.progress(progress / 100)
                    st.caption(f"{progress}% complete")

    with missing_column:
        st.caption("Missing assignments")

        if missing_submissions.empty:
            st.info("No missing assignments found.")
        else:
            for _, missing in missing_submissions.head(10).iterrows():
                with st.container(border=True):
                    st.markdown(
                        f"**{missing['student_name']}**"
                    )
                    st.caption(missing["course"])
                    st.write(
                        f"Missing: {missing['assignment']}"
                    )
                    st.caption(
                        f"Due: {missing['due_date']}"
                    )

    st.divider()
    st.subheader("Low quiz scores")

    if low_quiz_scores.empty:
        st.info("No low quiz scores found.")
    else:
        for _, quiz_score in low_quiz_scores.head(10).iterrows():
            with st.container(border=True):
                st.markdown(
                    f"**{quiz_score['student_name']}**"
                )
                st.caption(quiz_score["course"])
                st.write(
                    f"Quiz: {quiz_score['quiz']}"
                )

                percentage = round(
                    quiz_score["score"]
                    / quiz_score["total_questions"]
                    * 100
                )

                st.warning(f"Score: {percentage}%")

    st.divider()
    st.subheader("Instructor action center")
    st.caption(
        "Send follow-up reminders to individual students or entire courses."
    )

    action_type = st.radio(
        "Choose an action",
        [
            "Send reminder to one student",
            "Send reminder to all students in a course"
        ],
        horizontal=True
    )

    if action_type == "Send reminder to one student":
        student_options = follow_up_students.to_dict("records")

        if not student_options:
            st.info(
                "No students currently have low progress."
            )
        else:
            selected_student = st.selectbox(
                "Select student",
                student_options,
                format_func=lambda student: (
                    f"{student['student_name']} — "
                    f"{student['course']} "
                    f"({student['progress']}%)"
                )
            )

            reminder_message = st.text_area(
                "Follow-up message",
                value=(
                    "Your course progress is currently low. "
                    "Please complete the remaining lessons and "
                    "submit any pending assignments."
                )
            )

            if st.button(
                "Send follow-up notification",
                use_container_width=True
            ):
                create_notification(
                    selected_student["student_id"],
                    "Instructor follow-up",
                    reminder_message,
                    "info"
                )

                connection = get_connection()
                connection.execute(
                    """
                    INSERT INTO follow_up_history
                    (instructor_id, student_id, course_id, message)
                    VALUES (?, ?, ?, ?)
                    """,
                    (
                        user["id"],
                        selected_student["student_id"],
                        selected_student["course_id"],
                        reminder_message
                    )
                )
                connection.commit()
                connection.close()

                st.success(
                    f"Follow-up notification sent to "
                    f"{selected_student['student_name']}."
                )

    else:
        course_options = courses.to_dict("records")

        if not course_options:
            st.info("You have not created any courses yet.")
        else:
            selected_course = st.selectbox(
                "Select course",
                course_options,
                format_func=lambda course: course["title"]
            )

            reminder_message = st.text_area(
                "Course reminder message",
                value=(
                    "Please continue your course progress and "
                    "complete any pending lessons or assignments."
                )
            )

            if st.button(
                "Send course reminder",
                use_container_width=True
            ):
                course_students = enrollments[
                    enrollments["course"] == selected_course["title"]
                ]

                if course_students.empty:
                    st.warning(
                        "No students are enrolled in this course."
                    )
                else:
                    connection = get_connection()


                    enrolled_students = connection.execute(
                        """
                        SELECT student_id
                        FROM enrollments
                        WHERE course_id = ?
                        """,
                        (selected_course["id"],)
                    ).fetchall()


                    for student in enrolled_students:
                        create_notification(
                            student["student_id"],
                            "Course reminder",
                            reminder_message,
                            "info"
                        )

                        connection.execute(
                            """
                            INSERT INTO follow_up_history
                            (instructor_id, student_id, course_id, message)
                            VALUES (?, ?, ?, ?)
                            """,
                            (
                                user["id"],
                                student["student_id"],
                                selected_course["id"],
                                reminder_message
                            )
                        )

                    connection.commit()

                    st.success(
                        f"Reminder sent to "
                        f"{len(enrolled_students)} students."
                    )
                    connection.close()

    st.divider()
    st.subheader("Follow-up history")
    st.caption(
        "Reminders you have sent to students."
    )

    connection = get_connection()

    try:
        follow_up_history = pd.read_sql_query(
            """
            SELECT
                fh.id,
                u.full_name AS student_name,
                c.title AS course,
                fh.message,
                fh.sent_at,
                fh.read_at
            FROM follow_up_history fh
            JOIN users u ON u.id = fh.student_id
            LEFT JOIN courses c ON c.id = fh.course_id
            WHERE fh.instructor_id = ?
            ORDER BY fh.sent_at DESC
            """,
            connection,
            params=(user["id"],)
        )
    finally:
        connection.close()

    if follow_up_history.empty:
        st.info("No follow-up reminders have been sent yet.")
    else:
        for _, follow_up in follow_up_history.iterrows():
            with st.container(border=True):
                st.markdown(
                    f"**{follow_up['student_name']}**"
                )

                if follow_up["course"] is not None:
                    st.caption(follow_up["course"])

                st.write(follow_up["message"])
                st.caption(f"Sent: {follow_up['sent_at']}")

                if follow_up["read_at"] is not None:
                    st.success("Read by student")
                else:
                    st.warning("Not read yet")

def assignment_submission_page():
    user = st.session_state.user

    st.title("Assignment submissions")
    st.caption("Upload your assignment files and track instructor feedback.")

    connection = get_connection()

    try:
        assignments = pd.read_sql_query(
            """
            SELECT
                a.id,
                a.title,
                a.description,
                a.due_date,
                a.points,
                c.title AS course,
                s.id AS submission_id,
                s.filename,
                s.submitted_at,
                s.grade,
                s.feedback,
                s.graded_at
            FROM assignments a
            JOIN courses c ON c.id = a.course_id
            LEFT JOIN assignment_submissions s
                ON s.assignment_id = a.id
                AND s.student_id = ?
            WHERE EXISTS (
                SELECT 1
                FROM enrollments e
                WHERE e.course_id = a.course_id
                  AND e.student_id = ?
            )
            ORDER BY a.due_date ASC
            """,
            connection,
            params=(user["id"], user["id"])
        )
    finally:
        connection.close()

    if assignments.empty:
        st.info("No assignments are available for your enrolled courses.")
        return

    for _, assignment in assignments.iterrows():
        with st.container(border=True):
            st.subheader(assignment["title"])
            st.caption(assignment["course"])

            st.write(assignment["description"])

            col1, col2 = st.columns(2)

            with col1:
                st.caption(f"Due: {assignment['due_date']}")

            with col2:
                st.caption(f"Points: {assignment['points']}")

            if assignment["submission_id"] is not None:
                st.success(
                    f"Submitted on {assignment['submitted_at']}"
                )
                st.caption(
                    f"Uploaded file: {assignment['filename']}"
                )

                if assignment["grade"] is not None:
                    st.success(
                        f"Grade: {assignment['grade']} / "
                        f"{assignment['points']}"
                    )

                if assignment["feedback"]:
                    st.info(
                        f"Instructor feedback: "
                        f"{assignment['feedback']}"
                    )

                st.caption("You can upload a new file to resubmit.")

            uploaded_file = st.file_uploader(
                "Upload assignment file",
                type=[
                    "pdf", "doc", "docx", "txt",
                    "png", "jpg", "jpeg", "zip"
                ],
                key=f"assignment_upload_{assignment['id']}"
            )

            if st.button(
                "Submit assignment",
                key=f"assignment_submit_{assignment['id']}"
            ):
                if uploaded_file is None:
                    st.warning(
                        "Please choose a file before submitting."
                    )
                else:
                    safe_extension = os.path.splitext(
                        uploaded_file.name
                    )[1]

                    saved_filename = (
                        f"{user['id']}_"
                        f"{assignment['id']}_"
                        f"{uuid.uuid4().hex[:8]}"
                        f"{safe_extension}"
                    )

                    file_path = os.path.join(
                        UPLOAD_FOLDER,
                        saved_filename
                    )

                    with open(file_path, "wb") as file:
                        file.write(uploaded_file.getbuffer())

                    connection = get_connection()

                    if assignment["submission_id"] is not None:
                        connection.execute(
                            """
                            UPDATE assignment_submissions
                            SET filename = ?,
                                submitted_at = CURRENT_TIMESTAMP,
                                grade = NULL,
                                feedback = '',
                                graded_at = NULL
                            WHERE id = ?
                            """,
                            (
                                saved_filename,
                                assignment["submission_id"]
                            )
                        )
                    else:
                        connection.execute(
                            """
                            INSERT INTO assignment_submissions
                            (assignment_id, student_id, filename)
                            VALUES (?, ?, ?)
                            """,
                            (
                                assignment["id"],
                                user["id"],
                                saved_filename
                            )
                        )

                    connection.commit()
                    connection.close()

                    st.success("Assignment submitted successfully.")
                    st.rerun()

def assignment_grading_page():
    user = st.session_state.user

    st.title("Assignment grading")
    st.caption("Review student submissions, assign grades, and provide feedback.")

    connection = get_connection()

    try:
        submissions = pd.read_sql_query(
            """
            SELECT
                s.id,
                s.filename,
                s.submitted_at,
                s.grade,
                s.feedback,
                s.graded_at,
                u.full_name AS student_name,
                u.id AS student_id,
                a.title AS assignment,
                a.points,
                c.title AS course
            FROM assignment_submissions s
            JOIN users u ON u.id = s.student_id
            JOIN assignments a ON a.id = s.assignment_id
            JOIN courses c ON c.id = a.course_id
            WHERE c.instructor_id = ?
            ORDER BY s.submitted_at DESC
            """,
            connection,
            params=(user["id"],)
        )
    finally:
        connection.close()

    if submissions.empty:
        st.info("No assignment submissions have been received yet.")
        return

    for _, submission in submissions.iterrows():
        with st.container(border=True):
            st.subheader(submission["assignment"])
            st.caption(submission["course"])

            st.write(f"Student: **{submission['student_name']}**")
            st.caption(f"Submitted: {submission['submission_at'] if False else submission['submitted_at']}")
            st.caption(f"Maximum points: {submission['points']}")

            file_path = os.path.join(
                UPLOAD_FOLDER,
                submission["filename"]
            )

            if os.path.exists(file_path):
                with open(file_path, "rb") as file:
                    file_data = file.read()

                st.download_button(
                    "Download submission",
                    data=file_data,
                    file_name=submission["filename"],
                    key=f"download_submission_{submission['id']}"
                )
            else:
                st.warning(
                    "The submitted file could not be found on the server."
                )

            current_grade = (
                int(submission["grade"])
                if submission["grade"] is not None
                else 0
            )

            grade = st.number_input(
                "Grade",
                min_value=0,
                max_value=int(submission["points"]),
                value=current_grade,
                key=f"grade_{submission['id']}"
            )

            feedback = st.text_area(
                "Feedback",
                value=submission["feedback"] or "",
                key=f"feedback_{submission['id']}"
            )

            if st.button(
                "Save grade and feedback",
                key=f"save_grade_{submission['id']}"
            ):
                connection = get_connection()
                connection.execute(
                    """
                    UPDATE assignment_submissions
                    SET grade = ?,
                        feedback = ?,
                        graded_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                    """,
                    (
                        grade,
                        feedback,
                        submission["id"]
                    )
                )
                connection.commit()
                connection.close()

                create_notification(
                    submission["student_id"],
                    "Assignment graded",
                    (
                        f"Your submission for "
                        f"{submission['assignment']} has been graded."
                    ),
                    "grade"
                )

                st.success("Grade and feedback saved.")
                st.rerun()

def quiz_builder_page():
    user = st.session_state.user

    st.title("Quiz builder")
    st.caption("Create quizzes and add multiple-choice questions for your courses.")

    connection = get_connection()

    try:
        courses = pd.read_sql_query(
            """
            SELECT
                id,
                title
            FROM courses
            WHERE instructor_id = ?
            ORDER BY title
            """,
            connection,
            params=(user["id"],)
        )

        quizzes = pd.read_sql_query(
            """
            SELECT
                q.id,
                q.title,
                c.title AS course,
                COUNT(qq.id) AS question_count
            FROM quizzes q
            JOIN courses c ON c.id = q.course_id
            LEFT JOIN quiz_questions qq ON qq.quiz_id = q.id
            WHERE c.instructor_id = ?
            GROUP BY q.id, q.title, c.title
            ORDER BY q.id DESC
            """,
            connection,
            params=(user["id"],)
        )
    finally:
        connection.close()

    if courses.empty:
        st.info("Create a course before creating a quiz.")
        return

    st.subheader("Create a new quiz")

    with st.form("create_quiz_form"):
        selected_course = st.selectbox(
            "Course",
            courses.to_dict("records"),
            format_func=lambda course: course["title"]
        )

        quiz_title = st.text_input("Quiz title")

        submitted = st.form_submit_button("Create quiz")

        if submitted:
            if not quiz_title.strip():
                st.warning("Please enter a quiz title.")
            else:
                connection = get_connection()
                connection.execute(
                    """
                    INSERT INTO quizzes
                    (course_id, title)
                    VALUES (?, ?)
                    """,
                    (
                        selected_course["id"],
                        quiz_title.strip()
                    )
                )
                connection.commit()
                connection.close()

                st.success("Quiz created successfully.")
                st.rerun()

    st.divider()
    st.subheader("Your quizzes")

    if quizzes.empty:
        st.info("No quizzes have been created yet.")
    else:
        for _, quiz in quizzes.iterrows():
            with st.container(border=True):
                st.markdown(f"**{quiz['title']}**")
                st.caption(quiz["course"])
                st.caption(
                    f"{quiz['question_count']} questions"
                )

    st.divider()
    st.subheader("Add a question")

    if quizzes.empty:
        st.info("Create a quiz before adding questions.")
        return

    selected_quiz = st.selectbox(
        "Select quiz",
        quizzes.to_dict("records"),
        format_func=lambda quiz: (
            f"{quiz['title']} — {quiz['course']}"
        )
    )

    with st.form("add_question_form"):
        question_text = st.text_area("Question")

        option_a = st.text_input("Option A")
        option_b = st.text_input("Option B")
        option_c = st.text_input("Option C")
        option_d = st.text_input("Option D")

        correct_option = st.selectbox(
            "Correct answer",
            ["A", "B", "C", "D"]
        )

        question_submitted = st.form_submit_button(
            "Add question"
        )

        if question_submitted:
            if not question_text.strip():
                st.warning("Please enter the question.")
            elif not option_a.strip():
                st.warning("Please enter Option A.")
            elif not option_b.strip():
                st.warning("Please enter Option B.")
            elif not option_c.strip():
                st.warning("Please enter Option C.")
            elif not option_d.strip():
                st.warning("Please enter Option D.")
            else:
                connection = get_connection()
                connection.execute(
                    """
                    INSERT INTO quiz_questions
                    (
                        quiz_id,
                        question_text,
                        option_a,
                        option_b,
                        option_c,
                        option_d,
                        correct_option
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        selected_quiz["id"],
                        question_text.strip(),
                        option_a.strip(),
                        option_b.strip(),
                        option_c.strip(),
                        option_d.strip(),
                        correct_option
                    )
                )
                connection.commit()
                connection.close()

                st.success("Question added successfully.")
                st.rerun()

def quiz_page():
    user = st.session_state.user

    st.title("Quizzes")
    st.caption("Take quizzes from your enrolled courses and track your scores.")

    connection = get_connection()

    try:
        quizzes = pd.read_sql_query(
            """
            SELECT
                q.id,
                q.title,
                c.title AS course,
                COUNT(qq.id) AS question_count
            FROM quizzes q
            JOIN courses c ON c.id = q.course_id
            LEFT JOIN quiz_questions qq ON qq.quiz_id = q.id
            WHERE EXISTS (
                SELECT 1
                FROM enrollments e
                WHERE e.course_id = q.course_id
                  AND e.student_id = ?
            )
            GROUP BY q.id, q.title, c.title
            ORDER BY q.id DESC
            """,
            connection,
            params=(user["id"],)
        )
    finally:
        connection.close()

    if quizzes.empty:
        st.info("No quizzes are available for your enrolled courses.")
        return

    selected_quiz = st.selectbox(
        "Select quiz",
        quizzes.to_dict("records"),
        format_func=lambda quiz: (
            f"{quiz['title']} — {quiz['course']} "
            f"({quiz['question_count']} questions)"
        )
    )

    if selected_quiz["question_count"] == 0:
        st.info(
            "This quiz does not have any questions yet."
        )
        return

    connection = get_connection()

    try:
        questions = pd.read_sql_query(
            """
            SELECT
                id,
                question_text,
                option_a,
                option_b,
                option_c,
                option_d,
                correct_option
            FROM quiz_questions
            WHERE quiz_id = ?
            ORDER BY id
            """,
            connection,
            params=(selected_quiz["id"],)
        )
    finally:
        connection.close()

    st.subheader(selected_quiz["title"])
    st.caption(selected_quiz["course"])

    answers = {}

    with st.form("quiz_form"):
        for _, question in questions.iterrows():
            st.markdown(f"**{question['question_text']}**")

            answers[question["id"]] = st.radio(
                "Choose your answer",
                ["A", "B", "C", "D"],
                format_func=lambda option: {
                    "A": question["option_a"],
                    "B": question["option_b"],
                    "C": question["option_c"],
                    "D": question["option_d"]
                }[option],
                key=f"quiz_question_{question['id']}",
                label_visibility="collapsed"
            )

        submitted = st.form_submit_button(
            "Submit quiz",
            use_container_width=True
        )

    if submitted:
        score = 0

        for _, question in questions.iterrows():
            if answers[question["id"]] == question["correct_option"]:
                score += 1

        total_questions = len(questions)

        connection = get_connection()
        connection.execute(
            """
            INSERT INTO quiz_attempts
            (quiz_id, student_id, score, total_questions)
            VALUES (?, ?, ?, ?)
            """,
            (
                selected_quiz["id"],
                user["id"],
                score,
                total_questions
            )
        )
        connection.commit()
        connection.close()

        percentage = round(
            score / total_questions * 100
        )

        if percentage >= 60:
            st.success(
                f"Quiz submitted! You scored {score} out of "
                f"{total_questions} ({percentage}%)."
            )
        else:
            st.warning(
                f"Quiz submitted. You scored {score} out of "
                f"{total_questions} ({percentage}%)."
            )

        st.info(
            "Your quiz attempt has been saved. "
            "Your instructor can see the result in analytics."
        )

    st.divider()
    st.subheader("Your quiz results")

    connection = get_connection()

    try:
        quiz_results = pd.read_sql_query(
            """
            SELECT
                qa.id,
                q.title AS quiz,
                c.title AS course,
                qa.score,
                qa.total_questions,
                qa.submitted_at
            FROM quiz_attempts qa
            JOIN quizzes q ON q.id = qa.quiz_id
            JOIN courses c ON c.id = q.course_id
            WHERE qa.student_id = ?
              AND qa.total_questions > 0
            ORDER BY qa.id DESC
            """,
            connection,
            params=(user["id"],)
        )
    finally:
        connection.close()

    if quiz_results.empty:
        st.info("You have not taken any quizzes yet.")
    else:
        for _, result in quiz_results.iterrows():
            with st.container(border=True):
                st.markdown(f"**{result['quiz']}**")
                st.caption(result["course"])

                percentage = round(
                    result["score"]
                    / result["total_questions"]
                    * 100
                )

                result1, result2, result3 = st.columns(3)

                result1.metric(
                    "Score",
                    f"{result['score']} / "
                    f"{result['total_questions']}"
                )

                result2.metric(
                    "Percentage",
                    f"{percentage}%"
                )

                result3.metric(
                    "Result",
                    "Passed" if percentage >= 60 else "Needs improvement"
                )

                st.caption(
                    f"Submitted: {result['submitted_at']}"
                )

def student_enrollment_management_page():
    user = st.session_state.user

    st.title("Student enrollment management")
    st.caption("View enrolled students, track progress, send reminders, and manage enrollments.")

    connection = get_connection()

    try:
        courses = pd.read_sql_query(
            """
            SELECT
                id,
                title
            FROM courses
            WHERE instructor_id = ?
            ORDER BY title
            """,
            connection,
            params=(user["id"],)
        )
    finally:
        connection.close()

    if courses.empty:
        st.info("Create a course before managing student enrollments.")
        return

    selected_course = st.selectbox(
        "Select course",
        courses.to_dict("records"),
        format_func=lambda course: course["title"]
    )

    connection = get_connection()

    try:
        enrolled_students = pd.read_sql_query(
            """
            SELECT
                e.id AS enrollment_id,
                u.id AS student_id,
                u.full_name AS student_name,
                u.email,
                e.progress,
                e.enrolled_at
            FROM enrollments e
            JOIN users u ON u.id = e.student_id
            WHERE e.course_id = ?
            ORDER BY e.progress DESC, u.full_name
            """,
            connection,
            params=(selected_course["id"],)
        )
    finally:
        connection.close()

    if enrolled_students.empty:
        st.info("No students are enrolled in this course yet.")
        return

    st.subheader(f"Students enrolled in {selected_course['title']}")

    average_progress = round(
        enrolled_students["progress"].mean()
    )

    metric1, metric2, metric3 = st.columns(3)

    metric1.metric(
        "Enrolled students",
        len(enrolled_students)
    )

    metric2.metric(
        "Average progress",
        f"{average_progress}%"
    )

    metric3.metric(
        "Students below 50%",
        int((enrolled_students["progress"] < 50).sum())
    )

    st.divider()

    for _, student in enrolled_students.iterrows():
        with st.container(border=True):
            col1, col2 = st.columns([3, 1])

            with col1:
                st.markdown(f"**{student['student_name']}**")
                st.caption(student["email"])
                st.caption(
                    f"Enrolled: {student['enrolled_at']}"
                )

                progress = max(
                    0,
                    min(100, int(student["progress"]))
                )

                st.progress(progress / 100)
                st.caption(f"{progress}% complete")

            with col2:
                if st.button(
                    "Send reminder",
                    key=f"reminder_{student['enrollment_id']}"
                ):
                    create_notification(
                        student["student_id"],
                        "Course reminder",
                        (
                            f"Please continue your progress in "
                            f"{selected_course['title']} and complete "
                            f"any pending lessons or assignments."
                        ),
                        "info"
                    )

                    st.success(
                        f"Reminder sent to "
                        f"{student['student_name']}."
                    )

                if st.button(
                    "Remove enrollment",
                    key=f"remove_{student['enrollment_id']}"
                ):
                    connection = get_connection()
                    connection.execute(
                        """
                        DELETE FROM enrollments
                        WHERE id = ?
                        """,
                        (student["enrollment_id"],)
                    )
                    connection.commit()
                    connection.close()

                    st.success(
                        f"{student['student_name']} has been removed "
                        f"from {selected_course['title']}."
                    )
                    st.rerun()

    st.divider()
    st.subheader("Send a course-wide reminder")

    reminder_message = st.text_area(
        "Reminder message",
        value=(
            f"Please continue your progress in "
            f"{selected_course['title']} and complete any pending "
            f"lessons or assignments."
        )
    )

    if st.button(
        "Send reminder to all students",
        use_container_width=True
    ):
        connection = get_connection()

        students = connection.execute(
            """
            SELECT student_id
            FROM enrollments
            WHERE course_id = ?
            """,
            (selected_course["id"],)
        ).fetchall()

        for student in students:
            create_notification(
                student["student_id"],
                "Course reminder",
                reminder_message,
                "info"
            )

        connection.commit()
        connection.close()

        st.success(
            f"Reminder sent to {len(students)} students."
        )

def admin_user_management_page():
    user = st.session_state.user

    st.title("Admin user management")
    st.caption("View, search, and manage all NEXUS LMS users.")

    connection = get_connection()

    try:
        users = pd.read_sql_query(
            """
            SELECT
                id,
                full_name,
                email,
                role,
                created_at
            FROM users
            ORDER BY created_at DESC
            """,
            connection
        )
    finally:
        connection.close()

    total_users = len(users)
    total_students = int((users["role"] == "student").sum())
    total_instructors = int((users["role"] == "instructor").sum())
    total_admins = int((users["role"] == "admin").sum())

    admin1, admin2, admin3, admin4 = st.columns(4)

    admin1.metric("Total users", total_users)
    admin2.metric("Students", total_students)
    admin3.metric("Instructors", total_instructors)
    admin4.metric("Admins", total_admins)

    st.divider()

    search_text = st.text_input(
        "Search users",
        placeholder="Search by name or email"
    )

    role_filter = st.selectbox(
        "Filter by role",
        ["All roles", "student", "instructor", "admin"]
    )

    filtered_users = users.copy()

    if search_text.strip():
        search = search_text.strip().lower()

        filtered_users = filtered_users[
            filtered_users["full_name"].str.lower().str.contains(
                search,
                na=False
            )
            | filtered_users["email"].str.lower().str.contains(
                search,
                na=False
            )
        ]

    if role_filter != "All roles":
        filtered_users = filtered_users[
            filtered_users["role"] == role_filter
        ]

    st.subheader(f"Users ({len(filtered_users)})")

    if filtered_users.empty:
        st.info("No users match your search or filter.")
        return

    for _, selected_user in filtered_users.iterrows():
        with st.container(border=True):
            col1, col2 = st.columns([3, 2])

            with col1:
                st.markdown(
                    f"**{selected_user['full_name']}**"
                )
                st.caption(selected_user["email"])
                st.caption(
                    f"Role: {selected_user['role'].title()}"
                )
                st.caption(
                    f"Joined: {selected_user['created_at']}"
                )

            with col2:
                new_role = st.selectbox(
                    "Change role",
                    ["student", "instructor", "admin"],
                    index=[
                        "student", "instructor", "admin"
                    ].index(selected_user["role"]),
                    key=f"role_{selected_user['id']}"
                )

                if st.button(
                    "Save role",
                    key=f"save_role_{selected_user['id']}"
                ):
                    if new_role == selected_user["role"]:
                        st.info("The role is already up to date.")
                    else:
                        connection = get_connection()
                        connection.execute(
                            """
                            UPDATE users
                            SET role = ?
                            WHERE id = ?
                            """,
                            (
                                new_role,
                                selected_user["id"]
                            )
                        )
                        connection.commit()
                        connection.close()

                        st.success(
                            f"{selected_user['full_name']} is now "
                            f"an {new_role}."
                        )
                        st.rerun()

            with st.expander(
                "Reset password",
                key=f"reset_expander_{selected_user['id']}"
            ):
                new_password = st.text_input(
                    "New password",
                    type="password",
                    key=f"new_password_{selected_user['id']}"
                )

                if st.button(
                    "Reset password",
                    key=f"reset_password_{selected_user['id']}"
                ):
                    if len(new_password) < 6:
                        st.warning(
                            "Password must be at least 6 characters."
                        )
                    else:
                        connection = get_connection()
                        connection.execute(
                            """
                            UPDATE users
                            SET password_hash = ?
                            WHERE id = ?
                            """,
                            (
                                hash_password(new_password),
                                selected_user["id"]
                            )
                        )
                        connection.commit()
                        connection.close()

                        st.success(
                            "Password reset successfully."
                        )

            with st.expander(
                "Delete user",
                key=f"delete_expander_{selected_user['id']}"
            ):
                st.warning(
                    "This permanently deletes the user account. "
                    "This action cannot be undone."
                )

                if st.button(
                    "Delete user permanently",
                    key=f"delete_user_{selected_user['id']}"
                ):
                    if selected_user["id"] == user["id"]:
                        st.error(
                            "You cannot delete your own admin account."
                        )
                    else:
                        connection = get_connection()
                        connection.execute(
                            """
                            DELETE FROM users
                            WHERE id = ?
                            """,
                            (selected_user["id"],)
                        )
                        connection.commit()
                        connection.close()

                        st.success(
                            f"{selected_user['full_name']} has been deleted."
                        )
                        st.rerun()

# =========================
# SIDEBAR NAVIGATION
# =========================

def sidebar():
    user = st.session_state.user

    with st.sidebar:
        st.markdown(
            """
            <div style='display:flex; align-items:center; gap:10px; margin-bottom: 1.5rem;'>
              <div style='width:40px;height:40px;border-radius:12px;
                background:linear-gradient(135deg,#6C4CF1,#22D3EE);'></div>
              <div>
                <div style='font-weight:800;font-size:18px;'>NEXUS LMS</div>
                <div style='font-size:10px;color:#94A3B8;'>AI-POWERED LEARNING</div>
              </div>
            </div>
            """,
            unsafe_allow_html=True
        )

        if user["role"] == "student":
            pages = [
                ("dashboard", "🏠 Home"),
                ("courses", "📚 Courses"),
                ("ai_tutor", "🧠 AI Tutor"),
                ("assessments", "✅ Assessments"),
                ("assignment_submission", "📤 Submissions"),
                ("quiz_page", "🧩 Quizzes"),
                ("live_classes", "🎥 Live Classes"),
                ("certificates", "🎓 Certificates"),
                ("notifications", "🔔 Notifications"),
                ("progress_report", "📊 Progress Report")
            ]

        elif user["role"] == "instructor":
            pages = [
                ("instructor", "Instructor Studio"),
                ("assignment_grading", "📝 Assignment Grading"),
                ("quiz_builder", "🧩 Quiz Builder"),
                ("enrollment_management", "👥 Enrollments"),
                ("live_studio", "🎥 Live Class Studio"),
                ("create_course", "Create Course"),
                ("teaching_materials", "Teaching Materials"),
                ("courses", "Courses"),
                ("ai_tutor", "AI Tutor"),
                ("instructor_analytics", "📊 Instructor Analytics")
            ]

        else:
            pages = [
                ("admin", "🛡️ Admin Console"),
                ("admin_users", "👥 User Management"),
                ("analytics", "📊 Analytics"),
                ("courses", "📚 Courses"),
                ("ai_tutor", "AI Tutor")
            ]

        for page_id, label in pages:
            if st.button(
                label,
                use_container_width=True,
                key=f"nav_{page_id}"
            ):
                st.session_state.page = page_id
                st.rerun()

        st.divider()

        st.markdown(
            """
            <div class='nexus-card ai-glow' style='padding:16px;'>
              <div style='font-weight:700;'>NEXUS AI</div>
              <p style='font-size:12px;color:#94A3B8;'>
                Your personalized study copilot is ready.
              </p>
            </div>
            """,
            unsafe_allow_html=True
        )

        if st.button("Open AI Tutor", use_container_width=True):
            st.session_state.page = "ai_tutor"
            st.rerun()

        st.divider()

        st.caption(f"Signed in as **{user['full_name']}**")
        st.caption(f"Role: **{user['role'].title()}**")

        if st.button("Sign out", use_container_width=True):
            st.session_state.user = None
            st.session_state.page = "dashboard"
            st.rerun()


# =========================
# STUDENT DASHBOARD
# =========================

def parse_schedule(value):
    """Support new ISO dates and the old seeded assignment date format."""
    value = str(value or "").strip()

    try:
        return datetime.fromisoformat(value)
    except ValueError:
        pass

    for date_format in ("%b %d, %Y", "%B %d, %Y", "%Y-%m-%d"):
        try:
            parsed = datetime.strptime(value, date_format)
            return parsed.replace(hour=23, minute=59)
        except ValueError:
            continue

    # Relative strings such as "Today · 4:00 PM IST" are not
    # reliable stored dates, so they are excluded from upcoming lists.
    return None

def create_notification(
    user_id,
    title,
    message,
    notification_type="info"
):
    connection = get_connection()
    connection.execute(
        """
        INSERT INTO notifications
        (user_id, title, message, notification_type)
        VALUES (?, ?, ?, ?)
        """,
        (
            user_id,
            title,
            message,
            notification_type
        )
    )
    connection.commit()
    connection.close()

def render_sidebar_notifications():
    user = st.session_state.user

    connection = get_connection()

    try:
        unread_count = connection.execute(
            """
            SELECT COUNT(*) AS unread_count
            FROM notifications
            WHERE user_id = ?
              AND is_read = 0
            """,
            (user["id"],)
        ).fetchone()["unread_count"]
    finally:
        connection.close()

    if unread_count > 0:
        st.sidebar.button(
            f"🔔 Notifications ({unread_count})",
            key="sidebar_notifications"
        )
    else:
        st.sidebar.button(
            "🔔 Notifications",
            key="sidebar_notifications"
        )

def dashboard_page():
    user = st.session_state.user
    now = datetime.now()

    st.title(f"Welcome back, {user['full_name'].split()[0]}")
    st.caption(
        "Continue learning, track deadlines, and prepare for live sessions."
    )

    initialize_teaching_materials()

    connection = get_connection()

    try:
        enrollments = pd.read_sql_query(
            """
            SELECT DISTINCT
                c.id,
                c.title,
                c.category,
                e.progress
            FROM enrollments e
            JOIN courses c ON c.id = e.course_id
            WHERE e.student_id = ?
              AND EXISTS (
                  SELECT 1
                  FROM course_materials cm
                  WHERE cm.course_id = c.id
              )
            ORDER BY c.title
            """,
            connection,
            params=(user["id"],)
        )

        # Keep your existing assignments, sessions,
        # and quiz-attempt queries below this point.

        assignments = pd.read_sql_query(
            """
            SELECT
                a.id,
                a.title,
                a.description,
                a.due_date,
                a.points,
                c.title AS course
            FROM assignments a
            JOIN courses c ON c.id = a.course_id
            WHERE EXISTS (
                SELECT 1
                FROM enrollments e
                WHERE e.course_id = a.course_id
                  AND e.student_id = ?
            )
              AND EXISTS (
                  SELECT 1
                  FROM course_materials cm
                  WHERE cm.course_id = c.id
              )
            ORDER BY a.due_date ASC
            """,
            connection,
            params=(user["id"],)
        )

        sessions = pd.read_sql_query(
            """
            SELECT
                lc.id,
                lc.title,
                lc.instructor_name,
                lc.scheduled_at,
                lc.meeting_link,
                c.title AS course
            FROM live_classes lc
            JOIN courses c ON c.id = lc.course_id
            WHERE EXISTS (
                SELECT 1
                FROM enrollments e
                WHERE e.course_id = lc.course_id
                  AND e.student_id = ?
            )
              AND EXISTS (
                  SELECT 1
                  FROM course_materials cm
                  WHERE cm.course_id = c.id
              )
            ORDER BY lc.scheduled_at ASC
            """,
            connection,
            params=(user["id"],)
        )

        attempts = pd.read_sql_query(
            """
            SELECT score, total_questions
            FROM quiz_attempts
            WHERE student_id = ?
              AND total_questions > 0
            """,
            connection,
            params=(user["id"],)
        )

    finally:
        connection.close()

    upcoming_assignments = []

    for item in assignments.to_dict("records"):
        scheduled = parse_schedule(item["due_date"])

        if scheduled is not None and scheduled >= now:
            item["scheduled"] = scheduled
            upcoming_assignments.append(item)

    upcoming_assignments.sort(key=lambda item: item["scheduled"])

    upcoming_sessions = []

    for item in sessions.to_dict("records"):
        scheduled = parse_schedule(item["scheduled_at"])

        if scheduled is not None and scheduled >= now:
            item["scheduled"] = scheduled
            upcoming_sessions.append(item)

    upcoming_sessions.sort(key=lambda item: item["scheduled"])

    average_score = None

    if not attempts.empty:
        average_score = round(
            (attempts["score"] / attempts["total_questions"] * 100).mean()
        )

    metric1, metric2, metric3, metric4 = st.columns(4)

    metric1.metric("Enrolled courses", len(enrollments))
    metric2.metric("Upcoming deadlines", len(upcoming_assignments))
    metric3.metric("Upcoming sessions", len(upcoming_sessions))
    metric4.metric(
        "Average quiz score",
        f"{average_score}%" if average_score is not None else "Not taken"
    )

    st.divider()
    st.subheader("Notifications")

    connection = get_connection()

    try:
        notifications = pd.read_sql_query(
            """
            SELECT
                id,
                title,
                message,
                notification_type,
                is_read,
                created_at
            FROM notifications
            WHERE user_id = ?
            ORDER BY created_at DESC
            LIMIT 10
            """,
            connection,
            params=(user["id"],)
        )

        unread_count = connection.execute(
            """
            SELECT COUNT(*) AS unread_count
            FROM notifications
            WHERE user_id = ?
              AND is_read = 0
            """,
            (user["id"],)
        ).fetchone()["unread_count"]
    finally:
        connection.close()

    if unread_count > 0:
        st.warning(f"You have {unread_count} unread notifications.")
    else:
        st.info("You have no unread notifications.")

    if notifications.empty:
        st.info("No notifications yet.")
    else:
        for _, notification in notifications.iterrows():
            with st.container(border=True):
                notification_icon = {
                    "live_class": "🔴",
                    "recording": "🎥",
                    "grade": "✅",
                    "certificate": "🎓",
                    "info": "🔔"
                }.get(
                    notification["notification_type"],
                    "🔔"
                )

                st.markdown(
                    f"{notification_icon} "
                    f"**{notification['title']}**"
                )
                st.write(notification["message"])
                st.caption(notification["created_at"])

        if st.button("Mark all as read"):
            connection = get_connection()
            connection.execute(
                """
                UPDATE notifications
                SET is_read = 1
                WHERE user_id = ?
                """,
                (user["id"],)
            )
            connection.commit()
            connection.close()

            st.rerun()

    st.subheader("Learning achievements")

    connection = get_connection()

    try:
        completed_courses = pd.read_sql_query(
            """
            SELECT
                c.title,
                e.progress
            FROM enrollments e
            JOIN courses c ON c.id = e.course_id
            WHERE e.student_id = ?
              AND e.progress >= 100
            ORDER BY c.title
            """,
            connection,
            params=(user["id"],)
        )

        certificates = pd.read_sql_query(
            """
            SELECT
                c.title,
                cert.credential_id,
                cert.grade,
                cert.issued_at
            FROM certificates cert
            JOIN courses c ON c.id = cert.course_id
            WHERE cert.student_id = ?
            ORDER BY cert.issued_at DESC
            """,
            connection,
            params=(user["id"],)
        )
    finally:
        connection.close()

    achievement1, achievement2, achievement3 = st.columns(3)

    achievement1.metric(
        "Courses completed",
        len(completed_courses)
    )

    achievement2.metric(
        "Certificates earned",
        len(certificates)
    )

    achievement3.metric(
        "Average quiz score",
        f"{average_score}%" if average_score is not None else "Not taken"
    )

    if completed_courses.empty and certificates.empty:
        st.info(
            "Complete all lessons in a course to earn your first certificate."
        )
    else:
        achievements_column, certificates_column = st.columns(2)

        with achievements_column:
            st.caption("Completed courses")

            if completed_courses.empty:
                st.info("No completed courses yet.")

            for _, completed_course in completed_courses.iterrows():
                with st.container(border=True):
                    st.markdown(
                        f"✅ **{completed_course['title']}**"
                    )
                    st.caption("Course completed")

        with certificates_column:
            st.caption("Recent certificates")

            if certificates.empty:
                st.info("No certificates earned yet.")

            for _, certificate in certificates.head(3).iterrows():
                with st.container(border=True):
                    st.markdown(
                        f"🎓 **{certificate['title']}**"
                    )
                    st.caption(
                        f"Credential: {certificate['credential_id']}"
                    )

    st.divider()

    learning, assistant = st.columns([2, 1])

    with learning:
        st.subheader("Continue learning")

        if enrollments.empty:
            st.info("Enroll in a course to begin your learning plan.")

        for _, course in enrollments.iterrows():
            with st.container(border=True):
                st.subheader(course["title"])
                st.caption(course["category"])

                progress = max(0, min(100, int(course["progress"])))

                st.progress(progress / 100)
                st.caption(f"{progress}% complete")

                if st.button(
                    "Continue course",
                    key=f"home_course_{course['id']}"
                ):
                    st.session_state.selected_course_id = int(course["id"])
                    st.session_state.page = "course_detail"
                    st.rerun()

    with assistant:
        st.subheader("Learning assistant")

        with st.container(border=True):
            st.write(
                "Use the tutor to review a concept before your "
                "next assignment or workshop."
            )
            st.caption(
                "Demo tutor: responses currently use local rules, "
                "not a connected LLM."
            )

            if st.button("Ask NEXUS AI", key="home_tutor"):
                st.session_state.page = "ai_tutor"
                st.rerun()

        if st.button("Explore courses", key="home_explore"):
            st.session_state.page = "courses"
            st.rerun()

    st.divider()

    deadlines_column, sessions_column = st.columns(2)

    with deadlines_column:
        st.subheader("Upcoming deadlines")
        st.caption("Scheduled assignments from your enrolled courses.")

        if not upcoming_assignments:
            st.info("No upcoming deadlines for your enrolled courses.")

        for assignment in upcoming_assignments[:5]:
            with st.container(border=True):
                st.markdown(f"**{assignment['title']}**")
                st.caption(assignment["course"])

                st.write(
                    assignment["scheduled"].strftime(
                        "%d %b %Y · %I:%M %p"
                    )
                )

                days_left = (
                    assignment["scheduled"].date() - now.date()
                ).days

                if days_left == 0:
                    st.warning("Due today")
                elif days_left == 1:
                    st.warning("Due tomorrow")
                else:
                    st.caption(f"Due in {days_left} days")

                st.caption(f"{assignment['points']} points")

                with st.expander("View assignment"):
                    st.write(assignment["description"])

                if st.button(
                    "Open assessments",
                    key=f"home_assignment_{assignment['id']}"
                ):
                    st.session_state.page = "assessments"
                    st.rerun()

    with sessions_column:
        st.subheader("Live sessions")
        st.caption("Upcoming workshops from your enrolled courses.")

        if not upcoming_sessions:
            st.info("No upcoming sessions for your enrolled courses.")

        for session in upcoming_sessions[:5]:
            with st.container(border=True):
                st.markdown(f"**{session['title']}**")
                st.caption(session["course"])
                st.write(f"Instructor: {session['instructor_name']}")

                st.write(
                    session["scheduled"].strftime(
                        "%d %b %Y · %I:%M %p"
                    )
                )

                meeting_link = str(session["meeting_link"] or "").strip()

                if meeting_link.startswith(("https://", "http://")):
                    st.link_button("Open meeting", meeting_link)
                else:
                    st.caption(
                        "Demo session — meeting link has not been added."
                    )

        st.caption("New demo schedules use the server's local time.")


# =========================
# COURSES
# =========================

def courses_page():
    st.title("Course catalog")
    st.caption("Discover AI, programming, database, and data engineering programs")

        # Ensure the teaching-materials table exists.
    initialize_teaching_materials()

    connection = get_connection()

    courses = pd.read_sql_query(
        """
        SELECT
            c.id,
            c.title,
            c.description,
            c.category,
            c.difficulty,
            u.full_name AS instructor
        FROM courses c
        JOIN users u ON u.id = c.instructor_id
        WHERE EXISTS (
            SELECT 1
            FROM course_materials cm
            WHERE cm.course_id = c.id
        )
        ORDER BY c.title
        """,
        connection
    )

    enrolled = pd.read_sql_query(
        """
        SELECT course_id
        FROM enrollments
        WHERE student_id = ?
        """,
        connection,
        params=(st.session_state.user["id"],)
    )
    connection.close()

    enrolled_ids = enrolled["course_id"].tolist()

    search = st.text_input(
        "Search courses",
        placeholder="Search by title or category..."
    )

    if search:
        courses = courses[
            courses["title"].str.contains(search, case=False) |
            courses["category"].str.contains(search, case=False)
        ]

    if courses.empty:
        st.info("No courses found.")
        return

    for _, course in courses.iterrows():
        with st.container(border=True):
            col1, col2 = st.columns([3, 1])

            with col1:
                st.markdown(f"### {course['title']}")
                st.caption(
                    f"{course['category']} · {course['difficulty']} · "
                    f"Instructor: {course['instructor']}"
                )
                st.write(course["description"])

            with col2:
                if course["id"] in enrolled_ids:
                    if st.button(
                        "Continue",
                        key=f"continue_{course['id']}"
                    ):
                        st.session_state.selected_course_id = course["id"]
                        st.session_state.page = "course_detail"
                        st.rerun()
                else:
                    if st.button(
                        "View course",
                        key=f"view_{course['id']}"
                    ):
                        st.session_state.selected_course_id = course["id"]
                        st.session_state.page = "course_detail"
                        st.rerun()


def course_detail_page():
    course_id = st.session_state.selected_course_id

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
        SELECT c.*, u.full_name AS instructor_name
        FROM courses c
        JOIN users u ON u.id = c.instructor_id
        WHERE c.id = ?
        """,
        (course_id,)
    )

    course = cursor.fetchone()

    cursor.execute(
        """
        SELECT * FROM lessons
        WHERE course_id = ?
        """,
        (course_id,)
    )

    lessons = cursor.fetchall()

    cursor.execute(
        """
        SELECT * FROM enrollments
        WHERE student_id = ? AND course_id = ?
        """,
        (st.session_state.user["id"], course_id)
    )

    enrollment = cursor.fetchone()
    connection.close()

    if not course:
        st.error("Course not found.")
        return

    st.title(course["title"])
    st.caption(
        f"{course['category']} · {course['difficulty']} · "
        f"Instructor: {course['instructor_name']}"
    )

    with st.container(border=True):
        st.write(course["description"])

        if not enrollment:
            if st.button("Enroll now", use_container_width=True):
                connection = get_connection()
                cursor = connection.cursor()

                cursor.execute(
                    """
                    INSERT INTO enrollments (student_id, course_id, progress)
                    VALUES (?, ?, 0)
                    """,
                    (st.session_state.user["id"], course_id)
                )

                connection.commit()
                connection.close()

                st.success("Enrolled successfully.")
                st.rerun()
        else:
            st.metric("Progress", f"{enrollment['progress']}%")
            st.progress(enrollment["progress"] / 100)

    st.divider()
    st.subheader("Lessons")

    for lesson in lessons:
        with st.container(border=True):
            col1, col2 = st.columns([3, 1])

            with col1:
                st.markdown(f"**{lesson['title']}**")
                st.caption(f"{lesson['duration_minutes']} minutes")

            with col2:
                if st.button(
                    "Open lesson",
                    key=f"lesson_{lesson['id']}"
                ):
                    st.session_state.selected_lesson_id = lesson["id"]
                    st.session_state.page = "lesson"
                    st.rerun()

    st.divider()
    course_materials_section(course_id)

def issue_certificate_if_eligible(student_id, course_id):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
        SELECT progress
        FROM enrollments
        WHERE student_id = ?
          AND course_id = ?
        """,
        (student_id, course_id)
    )

    enrollment = cursor.fetchone()

    if enrollment is None or enrollment["progress"] < 100:
        connection.close()
        return False

    cursor.execute(
        """
        SELECT id
        FROM certificates
        WHERE student_id = ?
          AND course_id = ?
        """,
        (student_id, course_id)
    )

    existing_certificate = cursor.fetchone()

    if existing_certificate is not None:
        connection.close()
        return False

    credential_id = (
        f"NXS-{datetime.now().year}-"
        f"{course_id}-{student_id}-"
        f"{uuid.uuid4().hex[:8].upper()}"
    )

    cursor.execute(
        """
        INSERT INTO certificates
        (student_id, course_id, credential_id, grade)
        VALUES (?, ?, ?, ?)
        """,
        (
            student_id,
            course_id,
            credential_id,
            "Completed"
        )
    )

    connection.commit()
    connection.close()

    create_notification(
        student_id,
        "Certificate issued",
        "Congratulations! You completed a course and earned a certificate.",
        "certificate"
    )

    return True

def lesson_page():
    user = st.session_state.user
    lesson_id = st.session_state.get("selected_lesson_id")

    if not lesson_id:
        st.warning("Select a lesson from a course first.")
        return

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
        SELECT l.*, c.title AS course_title
        FROM lessons l
        JOIN courses c ON c.id = l.course_id
        WHERE l.id = ?
        """,
        (lesson_id,)
    )

    lesson = cursor.fetchone()

    cursor.execute(
        """
        SELECT COUNT(*) AS total_lessons
        FROM lessons
        WHERE course_id = ?
        """,
        (lesson["course_id"],)
    )

    total_lessons = cursor.fetchone()["total_lessons"]

    cursor.execute(
        """
        SELECT COUNT(*) AS completed_lessons
        FROM lesson_completions lc
        JOIN lessons l ON l.id = lc.lesson_id
        WHERE lc.student_id = ?
          AND l.course_id = ?
        """,
        (user["id"], lesson["course_id"])
    )

    completed_lessons = cursor.fetchone()["completed_lessons"]

    connection.close()

    if not lesson:
        st.error("Lesson not found.")
        return

    progress = 0

    if total_lessons > 0:
        progress = round(
            completed_lessons / total_lessons * 100
        )

    st.title(lesson["title"])
    st.caption(
        f"{lesson['course_title']} · "
        f"{lesson['duration_minutes']} minutes"
    )

    st.progress(progress / 100)
    st.caption(f"{progress}% complete")

    with st.container(border=True):
        st.write(lesson["content"])

    st.divider()
    course_materials_section(lesson["course_id"])

    already_completed = False

    connection = get_connection()
    completion = connection.execute(
        """
        SELECT id
        FROM lesson_completions
        WHERE student_id = ?
          AND lesson_id = ?
        """,
        (user["id"], lesson_id)
    ).fetchone()
    connection.close()

    if completion is not None:
        already_completed = True
        st.success("You have completed this lesson.")

    if not already_completed:
        if st.button(
            "Mark lesson as complete",
            use_container_width=True
        ):
            connection = get_connection()
            connection.execute(
                """
                INSERT OR IGNORE INTO lesson_completions
                (student_id, lesson_id)
                VALUES (?, ?)
                """,
                (user["id"], lesson_id)
            )

            cursor = connection.cursor()

            cursor.execute(
                """
                SELECT COUNT(*) AS total_lessons
                FROM lessons
                WHERE course_id = ?
                """,
                (lesson["course_id"],)
            )

            total_lessons = cursor.fetchone()["total_lessons"]

            cursor.execute(
                """
                SELECT COUNT(*) AS completed_lessons
                FROM lesson_completions lc
                JOIN lessons l ON l.id = lc.lesson_id
                WHERE lc.student_id = ?
                  AND l.course_id = ?
                """,
                (
                    user["id"],
                    lesson["course_id"]
                )
            )

            completed_lessons = cursor.fetchone()[
                "completed_lessons"
            ]

            new_progress = 0

            if total_lessons > 0:
                new_progress = round(
                    completed_lessons / total_lessons * 100
                )

            connection.execute(
                """
                UPDATE enrollments
                SET progress = ?
                WHERE student_id = ?
                  AND course_id = ?
                """,
                (
                    new_progress,
                    user["id"],
                    lesson["course_id"]
                )
            )

            connection.commit()
            connection.close()

            issue_certificate_if_eligible(
                user["id"],
                lesson["course_id"]
            )

            st.success("Lesson marked as complete.")
            st.rerun()

    st.divider()

    if st.button("Back to course", use_container_width=True):
        st.session_state.selected_course_id = lesson["course_id"]
        st.session_state.page = "course_detail"
        st.rerun()


# =========================
# AI TUTOR
# =========================

def ai_tutor_page():
    st.title("NEXUS AI Tutor")
    st.caption("Ask questions about your courses, lessons, and assessments")

    with st.container(border=True):
        for message in st.session_state.ai_messages:
            with st.chat_message(message["role"]):
                st.write(message["content"])

    prompt = st.chat_input("Ask about backpropagation, normalization, transformers...")

    if prompt:
        st.session_state.ai_messages.append(
            {
                "role": "user",
                "content": prompt
            }
        )

        response = generate_ai_response(prompt)

        st.session_state.ai_messages.append(
            {
                "role": "assistant",
                "content": response
            }
        )

        st.rerun()


# =========================
# ASSESSMENTS
# =========================
def assessments_page():
    user = st.session_state.user

    st.title("Assessments")
    st.caption("Quizzes, assignments, and adaptive practice")

    connection = get_connection()

    try:
        quizzes = pd.read_sql_query(
            """
            SELECT
                q.id,
                q.title,
                c.title AS course
            FROM quizzes q
            JOIN courses c ON c.id = q.course_id
            """,
            connection
        )

        assignments = pd.read_sql_query(
            """
            SELECT
                a.id,
                a.title,
                a.due_date,
                a.points,
                c.title AS course
            FROM assignments a
            JOIN courses c ON c.id = a.course_id
            """,
            connection
        )

        submissions = pd.read_sql_query(
            """
            SELECT
                assignment_id,
                filename,
                submitted_at,
                grade,
                feedback
            FROM assignment_submissions
            WHERE student_id = ?
            """,
            connection,
            params=(user["id"],)
        )
    finally:
        connection.close()

    left, right = st.columns(2)

    with left:
        st.subheader("Quizzes")

        if quizzes.empty:
            st.info("No quizzes available.")

        for _, quiz in quizzes.iterrows():
            with st.container(border=True):
                st.markdown(f"**{quiz['title']}**")
                st.caption(quiz["course"])

                if st.button(
                    "Start quiz",
                    key=f"quiz_{quiz['id']}"
                ):
                    st.session_state.selected_quiz_id = quiz["id"]
                    st.session_state.quiz_submitted = False
                    st.session_state.page = "quiz"
                    st.rerun()

    with right:
        st.subheader("Assignments")

        if assignments.empty:
            st.info("No assignments available.")

        for _, assignment in assignments.iterrows():
            assignment_submissions = submissions[
                submissions["assignment_id"] == assignment["id"]
            ]

            with st.container(border=True):
                st.markdown(f"**{assignment['title']}**")
                st.caption(
                    f"{assignment['course']} · "
                    f"Due {assignment['due_date']} · "
                    f"{assignment['points']} points"
                )

                if assignment_submissions.empty:
                    st.warning("Not submitted")

                    uploaded_file = st.file_uploader(
                        "Upload your assignment",
                        type=[
                            "pdf",
                            "doc",
                            "docx",
                            "txt",
                            "zip",
                            "py",
                            "ipynb"
                        ],
                        key=f"assignment_upload_{assignment['id']}"
                    )

                    if uploaded_file is not None:
                        st.success(
                            f"Selected file: {uploaded_file.name}"
                        )

                        if st.button(
                            "Submit assignment",
                            key=f"submit_assignment_{assignment['id']}"
                        ):
                            os.makedirs(
                                "assignment_submissions",
                                exist_ok=True
                            )

                            file_extension = os.path.splitext(
                                uploaded_file.name
                            )[1]

                            saved_filename = (
                                f"assignment_{assignment['id']}_"
                                f"student_{user['id']}_"
                                f"{datetime.now().strftime('%Y%m%d_%H%M%S')}"
                                f"{file_extension}"
                            )

                            saved_path = os.path.join(
                                "assignment_submissions",
                                saved_filename
                            )

                            with open(saved_path, "wb") as file:
                                file.write(uploaded_file.getvalue())

                            connection = get_connection()
                            connection.execute(
                                """
                                INSERT INTO assignment_submissions
                                (assignment_id, student_id, filename)
                                VALUES (?, ?, ?)
                                """,
                                (
                                    assignment["id"],
                                    user["id"],
                                    saved_filename
                                )
                            )
                            connection.commit()
                            connection.close()

                            st.success(
                                "Assignment submitted successfully."
                            )
                            st.rerun()
                else:
                    submission = assignment_submissions.iloc[0]

                    st.success(
                        f"Submitted on {submission['submitted_at']}"
                    )
                    st.caption(
                        f"File: {submission['filename']}"
                    )

                    submission_path = os.path.join(
                        "assignment_submissions",
                        submission["filename"]
                    )

                    if os.path.exists(submission_path):
                        with open(submission_path, "rb") as file:
                            st.download_button(
                                "Download my submission",
                                file.read(),
                                file_name=submission["filename"],
                                key=(
                                    f"student_download_submission_"
                                    f"{assignment['id']}"
                                )
                            )

                    if submission["grade"] is not None:
                        st.metric(
                            "Grade",
                            f"{submission['grade']} / "
                            f"{assignment['points']}"
                        )

                        if submission["feedback"]:
                            st.info(
                                f"Instructor feedback: "
                                f"{submission['feedback']}"
                            )
                    else:
                        st.info(
                            "Waiting for instructor grading."
                        )


def quiz_page():
    quiz_id = st.session_state.selected_quiz_id

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("SELECT * FROM quizzes WHERE id = ?", (quiz_id,))
    quiz = cursor.fetchone()

    cursor.execute(
        """
        SELECT * FROM quiz_questions
        WHERE quiz_id = ?
        """,
        (quiz_id,)
    )

    questions = cursor.fetchall()
    connection.close()

    if not quiz:
        st.error("Quiz not found.")
        return

    st.title(quiz["title"])
    st.caption("Answer all questions, then submit your assessment")

    answers = {}

    with st.form("quiz_form"):
        for index, question in enumerate(questions, start=1):
            st.markdown(f"### {index}. {question['question']}")

            answer = st.radio(
                "Select an answer",
                [
                    f"A. {question['option_a']}",
                    f"B. {question['option_b']}",
                    f"C. {question['option_c']}",
                    f"D. {question['option_d']}"
                ],
                key=f"question_{question['id']}",
                label_visibility="collapsed"
            )

            answers[question["id"]] = answer[0]

        submitted = st.form_submit_button(
            "Submit quiz",
            use_container_width=True
        )

    if submitted:
        score = 0

        for question in questions:
            if answers[question["id"]] == question["correct_option"]:
                score += 1

        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute(
            """
            INSERT INTO quiz_attempts
            (quiz_id, student_id, score, total_questions)
            VALUES (?, ?, ?, ?)
            """,
            (
                quiz_id,
                st.session_state.user["id"],
                score,
                len(questions)
            )
        )

        connection.commit()
        connection.close()

        st.session_state.quiz_score = score
        st.session_state.quiz_total = len(questions)
        st.session_state.quiz_submitted = True
        st.session_state.page = "quiz_result"
        st.rerun()


def quiz_result_page():
    score = st.session_state.quiz_score
    total = st.session_state.quiz_total

    percentage = int((score / total) * 100) if total else 0

    st.title("Assessment complete")

    col1, col2, col3 = st.columns(3)

    col1.metric("Score", f"{score}/{total}")
    col2.metric("Percentage", f"{percentage}%")
    col3.metric("Status", "Passed" if percentage >= 60 else "Needs practice")

    st.progress(percentage / 100)

    if st.button("Back to assessments", use_container_width=True):
        st.session_state.page = "assessments"
        st.rerun()

def live_studio_page():
    user = st.session_state.user

    st.title("Live Class Studio")
    st.caption("Add a Google Meet link, start the class, and publish recordings.")

    connection = get_connection()

    try:
        live_classes = pd.read_sql_query(
            """
            SELECT
                lc.id,
                lc.title,
                lc.scheduled_at,
                lc.meeting_link,
                c.title AS course
            FROM live_classes lc
            JOIN courses c ON c.id = lc.course_id
            WHERE c.instructor_id = ?
            ORDER BY lc.scheduled_at ASC
            """,
            connection,
            params=(user["id"],)
        )
    finally:
        connection.close()

    if live_classes.empty:
        st.info("Create and schedule a live class before starting a session.")
        return

    selected_class = st.selectbox(
        "Select live class",
        live_classes["title"].tolist(),
        key="live_studio_class_selector"
    )

    selected_class_id = int(
        live_classes.loc[
            live_classes["title"] == selected_class,
            "id"
        ].iloc[0]
    )

    selected_class_data = live_classes[
        live_classes["id"] == selected_class_id
    ].iloc[0]

    current_meeting_link = str(
        selected_class_data["meeting_link"] or ""
    ).strip()

    connection = get_connection()

    try:
        status_row = connection.execute(
            """
            SELECT status
            FROM live_class_status
            WHERE live_class_id = ?
            """,
            (selected_class_id,)
        ).fetchone()

        if status_row is None:
            connection.execute(
                """
                INSERT INTO live_class_status
                (live_class_id, status)
                VALUES (?, 'scheduled')
                """,
                (selected_class_id,)
            )
            connection.commit()
            class_status = "scheduled"
        else:
            class_status = status_row[0]
    finally:
        connection.close()

    status_label = {
        "scheduled": "🟡 Scheduled",
        "live": "🔴 Live now",
        "ended": "⚪ Ended"
    }.get(class_status, class_status)

    st.success(f"Class status: {status_label}")

    st.divider()
    st.subheader("Google Meet link")

    meeting_link = st.text_input(
        "Google Meet link",
        value=current_meeting_link,
        placeholder="https://meet.google.com/your-meeting-code",
        key=f"meeting_link_input_{selected_class_id}"
    )

    if st.button(
        "Save Meet link",
        key=f"save_meeting_link_{selected_class_id}"
    ):
        if not meeting_link.strip().startswith("https://meet.google.com/"):
            st.error(
                "Enter a valid Google Meet link, for example: "
                "https://meet.google.com/abc-defg-hij"
            )
        else:
            connection = get_connection()
            connection.execute(
                """
                UPDATE live_classes
                SET meeting_link = ?
                WHERE id = ?
                """,
                (
                    meeting_link.strip(),
                    selected_class_id
                )
            )
            connection.commit()
            connection.close()

            st.success("Google Meet link saved.")
            st.rerun()

    st.divider()
    st.subheader("Class controls")

    col1, col2 = st.columns(2)

    with col1:
        if class_status != "live":
            if st.button(
                "Start live class",
                key=f"start_live_class_{selected_class_id}"
            ):
                if not current_meeting_link:
                    st.error(
                        "Add a Google Meet link before starting the class."
                    )
                else:
                    connection = get_connection()
                    connection.execute(
                        """
                        INSERT INTO live_class_status
                        (live_class_id, status, started_at)
                        VALUES (?, 'live', CURRENT_TIMESTAMP)
                        ON CONFLICT(live_class_id)
                        DO UPDATE SET
                            status = 'live',
                            started_at = CURRENT_TIMESTAMP
                        """,
                        (selected_class_id,)
                    )
                    connection.commit()

                    enrolled_students = connection.execute(
                        """
                        SELECT student_id
                        FROM enrollments
                        WHERE course_id = ?
                        """,
                        (selected_class_id,)
                    ).fetchall()

                    for student in enrolled_students:
                        create_notification(
                            student["student_id"],
                            "Live class started",
                            f"{selected_class} is now live. Join from Live Classes.",
                            "live_class"
                        )

                    connection.close()

                    st.success("Class marked as live.")
                    st.rerun()
        else:
            st.info("This class is currently live.")

    with col2:
        if class_status == "live":
            if st.button(
                "End live class",
                key=f"end_live_class_{selected_class_id}"
            ):
                connection = get_connection()
                connection.execute(
                    """
                    UPDATE live_class_status
                    SET status = 'ended',
                        ended_at = CURRENT_TIMESTAMP
                    WHERE live_class_id = ?
                    """,
                    (selected_class_id,)
                )
                connection.commit()

                enrolled_students = connection.execute(
                    """
                    SELECT student_id
                    FROM enrollments
                    WHERE course_id = ?
                    """,
                    (selected_class_id,)
                ).fetchall()

                for student in enrolled_students:
                    create_notification(
                        student["student_id"],
                        "Live class ended",
                        f"{selected_class} has ended.",
                        "info"
                    )

                connection.close()

                st.success("Class ended.")
                st.rerun()

    if current_meeting_link:
        st.link_button(
            "Open Google Meet",
            current_meeting_link,
            use_container_width=True
        )

    st.divider()
    st.subheader("Attendance")

    connection = get_connection()

    try:
        participants = pd.read_sql_query(
            """
            SELECT
                u.full_name AS student,
                p.joined_at,
                p.left_at
            FROM live_class_participants p
            JOIN users u ON u.id = p.user_id
            WHERE p.live_class_id = ?
              AND p.role = 'student'
            ORDER BY p.joined_at DESC
            """,
            connection,
            params=(selected_class_id,)
        )
    finally:
        connection.close()

    if participants.empty:
        st.info("No students have joined this class yet.")
    else:
        st.dataframe(
            participants,
            use_container_width=True,
            hide_index=True
        )

    st.divider()
    st.subheader("Assignment submissions")

    connection = get_connection()

    try:
        submissions = pd.read_sql_query(
            """
            SELECT
                s.id,
                a.title AS assignment,
                a.points,
                u.full_name AS student,
                s.filename,
                s.submitted_at,
                s.grade,
                s.feedback
            FROM assignment_submissions s
            JOIN assignments a ON a.id = s.assignment_id
            JOIN users u ON u.id = s.student_id
            JOIN courses c ON c.id = a.course_id
            WHERE c.instructor_id = ?
            ORDER BY s.submitted_at DESC
            """,
            connection,
            params=(user["id"],)
        )
    finally:
        connection.close()

    if submissions.empty:
        st.info("No assignment submissions yet.")
    else:
        for _, submission in submissions.iterrows():
            with st.container(border=True):
                st.markdown(f"**{submission['assignment']}**")
                st.caption(
                    f"{submission['student']} · "
                    f"Submitted {submission['submitted_at']}"
                )

                submission_path = os.path.join(
                    "assignment_submissions",
                    submission["filename"]
                )

                if os.path.exists(submission_path):
                    with open(submission_path, "rb") as file:
                        st.download_button(
                            "Download submission",
                            file.read(),
                            file_name=submission["filename"],
                            key=(
                                f"instructor_download_submission_"
                                f"{submission['id']}"
                            )
                        )

                grade = st.number_input(
                    "Grade",
                    min_value=0,
                    max_value=int(submission["points"]),
                    value=int(
                        submission["grade"]
                        if submission["grade"] is not None
                        else 0
                    ),
                    key=f"grade_{submission['id']}"
                )

                feedback = st.text_area(
                    "Feedback",
                    value=submission["feedback"] or "",
                    key=f"feedback_{submission['id']}"
                )

                if st.button(
                    "Save grade",
                    key=f"save_grade_{submission['id']}"
                ):
                    connection = get_connection()
                    connection.execute(
                        """
                        UPDATE assignment_submissions
                        SET grade = ?,
                            feedback = ?,
                            graded_at = CURRENT_TIMESTAMP
                        WHERE id = ?
                        """,
                        (
                            grade,
                            feedback,
                            submission["id"]
                        )
                    )
                    connection.commit()

                    student_row = connection.execute(
                        """
                        SELECT student_id
                        FROM assignment_submissions
                        WHERE id = ?
                        """,
                        (submission["id"],)
                    ).fetchone()

                    if student_row is not None:
                        create_notification(
                            student_row["student_id"],
                            "Assignment graded",
                            (
                                f"Your submission for "
                                f"{submission['assignment']} has been graded."
                            ),
                            "grade"
                        )

                    connection.close()

                    st.success("Grade saved.")
                    st.rerun()

    st.divider()
    st.subheader("Publish class recording")

    recording = st.file_uploader(
        "Upload class recording",
        type=["mp4", "webm", "mov", "m4v"],
        key=f"recording_upload_{selected_class_id}"
    )

    if recording is not None:
        st.video(recording)

        if st.button(
            "Publish recording to students",
            key=f"publish_recording_{selected_class_id}"
        ):
            os.makedirs("recordings", exist_ok=True)

            file_extension = os.path.splitext(recording.name)[1]
            saved_filename = (
                f"class_{selected_class_id}_"
                f"{datetime.now().strftime('%Y%m%d_%H%M%S')}"
                f"{file_extension}"
            )

            saved_path = os.path.join("recordings", saved_filename)

            with open(saved_path, "wb") as file:
                file.write(recording.getvalue())

            connection = get_connection()
            connection.execute(
                """
                INSERT INTO live_class_recordings
                (live_class_id, instructor_id, filename)
                VALUES (?, ?, ?)
                """,
                (
                    selected_class_id,
                    user["id"],
                    saved_filename
                )
            )
            connection.commit()

            enrolled_students = connection.execute(
                """
                SELECT student_id
                FROM enrollments
                WHERE course_id = ?
                """,
                (selected_class_id,)
            ).fetchall()

            for student in enrolled_students:
                create_notification(
                    student["student_id"],
                    "Class recording available",
                    f"A recording for {selected_class} is now available.",
                    "recording"
                )

            connection.close()

            st.success("Recording published to students.")
            st.rerun()

# =========================
# LIVE CLASSES
# =========================

def live_classes_page():
    user = st.session_state.user

    st.title("Live classes")
    st.caption("Join live sessions and access published recordings.")

    connection = get_connection()

    try:
        classes = pd.read_sql_query(
            """
            SELECT
                lc.id,
                lc.title,
                c.title AS course,
                lc.instructor_name,
                lc.scheduled_at,
                COALESCE(lcs.status, 'scheduled') AS status
            FROM live_classes lc
            JOIN courses c ON c.id = lc.course_id
            LEFT JOIN live_class_status lcs
                ON lcs.live_class_id = lc.id
            ORDER BY lc.scheduled_at ASC
            """,
            connection
        )

        recordings = pd.read_sql_query(
            """
            SELECT
                live_class_id,
                filename,
                recorded_at
            FROM live_class_recordings
            """,
            connection
        )
    finally:
        connection.close()

    if classes.empty:
        st.info("No live classes scheduled.")
        return

    for _, live_class in classes.iterrows():
        class_status = live_class["status"]

        status_label = {
            "scheduled": "🟡 Scheduled",
            "live": "🔴 Live now",
            "ended": "⚪ Ended"
        }.get(class_status, class_status)

        with st.container(border=True):
            st.markdown(f"### {live_class['title']}")
            st.caption(
                f"{live_class['course']} · "
                f"{live_class['instructor_name']}"
            )
            st.write(f"🕒 {live_class['scheduled_at']}")
            st.write(status_label)

            if class_status == "live":
                meeting_link = str(
                    live_class["meeting_link"] or ""
                ).strip()

                if meeting_link:
                    if st.button(
                        "Join live class",
                        key=f"join_live_class_{live_class['id']}",
                        use_container_width=True
                    ):
                        connection = get_connection()

                        existing_attendance = connection.execute(
                            """
                            SELECT id
                            FROM live_class_participants
                            WHERE live_class_id = ?
                              AND user_id = ?
                            """,
                            (
                                int(live_class["id"]),
                                user["id"]
                            )
                        ).fetchone()

                        if existing_attendance is None:
                            connection.execute(
                                """
                                INSERT INTO live_class_participants
                                (live_class_id, user_id, role)
                                VALUES (?, ?, 'student')
                                """,
                                (
                                    int(live_class["id"]),
                                    user["id"]
                                )
                            )
                            connection.commit()

                        connection.close()

                        st.session_state[
                            f"meet_link_{live_class['id']}"
                        ] = meeting_link
                        st.rerun()

                    if st.session_state.get(
                        f"meet_link_{live_class['id']}"
                    ):
                        st.link_button(
                            "Open Google Meet",
                            st.session_state[
                                f"meet_link_{live_class['id']}"
                            ],
                            use_container_width=True
                        )
                        st.success(
                            "Your attendance has been recorded."
                        )
                else:
                    st.warning(
                        "The instructor has not added a meeting link yet."
                    )

            class_recordings = recordings[
                recordings["live_class_id"] == live_class["id"]
            ]

            if not class_recordings.empty:
                st.subheader("Recordings")

                for _, recording_item in class_recordings.iterrows():
                    recording_path = os.path.join(
                        "recordings",
                        recording_item["filename"]
                    )

                    if os.path.exists(recording_path):
                        with open(recording_path, "rb") as file:
                            st.download_button(
                                "Download recording",
                                file.read(),
                                file_name=recording_item["filename"],
                                key=(
                                    f"student_download_recording_"
                                    f"{recording_item['recorded_at']}_"
                                    f"{live_class['id']}"
                                )
                            )


# =========================
# CERTIFICATES
# =========================

def certificates_page():
    st.title("Certificates")
    st.caption("Your verified credentials and achievements")

    connection = get_connection()

    certificates = pd.read_sql_query(
        """
        SELECT
            cert.credential_id,
            c.title AS course,
            cert.grade,
            cert.issued_at
        FROM certificates cert
        JOIN courses c ON c.id = cert.course_id
        WHERE cert.student_id = ?
        """,
        connection,
        params=(st.session_state.user["id"],)
    )
    connection.close()

    if certificates.empty:
        st.info("No certificates issued yet.")
        return

    for _, certificate in certificates.iterrows():
        with st.container(border=True):
            st.markdown(f"### {certificate['course']}")
            st.caption(f"Credential ID: `{certificate['credential_id']}`")
            st.metric("Grade", certificate["grade"])
            st.caption(f"Issued: {certificate['issued_at']}")


# =========================
# INSTRUCTOR
# =========================

def instructor_page():
    user = st.session_state.user
    now = datetime.now()

    st.title("Instructor dashboard")
    st.caption("Monitor your courses, learners, assignments, and live classes.")

    connection = get_connection()

    try:
        courses = pd.read_sql_query(
            """
            SELECT
                c.id,
                c.title,
                c.category,
                c.difficulty,
                COUNT(DISTINCT e.id) AS enrolled_students
            FROM courses c
            LEFT JOIN enrollments e
                ON e.course_id = c.id
            WHERE c.instructor_id = ?
            GROUP BY c.id
            ORDER BY c.title
            """,
            connection,
            params=(user["id"],)
        )

        course_ids = courses["id"].tolist()

        if course_ids:
            id_placeholders = ", ".join(["?"] * len(course_ids))

            assignments = pd.read_sql_query(
                f"""
                SELECT
                    a.id,
                    a.title,
                    a.due_date,
                    a.points,
                    c.title AS course
                FROM assignments a
                JOIN courses c ON c.id = a.course_id
                WHERE c.instructor_id = ?
                ORDER BY a.due_date ASC
                """,
                connection,
                params=(user["id"],)
            )

            live_classes = pd.read_sql_query(
                f"""
                SELECT
                    lc.id,
                    lc.title,
                    lc.scheduled_at,
                    lc.meeting_link,
                    c.title AS course
                FROM live_classes lc
                JOIN courses c ON c.id = lc.course_id
                WHERE c.instructor_id = ?
                ORDER BY lc.scheduled_at ASC
                """,
                connection,
                params=(user["id"],)
            )

            progress = pd.read_sql_query(
                f"""
                SELECT
                    e.course_id,
                    AVG(e.progress) AS average_progress
                FROM enrollments e
                WHERE e.course_id IN ({id_placeholders})
                GROUP BY e.course_id
                """,
                connection,
                params=tuple(course_ids)
            )
        else:
            assignments = pd.DataFrame()
            live_classes = pd.DataFrame()
            progress = pd.DataFrame()

    finally:
        connection.close()

    upcoming_assignments = []

    for item in assignments.to_dict("records"):
        due_date = parse_schedule(item["due_date"])

        if due_date is not None and due_date >= now:
            item["scheduled"] = due_date
            upcoming_assignments.append(item)

    upcoming_assignments.sort(key=lambda item: item["scheduled"])

    upcoming_classes = []

    for item in live_classes.to_dict("records"):
        scheduled_at = parse_schedule(item["scheduled_at"])

        if scheduled_at is not None and scheduled_at >= now:
            item["scheduled"] = scheduled_at
            upcoming_classes.append(item)

    upcoming_classes.sort(key=lambda item: item["scheduled"])

    total_students = int(courses["enrolled_students"].sum()) if not courses.empty else 0

    average_progress = None

    if not progress.empty:
        average_progress = round(progress["average_progress"].mean())

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Your courses", len(courses))
    col2.metric("Enrolled learners", total_students)
    col3.metric(
        "Average progress",
        f"{average_progress}%" if average_progress is not None else "No data"
    )
    col4.metric("Upcoming live classes", len(upcoming_classes))

    st.divider()
    st.subheader("Your courses")

    if courses.empty:
        st.info("You have not created any courses yet.")
    else:
        st.dataframe(
            courses,
            use_container_width=True,
            hide_index=True
        )

    st.divider()
    st.subheader("Upcoming live classes")

    if not upcoming_classes:
        st.info("No upcoming live classes scheduled.")

    for live_class in upcoming_classes[:5]:
        with st.container(border=True):
            st.markdown(f"**{live_class['title']}**")
            st.caption(live_class["course"])
            st.write(
                live_class["scheduled"].strftime(
                    "%d %b %Y · %I:%M %p"
                )
            )

            meeting_link = str(live_class["meeting_link"] or "").strip()

            if meeting_link.startswith(("https://", "http://")):
                st.link_button("Open meeting", meeting_link)
            else:
                st.caption("Meeting link has not been added.")

    st.divider()
    st.subheader("Upcoming assignment deadlines")

    if not upcoming_assignments:
        st.info("No upcoming assignment deadlines.")

    for assignment in upcoming_assignments[:5]:
        with st.container(border=True):
            st.markdown(f"**{assignment['title']}**")
            st.caption(assignment["course"])
            st.write(
                assignment["scheduled"].strftime(
                    "%d %b %Y · %I:%M %p"
                )
            )
            st.caption(f"{assignment['points']} points")

    st.divider()
    st.subheader("Course progress")

    if progress.empty:
        st.info("No enrollment progress data available yet.")
    else:
        progress_chart = progress.merge(
            courses[["id", "title"]],
            left_on="course_id",
            right_on="id",
            how="left"
        )

        progress_chart["Average progress"] = progress_chart[
            "average_progress"
        ].round(1)

        st.bar_chart(
            progress_chart.set_index("title")["Average progress"]
        )


def create_course_page():
    st.title("Create course")
    st.caption("Publish a new learning program")

    with st.form("create_course_form"):
        title = st.text_input("Course title")
        description = st.text_area("Course description")
        category = st.text_input("Category", value="AI & ML")
        difficulty = st.selectbox(
            "Difficulty",
            ["Beginner", "Intermediate", "Advanced"]
        )

        submitted = st.form_submit_button(
            "Create course",
            use_container_width=True
        )

    if submitted:
        if not title or not description:
            st.error("Course title and description are required.")
            return

        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute(
            """
            INSERT INTO courses
            (title, description, category, difficulty, instructor_id)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                title,
                description,
                category,
                difficulty,
                st.session_state.user["id"]
            )
        )

        course_id = cursor.lastrowid

        cursor.execute(
            """
            INSERT INTO lessons
            (course_id, title, content, duration_minutes)
            VALUES (?, ?, ?, ?)
            """,
            (
                course_id,
                "1.1 Course Introduction",
                "Welcome to your new NEXUS LMS course.",
                10
            )
        )

        connection.commit()
        connection.close()

        st.success("Course created successfully.")
        st.session_state.page = "instructor"
        st.rerun()


# =========================
# ADMIN
# =========================

def admin_page():
    st.title("Admin dashboard")
    st.caption("Monitor users, courses, enrollments, live classes, and certificates.")

    connection = get_connection()

    try:
        users = pd.read_sql_query(
            """
            SELECT
                id,
                full_name,
                email,
                role,
                created_at
            FROM users
            ORDER BY created_at DESC
            """,
            connection
        )

        courses = pd.read_sql_query(
            """
            SELECT
                c.id,
                c.title,
                c.category,
                c.difficulty,
                u.full_name AS instructor,
                COUNT(e.id) AS enrolled_students
            FROM courses c
            JOIN users u
                ON u.id = c.instructor_id
            LEFT JOIN enrollments e
                ON e.course_id = c.id
            GROUP BY c.id
            ORDER BY c.title
            """,
            connection
        )

        enrollments = pd.read_sql_query(
            """
            SELECT
                e.id,
                u.full_name AS student,
                c.title AS course,
                e.progress,
                e.enrolled_at
            FROM enrollments e
            JOIN users u ON u.id = e.student_id
            JOIN courses c ON c.id = e.course_id
            ORDER BY e.enrolled_at DESC
            """,
            connection
        )

        live_classes = pd.read_sql_query(
            """
            SELECT
                lc.id,
                lc.title,
                c.title AS course,
                lc.instructor_name,
                lc.scheduled_at,
                lc.meeting_link
            FROM live_classes lc
            JOIN courses c ON c.id = lc.course_id
            ORDER BY lc.scheduled_at ASC
            """,
            connection
        )

        certificates = pd.read_sql_query(
            """
            SELECT
                cert.id,
                u.full_name AS student,
                c.title AS course,
                cert.issued_at
            FROM certificates cert
            JOIN users u ON u.id = cert.student_id
            JOIN courses c ON c.id = cert.course_id
            ORDER BY cert.issued_at DESC
            """,
            connection
        )

    finally:
        connection.close()

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Total users", len(users))
    col2.metric("Total courses", len(courses))
    col3.metric("Total enrollments", len(enrollments))
    col4.metric("Certificates issued", len(certificates))

    col5, col6, col7, col8 = st.columns(4)

    col5.metric("Live classes", len(live_classes))
    col6.metric(
        "Students",
        len(users[users["role"] == "student"])
    )
    col7.metric(
        "Instructors",
        len(users[users["role"] == "instructor"])
    )
    col8.metric(
        "Admins",
        len(users[users["role"] == "admin"])
    )

    st.divider()
    st.subheader("Users")

    if users.empty:
        st.info("No users found.")
    else:
        st.dataframe(
            users,
            use_container_width=True,
            hide_index=True
        )

    st.divider()
    st.subheader("Courses")

    if courses.empty:
        st.info("No courses have been created yet.")
    else:
        st.dataframe(
            courses,
            use_container_width=True,
            hide_index=True
        )

    st.divider()
    st.subheader("Recent enrollments")

    if enrollments.empty:
        st.info("No enrollments recorded yet.")
    else:
        st.dataframe(
            enrollments.head(10),
            use_container_width=True,
            hide_index=True
        )

    st.divider()
    st.subheader("Live class schedule")

    if live_classes.empty:
        st.info("No live classes scheduled.")
    else:
        st.dataframe(
            live_classes,
            use_container_width=True,
            hide_index=True
        )

    st.divider()
    st.subheader("Issued certificates")

    if certificates.empty:
        st.info("No certificates have been issued yet.")
    else:
        st.dataframe(
            certificates,
            use_container_width=True,
            hide_index=True
        )


def analytics_dashboard():
    st.title("Analytics dashboard")
    st.caption("Explore platform-wide and course-specific learning insights.")

    connection = get_connection()

    try:
        users = pd.read_sql_query(
            """
            SELECT id, full_name, role, created_at
            FROM users
            """,
            connection
        )

        courses = pd.read_sql_query(
            """
            SELECT id, title, category, difficulty
            FROM courses
            ORDER BY title
            """,
            connection
        )

        enrollments = pd.read_sql_query(
            """
            SELECT
                e.id,
                e.student_id,
                e.course_id,
                e.progress,
                e.enrolled_at,
                c.title AS course
            FROM enrollments e
            JOIN courses c ON c.id = e.course_id
            """,
            connection
        )

        quiz_attempts = pd.read_sql_query(
            """
            SELECT
                qa.id,
                qa.score,
                qa.total_questions,
                qa.submitted_at,
                c.title AS course
            FROM quiz_attempts qa
            JOIN quizzes q ON q.id = qa.quiz_id
            JOIN courses c ON c.id = q.course_id
            WHERE qa.total_questions > 0
            """,
            connection
        )

        live_classes = pd.read_sql_query(
            """
            SELECT
                lc.id,
                lc.title,
                lc.scheduled_at,
                c.title AS course
            FROM live_classes lc
            JOIN courses c ON c.id = lc.course_id
            """,
            connection
        )

        certificates = pd.read_sql_query(
            """
            SELECT
                cert.id,
                cert.issued_at,
                c.title AS course
            FROM certificates cert
            JOIN courses c ON c.id = cert.course_id
            """,
            connection
        )

    finally:
        connection.close()

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Total users", len(users))
    col2.metric("Total courses", len(courses))
    col3.metric("Total enrollments", len(enrollments))
    col4.metric("Certificates issued", len(certificates))

    st.divider()
    st.subheader("Platform overview")

    overview_tab, course_tab = st.tabs(
        ["Platform overview", "Course details"]
    )

    with overview_tab:
        st.subheader("Enrollments over time")

        if enrollments.empty:
            st.info("No enrollment data available yet.")
        else:
            enrollment_trend = enrollments.copy()
            enrollment_trend["enrolled_at"] = pd.to_datetime(
                enrollment_trend["enrolled_at"],
                errors="coerce"
            )
            enrollment_trend["date"] = enrollment_trend[
                "enrolled_at"
            ].dt.date

            daily_enrollments = (
                enrollment_trend
                .groupby("date")
                .size()
                .reset_index(name="Enrollments")
            )

            st.bar_chart(
                daily_enrollments.set_index("date")
            )

        st.subheader("Enrollments by course")

        if enrollments.empty:
            st.info("No course enrollment data available yet.")
        else:
            course_enrollments = (
                enrollments
                .groupby("course")
                .size()
                .reset_index(name="Enrollments")
            )

            st.bar_chart(
                course_enrollments.set_index("course")
            )

        st.subheader("Certificates by course")

        if certificates.empty:
            st.info("No certificates issued yet.")
        else:
            certificate_counts = (
                certificates
                .groupby("course")
                .size()
                .reset_index(name="Certificates")
            )

            st.bar_chart(
                certificate_counts.set_index("course")
            )

    with course_tab:
        if courses.empty:
            st.info("No courses available.")
        else:
            selected_course = st.selectbox(
                "Select a course",
                courses["title"].tolist(),
                key="analytics_course_selector"
            )

            selected_course_id = int(
                courses.loc[
                    courses["title"] == selected_course,
                    "id"
                ].iloc[0]
            )

            course_enrollments = enrollments[
                enrollments["course_id"] == selected_course_id
            ]

            course_quiz_attempts = quiz_attempts[
                quiz_attempts["course"] == selected_course
            ]

            course_live_classes = live_classes[
                live_classes["course"] == selected_course
            ]

            course_certificates = certificates[
                certificates["course"] == selected_course
            ]

            metric1, metric2, metric3, metric4 = st.columns(4)

            metric1.metric(
                "Enrolled students",
                len(course_enrollments)
            )

            if course_enrollments.empty:
                metric2.metric("Average progress", "No data")
            else:
                metric2.metric(
                    "Average progress",
                    f"{round(course_enrollments['progress'].mean())}%"
                )

            metric3.metric(
                "Quiz attempts",
                len(course_quiz_attempts)
            )

            metric4.metric(
                "Certificates issued",
                len(course_certificates)
            )

            st.divider()
            st.subheader("Course information")

            course_info = courses[
                courses["id"] == selected_course_id
            ].iloc[0]

            st.markdown(f"**{course_info['title']}**")
            st.caption(
                f"{course_info['category']} · "
                f"{course_info['difficulty']}"
            )

            st.divider()
            st.subheader("Live classes")

            if course_live_classes.empty:
                st.info("No live classes scheduled for this course.")
            else:
                st.dataframe(
                    course_live_classes,
                    use_container_width=True,
                    hide_index=True
                )

            st.divider()
            st.subheader("Enrolled students")

            if course_enrollments.empty:
                st.info("No students are enrolled in this course yet.")
            else:
                student_details = course_enrollments.merge(
                    users[["id", "full_name", "role"]],
                    left_on="student_id",
                    right_on="id",
                    how="left"
                )

                student_details = student_details[
                    ["full_name", "progress", "enrolled_at"]
                ]

                st.dataframe(
                    student_details,
                    use_container_width=True,
                    hide_index=True
                )

            st.divider()
            st.subheader("Quiz performance")

            if course_quiz_attempts.empty:
                st.info("No quiz attempts recorded for this course.")
            else:
                quiz_details = course_quiz_attempts.copy()
                quiz_details["Score percentage"] = (
                    quiz_details["score"]
                    / quiz_details["total_questions"]
                    * 100
                ).round(1)

                st.dataframe(
                    quiz_details[
                        ["course", "score", "total_questions", "Score percentage"]
                    ],
                    use_container_width=True,
                    hide_index=True
                )

            st.divider()
            st.subheader("Certificates")

            if course_certificates.empty:
                st.info("No certificates issued for this course yet.")
            else:
                st.dataframe(
                    course_certificates,
                    use_container_width=True,
                    hide_index=True
                )


def live_class_room_page():
    user = st.session_state.user

    selected_class_id = st.session_state.get(
        "selected_live_class_id"
    )

    if selected_class_id is None:
        st.warning("Select a live class first.")
        return

    connection = get_connection()

    live_class = pd.read_sql_query(
        """
        SELECT
            lc.id,
            lc.title,
            lc.instructor_name,
            lc.scheduled_at,
            lc.meeting_link,
            c.title AS course
        FROM live_classes lc
        JOIN courses c ON c.id = lc.course_id
        WHERE lc.id = ?
        """,
        connection,
        params=(selected_class_id,)
    )
    connection.close()

    if live_class.empty:
        st.warning("Live class not found.")
        return

    live_class = live_class.iloc[0]

    st.title(live_class["title"])
    st.caption(
        f"{live_class['course']} · "
        f"Instructor: {live_class['instructor_name']}"
    )

    room_name = f"nexus-lms-class-{live_class['id']}"

    st.info(
        "Use the controls at the bottom of the meeting window to turn on "
        "your camera, microphone, share your screen, chat, or leave."
    )

    components.html(
        f"""
        <script src="https://meet.jit.si/external_api.js"></script>
        <div id="nexus-meet" style="height: 700px; width: 100%;
            border-radius: 12px; overflow: hidden;"></div>
        <script>
            const domain = 'meet.jit.si';
            const options = {{
                roomName: '{room_name}',
                width: '100%',
                height: 700,
                parentNode: document.querySelector('#nexus-meet'),
                userInfo: {{
                    displayName: '{user["full_name"]}'
                }},
                configOverwrite: {{
                    prejoinPageEnabled: false
                }},
                interfaceConfigOverwrite: {{
                    MOBILE_APP_PROMO: false
                }}
            }};

            const api = new JitsiMeetExternalAPI(domain, options);
        </script>
        """,
        height=720
    )

    st.divider()

    if st.button("Back to live classes"):
        st.session_state.page = "live_classes"
        st.rerun()

def live_class_room_page():
    import streamlit.components.v1 as components

    user = st.session_state.user

    selected_class_id = st.session_state.get(
        "selected_live_class_id"
    )

    if selected_class_id is None:
        st.warning("Select a live class first.")
        return

    connection = get_connection()

    live_class = pd.read_sql_query(
        """
        SELECT
            lc.id,
            lc.title,
            lc.instructor_name,
            c.title AS course
        FROM live_classes lc
        JOIN courses c ON c.id = lc.course_id
        WHERE lc.id = ?
        """,
        connection,
        params=(selected_class_id,)
    )
    connection.close()

    if live_class.empty:
        st.warning("Live class not found.")
        return

    live_class = live_class.iloc[0]

    st.title(live_class["title"])
    st.caption(
        f"{live_class['course']} · "
        f"Instructor: {live_class['instructor_name']}"
    )

    room_name = f"nexus-lms-class-{live_class['id']}"

    st.info(
        "Allow camera and microphone access when prompted. "
        "Use the meeting controls for audio, video, chat, and screen sharing."
    )

    components.html(
        f"""
        <script src="https://meet.jit.si/external_api.js"></script>
        <div id="nexus-meet"
            style="height: 700px; width: 100%;
            border-radius: 12px; overflow: hidden;">
        </div>
        <script>
            const options = {{
                roomName: '{room_name}',
                width: '100%',
                height: 700,
                parentNode: document.querySelector('#nexus-meet'),
                userInfo: {{
                    displayName: '{user["full_name"]}'
                }},
                configOverwrite: {{
                    prejoinPageEnabled: false
                }}
            }};

            new JitsiMeetExternalAPI('meet.jit.si', options);
        </script>
        """,
        height=720
    )

    if st.button("Back to live classes"):
        st.session_state.page = "live_classes"
        st.rerun()

# =========================
# ROUTER
# =========================

def render_page():
    page = st.session_state.page

    if page == "dashboard":
        dashboard_page()

    elif page == "courses":
        courses_page()

    elif page == "course_detail":
        course_detail_page()

    elif page == "lesson":
        lesson_page()

    elif page == "ai_tutor":
        ai_tutor_page()

    elif page == "assessments":
        assessments_page()

    elif page == "assignment_submission":
        assignment_submission_page()

    elif page == "quiz_page":
        quiz_page()

    elif page == "quiz":
        quiz_page()

    elif page == "quiz_result":
        quiz_result_page()

    elif page == "live_classes":
        live_classes_page()

    elif page == "certificates":
        certificates_page()

    elif page == "notifications":
        notifications_page()

    elif page == "progress_report":
        progress_report_page()

    elif page == "instructor_analytics":
        instructor_analytics_page()

    elif page == "assignment_grading":
        assignment_grading_page()

    elif page == "quiz_builder":
        quiz_builder_page()

    elif page == "enrollment_management":
        student_enrollment_management_page()

    elif page == "admin_users":
        admin_user_management_page()

    elif page == "instructor":
        instructor_page()

    elif page == "live_studio":
        live_studio_page()

    elif page == "create_course":
        create_course_page()

    elif page == "admin":
        admin_page()

    elif page == "analytics":
        analytics_dashboard()

    elif page == "teaching_materials":
        teaching_materials_page()

    else:
        dashboard_page()


# =========================
# MAIN APP
# =========================
# =========================
# COURSE TEACHING MATERIALS
# =========================

from pathlib import Path
from uuid import uuid4
import hashlib


MATERIALS_DIRECTORY = (
    Path(__file__).resolve().parent / "uploads" / "course_materials"
)

ALLOWED_MATERIAL_TYPES = {
    ".pdf": "application/pdf",
    ".md": "text/markdown",
    ".txt": "text/plain",
    ".csv": "text/csv",
    ".py": "text/plain",
    ".ipynb": "application/x-ipynb+json",
    ".pptx": (
        "application/vnd.openxmlformats-officedocument."
        "presentationml.presentation"
    ),
    ".docx": (
        "application/vnd.openxmlformats-officedocument."
        "wordprocessingml.document"
    ),
}

MAX_MATERIAL_SIZE = 25 * 1024 * 1024


def initialize_teaching_materials():
    MATERIALS_DIRECTORY.mkdir(parents=True, exist_ok=True)

    connection = get_connection()

    try:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS course_materials (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                course_id INTEGER NOT NULL,
                uploaded_by INTEGER NOT NULL,
                title TEXT NOT NULL,
                description TEXT DEFAULT '',
                original_name TEXT NOT NULL,
                stored_name TEXT NOT NULL UNIQUE,
                mime_type TEXT NOT NULL,
                file_size INTEGER NOT NULL,
                content_hash TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(course_id, content_hash),
                FOREIGN KEY(course_id) REFERENCES courses(id),
                FOREIGN KEY(uploaded_by) REFERENCES users(id)
            )
            """
        )
        connection.commit()

    finally:
        connection.close()


def material_upload_allowed(course):
    user = st.session_state.get("user")

    if not user:
        return False

    return (
        user["role"] == "admin"
        or (
            user["role"] == "instructor"
            and int(course["instructor_id"]) == int(user["id"])
        )
    )


def material_read_allowed(course):
    user = st.session_state.get("user")

    if not user:
        return False

    if material_upload_allowed(course):
        return True

    connection = get_connection()

    try:
        enrollment = connection.execute(
            """
            SELECT id
            FROM enrollments
            WHERE student_id = ? AND course_id = ?
            LIMIT 1
            """,
            (int(user["id"]), int(course["id"]))
        ).fetchone()

        return enrollment is not None

    finally:
        connection.close()


def store_teaching_file(course, uploaded_file, title, description):
    if not material_upload_allowed(course):
        return False, "You cannot upload files to this course."

    original_name = uploaded_file.name.replace("\\", "/").split("/")[-1]
    extension = Path(original_name).suffix.lower()

    if extension not in ALLOWED_MATERIAL_TYPES:
        return False, "This file type is not supported."

    content = uploaded_file.getvalue()

    if not content:
        return False, "The selected file is empty."

    if len(content) > MAX_MATERIAL_SIZE:
        return False, "Each file must be 25 MB or smaller."

    content_hash = hashlib.sha256(content).hexdigest()
    stored_name = f"{uuid4().hex}{extension}"
    stored_path = MATERIALS_DIRECTORY / stored_name

    connection = get_connection()

    try:
        duplicate = connection.execute(
            """
            SELECT id
            FROM course_materials
            WHERE course_id = ? AND content_hash = ?
            """,
            (int(course["id"]), content_hash)
        ).fetchone()

        if duplicate:
            return False, f"Already uploaded: {original_name}"

        stored_path.write_bytes(content)

        connection.execute(
            """
            INSERT INTO course_materials (
                course_id,
                uploaded_by,
                title,
                description,
                original_name,
                stored_name,
                mime_type,
                file_size,
                content_hash
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                int(course["id"]),
                int(st.session_state.user["id"]),
                title.strip() or original_name,
                description.strip(),
                original_name,
                stored_name,
                ALLOWED_MATERIAL_TYPES[extension],
                len(content),
                content_hash
            )
        )

        connection.commit()
        return True, f"Uploaded successfully: {original_name}"

    except Exception:
        connection.rollback()
        stored_path.unlink(missing_ok=True)
        return False, f"Could not save: {original_name}"

    finally:
        connection.close()




def teaching_materials_page():
    user = st.session_state.get("user")

    if not user or user["role"] not in ("instructor", "admin"):
        st.error("Only instructors and admins can manage teaching materials.")
        return

    st.title("Teaching Materials")
    st.caption("Select a course and upload its learning resources.")

    initialize_teaching_materials()

    connection = get_connection()

    try:
        if user["role"] == "admin":
            courses = connection.execute(
                "SELECT * FROM courses ORDER BY title"
            ).fetchall()

        else:
            courses = connection.execute(
                """
                SELECT *
                FROM courses
                WHERE instructor_id = ?
                ORDER BY title
                """,
                (int(user["id"]),)
            ).fetchall()

    finally:
        connection.close()

    if not courses:
        st.info("Create a course first.")
        return

    course_lookup = {course["id"]: course for course in courses}

    selected_course = st.selectbox(
        "Select course",
        options=list(course_lookup),
        format_func=lambda course_id: course_lookup[course_id]["title"]
    )

    st.divider()
    course_materials_section(selected_course)

def course_materials_section(course_id):
    initialize_teaching_materials()

    connection = get_connection()

    try:
        course = connection.execute(
            "SELECT * FROM courses WHERE id = ?",
            (int(course_id),)
        ).fetchone()

    finally:
        connection.close()

    if course is None:
        st.error("Course not found.")
        return

    st.subheader("Course teaching materials")

    if not material_read_allowed(course):
        st.info("Enroll in this course to access teaching files.")
        return

    if material_upload_allowed(course):
        with st.expander("Upload teaching files", expanded=True):
            st.caption(
                "Upload notes, slides, PDFs, notebooks, or Python examples. "
                "Maximum file size: 25 MB each."
            )

            with st.form(
                f"teaching_upload_{course_id}",
                clear_on_submit=True
            ):
                title = st.text_input(
                    "Material title",
                    placeholder="Example: Introduction to Generative AI"
                )

                description = st.text_area(
                    "Description and source",
                    placeholder=(
                        "Describe the material and include its original "
                        "source and required attribution."
                    )
                )

                files = st.file_uploader(
                    "Choose teaching files",
                    type=[
                        "pdf", "md", "txt", "csv",
                        "py", "ipynb", "pptx", "docx"
                    ],
                    accept_multiple_files=True,
                    key=f"teaching_files_{course_id}"
                )

                submitted = st.form_submit_button(
                    "Save teaching materials"
                )

            if submitted:
                if not files:
                    st.warning("Choose at least one file.")

                else:
                    for uploaded_file in files:
                        file_title = (
                            title if len(files) == 1 else uploaded_file.name
                        )

                        success, message = store_teaching_file(
                            course,
                            uploaded_file,
                            file_title,
                            description
                        )

                        if success:
                            st.success(message)
                        else:
                            st.warning(message)

    connection = get_connection()

    try:
        materials = connection.execute(
            """
            SELECT cm.*, u.full_name AS uploader_name
            FROM course_materials cm
            JOIN users u ON u.id = cm.uploaded_by
            WHERE cm.course_id = ?
            ORDER BY cm.created_at DESC, cm.id DESC
            """,
            (int(course_id),)
        ).fetchall()

    finally:
        connection.close()

    if not materials:
        st.info("No teaching files uploaded for this course yet.")
        return

    seen_material_ids = set()
    unique_materials = []

    for material in materials:
        material_id = material["id"]

        if material_id in seen_material_ids:
            continue

        seen_material_ids.add(material_id)
        unique_materials.append(material)

    for material in unique_materials:
        with st.container(border=True):
            st.write(material["title"])

            if material["description"]:
                st.write(material["description"])

            st.caption(
                f"{material['original_name']} | "
                f"{material['file_size'] / 1024:.1f} KB | "
                f"Uploaded by {material['uploader_name']}"
            )

            file_path = MATERIALS_DIRECTORY / material["stored_name"]

            if file_path.resolve().parent != MATERIALS_DIRECTORY.resolve():
                st.error("Invalid file location.")
                continue

            if not file_path.is_file():
                st.warning("File missing. Ask the instructor to upload it again.")
                continue

            st.download_button(
                "Download material",
                data=file_path.read_bytes(),
                file_name=material["original_name"],
                mime=material["mime_type"],
                key=f"teaching_download_{course_id}_{material['id']}"
            )

            extension = file_path.suffix.lower()

            if extension == ".pdf":
                with st.expander("Preview PDF"):
                    try:
                        with file_path.open("rb") as pdf_file:
                            st.pdf(pdf_file, height=600)
                    except (OSError, ValueError):
                        st.warning(
                            "PDF preview unavailable. Download the file to read it."
                        )

            if extension in (".md", ".txt", ".py"):
                with st.expander("Read teaching material"):
                    try:
                        text = file_path.read_text(encoding="utf-8-sig")

                        if extension == ".md":
                            st.markdown(text, unsafe_allow_html=False)

                        elif extension == ".py":
                            st.code(text, language="python")

                        else:
                            st.text(text)

                    except (UnicodeDecodeError, OSError):
                        st.warning(
                            "Preview unavailable. Download the file to read it."
                        )
    
def main():
    if st.session_state.user is None:
        authentication_page()
        return

    sidebar()
    render_page()


if __name__ == "__main__":
    main()