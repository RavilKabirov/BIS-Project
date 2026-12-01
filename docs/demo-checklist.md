# Demo verification checklist

Start Django and Angular with the [README instructions](../README.md). Load the demo data and use a fresh local database if the demo student has already used all attempts.

| Scenario | What to do | Expected result |
| --- | --- | --- |
| Sign-in and roles | Sign in with each demo account. | The student opens the published catalog. The teacher opens their own test list and sees a create action. |
| Language persistence | Switch among English, Russian and Kazakh, then reload the page. | Labels and controls update immediately. The selected language persists after reloading. |
| Search and filters | As a student, search for `ДЕРЕКҚОР`, select the advanced level, then clear the filters. | The Kazakh test matches the uppercase search. Reset restores the published catalog. |
| Teacher status filter | As a teacher, search for `Черновик` and choose the draft status. | Only the demo draft remains in the teacher catalog. |
| Test creation and editing | As a teacher, edit the demo draft's title and publish it, then open the student catalog. | The revised title appears under published tests. |
| Timed attempt and resume | As a student, start Web Basics, pick one answer, wait for it to save and reload. | The previous answer is selected and the timer continues. |
| Submission and retry | Answer HTTPS and HTML in Web Basics, submit it, then open the attempt details. | The result and individual answers are visible. The student can retry while attempts remain. |
| Open-answer grading | Submit the SQL test with an open answer. As a teacher, open the attempt from that test's results and grade the answer. | The attempt changes from a provisional result to a graded result. |
| Placement and materials | Take the five-question level check and download the demo study notes. | The account shows a proficiency result and the handout downloads. |
| Django admin | Sign in at `http://127.0.0.1:8000/admin/` with the local superuser. | The staff view lists users, tests, questions and attempts. |

Run `python src/manage.py test online_testing_sys` for automated API checks. From `src/frontend`, run `npm run build` to check TypeScript and Angular templates.
