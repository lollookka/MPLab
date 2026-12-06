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

**Current Status:** Group 5 has confirmed the core question and test-case data requirements. Phase 1 (SQLite storage) has been implemented, including question and test-case CRUD operations, database constraints, error handling and a dedicated storage test suite. Final verification is pending execution of the automated tests and confirmation of the question-deletion policy with Group 6. Phase 2 (input validation) and the question service/query layers remain in progress.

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
├── INTERFACE.md
├── question_service.py
├── question_queries.py
├── question_validation.py
├── question_storage.py
└── tests/
    ├── conftest.py
    ├── test_lecturer_questions.py
    └── test_question_storage.py
```

### 5.1 File Responsibilities

| File | Purpose | Assigned Member |
|---|---|---|
| `README.md` | Component documentation | Shaif |
| `INTERFACE.md` | Storage-layer interface contract | Liang |
| `question_service.py` | Question creation, editing and service coordination | Keertti |
| `question_queries.py` | Question retrieval, listing and deletion | Sanchay |
| `question_validation.py` | Question and test-case validation | Liang |
| `question_storage.py` | SQLite database operations | Liang |
| `tests/conftest.py` | Shared pytest fixtures for isolated database testing | Liang |
| `tests/test_question_storage.py` | Automated tests for SQLite storage operations | Liang |
| `tests/test_lecturer_questions.py` | Broader lecturer-service tests and integration testing | Liang, with coordination by Shaif |

**Implementation Progress:** `question_storage.py`, `INTERFACE.md`, `conftest.py` and `test_question_storage.py` have been added for Phase 1. The question service, query and validation modules, and broader lecturer-service tests remain to be implemented in their respective phases.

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
2. Group 5 requests the question's complete grading information from Group 4.
3. Group 4 returns the programming language and all associated test cases, including hidden test cases.
4. Group 5 submits each test case to Group 2's execution controller through `POST /api/execute`.
5. Group 5 compares the program output against the expected output.
6. Group 5 produces the aggregate assessment result for the requesting component.

### 6.3 Component Architecture

```text
                  Group 3
             Shared Frontend
                    |
                    v
          Group 4 — Lecturer Service
                    |
          +---------+---------+
          |                   |
          v                   v
    Validation          Question Service
                              |
                              v
                       SQLite Database
                              |
                              v
                       Group 5 — Assessment
                              |
                              v
                     Group 2 — Controller
                              |
                              v
                     Language Execution
```

The database is managed exclusively by Group 4's lecturer service. Group 5 retrieves grading information through the dedicated grading endpoint.

## 7. Database Design and Validation

### 7.1 Questions Table

Group 5 confirmed that an integer primary key is suitable for identifying questions. SQLite autoincrement is acceptable.

| Field | Data Type | Requirement | Description |
|---|---|---|---|
| `id` | INTEGER | Primary key | Unique question identifier |
| `title` | TEXT | Required | Question title displayed in the interface |
| `description` | TEXT | Required | Programming problem statement |
| `language` | TEXT | Required | Required programming language |
| `created_at` | TIMESTAMP | Optional | Question creation timestamp |
| `updated_at` | TIMESTAMP | Optional | Last modification timestamp |

The `id` field is referenced by Group 5's assessment component and Group 6's submissions component through `question_id`.

No additional slug is required.

### 7.2 Test Cases Table

Group 5 confirmed the following test-case structure.

| Field | Data Type | Requirement | Description |
|---|---|---|---|
| `id` | INTEGER | Required, primary key | Unique test-case identifier |
| `question_id` | INTEGER | Required, foreign key | Associated question identifier |
| `stdin` | TEXT | Required | Input supplied to the submitted program |
| `expected_stdout` | TEXT | Required | Expected program output |
| `is_hidden` | BOOLEAN | Required | Indicates whether the test case is hidden |
| `sort_order` | INTEGER | Required | Determines test execution order |

The `question_id` field references `Questions(id)`.

Each question may have multiple associated test cases.

The database must maintain referential integrity between questions and their test cases.

### 7.3 Database Relationships

```text
Questions
---------
id (PK)
title
description
language
created_at
updated_at
     |
     | 1
     |
     | Many
     v
