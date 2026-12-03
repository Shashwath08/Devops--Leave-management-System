# Employee Leave Management System

A DevOps subject project built with HTML, CSS, Python Flask, MySQL, GitHub, Jenkins and Docker.

## Features
- Employee registration and login
- Employee leave application (Casual, Sick and Earned leave)
- Employee can view their own leave requests and statuses
- Admin can view all requests and approve/reject pending requests with an optional comment
- Password hashing, role checks, form validation and CSRF protection
- Docker Compose for Flask + MySQL
- Jenkins pipeline for checkout, tests, Docker build and deployment

## Run locally with Docker

Install Docker Desktop and start it. From this project directory:

```bash
docker compose up --build -d
```

Open http://localhost:5000

Register an employee account using the website. To create the admin account:

```bash
docker compose exec web flask --app app create-admin
```

Follow the prompts. Then sign in with the admin account.

Stop containers:

```bash
docker compose down
```

Remove database data too (this permanently deletes the local MySQL volume):

```bash
docker compose down -v
```

## Run without Docker (optional)

You need Python 3.12+ and a running MySQL server. Create a database and configure:

```powershell
$env:DATABASE_URL="mysql+pymysql://leave_user:leave_pass@localhost:3306/leave_db"
$env:SECRET_KEY="use-a-long-random-secret"
pip install -r requirements.txt
flask --app app init-db
flask --app app run
```

## GitHub workflow
1. Create an empty GitHub repository.
2. Add this project and push it to the `main` branch.
3. Add a `Jenkinsfile` at the repository root (already included).
4. In Jenkins, create a Pipeline job and configure **Pipeline script from SCM**.
5. Select Git, enter the repository URL and choose branch `*/main`.

## Jenkins prerequisites
The Jenkins agent executing this pipeline must have:
- Python 3
- Docker Engine / Docker CLI
- Docker Compose v2 (`docker compose`)
- Permission to access the Docker daemon
- Network access to install Python packages

The supplied Jenkinsfile uses Linux shell (`sh`) steps. For a Windows-only Jenkins agent, convert these to `bat` steps or use a Linux-based Jenkins agent.

The pipeline runs tests, builds a Docker image and deploys using `docker compose`. For a classroom demonstration, Jenkins and Docker may run on the same Linux host/agent. Do not expose the Docker socket or Jenkins UI publicly without appropriate security controls.

## Suggested classroom CI/CD demonstration
1. Make a small visible change to a heading or CSS file.
2. Commit and push to GitHub.
3. Trigger the Jenkins pipeline (or configure a GitHub webhook).
4. Show Checkout → Install dependencies → Run tests → Build Docker image → Deploy stages.
5. Refresh the running app and show the updated change.
6. Demonstrate an employee submitting a leave request and an admin approving/rejecting it.

## Important production notes
This is an academic starter project, not a production HR system. Before real deployment, move credentials to Jenkins credentials/secrets, use a strong secret key, add HTTPS, backups, audit logging, rate limiting, and a controlled admin-provisioning process. The demo compose file contains development credentials.
