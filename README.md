# SkillVerity AI

A web platform for students, fresh graduates and employers in Pakistan. It replaces unproven CV claims with skill scores backed by evidence from CVs, GitHub and LeetCode, then uses those scores for job matching and hiring.

Fixed, configurable formulas produce every score and ranking. AI only extracts skills, explains gaps and runs mock interviews. A person always makes the hiring decision.

## What works now

- **Homepage** with interactive samples
- **Accounts:** sign-up, sign-in, email confirmation, password reset, GitHub and Google sign-in
- **Roles:** student, employer and admin, each with their own pages
- **Student area:** Home, Profile with scores and GitHub activity, Settings. Students connect GitHub, upload a private CV, add a LeetCode username, choose a goal and who can see their scores, and can delete their account
- **CV autofill:** reads an uploaded CV with fixed rules and fills in the details form. If the student agrees, an AI service fills in the rest. Nothing is saved until the student has checked it
- **Skill scores:** reads public GitHub projects and the CV, lets the student check the skills found, then scores each one and shows where every point came from
- **Jobs:** companies we have checked post jobs, and more come from Himalayas, Jobicy, RemoteJobs.org and employers in Pakistan. Each job shows how well the student fits and why. Students can also check any job ad they paste
- **Roadmaps:** a path for each of the 32 skills we know, with a basic, medium and advanced level. Each level has topics in order, their subtopics, free documentation, articles, videos and practice, and a project at the end. Fixed rules make it personal: the score suggests the level to start at, topics that the student's own projects already use are marked, and every suggestion says why. A student can always start at another level, also to learn something again. The 32 roadmaps are text files in `backend/app/roadmap_files/`, and every link is checked once a week.
- **AI in the roadmaps:** for a skill without a roadmap, AI makes one in a few seconds, and an admin can correct it later. AI also explains each topic with its purpose and examples, writes personal advice, finds paid courses, and looks for a new page when a link breaks. Everything that AI added has a small AI mark. AI never writes an address: it chooses from the results of a real web search, and we open each page first. Views and likes come from YouTube. The pace a student picks only changes the time estimate. AI never changes a score
- **Trends:** how many developers in Pakistan use each technology and how fast it grows, beside the student's scores and job matches. The figures are GitHub's open data
- **Similar jobs:** each job page lists jobs about the same kind of work, found with embeddings (pgvector). The model is small and runs on our own server. It never changes a score or a match
- **Practice interviews:** three questions for every skill, by text or voice. With an AI service, students see which points they covered and get a follow-up question. Without one, they compare the answer with the points themselves. Practice never changes a score
- **Updates:** what companies decided about an application, invitations to apply, and changed scores, with a count of what is new
- **Shared profile:** a student can share one page with scores by a private link that ends when they choose, or save it as a PDF. The CV, email and phone number are never on it
- **Jobs abroad:** a public page with remote and foreign jobs from Adzuna, once its key is set
- **Quizzes:** 30 minutes for each skill, with multiple choice, theory and code. Python, JavaScript and SQL answers really run, in a sandbox without files, network or keys. The server keeps the time and never sends the right answers
- **Opportunities:** scholarships, internships, hackathons and competitions checked on the organiser's own page, Erasmus Mundus degrees, Codeforces contests, online events, more contests from CLIST once its key is set, and anything an admin adds
- **Hiring:** students apply with their scores. Companies see candidates ranked by fixed rules, can hide names, compare people, find students who agreed to be found, plan interviews and work as a team. A person makes every decision, and the record of decisions cannot be changed
- **Company checks:** employers send their details, and an admin verifies them, turns them down or asks for details
- **Admin pages:** what waits for a decision, companies, people (with a pause button), job sources and repeated ads, other names for skills, scoring rules with versions, opportunities, and a record of who did what

LeetCode points are not built yet.

New to the code? Start with [How the code works](docs/HOW_IT_WORKS.md).

## How it is built

| Folder | What it is |
| --- | --- |
| `frontend` | Website: Next.js, React, TypeScript, Tailwind CSS |
| `backend` | API: Python, FastAPI, SQLAlchemy, Alembic |

Supabase provides sign-in, the PostgreSQL database and private CV storage. The browser only talks to the website. The website calls the API, and the API checks the person and their role on every request.

## How a skill is scored

`points = points the source can give x depth of the work x how recent it is`

- A quiz gives up to 40 points, GitHub 30, LeetCode 15 and the CV 15. A skill is proven from 50.
- Work from the last 30 days keeps all of its points. Older work keeps 90%, 75% or 50%.
- All of the student's own repositories count. Each one is read once, and again only after it changed. Forks, library folders and repeated files earn nothing. Work added in only a few commits earns less.
- A library such as React earns points for how it is used: in how many files, and how many different parts of it. Only listing it earns nothing.
- Private repositories count only when the student picks them on GitHub. Access is read-only. Companies see how many points private work gives, never the names or the code.
- The code is read in memory. It is never run or stored.
- Text in a CV is only searched for skill names, so it cannot change a rule.

