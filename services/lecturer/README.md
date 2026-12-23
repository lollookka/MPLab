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

This component allows lecturers to create, retrieve, update and archive programming questions. It also provides question validation, persistent storage and test-case management to support programming exercises and automated assessment.

Lecturer Question Management is developed separately from the Python Execution Module.

**Python Module:** `languages/python/`  
**Lecturer Question Management:** `services/lecturer/`

The lecturer service integrates with:

- **Group 3:** Shared frontend and lecturer interface.
- **Group 5:** Automated assessment and test-case execution.
- **Group 6:** Student submissions and results management.

**Current Status:** The SQLite storage layer implements question and test-case CRUD operations, archive/unarchive behavior, archived-question retrieval and list filtering, and an idempotent migration that adds `is_archived` without replacing existing question or test-case records. Hidden test cases are excluded by default from question-with-cases and test-case-list retrieval; authorised grading callers must explicitly request them. `get_test_case()` remains a full internal-record accessor.

Question and test-case validation (`question_validation.py`), the question service (`question_service.py`) and the query layer (`question_queries.py`) are implemented and tested. The query layer builds the student view: visible test cases in full, hidden test cases removed, and a `hidden_test_count`. The HTTP API (`server.py`, Section 8) serves these on 127.0.0.1:8002, matching the routes Group 3's frontend calls and Group 5's grading client. Access control for lecturer-only requests, nginx deployment and full platform integration remain outstanding. Permanent deletion returns 405 until Group 6 confirms its policy.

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

The Lecturer Question Management component supports the following functionality:

| Feature | Description |
|---|---|
| Create Question | Allow lecturers to create programming questions |
| List Questions | Retrieve a list of available questions |
| Retrieve Question | Retrieve a specific question using its unique ID |
| Update Question | Allow lecturers to modify existing questions |
| Archive Question | Make a question unavailable for new submissions without deleting its record |
| Unarchive Question | Restore an archived question to active status |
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
- Maximum mark (`max_mark`).
- Archive status (`is_archived`).
- Associated test cases.
- Creation and modification timestamps where applicable.

New questions should default to `is_archived=False`.

The question description will use a documented text format. The exact choice between Markdown and plain text remains to be confirmed.

### 3.2 Test Case Management

Each question can contain multiple test cases.

A test case stores:

- Standard input (`stdin`).
- Expected standard output (`expected_stdout`).
- Visibility status (`is_hidden`).
- Execution order (`sort_order`).

The system must distinguish between student-visible information and grading information.

### 3.3 Question Archiving

Group 4 has adopted an archive-first approach following coordination with Group 6.

The intended behaviour is:

1. Lecturers can archive questions that are no longer available for new submissions.
2. Archived questions remain stored in the database.
3. Existing submissions retain their original `question_id`.
4. Archived questions remain retrievable when viewing historical submissions.
5. New submissions must be rejected for archived questions.
6. Archived questions are excluded from the exercise list by default, with the option to retrieve them when required.
7. Questions should not be permanently deleted while existing submissions still reference them.

The archive feature preserves the original question record and its associated test cases.

Permanent deletion is a separate operation and requires an agreed data-retention policy with Group 6.

## 4. Technologies

| Component | Technology |
|---|---|
| Backend Language | Python |
| Database | SQLite |
| Communication | REST-style JSON API |
| Testing | Python and pytest |
| Frontend Integration | Group 3 shared frontend |
| Assessment Integration | Group 5 assessment service |

SQLite is used for persistent question and test-case storage.

Other groups must communicate with the lecturer service through its agreed API rather than accessing the SQLite database directly.

