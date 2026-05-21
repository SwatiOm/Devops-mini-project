// Jenkinsfile - DevOps mini project pipeline
// Stages: Checkout → Test → Build → Trivy Scan → Push to ECR → Deploy to K8s → Smoke Test

pipeline {
    agent any

    environment {
        AWS_REGION       = 'us-east-1'
        ECR_REPO         = 'quote-app'
        // Store AWS account ID as a Jenkins "Secret text" credential
        AWS_ACCOUNT_ID   = credentials('aws-account-id')
        IMAGE_TAG        = "${env.BUILD_NUMBER}"
        ECR_URI          = "${AWS_ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com/${ECR_REPO}"
        HELM_RELEASE     = 'quote-app'
        K8S_NAMESPACE    = 'quote-app'
    }

    options {
        timeout(time: 30, unit: 'MINUTES')
        buildDiscarder(logRotator(numToKeepStr: '10'))
        timestamps()
        ansiColor('xterm')
    }

    stages {

        stage('Checkout') {
            steps {
                checkout scm
                sh 'echo "Build #${BUILD_NUMBER} on commit $(git rev-parse --short HEAD)"'
            }
        }

        stage('Test') {
            steps {
                sh '''
                  python3 -m venv venv
                  . venv/bin/activate
                  pip install --quiet -r app/requirements.txt pytest
                  pytest tests/ -v --junitxml=test-results.xml
                '''
            }
            post {
                always {
                    junit allowEmptyResults: true, testResults: 'test-results.xml'
                }
            }
        }

        stage('Build Image') {
            steps {
                sh '''
                  docker build \
                    -t ${ECR_REPO}:${IMAGE_TAG} \
                    -t ${ECR_URI}:${IMAGE_TAG} \
                    -t ${ECR_URI}:latest \
                    .
                  docker images ${ECR_REPO}:${IMAGE_TAG}
                '''
            }
        }

        stage('Trivy Security Scan') {
            steps {
                sh '''
                  trivy image \
                    --severity HIGH,CRITICAL \
                    --ignore-unfixed \
                    --exit-code 1 \
                    --no-progress \
                    --format table \
                    --output trivy-report.txt \
                    ${ECR_REPO}:${IMAGE_TAG}
                '''
            }
            post {
                always {
                    archiveArtifacts artifacts: 'trivy-report.txt', allowEmptyArchive: true
                    sh 'cat trivy-report.txt || true'
                }
            }
        }

        stage('Push to ECR') {
            steps {
                withCredentials([[
                    $class: 'AmazonWebServicesCredentialsBinding',
                    credentialsId: 'aws-creds'
                ]]) {
                    sh '''
                      aws ecr get-login-password --region ${AWS_REGION} | \
                        docker login --username AWS \
                                     --password-stdin ${AWS_ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com
                      docker push ${ECR_URI}:${IMAGE_TAG}
                      docker push ${ECR_URI}:latest
                    '''
                }
            }
        }

        stage('Deploy to Kubernetes') {
            steps {
                withCredentials([file(credentialsId: 'kubeconfig', variable: 'KUBECONFIG')]) {
                    sh '''
                      helm upgrade --install ${HELM_RELEASE} ./helm/quote-app \
                        --namespace ${K8S_NAMESPACE} --create-namespace \
                        --set image.repository=${ECR_URI} \
                        --set image.tag=${IMAGE_TAG} \
                        --wait --timeout 5m
                      kubectl -n ${K8S_NAMESPACE} get all
                    '''
                }
            }
        }

        stage('Smoke Test') {
            steps {
                withCredentials([file(credentialsId: 'kubeconfig', variable: 'KUBECONFIG')]) {
                    sh '''
                      kubectl -n ${K8S_NAMESPACE} rollout status deployment/${HELM_RELEASE} --timeout=120s
                      kubectl -n ${K8S_NAMESPACE} run smoke-${BUILD_NUMBER} \
                        --rm -i --restart=Never --image=curlimages/curl --quiet -- \
                        curl -fsS http://${HELM_RELEASE}:5000/health
                    '''
                }
            }
        }
    }

    post {
        success {
            echo "✅ Pipeline SUCCESS - ${ECR_URI}:${IMAGE_TAG} deployed to ${K8S_NAMESPACE}"
        }
        failure {
            echo "❌ Pipeline FAILED at stage: ${env.STAGE_NAME}"
        }
        always {
            sh '''
              docker rmi ${ECR_REPO}:${IMAGE_TAG} || true
              docker rmi ${ECR_URI}:${IMAGE_TAG} || true
              rm -rf venv/
            '''
        }
    }
}
