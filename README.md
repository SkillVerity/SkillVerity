# SkillVerity AI

A web platform for students, fresh graduates and employers in Pakistan. It replaces unproven CV claims with skill scores backed by evidence from CVs, GitHub and LeetCode, then uses those scores for job matching and hiring.

Fixed, configurable formulas produce every score and ranking. AI only extracts skills, explains gaps, structures roadmaps and runs mock interviews. A person always makes the hiring decision.

## What works now

- **Homepage** with interactive samples
- **Accounts:** sign-up, sign-in, email confirmation, password reset, GitHub and Google sign-in
- **Roles:** student, employer and admin, each with their own pages
- **Student profile:** connect GitHub, upload a private CV, add a LeetCode username, choose a goal and who can see the scores
- **Skill scores:** reads public GitHub projects and the CV, lets the student check the skills found, then scores each one and shows where every point came from
- **Company checks:** employers send their details, and an admin approves, refuses or asks for a correction

LeetCode points, job matching, roadmaps, interviews and the hiring portal are not built yet.

## How it is built

| Folder | What it is |
| --- | --- |
| `frontend` | Website: Next.js, React, TypeScript, Tailwind CSS |
| `backend` | API: Python, FastAPI, SQLAlchemy, Alembic |

Supabase provides sign-in, the PostgreSQL database and private CV storage. The browser only talks to the website. The website calls the API, and the API checks the person and their role on every request.

## How a skill is scored

`points = points the source can give x depth of the work x how recent it is`

- GitHub gives up to 50 points, LeetCode 30 and the CV 20. A skill is proven from 50.
- Work from the last 30 days keeps all of its points. Older work keeps 90%, 75% or 50%.
- Only the student's own public repositories count, the 10 newest. Forks, library folders and repeated files earn nothing. Work added in only a few commits earns less.
- The code is read in memory. It is never run or stored.
- Text in a CV is only searched for skill names, so it cannot change a rule.

## Set up

You need Python 3.11 or newer and Node.js 22 or newer.

1. Copy `.env.example` to `.env` and fill in the values. Git ignores `.env`. Never put real keys anywhere else.
2. Install the API and create the database tables:

   ```powershell
   cd backend
   python -m venv .venv
   .venv\Scripts\pip install -r requirements-dev.txt
   .venv\Scripts\alembic upgrade head
   ```

3. Install the website:

   ```powershell
   cd frontend
   npm install
   ```

4. In Supabase, set the site URL to `http://localhost:3000`, allow the redirect URL `http://localhost:3000/auth/callback`, and turn on GitHub sign-in and manual linking.

Then run `start.cmd` and open <http://localhost:3000>.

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
npm run build
npm run test:e2e
```

## Changing the rules

- Order of the student profile steps: `frontend/src/lib/profile-steps.ts`
- When a profile is complete: `backend/app/students.py`
- Every score rule (points for each source, proven mark, older work, depth of work, skills for each goal): `backend/app/scoring_rules.json`. Copy the file to `frontend/src/lib/scoring-rules.json` after a change. A test fails if the two differ.
- Skills we know and how they are recognised: `backend/app/skills.py`
