
# Lecturer Question Management — MPLab

**Course:** WIF3010 Programming Language Paradigms  
**Project:** MPLab — Multi-Language Programming Lab  
**Group:** Group 4 — Team Fahh  
**Component:** Lecturer Question Management  
**Academic Session:** Semester 1, 2026/2027  
**Institution:** Universiti Malaya  
**Related Specification:** MPLab API Specification v1.1

## 1. Overview

Lecturer Question Management is Group 4's shared-platform responsibility in the MPLab project.

This component is intended to allow lecturers to create, retrieve, update and delete programming questions. It also provides validation and persistent storage functionality to support programming exercises and assessment.

Lecturer Question Management is developed separately from the Python Execution Module.

**Python Module:** `languages/python/`  
**Lecturer Question Management:** `services/lecturer/`

The lecturer service will integrate with Group 3's frontend and Group 5's automated assessment component.

**Current Status:** Initial repository structure and documentation created. Implementation and testing are pending verification.

## 2. Group Members and Responsibilities

Group 4 consists of six members.

| No. | Member | Overall Project Responsibilities |
|---|---|---|
| 1 | Shaif Ahmad Bin Tufail Ahmad | Task E Integration and Testing, Project Coordination |
| 2 | Keertti A/P Rasanran | Task A Python Investigation, Question Creation and Editing |
| 3 | Sanchay A/L Ravindran | Task C Output/Error Handling, Question Retrieval and Deletion |
| 4 | Yashveena S. Jayaganthan | Task D Python Demonstrations, Task E Testing |
| 5 | Maredu Anes | Task B CPython Installation, Task C Interpreter Execution |
| 6 | Liang Bohao | Lecturer Question Validation, Storage and Quality Assurance |

### Lecturer Question Management Assignments

| Member | Assigned Work |
|---|---|
| Keertti A/P Rasanran | Question creation and editing |
| Sanchay A/L Ravindran | Question retrieval and deletion |
| Liang Bohao | Question validation, SQLite storage and quality assurance |
| Shaif Ahmad Bin Tufail Ahmad | Integration coordination and GitHub reviews |

Maredu and Yashveena primarily contribute to the separate Python language module.

## 3. Planned Features

The Lecturer Question Management component is intended to support the following features.

| Feature | Description |
|---|---|
| Create Question | Add new programming questions |
| List Questions | Retrieve a list of stored questions |
| Retrieve Question | Retrieve a question using its ID |
| Update Question | Edit an existing question |
| Delete Question | Remove a question according to the agreed deletion policy |
| Question Validation | Validate question details and associated information |
| Question Storage | Store, update and retrieve question records |
| Test Case Management | Associate questions with test inputs and expected outputs |
| Assessment Integration | Provide question information to Group 5 |

The final question fields, test-case structure and API behavior will be confirmed with the relevant groups.

## 4. Proposed Technologies

| Component | Proposed Technology |
|---|---|
| Backend Language | Python |
| Database | SQLite |
| Communication | REST-style JSON API |
| Testing | Python automated testing |

These technologies are proposed by Group 4.

Group 1's execution API specification does not define the lecturer question management API. Therefore, the final REST endpoints and database structure must be agreed upon separately with Groups 3 and 5.

## 5. Repository Folder Structure

The initial folder structure has been created in the `group4/lecturer-questions` branch.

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

### File Responsibilities

| File | Purpose | Assigned Member |
|---|---|---|
| `README.md` | Component documentation | Shaif |
| `question_service.py` | Question creation, editing and service coordination | Keertti |
| `question_queries.py` | Question retrieval, listing and deletion | Sanchay |
| `question_validation.py` | Question information validation | Liang |
| `question_storage.py` | SQLite database operations | Liang |
| `tests/test_lecturer_questions.py` | Component testing and quality assurance | Liang, with integration coordination by Shaif |

Some files may currently contain placeholder content. Implementation and testing must be completed by the assigned members.

## 6. Proposed Component Workflow

The intended workflow is:

1. A lecturer accesses the question management interface developed by Group 3.
2. The frontend sends a request to Group 4's lecturer question service.
3. The service validates the submitted question information.
4. The appropriate create, retrieve, update or delete operation is performed.
5. The database stores or retrieves the relevant records.
6. The service returns a response to the frontend.
7. Group 5 retrieves the required question and test-case information through an agreed service interface.

### Proposed Architecture

```text
Group 3 — Lecturer Interface
             |
             v
Group 4 — Question Service
             |
             +--> Question Validation
             |
             +--> Create / Read / Update / Delete
             |
             v
       SQLite Database
             |
             v
Group 5 — Assessment Service
   (via agreed service API)
```

The exact communication interfaces must be confirmed before integration.

## 7. Question Storage and Validation

### 7.1 Proposed SQLite Database

SQLite is the proposed database technology for storing lecturer-authored questions and associated test cases.

The initial database design includes two tables.

### Questions Table

| Field | Description |
|---|---|
| `id` | Unique question identifier |
| `title` | Programming question title |
| `description` | Programming question description |
| `language` | Supported programming language |
| `created_at` | Question creation timestamp |
| `updated_at` | Last modification timestamp |

### Test Cases Table

| Field | Description |
|---|---|
| `id` | Unique test case identifier |
| `question_id` | Associated question identifier |
| `stdin` | Input supplied to the program |
| `expected_stdout` | Expected program output |
| `is_hidden` | Whether the test case is hidden from students |
| `sort_order` | Ordering of test cases |

The final database schema must be reviewed with Group 5.

### 7.2 Question Validation

The validation component is intended to check:

- Required question information.
- Supported programming language values.
- Valid data types and formats.
- Missing or invalid question identifiers.
- Valid question and test-case relationships.
- Data consistency.
- Invalid or incomplete question requests.

