# Entity–relationship diagram

~~~mermaid
erDiagram
    USER ||--o{ TEST : authors
    USER ||--o{ TEST_ATTEMPT : starts
    USER ||--o{ LEVEL_ASSESSMENT_ATTEMPT : takes
    USER ||--o{ STUDY_MATERIAL : uploads
    TEST ||--o{ QUESTION : contains
    TEST ||--o{ TEST_ATTEMPT : receives
    QUESTION ||--o{ ANSWER_OPTION : offers
    QUESTION ||--o{ STUDENT_ANSWER : receives
    TEST_ATTEMPT ||--o{ STUDENT_ANSWER : records
    ANSWER_OPTION |o--o{ STUDENT_ANSWER : selected_in

    USER {
        int user_id PK
        string username UK
        string email UK
        string role
        string proficiency_level
    }
    TEST {
        int test_id PK
        int created_by_id FK
        string title
        string difficulty
        string status
        int time_limit_minutes
        int max_attempts
    }
    QUESTION {
        int question_id PK
        int test_id FK
        text question_text
        string question_type
        int points
        boolean archived
    }
    ANSWER_OPTION {
        int option_id PK
        int question_id FK
        string option_text
        boolean is_correct
    }
    TEST_ATTEMPT {
        int attempt_id PK
        int test_id FK
        int student_id FK
        json question_snapshot
        datetime started_at
        datetime submitted_at
        decimal score
        string status
    }
    STUDENT_ANSWER {
        int student_answer_id PK
        int attempt_id FK
        int question_id FK
        int selected_option_id FK
        text answer_text
        boolean is_correct
        decimal points_awarded
    }
    LEVEL_ASSESSMENT_ATTEMPT {
        int attempt_id PK
        int student_id FK
        json question_ids
        int score
        string resulting_level
        datetime submitted_at
    }
    STUDY_MATERIAL {
        int id PK
        int uploaded_by_id FK
        string title
        string file
        string original_name
        datetime uploaded_at
    }
~~~

Each attempt can store at most one answer per question. An open answer has no selected option. A test attempt snapshots the questions at its start. Placement question IDs are stored as JSON in a separate record. Achievements are calculated from submitted attempts.
