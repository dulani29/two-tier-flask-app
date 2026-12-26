# DevOps Project Report: Automated CI/CD Pipeline for a Two-Tier Flask App on AWS

**Author:** Dulani  
**Date:** December 26, 2026

![Live application](docs/screenshots/app.png)

## Table of Contents
1. [Project Overview](#1-project-overview)
2. [Architecture Diagram](#2-architecture-diagram)
3. [Step 1: Prepare the EC2 Instance](#3-step-1-prepare-the-ec2-instance)
4. [Step 2: Install Dependencies](#4-step-2-install-dependencies)
5. [Step 3: Set Up Jenkins](#5-step-3-set-up-jenkins)
6. [Step 4: Configure the GitHub Repository](#6-step-4-configure-the-github-repository)
7. [Step 5: Create and Run the Pipeline](#7-step-5-create-and-run-the-pipeline)
8. [Problems I Solved](#8-problems-i-solved)
9. [Conclusion](#9-conclusion)
10. [Infrastructure Diagram](#10-infrastructure-diagram)
11. [Workflow Diagram](#11-workflow-diagram)

## 1. Project Overview
This report explains how I deployed a cloud provider poll, built with Flask and MySQL, on an AWS EC2 instance. Docker Compose runs the two containers, and Jenkins redeploys the app when new code is pushed to GitHub.

The app allows one vote per email address, shows live results, has a password-protected admin page with CSV export, and provides a `/health` endpoint.

| Layer | Tools |
|---|---|
| Application | Python 3.12, Flask, Gunicorn |
| Database | MySQL 8.4 |
| Containers | Docker, Docker Compose |
| CI/CD | Jenkins, GitHub |
| Infrastructure | AWS EC2 (`t3.small`, Ubuntu 26.04, eu-north-1) |

## 2. Architecture Diagram
```
+-----------+     +-------------+     +------------------------------+
| Developer |---->| GitHub repo |<----|  AWS EC2                     |
| git push  |     +-------------+     |  Jenkins (polls every 5 min) |
+-----------+                         |              |               |
                                      |              v               |
                                      |  Docker Compose              |
+-----------+        HTTP :5000       |  +------------------------+  |
|   User    |------------------------>|  | Flask + Gunicorn       |  |
+-----------+                         |  +-----------+------------+  |
                                      |              v               |
                                      |  +------------------------+  |
                                      |  | MySQL (db_data volume) |  |
                                      |  +------------------------+  |
                                      +------------------------------+
```

## 3. Step 1: Prepare the EC2 Instance
1. Launch an Ubuntu EC2 instance (`t3.small`, 20 GB storage).
2. In the security group, allow ports 22 (SSH), 5000 (app) and 8080 (Jenkins) from trusted sources only.
3. Connect over SSH:
   ```bash
   ssh -i <key.pem> ubuntu@<ec2-public-ip>
   ```

![EC2 instance](docs/screenshots/ec2.png)

## 4. Step 2: Install Dependencies
```bash
sudo apt update
sudo apt install -y docker.io docker-compose-v2 docker-buildx git
sudo usermod -aG docker ubuntu
```
Log out and back in, then add 2 GB of swap:
```bash
sudo fallocate -l 2G /swapfile
sudo chmod 600 /swapfile
sudo mkswap /swapfile
sudo swapon /swapfile
echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab
```

## 5. Step 3: Set Up Jenkins
1. Install OpenJDK 21 and Jenkins LTS using the [official Linux guide](https://www.jenkins.io/doc/book/installing/linux/).
2. Give Jenkins access to Docker:
   ```bash
   sudo usermod -aG docker jenkins
   sudo systemctl restart jenkins
   ```
3. Open `http://<ec2-public-ip>:8080` and complete the setup wizard.
4. Add two credentials:
   - `poll-env`: a secret file containing the `.env` values
   - `github-token`: your GitHub username and an access token

## 6. Step 4: Configure the GitHub Repository
The deployment uses these files:

| File | Purpose |
|---|---|
| [`Dockerfile`](Dockerfile) | Builds the Flask app image |
| [`docker-compose.yml`](docker-compose.yml) | Runs the app and MySQL together |
| [`Jenkinsfile`](Jenkinsfile) | Defines the pipeline |

Keep secrets in a `.env` file and never commit it:
```
DB_NAME=polldb
DB_USER=polluser
DB_PASSWORD=<password>
DB_ROOT_PASSWORD=<another-password>
ADMIN_PASSWORD=<admin-password>
```

## 7. Step 5: Create and Run the Pipeline
1. In Jenkins, select **New Item**, then **Pipeline**.
2. Choose **Pipeline script from SCM** and **Git**.
3. Enter the repository URL, select `github-token`, set the branch to `main` and the script path to `Jenkinsfile`.
4. Click **Build Now** once. Jenkins then checks GitHub about every 5 minutes.

![Jenkins dashboard](docs/screenshots/jenkins-dashboard.png)
![Pipeline checkout](docs/screenshots/build-checkout.png)
![Successful builds](docs/screenshots/jenkins-build.png)
![Health check passing](docs/screenshots/health-check.png)

The app is then available at `http://<ec2-public-ip>:5000`.

![Admin page with test data](docs/screenshots/admin.png)

**Rollback:** run `git revert HEAD` and `git push`. This rolls back code, not database data.

## 8. Problems I Solved
| Problem | Cause | Fix |
|---|---|---|
| App would not start on macOS | Port 5000 already in use | Made the host port configurable with `APP_PORT` |
| Connection reset | Dockerfile listened on 8080 while Compose mapped to 5000 | Used port 5000 in both |
| Site timed out on EC2 | Security group rule did not match my IPv4 address | Allowed my current IPv4 address |
| Build stuck in the queue | `/tmp` was below the Jenkins free-space limit | Moved `/tmp` to disk and rebooted |

## 9. Conclusion
A push to `main` now rebuilds and redeploys the app, followed by a health check. Next steps are HTTPS with Nginx, a `pytest` stage, database backups and a separate Jenkins server.

## 10. Infrastructure Diagram
```mermaid
flowchart LR
    user([User]) -->|:5000| web
    subgraph ec2[AWS EC2]
        jenkins[Jenkins :8080] --> web[Flask + Gunicorn]
        web --> db[(MySQL)]
    end
    github[GitHub] --> jenkins
```

## 11. Workflow Diagram
```mermaid
flowchart LR
    A[git push] --> B[Jenkins detects change] --> C[Checkout] --> D[Build and deploy] --> E[Health check]
```

## Acknowledgement
Project idea based on [prashantgohel321/DevOps-Project-Two-Tier-Flask-App](https://github.com/prashantgohel321/DevOps-Project-Two-Tier-Flask-App).