Supported language identifiers should follow Group 1's official API specification.

Additional validation rules will be determined after the question schema is finalized.

## 8. Proposed REST API Endpoints

The following endpoints are proposed for discussion with Groups 3 and 5.

They are not yet finalized.

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/questions` | Create a new programming question |
| GET | `/api/questions` | Retrieve a list of questions |
| GET | `/api/questions/{id}` | Retrieve a question by ID |
| PUT | `/api/questions/{id}` | Update an existing question |
| DELETE | `/api/questions/{id}` | Delete a question |

### Example Question Request

```json
{
  "title": "Add Two Numbers",
  "description": "Read two numbers and print their sum.",
  "language": "python",
  "test_cases": [
    {
      "stdin": "5 10\n",
      "expected_stdout": "15\n",
      "is_hidden": false
    }
  ]
}
```

The example is illustrative and does not represent a finalized API contract.

The following details require agreement:

- Question creation and editing fields.
- Request and response formats.
- Error handling.
- Question IDs.
- Test-case storage and retrieval.
- Hidden test-case visibility.
- Question deletion behavior.
- Lecturer authentication and authorization requirements, if included in the approved project scope.

## 9. Integration with Other Groups

| Group | Component | Integration Purpose |
|---|---|---|
| Group 3 | Frontend and Code Editor | Lecturer question creation and management interface |
| Group 5 | Automated Assessment | Retrieve questions and associated test cases |
| Group 6 | Student Submissions | Associate submitted solutions with question identifiers where required |
| Group 1 | API Specification | Consistent programming language identifiers and integration standards |
| Group 2 | Execution Controller | Execute submitted programs when requested through the assessment workflow |

The question management service should expose information through agreed interfaces rather than requiring other groups to access its database directly.

### Main Integration Requirements

**Group 3**

Confirm the required lecturer interface fields, request formats and expected responses.

**Group 5**

Confirm the question and test-case structure, assessment requirements and data retrieval interface.

**Group 6**

Confirm whether student submissions require question identifiers or additional question-related information.

The final interfaces must be approved before cross-group integration is considered complete.

## 10. Testing Plan

The Lecturer Question Management component will be tested using the following cases.

| Test Case | Expected Result |
|---|---|
| Create a valid question | Question successfully stored |
| Retrieve an existing question | Correct question returned |
| Retrieve a list of questions | Matching questions returned |
| Update an existing question | Stored information updated |
| Delete an existing question | Agreed deletion behavior applied |
| Submit invalid question data | Validation error returned |
| Retrieve an unknown question | Appropriate not-found response |
| Submit an unsupported language | Request rejected |
| Add test cases to a question | Test cases associated correctly |
| Retrieve question test cases | Correct associated test cases returned |
| Hidden test-case access | Hidden information protected according to agreed permissions |
| Database operation failure | Error handled appropriately |
| Frontend integration | Compatible requests and responses |
| Assessment integration | Group 5 can retrieve the required information |

Testing evidence and results must be documented after implementation.

**Testing Status:** Pending verification.

## 11. GitHub Development and Integration

**Official Repository:** https://github.com/lollookka/MPLab

**Development Branch:** `group4/lecturer-questions`

**Assigned Folder:** `services/lecturer/`

### Contribution Rules

1. Work on development branches rather than directly on `main`.
2. Keep changes within Group 4's assigned folders.
3. Coordinate file ownership before editing.
4. Commit changes using descriptive messages.
5. Test changes before requesting integration.
6. Open pull requests with titles beginning `G4:`.
7. Obtain the required approval before merging.
8. Do not commit credentials, confidential student data, VM details or API keys.

### Partner Group Review Requirement

According to MPLab API Specification v1.1, Section 5.4:

- Group 4's designated partner group is Group 5.
- Pull requests modifying `services/lecturer/` require review and approval from a member of Group 5.
- Changes limited to `languages/python/` can be approved by a member of Group 4.

Cross-group reviews help ensure the lecturer service is compatible with the assessment component.

## 12. Development Status

**Current Phase:** Initial Implementation Preparation

| Component | Status |
|---|---|
| Group member responsibilities | Defined |
| Lecturer development branch | Created |
| Component README | Documentation prepared |
| Initial folder structure | Created |
| Question creation and editing | Implementation pending verification |
| Question retrieval and deletion | Implementation pending verification |
| Question validation | Implementation pending verification |
| SQLite database storage | Proposed; implementation pending verification |
| REST API endpoints | Pending agreement with Groups 3 and 5 |
| Automated testing | Pending verification |
| Frontend integration | Pending |
| Assessment integration | Pending |
| Group 5 pull request review | Required before merging |

This document describes the component's planned implementation and integration approach. It does not claim that unfinished features have been implemented, deployed or successfully tested.

## 13. Next Steps

1. Confirm the question and test-case API with Groups 3 and 5.
2. Finalize the proposed database schema.
3. Implement question creation, retrieval, updating and deletion.
4. Implement question validation and SQLite storage.
5. Develop automated tests and record results.
6. Integrate with Group 3's lecturer interface.
7. Verify compatibility with Group 5's assessment service.
8. Request Group 5 review before merging shared-service changes.

## 14. References

- [MPLab Official Repository](https://github.com/lollookka/MPLab)
- [MPLab API Specification v1.1](../../API_SPEC.md)
- [Python Execution Module Branch](https://github.com/lollookka/MPLab/tree/group4/python-executor/languages/python)

---

**Group 4 — Team Fahh**  
WIF3010 Programming Language Paradigms  
Universiti Malaya  
Semester 1, 2026/2027