Test_Cases
----------
id (PK)
question_id (FK)
stdin
expected_stdout
is_hidden
sort_order
```

### 7.4 Question Validation

The validation component checks:

- Required question information.
- Valid question titles and descriptions.
- Supported programming language identifiers.
- Valid question and test-case IDs.
- Required test-case fields.
- Correct data types and formats.
- Valid test-case relationships.
- Valid visibility values.
- Valid test-case ordering.
- Missing or incomplete request information.

Supported programming language identifiers must follow Group 1's API Specification v1.1, Section 4.

### 7.5 Data Consistency

The service must ensure:

- Every test case belongs to an existing question.
- Question IDs remain stable when questions are updated.
- Test cases are returned in `sort_order`.
- Updating a question does not unintentionally remove its test cases.
- Question deletion follows an agreed test-case deletion policy.

The final deletion behavior and description format should be documented before implementation is considered complete.

## 8. REST API Specification

The lecturer service exposes REST-style JSON endpoints for Group 3's frontend and Group 5's assessment component.

The following endpoints form the proposed integration contract based on Group 4's design and Group 5's response.

| Method | Endpoint | Purpose | Caller |
|---|---|---|---|
| GET | `/api/questions` | Retrieve a list of questions | Group 3 |
| GET | `/api/questions/{id}` | Retrieve student-facing question details | Group 3 |
| POST | `/api/questions` | Create a question | Group 3 |
| PUT | `/api/questions/{id}` | Update a question | Group 3 |
| DELETE | `/api/questions/{id}` | Delete a question | Group 3 |
| GET | `/api/questions/{id}/grading` | Retrieve complete grading information, including hidden test cases | Group 5 |

### 8.1 Create Question

**Method:** `POST`

**Endpoint:** `/api/questions`

Creates a new programming question and its associated test cases.

Example request:

```json
{
  "title": "Add Two Numbers",
  "description": "Read two numbers and print their sum.",
  "language": "python",
  "test_cases": [
    {
      "stdin": "5 10\n",
      "expected_stdout": "15\n",
      "is_hidden": false,
      "sort_order": 1
    }
  ]
}
```

The service validates the request and stores the question and associated test cases.

The question ID and test-case IDs are generated by the database.

### 8.2 Retrieve Question List

**Method:** `GET`

**Endpoint:** `/api/questions`

Retrieves a list of programming questions for the frontend.

The proposed summary response includes:

```json
{
  "questions": [
    {
      "id": 1,
      "title": "Add Two Numbers",
      "language": "python"
    }
  ]
}
```

The final list response format and any additional fields must be confirmed with Group 3.

### 8.3 Retrieve Individual Question

**Method:** `GET`

**Endpoint:** `/api/questions/{id}`

Retrieves an individual question for display to students or use by the frontend.

The response may include:

- Question ID.
- Title.
- Description.
- Required programming language.
- Student-visible test-case information, according to the agreed frontend requirements.

**Security requirement:** Hidden test-case expected outputs must never be exposed through this student-facing endpoint.

The exact visibility and sample-input response format must be confirmed with Group 3.

### 8.4 Update Question

**Method:** `PUT`

**Endpoint:** `/api/questions/{id}`

Updates an existing question and its associated test cases.

The update operation must:

- Verify that the question exists.
- Validate the submitted information.
- Preserve the question's stable ID.
- Update the associated test cases according to the agreed update behavior.
- Maintain database consistency.

### 8.5 Delete Question

**Method:** `DELETE`

**Endpoint:** `/api/questions/{id}`

Deletes an existing question according to the agreed deletion policy.

The service must handle unknown question IDs and maintain referential integrity with associated test cases.

The final deletion behavior must be coordinated with Group 6 because submissions may reference existing question IDs.

### 8.6 Retrieve Grading Information

**Method:** `GET`

**Endpoint:** `/api/questions/{id}/grading`

This endpoint is intended for Group 5's assessment service.

It returns the complete question information and all associated test cases, including:

- Test-case IDs.
- Question IDs.
- Standard input.
- Expected standard output.
- Hidden or visible status.
- Execution order.

Example response:

```json
{
  "question_id": 1,
  "title": "Add Two Numbers",
  "description": "Read two numbers and print their sum.",
  "language": "python",
  "test_cases": [
    {
      "id": 10,
      "question_id": 1,
      "stdin": "5 10\n",
      "expected_stdout": "15\n",
      "is_hidden": false,
      "sort_order": 1
    },
    {
      "id": 11,
      "question_id": 1,
      "stdin": "20 30\n",
      "expected_stdout": "50\n",
      "is_hidden": true,
      "sort_order": 2
    }
  ]
}
```

This response is intended for assessment use, not direct student access.

Access restrictions for this endpoint must be agreed upon and implemented before deployment.

### 8.7 Error Handling

The service should return consistent JSON error responses for:

- Invalid question data.
- Missing required fields.
- Unsupported languages.
- Unknown question IDs.
- Invalid test-case information.
- Database operation failures.
- Invalid request formats.

The exact HTTP status codes and error response structure must be agreed with Group 3 and Group 5.

## 9. Integration with Other Groups

### 9.1 Group 3 — Frontend and Code Editor

Group 3 is responsible for the shared web interface and code editor.

Group 4 provides the lecturer question management backend.

Integration requirements:

- Retrieve the list of questions.
- Display individual question information.
- Create new questions.
- Edit existing questions.
- Delete questions.
- Manage associated test cases.
- Display appropriate validation and error messages.

Group 4 and Group 3 must confirm the distinction between student-facing question information and the lecturer's full question editor.

The final response fields and frontend requirements remain subject to confirmation.

### 9.2 Group 5 — Automated Assessment

Group 5 is responsible for automated assessment and test-case execution.

Group 5 has provided the following requirements:

- Integer question IDs using SQLite autoincrement are acceptable.
- Assessment and Group 6 submissions will reference `question_id`.
- Question records require `id`, `title`, `description` and `language`.
- Test cases require `id`, `question_id`, `stdin`, `expected_stdout`, `is_hidden` and `sort_order`.
- Assessment retrieves grading information through `GET /api/questions/{id}/grading`.
- Assessment must run both visible and hidden test cases.
- Hidden expected outputs must not be exposed to students.
- Test cases are executed in `sort_order`.

#### Output Comparison Rules

Group 5 proposes the following output comparison procedure:

1. Normalize line endings to `\n`.
2. Compare the full output strings.
3. Do not trim trailing whitespace unless both groups agree to change the rule.

Group 5 will document its comparison rules in `services/assessment/README.md`.

#### Assessment Result Handling

Group 5 proposes an aggregate grading response containing:

- `question_id`
- `passed`
- `total`
- `results`

Each individual result may contain:

- `test_case_id`
- `passed`
- `is_hidden`
- `status`
- An optional message

For failed hidden test cases, the student-facing result must not reveal expected output or actual output. A generic failure message may be returned instead.

The final grading response contract must be coordinated with Group 3.

### 9.3 Group 6 — Student Submissions and Results

Group 6 is responsible for student submissions and results management.

The submission service will reference questions using `question_id`.

The following details require confirmation:

- Whether submission requests contain only `question_id` and `source_code`.
- Whether a `submission_id` is also required.
- Whether Group 5 must return or retain the submission ID.
- How submission results are associated with the corresponding question.

Group 4 must maintain stable question IDs to support this integration.

### 9.4 Group 1 — API Specification

Group 1 maintains the official MPLab API Specification.

Group 4 must follow API Specification v1.1 for supported programming language identifiers and relevant integration conventions.

The lecturer question management API is maintained separately because the execution API specification does not define these question-management endpoints.

### 9.5 Group 2 — Execution Controller

Group 2 provides the shared execution controller.

Group 4 does not execute student programs directly through the lecturer question service.

Instead, Group 5 retrieves the grading data from Group 4 and sends individual execution requests to Group 2 through the official execution API.

### 9.6 Partner Group Review Requirement

According to API Specification v1.1, Section 5.4:

- Group 4's designated partner group is Group 5.
- Pull requests modifying `services/lecturer/` require review and approval from a member of Group 5.

Group 5's review ensures that the lecturer service remains compatible with the automated assessment component.

## 10. Testing Plan

The lecturer question management component will be tested using automated tests and integration testing.

### 10.1 Question Management Tests

| Test Case | Expected Result |
|---|---|
| Create a valid question | Question successfully stored |
| Create a question with test cases | Question and test cases stored correctly |
| Retrieve an existing question | Correct question returned |
| Retrieve a list of questions | Matching questions returned |
| Update an existing question | Stored information updated |
| Delete an existing question | Agreed deletion behavior applied |
| Retrieve an unknown question | Appropriate not-found response |
| Submit invalid question data | Validation error returned |
| Submit an unsupported language | Request rejected |
| Submit missing required fields | Validation error returned |

### 10.2 Test Case Management Tests

| Test Case | Expected Result |
|---|---|
| Add test cases to a question | Test cases associated correctly |
| Retrieve test cases | Correct test cases returned |
| Update test cases | Associated test-case information updated |
| Delete a test case | Agreed deletion behavior applied |
| Retrieve test cases in order | Test cases returned according to `sort_order` |
| Submit invalid test-case data | Validation error returned |
| Use an unknown question ID | Appropriate error returned |

### 10.3 Hidden Test Case Security Tests

| Test Case | Expected Result |
|---|---|
| Retrieve student-facing question | Hidden expected outputs are not exposed |
| Retrieve grading information | All test cases are available to the authorised assessment service |
| Submit a hidden test case | Hidden status is maintained |
| Return failed hidden test result | Expected and actual output are not exposed to students |

### 10.4 Integration Tests

| Test Case | Expected Result |
|---|---|
| Group 3 retrieves questions | Frontend receives compatible question information |
| Group 3 creates a question | Question is stored successfully |
| Group 3 updates a question | Changes are reflected in storage |
| Group 5 retrieves grading information | Complete grading data is returned |
| Group 5 executes test cases | Assessment can use the retrieved test cases |
| Group 6 references a question | Stable question ID is available |
| Database operation failure | Error handled appropriately |

### 10.5 Output Comparison Requirements

Group 5's proposed comparison procedure must be reflected in the integration tests:

- Normalize line endings to `\n`.
- Compare complete output strings.
- Preserve trailing whitespace unless a different rule is agreed.

Testing evidence and results must be documented after implementation.

**Phase 1 Storage Tests:** A dedicated test suite has been implemented in `tests/test_question_storage.py`. It covers database initialisation, question and test-case operations, hidden-test filtering, ordering, unknown IDs, database errors, foreign-key enforcement and transaction rollback.

The test suite still needs to be executed and its results recorded.

**Overall Lecturer-Service Testing:** Pending implementation of the validation, service and query layers, followed by unit and integration verification.

## 11. GitHub Development and Integration

**Official Repository:** https://github.com/lollookka/MPLab

**Development Branch:** `group4/lecturer-questions`

**Assigned Folder:** `services/lecturer/`

### 11.1 Contribution Rules

1. Work on development branches rather than directly on `main`.
2. Keep changes within Group 4's assigned folders.
3. Coordinate file ownership before editing.
4. Commit changes using descriptive messages.
5. Test changes before requesting integration.
6. Open pull requests with titles beginning `G4:`.
7. Obtain the required approval before merging.
8. Do not commit credentials, confidential student data, VM details or API keys.

### 11.2 Partner Group Review Requirement

According to MPLab API Specification v1.1, Section 5.4:

- Group 4's designated partner group is Group 5.
- Pull requests modifying `services/lecturer/` require review and approval from a member of Group 5.
- Changes limited to `languages/python/` can be approved by a member of Group 4.

### 11.3 Development Branch

All Lecturer Question Management implementation work must be committed to:

`group4/lecturer-questions`

Changes should be reviewed and tested before a pull request is submitted to `main`.

## 12. Development Status

**Current Phase:** Phase 1 — SQLite Storage (Implementation Completed; Final Verification Pending)

| Component | Status |
|---|---|
| Group member responsibilities | Defined |
| Lecturer development branch | Created |
| Question and test-case data structure | Confirmed with Group 5 |
| SQLite schema and tables | Implemented |
| Database initialisation and configuration | Implemented |
| Question storage CRUD operations | Implemented |
| Test-case storage CRUD operations | Implemented |
| Foreign-key enforcement and transaction rollback | Implemented |
| Storage error handling | Implemented |
| Hidden test-case filtering and ordering | Implemented |
| Storage interface documentation (`INTERFACE.md`) | Added |
| Storage test fixture (`conftest.py`) | Added |
| Automated storage tests (`test_question_storage.py`) | Implemented; execution pending |
| Question deletion policy | Provisional `CASCADE`; Group 6 confirmation pending |
| Question validation (Phase 2) | Not yet implemented |
| Question service (`question_service.py`) | Not yet implemented |
| Question queries (`question_queries.py`) | Not yet implemented |
| Student-facing question endpoint | Contract and implementation pending |
| Grading endpoint | Contract and implementation pending |
| Frontend integration | Pending |
| Assessment integration | Pending |
| Submission integration | Pending |
| Group 5 partner review | Required before merging changes to `services/lecturer/` |

**Phase 1 Completion Criteria:**

1. Execute the automated storage test suite and confirm that all tests pass.
2. Confirm the question-deletion policy with Group 6 because student submissions reference `question_id`.

The storage implementation is in place, but Phase 1 should only be marked fully verified after these outstanding checks are completed.

This status does not imply that the complete Lecturer Question Management service has been implemented, integrated or deployed.

## 13. Next Steps

The following activities are planned to complete the Lecturer Question Management component.

1. Run `python -m pytest services/lecturer/tests -v` from the repository root and resolve any Phase 1 storage-test failures.
2. Confirm the question-deletion policy with Group 6 because submissions reference `question_id`.
3. Review `INTERFACE.md` with Keertti and Sanchay to ensure the storage methods support their service and query implementations.
4. Implement Phase 2 question and test-case validation.
5. Implement question creation and editing in `question_service.py`.
6. Implement question listing, retrieval and deletion in `question_queries.py`.
7. Finalize student-facing response requirements with Group 3 and the grading endpoint contract with Group 5.
8. Implement and test the lecturer API/service integration.
9. Verify assessment compatibility with Group 5 and question-ID compatibility with Group 6.
10. Request the required Group 5 review before merging changes to `main`.

## 14. References

- [MPLab Official Repository](https://github.com/lollookka/MPLab)
- [MPLab API Specification v1.1](../../API_SPEC.md)
- [Python Execution Module](https://github.com/lollookka/MPLab/tree/group4/python-executor/languages/python)

---

**Group 4 — Team Fahh**  
WIF3010 Programming Language Paradigms  
Universiti Malaya  
Semester 1, 2026/2027