The class uses one shared SQLite database file. The storage layer picks its path in this order: the `db_path` argument, the `MPLAB_DB` environment variable, the legacy `MPLAB_LECTURER_DB` environment variable, then the default file `services/lecturer/lecturer_questions.db`.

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
├── server.py
└── tests/
    ├── conftest.py
    ├── test_lecturer_questions.py
    ├── test_question_queries.py
    ├── test_question_service.py
    ├── test_question_storage.py
    ├── test_question_validation.py
    └── test_server.py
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
| `server.py` | HTTP API (`/api/questions` routes, Section 8) | Shaif |
| `tests/conftest.py` | Shared pytest fixtures for isolated database testing | Liang |
| `tests/test_question_storage.py` | Automated tests for SQLite storage operations | Liang |
| `tests/test_question_validation.py` | Automated tests for question and test-case validation | Liang |
| `tests/test_question_service.py` | Automated tests for the question service | Keertti |
| `tests/test_question_queries.py` | Automated tests for the query layer and student view | Sanchay |
| `tests/test_server.py` | HTTP API tests against a real server and a temporary database | Shaif |
| `tests/test_lecturer_questions.py` | Broader lecturer-service tests and integration testing | Liang, with coordination by Shaif |

**Implementation Progress:** The storage implementation includes question and test-case CRUD, archive/unarchive operations, archived-question retrieval and list filtering, and migration from databases without `is_archived`. The interface documentation, isolated database fixture and storage tests are present. The validation, service and query modules and their tests are implemented. `question_queries.get_question_for_student` is the student-facing filtering layer. The HTTP API (`server.py`) and its tests are implemented.

## 6. System Architecture and Workflow

The lecturer service acts as the backend between Group 3's frontend, the SQLite database and Group 5's assessment service.

### 6.1 Lecturer Question Management Workflow

1. A lecturer accesses the question management interface developed by Group 3.
2. The frontend sends a request to Group 4's lecturer question service.
3. The service validates the submitted question information.
4. The appropriate create, retrieve, update, archive or unarchive operation is performed.
5. The database stores or retrieves the relevant question and test-case records.
6. The service returns the appropriate JSON response to the frontend.

### 6.2 Assessment Workflow

1. Group 5 receives a grading request containing at least `question_id` and `source_code`.
2. Group 5 requests the question's complete grading information from Group 4.
3. Group 4 returns the programming language and all associated test cases, including hidden test cases.
4. Group 5 submits each test case to Group 2's execution controller through `POST /api/execute`.
5. Group 5 compares the program output against the expected output.
6. Group 5 produces the aggregate assessment result for the requesting component.

### 6.3 Archived Question and Historical Submission Workflow

1. A lecturer archives a question that is no longer available for new submissions.
2. The question's `is_archived` status is updated to `True`.
3. The question record, original question ID and associated test cases remain stored.
4. Group 6 prevents new submissions from being made against that archived question.
5. Existing submissions continue referencing the original `question_id`.
6. When a historical submission is viewed, the original question remains retrievable using its ID.

### 6.4 Component Architecture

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

                  Group 6 — Submissions
                              |
                              v
                    Original question_id
                              |
                              v
                    Group 4 question lookup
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
| `max_mark` | INTEGER | Nullable in the database; positive integer, to be required by validation | Maximum mark for the question, agreed with Group 5 and returned in the grading response |
| `is_archived` | BOOLEAN | Required, default `False` | Indicates whether the question is archived |
| `created_at` | TIMESTAMP | Optional | Question creation timestamp |
| `updated_at` | TIMESTAMP | Optional | Last modification timestamp |

The `id` field is referenced by Group 5's assessment component and Group 6's submissions component through `question_id`.

No additional slug is required.

**Migration requirement:** Existing question records must be preserved when adding `is_archived`. Existing records should default to `False`, and their question IDs and associated test cases must remain unchanged. The same applies when adding `max_mark`: existing records get `NULL`, with IDs and test cases unchanged.

### 7.2 Test Cases Table

Group 5 confirmed the following test-case structure.

| Field | Data Type | Requirement | Description |
|---|---|---|---|
| `id` | INTEGER | Required, primary key, AUTOINCREMENT | Unique test-case identifier; IDs of deleted test cases are never reused |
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
max_mark
is_archived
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
- Valid question and test-case relationships.
- Valid visibility values.
- Valid test-case ordering.
- Missing or incomplete request information.

