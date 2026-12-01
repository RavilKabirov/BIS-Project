# AI usage

We worked under a tight deadline, so we used ChatGPT and Codex to help write and revise parts of the code. We reviewed the generated changes, tested the workflows manually and corrected the code where it failed or did not match the assignment.

| Tool | What we used it for | What we checked or changed |
| --- | --- | --- |
| ChatGPT and Codex | Drafting and refining Angular and Django code, language strings, and submission documentation. | We reviewed the diffs against the existing project, switched between all three interface languages in the browser, tested title search and role-specific filters, created a test as a teacher, submitted an attempt as a student, and corrected the placement quiz submission. |
| Groq API | Optional in-app generation of draft multiple-choice questions and teacher advice. | A teacher chooses which draft questions to keep or edit before publishing. The regular assessment and grading flows work without a Groq key. |

The Django tests cover catalog visibility, title search and combined filters, attempt scoring and level assessment. The Angular build checks the TypeScript and templates.
