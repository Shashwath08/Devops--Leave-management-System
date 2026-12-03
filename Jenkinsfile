pipeline {
    agent any

    environment {
        PYTHON = 'C:\\Users\\shashwath R\\AppData\\Local\\Programs\\Python\\Python312\\python.exe'
        DOCKER = 'C:\\Users\\shashwath R\\AppData\\Local\\Programs\\DockerDesktop\\resources\\bin\\docker.exe'
        COMPOSE = 'C:\\Users\\shashwath R\\AppData\\Local\\Programs\\DockerDesktop\\resources\\bin\\docker-compose.exe'
        IMAGE_NAME = 'employee-leave-management'
    }

    stages {
        stage('Checkout') {
            steps {
                echo 'Source code downloaded from GitHub.'
            }
        }

        stage('Install Dependencies') {
            steps {
                bat '"%PYTHON%" -m venv .venv'
                bat '.venv\\Scripts\\python.exe -m pip install --upgrade pip'
                bat '.venv\\Scripts\\python.exe -m pip install -r requirements.txt'
            }
        }

        stage('Run Tests') {
            steps {
                bat '.venv\\Scripts\\python.exe -m pytest -v'
            }
        }

        stage('Build Docker Image') {
            steps {
                bat '"%DOCKER%" build -t %IMAGE_NAME%:%BUILD_NUMBER% .'
                bat '"%DOCKER%" tag %IMAGE_NAME%:%BUILD_NUMBER% %IMAGE_NAME%:latest'
            }
        }
    }

    post {
        success {
            echo 'SUCCESS: Dependencies installed, tests passed and Docker image built!'
        }

        failure {
            echo 'FAILED: Check the Console Output for the error.'
        }
    }
}