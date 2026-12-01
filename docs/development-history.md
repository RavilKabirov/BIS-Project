# Development history

The team started building Basis before it had a shared GitHub repository. The timeline below is a retrospective prepared from the team's submission notes. The five phases are approximate. The account handles identify the team members credited in those notes.

## Reconstructed development timeline

| Phase | Work reported by the team | Project evidence |
| --- | --- | --- |
| 1. Initial design and backend | **@RavilKabirov** drafted serializers and views. **@FaradeiKBTU** and **@orkenbekm** set up data and the database. **@Konst-spec** worked on analysis and requirements. **@Serzhan-web** worked on architecture and security. | [Models](../src/online_testing_sys/models.py), [serializers](../src/online_testing_sys/serializers.py), [system analysis](README.md) |
| 2. First usable workflow | **@RavilKabirov** prepared backend data. **@FaradeiKBTU** worked on test taking. **@Konst-spec** built the home, sign-in and account screens. **@Serzhan-web** worked on authorization and CORS. **@orkenbekm** tested the application. | [Django settings](../src/core/settings.py), [Angular routes](../src/frontend/src/app/app.routes.ts), [API tests](../src/online_testing_sys/tests.py) |
| 3. Integrating assessment features | **@RavilKabirov** connected the frontend and backend. **@FaradeiKBTU** worked on the placement quiz. **@Konst-spec** worked on password reset and student or teacher registration. **@Serzhan-web** worked on the timer and saved attempts. **@orkenbekm** worked on the teacher test catalog. | [API client](../src/frontend/src/app/auth.service.ts), [attempt and placement endpoints](../src/online_testing_sys/views.py), [test-taking screen](../src/frontend/src/app/take-test.component.ts) |
| 4. Completing teacher and student workflows | **@RavilKabirov** worked on achievements. **@FaradeiKBTU** added study-material and open-answer workflows. **@Konst-spec** checked how passwords were stored. **@Serzhan-web** worked on result review and retries. **@orkenbekm** worked on teacher advice. | [Achievements](../src/online_testing_sys/achievements.py), [attempt scoring](../src/online_testing_sys/attempts.py), [AI service](../src/online_testing_sys/ai_service.py) |
| 5. Preparing the demo | **@RavilKabirov** worked on language support. **@FaradeiKBTU** tested the backend. **@Konst-spec** worked on search and filters. **@Serzhan-web** tested the frontend. **@orkenbekm** worked on editing tests. | [Translation catalog](../src/frontend/src/app/translations.ts), [catalog screen](../src/frontend/src/app/tests.component.ts), [test editor](../src/frontend/src/app/create-test.component.ts), [demo checklist](demo-checklist.md) |

## Recorded Git history

The submission preserves source commits recovered from the initial backend and team application repositories. Removing local databases, generated files, dependencies and embedded secrets changed the imported commit hashes. The recovered commits retain their original author metadata and dates. The later commits record the work done to package, document and verify the final submission.