Supported programming language identifiers must follow Group 1's API Specification v1.1, Section 4.

### 7.5 Data Consistency and Archiving

The service must ensure:

- Every test case belongs to an existing question.
- Question IDs remain stable when questions are updated.
- Test cases are returned in `sort_order`.
- Updating a question does not unintentionally remove its test cases.
- Archiving does not delete the question or its associated test cases.
- Archived questions remain retrievable by their original question IDs.
- Existing submissions retain their references to the original questions.
- New submissions are rejected for archived questions by the submission service.
- Permanent deletion does not remove questions that are still referenced by submissions.

## 8. REST API Specification

The lecturer service exposes REST-style JSON endpoints for Group 3's frontend and Group 5's assessment component. They are implemented in `server.py` (Python standard library only, `ThreadingHTTPServer`). Handlers only parse the request, call `question_service` or `question_queries`, and return JSON; validation and SQL stay in those modules. See `INTERFACE.md` for the full contract.

| Method | Endpoint | Success | Purpose | Caller |
|---|---|---|---|---|
| GET | `/api/questions` | 200 | List questions (plain JSON list). `?include_archived=true` includes archived ones | Group 3 |
| POST | `/api/questions` | 201 | Create a question | Group 3 |
| GET | `/api/questions/{id}` | 200 | Student view. Only `?include_hidden=true` returns the lecturer view | Group 3 |
| PUT | `/api/questions/{id}` | 200 | Update a question | Group 3 |
| POST | `/api/questions/{id}/archive` | 200 | Archive (no request body) | Group 3 |
| POST | `/api/questions/{id}/unarchive` | 200 | Unarchive (no request body) | Group 3 |
| GET | `/api/questions/{id}/grading` | 200 | Grading information, including hidden test cases | Group 5 only, never from outside the VM |
| OPTIONS | any route above | 204 | CORS preflight | Browsers |
| DELETE | `/api/questions/{id}` | 405 | Not available: archive instead | — |

### 8.1 Create Question

**`POST /api/questions`** → **201** with the created question, including its `test_cases`, and a `Location: /api/questions/{id}` header.

Example request:

