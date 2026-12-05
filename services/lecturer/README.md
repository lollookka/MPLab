# Lecturer Question Management — MPLab

**Course:** WIF3010 Programming Language Paradigms  
**Project:** MPLab — Multi-Language Programming Lab  
**Group:** Group 4 — Team Fahh  
**Component:** Lecturer Question Management  
**Academic Session:** Semester 1, 2026/2027  
**Institution:** Universiti Malaya  
**Related Specification:** MPLab API Specification v1.1

---

## 1. Overview

Lecturer Question Management is Group 4's shared-platform responsibility in the MPLab project.

This component allows lecturers to create, retrieve, update and delete programming questions. It also provides question validation, persistent storage and test-case management to support programming exercises and automated assessment.

Lecturer Question Management is developed separately from the Python Execution Module.

**Python Module:** `languages/python/`  
**Lecturer Question Management:** `services/lecturer/`

The lecturer service integrates with:

- **Group 3:** Shared frontend and lecturer interface.
- **Group 5:** Automated assessment and test-case execution.
- **Group 6:** Student submissions and results management.

**Current Status:** Repository structure and initial documentation have been created. Group 5 has provided its proposed question and test-case requirements. Backend implementation and testing remain to be completed.

## 2. Group Members and Responsibilities

Group 4 consists of six members.

| No. | Member | Overall Project Responsibilities |
|---|---|---|
| 1 | Shaif Ahmad Bin Tufail Ahmad | Task E Integration and Testing, Project Coordination, GitHub Management |
| 2 | Keertti A/P Rasanran | Task A Python Investigation, Question Creation and Editing |
| 3 | Sanchay A/L Ravindran | Task C Output/Error Handling, Question Retrieval and Deletion |
| 4 | Yashveena S. Jayaganthan | Task D Python Demonstrations, Task E Testing |
| 5 | Maredu Anes | Task B CPython Installation, Task C Interpreter Execution |
| 6 | Liang Bohao | Lecturer Question Validation, Storage and Quality Assurance |

### 2.1 Lecturer Question Management Assignments

| Member | Assigned Work |
|---|---|
| Keertti A/P Rasanran | Question creation and editing |
| Sanchay A/L Ravindran | Question retrieval, listing and deletion |
| Liang Bohao | Question validation, SQLite storage and quality assurance |
| Shaif Ahmad Bin Tufail Ahmad | Integration coordination, API contract and GitHub reviews |

Maredu and Yashveena primarily contribute to the separate Python language module.

## 3. Features and Functional Requirements

The Lecturer Question Management component supports the following planned functionality.

| Feature | Description |
|---|---|
| Create Question | Allow lecturers to create programming questions |
| List Questions | Retrieve a list of available questions |
| Retrieve Question | Retrieve a specific question using its unique ID |
| Update Question | Allow lecturers to modify existing questions |
| Delete Question | Allow lecturers to delete questions according to the agreed deletion policy |
| Question Validation | Validate question information and associated test cases |
| Question Storage | Persist question and test-case records using SQLite |
| Test Case Management | Add, retrieve, update and remove test cases associated with questions |
| Assessment Integration | Provide question and grading information to Group 5 |

### 3.1 Question Information

Each question contains the following information:

- Unique question ID.
- Question title.
- Question description.
- Required programming language.
- Associated test cases.
- Creation and modification timestamps where applicable.

The question description will use a documented text format. The exact choice between Markdown and plain text remains to be confirmed.

### 3.2 Test Case Management

Each question can contain multiple test cases.

A test case stores:

- Standard input (`stdin`).
- Expected standard output (`expected_stdout`).
- Visibility status (`is_hidden`).
- Execution order (`sort_order`).

The system must distinguish between student-visible information and grading information.

## 4. Technologies

| Component | Technology |
|---|---|
| Backend Language | Python |
| Database | SQLite |
| Communication | REST-style JSON API |
| Testing | Python automated testing |
| Frontend Integration | Group 3 shared frontend |
| Assessment Integration | Group 5 assessment service |

SQLite is used for persistent question and test-case storage.

Other groups must communicate with the lecturer service through its agreed API rather than accessing the SQLite database directly.

The execution API maintained by Group 1 does not define the lecturer question endpoints. These endpoints are documented separately in this README.

## 5. Repository Structure

The lecturer question management component is developed in the `group4/lecturer-questions` branch.

```text
services/lecturer/
├── README.md
├── question_service.py
├── question_queries.py
├── question_validation.py
├── question_storage.py
└── tests/
    └── test_lecturer_questions.py
```

### 5.1 File Responsibilities

| File | Purpose | Assigned Member |
|---|---|---|
| `README.md` | Component documentation | Shaif |
| `question_service.py` | Question creation, editing and service coordination | Keertti |
| `question_queries.py` | Question retrieval, listing and deletion | Sanchay |
| `question_validation.py` | Question and test-case validation | Liang |
| `question_storage.py` | SQLite database operations | Liang |
| `tests/test_lecturer_questions.py` | Component testing and quality assurance | Liang, with integration coordination by Shaif |

Some files may currently contain placeholder content. Their presence does not indicate completed implementation.

## 6. System Architecture and Workflow

The lecturer service acts as the backend between Group 3's frontend, the SQLite database and Group 5's assessment service.

### 6.1 Lecturer Question Management Workflow

1. A lecturer accesses the question management interface developed by Group 3.
2. The frontend sends a request to Group 4's lecturer question service.
3. The service validates the submitted question information.
4. The appropriate create, retrieve, update or delete operation is performed.
5. The database stores or retrieves the relevant question and test-case records.
6. The service returns the appropriate JSON response to the frontend.

### 6.2 Assessment Workflow

1. Group 5 receives a grading request containing at least `question_id` and `source_code`.
2. Group 5 requests the question's complete
