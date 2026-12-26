pipeline {
    agent any
    triggers { pollSCM('H/5 * * * *') }
    stages {
        stage('Checkout') {
            steps { checkout scm }
        }
        stage('Deploy') {
            steps {
                withCredentials([file(credentialsId: 'poll-env', variable: 'ENV_FILE')]) {
                    sh 'docker compose --env-file "$ENV_FILE" up -d --build'
                }
            }
        }
        stage('Health check') {
            steps {
                sh 'curl -f --retry 15 --retry-delay 4 --retry-all-errors http://localhost:5000/health'
            }
        }
    }
}