## Where AI is used

Only in `backend/app/ai.py`, which works with any service that offers the "chat completions" format (`AI_BASE_URL`, `AI_MODEL` and `AI_API_KEY` in `.env`). AI suggests text that a person checks. It never sets a score, a match or a decision. Without a key, everything else still works.

## Where jobs come from

The API collects by itself while it runs: jobs twice a day and scholarships once a day. We follow each site's rules, so please keep them when you change this part (`backend/app/job_sources.py`):

- **Himalayas:** show its name, use its apply link unchanged, remove expired jobs, never pass its jobs to other sites.
- **Jobicy:** show its name, keep its link, check at most once an hour.
- **Employers in Pakistan:** Motive, Careem, foodpanda, Educative and NielsenIQ publish their own lists. Link to the employer, and leave out adverts older than 120 days.
- **RemoteJobs.org:** show its name and keep its links, at most 200 requests an hour. Only jobs that name Pakistan, because its "Anywhere in the World" label is often wrong.
- **Codeforces:** its public list of contests.
- **Pakistan Hackathons:** its public `data.json`, once a day, with credit. Hackathons only for teenagers or one community are left out.
- **developers.events:** technology events, free to reuse with credit (MIT).
- **Erasmus Mundus:** credit the European Union.
- **CLIST:** show its name. For personal, educational and community projects.

`backend/app/official_opportunities.json` holds scholarships, internships and competitions that were read on the organiser's own page. Leave out rounds that are closed, and programmes that Pakistani students cannot join. Entries without a closing date disappear after the `check_again` date, so check them all again before it.

**Adzuna** jobs are only on the public page `/jobs-abroad`. Its terms allow that without a licence, with "Adzuna" as a link on every advert. Never show them after sign-in, match them with students, or count them: that needs a commercial licence. The page is off until `ADZUNA_LIVE=yes`, because a new account has only 25 test calls.

Jooble jobs work only while the app runs on your own computer. Its terms ask for written permission before a public website shows them, so set `JOOBLE_ALLOWED=yes` only after Jooble agreed in writing. Without it, a public website removes them when it starts.

## Set up

You need Python 3.11 or newer and Node.js 22 or newer.

1. Copy `.env.example` to `.env` and fill in the values. Git ignores `.env`. Never put real keys anywhere else.
2. Install the API and create the database tables:

   ```powershell
   cd backend
   python -m venv .venv
   .venv\Scripts\pip install -r requirements-dev.txt
   .venv\Scripts\alembic upgrade head
   .venv\Scripts\python -m app.similar_jobs
   ```

3. Install the website:

   ```powershell
   cd frontend
   npm install
   ```

4. In Supabase, set the site URL to `http://localhost:3000`, allow the redirect URL `http://localhost:3000/auth/callback`, and turn on GitHub sign-in and manual linking.

Then run `start.cmd`. It builds the website, which takes about a minute, and opens <http://localhost:3000>. After you changed code or pulled a new version, close its two windows and run it again.

While you write code, use the slower versions that show every change at once: `.venv\Scripts\python -m uvicorn app.main:app --reload` in `backend` and `npm run dev` in `frontend`.

To make someone an admin, let them sign up first, then run this in `backend`:

```powershell
.venv\Scripts\python -m app.make_admin person@example.com
```

## Tests

The tests use a temporary database and a stand-in for Supabase, so they never touch real data.

```powershell
cd backend
.venv\Scripts\python -m pytest
```

```powershell
cd frontend
npm run build:test
npm run test:e2e
```

## Changing the rules

- Order of the student profile steps on Home and in Settings: `frontend/src/lib/profile-steps.ts`
- When a profile is complete: `backend/app/students.py`
- Every score rule (points for each source, proven mark, older work, depth of work, skills for each goal): `backend/app/scoring_rules.json`. Copy the file to `frontend/src/lib/scoring-rules.json` after a change. A test fails if the two differ.
- Skills we know and how they are recognised: `backend/app/skills.py`

## Private repositories (optional)

A student can only share private repositories after SkillVerity has its own GitHub App:

1. Register the app on GitHub under **Settings > Developer settings > GitHub Apps**. Give it the repository permission **Contents: Read-only**, turn the webhook off, let any account install it, and set the setup URL to `http://localhost:3000/profile`.
2. Generate a private key there and move the `.pem` file into the project folder. Git ignores it.
3. Fill in `GITHUB_APP_ID`, `GITHUB_APP_NAME` (the last part of the app's public link) and `GITHUB_APP_KEY` (the name of the `.pem` file) in `.env`, then start the app again.

## Quiz questions

The questions and their right answers are not in this repository, because anyone could read them. They are in the database, and the text files are in the folder `quiz-questions`, which Git ignores. Its README explains how a question is written. To load them after a change, run this in `backend`:

```powershell
.venv\Scripts\python -m app.load_quiz
```

An admin can also let AI write new multiple choice questions under **Questions** in the admin menu. Each one is answered a second time by AI without the right answer, thrown away when the two do not agree, and used only after an admin accepts it.
