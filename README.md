# DevOps Project: Two-Tier Flask App with a Jenkins CI/CD Pipeline on AWS

A cloud provider poll built with Flask and MySQL, containerised with Docker Compose
and redeployed on AWS EC2 by Jenkins whenever new code is pushed to GitHub.

![Live application](docs/screenshots/app.png)

## Contents
- [Features](#features)
- [Tech stack](#tech-stack)
- [Architecture](#architecture)
- [CI/CD workflow](#cicd-workflow)
- [Run locally](#run-locally)
- [Deploy on AWS EC2](#deploy-on-aws-ec2)
- [Jenkins pipeline](#jenkins-pipeline)
- [Screenshots](#screenshots)
- [Rollback](#rollback)
- [Problems I solved](#problems-i-solved)
- [Limitations and next steps](#limitations-and-next-steps)

## Features
- Vote for AWS, Azure or Google Cloud, one vote per email address
- Live results, refreshed every 3 seconds
- Password-protected admin page with CSV export
- Health check endpoint at `/health`

## Tech stack
| Layer | Tools |
|---|---|
| Application | Python 3.12, Flask, Gunicorn |
| Database | MySQL 8.4 |
| Containers | Docker, Docker Compose |
| CI/CD | Jenkins, GitHub |
| Infrastructure | AWS EC2 (`t3.small`, Ubuntu 26.04, eu-north-1) |

## Architecture
```mermaid
flowchart LR
    user([User]) -->|HTTP :5000| web
    subgraph ec2[AWS EC2]
        jenkins[Jenkins :8080]
        subgraph compose[Docker Compose]
            web[Flask + Gunicorn] --> db[(MySQL)]
        end
        jenkins -->|build and deploy| compose
        db --- vol[(db_data volume)]
    end
    github[GitHub] -->|Jenkins polls and pulls| jenkins
```

## CI/CD workflow
```mermaid
flowchart LR
    A[git push] --> B[Jenkins detects the change] --> C[Checkout] --> D[docker compose up --build] --> E[Health check]
```

## Run locally
```bash
git clone https://github.com/dulani29/DevOps-Project-Two-Tier-Flask-App.git
cd DevOps-Project-Two-Tier-Flask-App
```
Create a `.env` file (never commit it):
```
DB_NAME=polldb
DB_USER=polluser
DB_PASSWORD=<password>
DB_ROOT_PASSWORD=<another-password>
ADMIN_PASSWORD=<admin-password>
```
```bash
docker compose up -d --build
```
Open http://localhost:5000. On macOS, AirPlay Receiver may use port 5000; add `APP_PORT=5001` to `.env`.

## Deploy on AWS EC2
1. Launch an Ubuntu EC2 instance (`t3.small`, 20 GB).
2. Allow ports 22, 5000 and 8080 only from trusted sources.
3. Install Docker:
   ```bash
   sudo apt update
   sudo apt install -y docker.io docker-compose-v2 docker-buildx git
   sudo usermod -aG docker ubuntu
   ```
4. Add 2 GB of swap.
5. Clone the repository, create `.env` and run `docker compose up -d --build`.

## Jenkins pipeline
1. Install OpenJDK 21 and Jenkins (LTS).
2. Give Jenkins access to Docker: `sudo usermod -aG docker jenkins`, then restart it.
3. Add two credentials:
   - `poll-env`: secret file containing the `.env` values
   - `github-token`: username and a GitHub access token
4. Create a **Pipeline script from SCM** job using this repository, branch `main`, script `Jenkinsfile`.
5. Run **Build Now** once. After that Jenkins checks GitHub about every 5 minutes.

## Screenshots

### Jenkins builds
![Jenkins builds](docs/screenshots/jenkins-build.png)

### Health check
![Health check](docs/screenshots/health-check.png)

### Admin page (test data)
![Admin page (test data)](docs/screenshots/admin.png)

### EC2 instance
![EC2 instance](docs/screenshots/ec2.png)

## Rollback
Revert the bad commit and push. Jenkins redeploys the earlier code.
```bash
git revert HEAD
git push
```
This rolls back code only, not database data.

## Problems I solved
| Problem | Cause | Fix |
|---|---|---|
| App would not start on macOS | Port 5000 already in use | Made the host port configurable with `APP_PORT` |
| Connection reset | Dockerfile listened on 8080 while Compose mapped to 5000 | Used port 5000 in both |
| Site timed out on EC2 | Security group rule did not match my IPv4 address | Allowed my current IPv4 address |
| Build stuck in the queue | `/tmp` was below the Jenkins free-space limit | Moved `/tmp` to disk (`sudo systemctl mask tmp.mount`, then reboot) |

## Limitations and next steps
- Traffic is plain HTTP, so use test data only. Next: Nginx with HTTPS.
- No automated tests yet. Next: a `pytest` stage before deployment.
- Jenkins and the app share one server.
- No database backups yet.

## Acknowledgement
Project idea based on
[prashantgohel321/DevOps-Project-Two-Tier-Flask-App](https://github.com/prashantgohel321/DevOps-Project-Two-Tier-Flask-App).
