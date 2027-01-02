# How the code works

Read this first. It explains the project in the order that a click travels through it.

## The big picture

```
Browser  ->  Website (frontend, Next.js)  ->  API (backend, FastAPI)  ->  Database (Supabase)
```

1. The **browser** only talks to the website.
2. The **website** makes the pages. It asks the API for everything it shows.
3. The **API** checks who is asking and what they may do. Then it reads or changes the database.
4. The **database** keeps everything: accounts, scores, jobs and applications.

## Follow one click: "Apply with my scores"

1. The button is in `frontend/src/components/app/application-forms.tsx`.
2. It calls `applyForJob` in `frontend/src/lib/hiring-actions.ts`. This runs on the website's server, not in the browser.
3. `api(...)` in `frontend/src/lib/api.ts` sends the request to the API, with the person's sign-in token.
4. `apply` in `backend/app/routers/applications.py` answers. `student: Student` in its first line is the check that only a signed-in student gets in.
5. The function checks the job, saves the application and writes the action in the audit log.
6. The website shows "Your applications" with fresh details.

Every other button works the same way: component, action, `api(...)`, router, database.

## Where to find things

| What | Website: `frontend/src/` | API: `backend/app/` |
| --- | --- | --- |
| Sign-up and sign-in | `lib/auth-actions.ts`, `app/(auth)/` | `auth.py`, `routers/me.py` |
| Skill scores | `app/(signed-in)/profile/` | `scoring.py`, `evaluation.py`, `scoring_rules.json` |
| Reading GitHub | | `github_evidence.py` |
| Reading a CV | `app/(signed-in)/profile/details/` | `cv_files.py`, `cv_evidence.py`, `cv_details.py` |
| Jobs and matching | `app/(signed-in)/jobs/` | `matching.py`, `routers/jobs.py` |
| Collecting jobs and events | | `job_sources.py`, `job_boards.py`, `events.py` |
| Similar jobs | `app/(signed-in)/jobs/[id]/page.tsx` | `similar_jobs.py` |
| Roadmaps and trends | `app/(signed-in)/roadmaps/`, `trends/` | `roadmap_files/` (the text), `roadmaps.py` (reads it), `roadmap_plan.py` (makes it personal), `roadmap_writer.py` (AI makes a new one), `roadmap_helper.py` (AI explains and advises), `link_finder.py` (finds pages and videos), `link_care.py` (checks and repairs links), `roadmap_extras.py`, `routers/ai_roadmaps.py` (admin), `trends.py`, `routers/learning.py` |
| Quizzes | `app/(signed-in)/quizzes/`, `components/app/quiz-form.tsx` | `quizzes.py`, `routers/quizzes.py`, `code_runner.py`, `sandbox.py`, `question_writer.py` |
| Practice interviews | `app/(signed-in)/interviews/` | `questions.py`, `practice.py`, `routers/practice.py` |
| Admin pages | `app/(signed-in)/admin/`, `lib/admin-actions.ts` | `admin.py`, `routers/admin.py` |
| Hiring | `app/(signed-in)/company/` | `hiring.py`, `routers/hiring.py` |
| AI | | `ai.py` |
| Tables | | `models.py`, and `migrations/` for changes to them |

`schemas.py` says what goes in and out of the API. FastAPI refuses a request that does not fit it.

## How a skill gets its score

```
points = points the source can give  x  depth of the work  x  how recent it is
```

- A quiz can give 40 points, GitHub 30, LeetCode 15 and the CV 15. LeetCode is not counted yet.
- **Depth** is from 0 to 1. For example, more code and more endpoints mean more depth.
- **Recent** work keeps all its points. Older work keeps 90%, 75% or 50%.
- A skill is proven from 50 points.

Example: a project with a depth of 0.6 that changed last week gives 50 x 0.6 x 1 = 30 points.

All the numbers start in `scoring_rules.json`. An admin can change the match and older-work numbers on the Scoring page, and each change is saved as a new version. AI never sets a score.

## How a job match is made

`matching.py` adds up five parts, 100 points together: required skills 55, preferred skills 20, experience 10, education 10 and location 5. The rules are the same for everyone.

## How people's data is protected

- The API checks the sign-in token on every request, and reads the person's role from the database.
- When someone opens or changes an application, an interview or a job of their own, the database question includes their own id or their company's id. So nobody can open someone else's by guessing an address.
- GitHub is connected by signing in to GitHub, so nobody can claim another person's work.
- Files from GitHub and CVs are read as text. They are never run.
- CV text goes to the AI service only when the student presses the button that says so.
- For advice about a roadmap, the AI service gets scores, skills, the goal and titles of matched jobs. It never gets a name, a CV or code.
- Keys are only in `.env`, which Git ignores.

## Words you will meet in the code

| Word | What it means |
| --- | --- |
| Router | A file with the addresses of the API, such as `/me/jobs` |
| Schema | The form that data must have |
| Model | A database table written as a Python class |
| Migration | A step that changes the tables without losing what is in them |
| Component | A piece of a page that can be used again |
| Server action | A function that a form calls and that runs on the server |
| Token | Proof that a person is signed in |
| `async` / `await` | Wait for a slow answer without stopping everything else |
| Regular expression | A pattern that finds text, such as an email address |

## Try it yourself

1. Change `proven_from` in both copies of the rules, `backend/app/scoring_rules.json` and `frontend/src/lib/scoring-rules.json`. More or fewer skills become proven after the next check.
2. Run the tests (see the README). They tell you when a change breaks something.
