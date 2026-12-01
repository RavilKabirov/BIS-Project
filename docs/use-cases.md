# Use-case diagram

~~~mermaid
flowchart LR
    Guest[Visitor]
    Student[Student]
    Teacher[Teacher]
    Staff[Staff administrator]

    subgraph Basis["Basis online testing system"]
        direction TB
        Auth([Register, sign in or reset password])
        Locale([Switch interface language])
        Catalog([Find tests by title and difficulty])
        Attempt([Start, resume and submit a timed test])
        Results([Review own results and achievements])
        Placement([Take a placement quiz])
        Author([Create, edit and publish tests])
        Status([Filter own tests by publication status])
        Grade([Review student attempts and grade open answers])
        DraftAI([Generate draft questions or request advice])
        Download([Download study materials])
        Upload([Upload study materials])
        Admin([Manage users and assessment records])
    end

    Guest --- Auth
    Guest --- Locale
    Student --- Catalog
    Student --- Attempt
    Student --- Results
    Student --- Placement
    Student --- Download
    Teacher --- Catalog
    Teacher --- Author
    Teacher --- Status
    Teacher --- Grade
    Teacher --- DraftAI
    Teacher --- Upload
    Staff --- Admin
~~~

Students see published tests. Teachers work with tests they own. Django admin requires a staff account with the appropriate model permissions.