```json
{
  "title": "Add Two Numbers",
  "description": "Read two numbers and print their sum.",
  "language": "python",
  "max_mark": 10,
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

All five fields are required and validated by `validate_question`. Unknown fields (such as the `id` and `is_archived` Group 3's frontend sends) are ignored. The question ID and test-case IDs are generated by the database. New questions are active (`is_archived=false`).

### 8.2 Retrieve Question List

**`GET /api/questions`** → **200** with a plain JSON list (not wrapped in an object):

```json
[
  {
    "id": 1,
    "title": "Add Two Numbers",
    "description": "Read two numbers and print their sum.",
    "language": "python",
    "max_mark": 10,
    "is_archived": false,
    "created_at": "2026-12-05T13:45:00+00:00",
    "updated_at": "2026-12-05T13:45:00+00:00",
    "test_case_count": 2
  }
]
```

`test_case_count` is the number of test cases of the question, hidden ones included. The test cases themselves are not part of the list.

Archived questions are left out unless the query is exactly `?include_archived=true`.

### 8.3 Retrieve Individual Question

**`GET /api/questions/{id}`** → **200** with the student view (`question_queries.get_question_for_student`): the question fields, the visible test cases in full (`stdin` and `expected_stdout` included), and `hidden_test_count`. Hidden test cases are removed completely: no ID, input or expected output.

**`GET /api/questions/{id}?include_hidden=true`** → **200** with the lecturer view (`get_question_for_lecturer`): all test cases, hidden ones included, and no `hidden_test_count`. Only exactly `include_hidden=true` does this; any other value (`1`, `TRUE`, `yes`, empty, repeated) returns the student view.

Archived questions remain retrievable by their original IDs, so existing submissions can still display their question.

**Security requirement:** the default `GET` never contains hidden test data. **`?include_hidden=true` has no access control yet**: anyone who can reach the API can request the lecturer view. Authentication for lecturer-only requests must be agreed and added before deployment to students.

### 8.4 Update Question

**`PUT /api/questions/{id}`** → **200** with the updated question (without `test_cases`).

Only the fields that are sent are changed (`validate_question_update`); at least one of `title`, `description`, `language`, `max_mark`, `test_cases` must be sent. If `test_cases` is sent, it replaces all of the question's test cases in the same transaction as the other changes; the new test cases always get new IDs. The question ID never changes. `is_archived` in the body is ignored: use the archive routes.

### 8.5 Archive and Unarchive Question

**`POST /api/questions/{id}/archive`** and **`POST /api/questions/{id}/unarchive`** → **200** with the updated question. No request body is needed; any body is ignored. Repeating the call is harmless.

Archiving does not delete the question, change its ID or remove its test cases. An archived question is left out of the default list but can still be retrieved and graded.

The submission service must reject new submissions for archived questions. This behaviour must be coordinated with Group 6.

### 8.6 Permanent Question Deletion

**`DELETE /api/questions/{id}`** → **405** with `{"message": "Permanent deletion is not available. Archive the question instead."}`, whether or not the question exists.

A question must not be permanently deleted while existing submissions still reference it. Permanent deletion stays unavailable until the deletion and retention policy is agreed with Group 6. Use archiving instead.

### 8.7 Retrieve Grading Information

**`GET /api/questions/{id}/grading`** → **200** with `question_queries.get_grading`:

```json
{
  "question_id": 1,
  "language": "python",
  "max_mark": 10,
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

This endpoint is for Group 5's assessment service only. Group 5's `fetch_grading` calls it directly on `http://127.0.0.1:8002` (tested in `tests/test_server.py`). It works for archived questions too. Its responses never carry CORS headers, so browsers on other origins cannot read it, and nginx must block it from outside (Section 8.9).

### 8.8 Error Handling

Every error is JSON:

```json
{"message": "Validation failed", "errors": [{"field": "language", "message": "must be one of: c, cpp, ..."}]}
```

`errors` is present only for validation errors; all other errors have `message` only.

| Status | When |
|---|---|
| 400 | Validation error (with `errors`), invalid JSON, body not a JSON object, invalid question ID (not a positive integer, or too large for SQLite), invalid `Content-Length`, chunked body |
| 404 | Unknown question (`Question {id} not found`) or unknown route (`Not found`). Trailing slashes are unknown routes |
| 405 | Wrong method for the route (with an `Allow` header); `DELETE` on a question has the message from Section 8.6 |
| 413 | Request body over 1 MB (1,048,576 bytes) |
| 500 | Database or unexpected error: `{"message": "Internal server error"}`. The details are logged to stderr and never returned |

CORS: `Access-Control-Allow-Origin: *` is sent on every response, including errors, except on the grading route. `OPTIONS` allows `GET, POST, PUT, OPTIONS` and the `Content-Type` header. Responses also carry `Cache-Control: no-store`.

Rejecting submissions to archived questions is the submission service's job (Group 6), not this API's.

### 8.9 Running the Server and nginx

Run from the repository root:

```powershell
python -m services.lecturer.server
```

- Listens on **127.0.0.1 only**, never on a public interface.
- Port: `MPLAB_LECTURER_PORT`, default **8002** (the port Group 5's `grading_client.py` already uses).
- Database: `MPLAB_DB`, then `MPLAB_LECTURER_DB`, then `services/lecturer/lecturer_questions.db` (Section 4).
- Stop with Ctrl+C. Request logs and error details go to stderr.

nginx already sends `/api/` to the execution controller (port 8000). It must send `/api/questions` to port 8002 instead, and must **block `/api/questions/{id}/grading` from outside**. Group 5 reaches the grading route directly on 127.0.0.1:8002, not through nginx. For example:

```nginx
# Grading data (all hidden test cases) is for Group 5 on this machine only.
# Regex locations win over the prefix location below.
location ~* ^/api/questions/.*/grading {
    return 404;
}

location /api/questions {
    proxy_pass http://127.0.0.1:8002;
    client_max_body_size 1m;
}
```

After deploying, check from outside the VM that `GET /api/questions/1/grading` returns nginx's 404 and that `GET /api/questions` still works.

## 9. Integration with Other Groups

### 9.1 Group 3 — Frontend and Code Editor

Group 3 is responsible for the shared web interface and code editor.

Group 4 provides the lecturer question management backend.

Integration requirements:

- Retrieve the list of questions.
- Display individual question information.
- Create new questions.
- Edit existing questions.
- Archive and unarchive questions.
- Display appropriate validation and error messages.
- Retrieve historical questions when viewing existing submissions, where required.

Group 4 and Group 3 must confirm the distinction between student-facing question information and the lecturer's full question editor.

The final response fields and frontend requirements remain subject to confirmation.

### 9.2 Group 5 — Automated Assessment

Group 5 is responsible for automated assessment and test-case execution.

Group 5 has provided the following requirements:

- Integer question IDs using SQLite autoincrement are acceptable.
- Assessment and Group 6 submissions will reference `question_id`.
- Question records require `id`, `title`, `description` and `language`.
- Each question has a `max_mark` (positive integer), returned in the grading response.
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

Group 6 has clarified the following requirements regarding archived questions:

1. Existing submissions must retain their link to the original question.
2. Archived questions must remain retrievable when viewing historical submissions.
3. New submissions must not be accepted for archived questions.
4. Group 4 can decide how archived questions are displayed in the exercise list.
5. Permanent deletion must be treated separately from archiving because deleting a question may cause complications for existing submissions.

Based on this agreement, Group 4 will maintain stable question IDs and preserve archived question records.

The submission service must check the question's archive status before accepting new submissions.

The exact permanent-deletion and data-retention policy requires further agreement before implementation.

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
| Archive a question | Question marked as archived without deletion |
| Unarchive a question | Question restored to active status |
| Retrieve an archived question | Original question returned using its ID |
| List questions without archive option | Archived questions excluded |
| List questions with archive option | Archived questions included |
| Attempt to permanently delete a referenced question | Deletion prevented |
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
| Archive a question | Associated test cases remain intact |

### 10.3 Database Migration Tests

| Test Case | Expected Result |
|---|---|
| Open an existing database without `is_archived` | Migration adds the archive field |
| Open an existing database without `max_mark` | Migration adds a nullable `max_mark`; IDs and test cases unchanged |
| Migrate existing questions | Existing questions remain intact |
| Check migrated archive status | Existing questions default to `False` |
| Check question IDs after migration | Original IDs remain unchanged |
| Check associated test cases after migration | Existing test cases remain intact |
| Initialise an already migrated database | Initialisation remains safe and idempotent |

### 10.4 Hidden Test Case Security Tests

| Test Case | Expected Result |
|---|---|
| Retrieve student-facing question | Hidden expected outputs are not exposed |
| Retrieve grading information | All test cases are available to the authorised assessment service |
| Submit a hidden test case | Hidden status is maintained |
| Return failed hidden test result | Expected and actual output are not exposed to students |

### 10.5 Integration Tests

| Test Case | Expected Result |
|---|---|
| Group 3 retrieves questions | Frontend receives compatible question information |
| Group 3 creates a question | Question is stored successfully |
| Group 3 updates a question | Changes are reflected in storage |
| Group 5 retrieves grading information | Complete grading data is returned |
| Group 5 executes test cases | Assessment can use the retrieved test cases |
| Group 6 references a question | Stable question ID is available |
| Group 6 attempts a new submission to an archived question | Submission is rejected |
| Group 6 views an existing submission | Original question remains retrievable |
| Database operation failure | Error handled appropriately |

### 10.6 Output Comparison Requirements

Group 5's proposed comparison procedure must be reflected in the integration tests:

- Normalize line endings to `\n`.
- Compare complete output strings.
- Preserve trailing whitespace unless a different rule is agreed.

Testing evidence and results must be documented after implementation.

**Lecturer Storage Test Evidence:** The dedicated lecturer test suite was executed locally using:

```powershell
python -m pytest services/lecturer/tests -v
```

Result:

- 94 tests collected.
- 94 tests passed.
- 0 failures.
- 0 errors.
- Execution time: 2.69 seconds.
- Environment: Python 3.14.3.

**Lecturer Validation Test Evidence:** After `question_validation.py` was added, the same command gave:

- 254 tests collected (94 storage + 160 validation).
- 254 tests passed.
- 0 failures.
- 0 errors.
- Environment: Python 3.13.

**Lecturer Service and Query Test Evidence:** After `question_service.py` and `question_queries.py` were added, the same command gave:

- 348 tests collected (104 storage + 160 validation + 63 service + 21 queries).
- 348 tests passed.
- 0 failures.
- 0 errors.
- Environment: Python 3.14.3.

The suite covers storage CRUD, hidden-test retrieval, archiving, migration, input validation, service coordination and error mapping, and the student, lecturer and grading views (including that hidden test data never appears in the student view). These are not evidence that the HTTP endpoints or cross-group integration are complete; those still require implementation and tests.

**Lecturer HTTP API Test Evidence:** After `server.py` was added, the same command gave:

- 497 tests collected (104 storage + 160 validation + 63 service + 21 queries + 149 server).
- 497 tests passed.
- 0 failures.
- 0 errors.
- Environment: Python 3.14.3.

`tests/test_server.py` runs a real server on a free port with a temporary database and covers every route, every error status, CORS, the 1 MB limit, that hidden test data never appears in the default `GET`, and Group 5's `fetch_grading` over HTTP. It is not evidence of deployment, access control or integration with Group 3 and Group 6 on the VM.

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

**Current Phase:** Phase 4 — storage, validation, service, query layers and HTTP API implemented and tested; access control, deployment and integration remain

| Component | Status |
|---|---|
| Group member responsibilities | Defined |
| Lecturer development branch | Created |
| Question and test-case data structure | Confirmed with Group 5 |
| SQLite schema, initialisation and configuration | Implemented |
| Question and test-case storage CRUD operations | Implemented |
| Foreign-key enforcement, transaction rollback and storage error handling | Implemented |
| Archive/unarchive methods and archived-question retrieval/list filtering | Implemented |
| Migration adding `is_archived` to existing databases | Implemented; existing question and test-case records are preserved |
| Hidden-test filtering and deterministic ordering | Implemented for question-with-cases and test-case-list retrieval; `get_test_case()` returns a complete internal record |
| Storage interface documentation (`INTERFACE.md`) | Updated with defaults and hidden-output security guidance |
| Storage test fixture (`conftest.py`) | Implemented |
| Lecturer tests | 497 passed locally on Python 3.14.3 (104 storage, 160 validation, 63 service, 21 queries, 149 server) |
| Question validation (`question_validation.py`) | Implemented to the Group 5 agreement: `ValidationError`, `validate_question`, `validate_question_update`, `validate_test_case`; collects all errors; 160 tests in `tests/test_question_validation.py` |
| Question service (`question_service.py`) | Implemented: create, update (with atomic test-case replacement), archive, unarchive; maps storage errors to `QuestionServiceNotFoundError` / `QuestionServiceDatabaseError` |
| Question queries (`question_queries.py`) | Implemented: `list_questions` (with `test_case_count`), `get_question_for_student` (with `hidden_test_count`), `get_question_for_lecturer`, `get_grading` |
| Student-facing filtering of hidden test cases | Implemented in `get_question_for_student`: hidden test cases are removed completely; visible ones keep `expected_stdout` |
| Grading retrieval | Implemented in `get_grading` and `GET /api/questions/{id}/grading`; Group 5's `fetch_grading` tested over HTTP. Protected only by nginx blocking it from outside |
| HTTP API (`server.py`) | Implemented: all Section 8 routes, JSON errors, CORS, 1 MB body limit, 127.0.0.1 on port 8002 (`MPLAB_LECTURER_PORT`); 149 tests in `tests/test_server.py` |
| Access control for `?include_hidden=true` | Not implemented; must be agreed and added before deployment to students |
| nginx routing (`/api/questions` to 8002, grading blocked from outside) | Documented (Section 8.9); not yet deployed |
| Permanent deletion policy | Requires Group 6 confirmation; `DELETE /api/questions/{id}` returns 405 until confirmed |
| Frontend integration | Pending |
| Assessment integration | Grading route works with Group 5's `fetch_grading` locally; end-to-end on the VM pending |
| Submission integration | Pending |
| Group 5 partner review | Required before merging changes to `services/lecturer/` |

### 12.1 Storage Status

The storage implementation now provides the archive and migration behavior described in Sections 3.3 and 7. The lecturer test suite covers these operations, including preservation of visible and hidden test cases through migration and repeated initialization.

This status does not imply that the complete Lecturer Question Management service has been implemented, integrated or deployed. In particular, the storage layer is not an API security boundary and must not be returned directly to students.

## 13. Next Steps

The following contract-first proposal captures the intended responsibilities without defining undocumented function signatures or endpoint responses:

- **`question_validation.py`** (done; see `INTERFACE.md`): require title and description to be non-empty strings (confirm whitespace and length policy); require `language` to be one of the ten exact lowercase values in `API_SPEC.md` Section 4 (`c`, `cpp`, `java`, `python`, `javascript`, `go`, `ruby`, `php`, `haskell`, `prolog`); validate required test-case fields and their types (`stdin`/`expected_stdout` strings, `is_hidden` boolean, and `sort_order` positive integer). Reject booleans for `sort_order` explicitly (`bool` is a subclass of `int` in Python). Agree validator function signatures and validation-error format before implementing the module.
- **`question_service.py`** (done; see `INTERFACE.md`): coordinate validation with storage for creation, editing, archiving and unarchiving; preserve existing test cases unless an agreed update contract says otherwise; map storage exceptions through an agreed service error contract. Do not expose permanent deletion until Group 6 confirms the reference/retention policy.
- **`question_queries.py`** (done; see `INTERFACE.md`): list active questions by default; retrieve questions by ID including archived questions needed for historical submissions; provide hidden test cases to Group 5 only through an authorised grading path that explicitly passes `include_hidden=True`; build student-facing response data that never includes hidden expected outputs. Do not return raw storage records or `get_test_case()` results directly to students.

Before implementing these modules, confirm the validation error representation and callable signatures, Group 3's student-facing fields and response shapes, the Group 5 grading access contract, archive service routes, and Group 6's permanent-deletion policy. The README's REST examples are proposals, not a finalized API contract.

1. Agree the missing validation, service and query contracts with the relevant groups.
2. ~~Implement validation and focused tests against the agreed rules and API language list.~~ Done.
3. ~~Implement service coordination and query projections without exposing hidden expected outputs.~~ Done.
4. ~~Add tests for authorized grading retrieval, student-safe responses, archive handling and storage error mapping.~~ Done.
5. ~~Build the HTTP endpoints.~~ Done (`server.py`, Section 8).
6. Agree and add access control for lecturer-only requests (`?include_hidden=true`, create, update, archive) before deployment to students.
7. Configure nginx as in Section 8.9 and check from outside that the grading route is blocked.
8. Confirm Group 6's permanent-deletion policy before exposing any permanent-delete operation.
9. Verify frontend, assessment and submission integration, then request the required Group 5 partner review before merging.

## 14. References

- [MPLab Official Repository](https://github.com/lollookka/MPLab)
- [MPLab API Specification v1.1](../../API_SPEC.md)
- [Python Execution Module](https://github.com/lollookka/MPLab/tree/group4/python-executor/languages/python)

---

**Group 4 — Team Fahh**  
WIF3010 Programming Language Paradigms  
Universiti Malaya  
Semester 1, 2026/2027
