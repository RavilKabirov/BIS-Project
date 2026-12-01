# System analysis

## Aim

Build a web-based assessment system where teachers can publish timed quizzes and students can find, complete and review them in the interface language they prefer.

## Objectives

1. Provide separate student and teacher workflows and a staff administration panel.
2. Let teachers create and edit published tests and drafts with a difficulty, time limit, attempt limit and a mix of question types.
3. Let students find published tests by title and difficulty, resume timed attempts and review results.
4. Score multiple-choice answers automatically and let teachers grade open answers.
5. Support study materials, achievements and a short placement quiz across three difficulty levels.
6. Provide an English, Russian and Kazakh interface and a reproducible local demonstration.

## Competitor analysis

| Product | Documented assessment workflow | Implication for Basis |
| --- | --- | --- |
| Moodle Quiz | Course quizzes use a question bank, configurable attempts and review options. [Moodle Quiz documentation](https://docs.moodle.org/en/Quiz_activity) | A small team can demonstrate Basis with a single teacher catalog and a short local setup. Moodle offers a broader course-management environment. |
| Google Forms | A form can become a quiz with an answer key, points, automatic or manual grading and configurable grade release. [Google Forms quiz documentation](https://support.google.com/docs/answer/7032287?hl=en) | Basis groups tests in a searchable catalog and keeps attempt history and placement inside the student account. |
| Wayground | Teachers can host or assign assessments, generate questions with AI and use reports for session and question analysis. [Wayground assessment documentation](https://help.wayground.com/support/solutions/articles/158000462332-create-an-assessment-quiz) | Basis focuses on timed individual attempts, a placement quiz and teacher-controlled publication in a lightweight local system. |

## SWOT

| Strengths | Weaknesses |
| --- | --- |
| Three interface languages, searchable catalog and role-specific flows. | The demo uses SQLite and local file storage. |
| Mixed question types, saved attempts and grade review. | Analytics focus on individual attempts and basic achievements. |
| Demo data and core workflows work independently of the AI provider. | Uploaded materials and teacher-authored test content use the original language. |

| Opportunities | Threats |
| --- | --- |
| Add class rosters, assignments, grade export and question-bank import. | Established learning systems already offer wider integrations and reporting. |
| Use feedback from multilingual classes to improve wording and navigation. | Uploaded content and student records require careful access control and retention practices. |
| Extend grading and reporting for course-wide use. | The external AI provider may be unavailable or generate inaccurate suggestions. |

## Diagrams

- [Use-case diagram](use-cases.md)
- [Entity–relationship diagram](er-diagram.md)

## Submission records

- [Reconstructed development timeline](development-history.md)
- [Demo verification checklist](demo-checklist.md)
