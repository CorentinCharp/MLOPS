# 📋 Next Steps - Plan d'Action pour l'Équipe

Document récapitulatif des prochaines étapes pour finaliser le projet MLOps.

## 🎯 État Actuel du Projet

### ✅ Ce qui est FAIT

1. **Infrastructure de base**
   - ✅ Docker Compose avec tous les services
   - ✅ PostgreSQL (métadonnées)
   - ✅ MinIO (storage S3)
   - ✅ MLflow (tracking)
   - ✅ Airflow (orchestration)

2. **Pipeline de Training**
   - ✅ Module de prétraitement (`SkinDiseasePreprocessor`)
   - ✅ Module de training (`SkinDiseaseTrainer`)
   - ✅ DAG Airflow complet et fonctionnel
   - ✅ Intégration MLflow automatique
   - ✅ Sauvegarde des modèles dans MinIO

3. **Documentation**
   - ✅ README complet
   - ✅ Guide d'intégration
   - ✅ Quick Start
   - ✅ Architecture détaillée
   - ✅ Script de setup automatisé

### 🔄 Ce qui est EN COURS

- ⏳ Tests du pipeline complet
- ⏳ Optimisation des hyperparamètres
- ⏳ Documentation additionnelle

### ❌ Ce qui RESTE À FAIRE

Voir les sections ci-dessous pour le détail.

## 🗓️ Roadmap par Semaine

### Semaine 1-2 : API & WebApp (Personne #3)

#### Objectif
Créer une API REST pour servir le modèle et une interface utilisateur web.

#### Tâches Détaillées

**1. API FastAPI (3-4 jours)**

**Fichier** : `src/api/main.py`

Structure de base :
```python
from fastapi import FastAPI, File, UploadFile
from tensorflow import keras
import numpy as np
from PIL import Image

app = FastAPI(title="Skin Disease Classifier API")

# Charger le modèle au démarrage
model = keras.models.load_model("path/to/model.keras")

@app.get("/health")
async def health():
    return {"status": "healthy"}

@app.post("/predict")
async def predict(file: UploadFile = File(...)):
    # Prétraiter l'image
    # Faire la prédiction
    # Retourner le résultat
    pass

@app.get("/models")
async def list_models():
    # Lister les modèles disponibles dans MinIO
    pass
```

**Features à implémenter** :
- [ ] Endpoint `/health` (health check)
- [ ] Endpoint `/predict` (prédiction sur image)
- [ ] Endpoint `/models` (liste des modèles disponibles)
- [ ] Endpoint `/metrics` (métriques Prometheus)
- [ ] Chargement du modèle depuis MinIO
- [ ] Prétraitement des images (resize, normalize)
- [ ] Gestion des erreurs
- [ ] Logging structuré
- [ ] Documentation Swagger automatique

**Tests** :
```bash
# Installation
pip install fastapi uvicorn python-multipart

# Lancement
uvicorn src.api.main:app --reload --port 8000

# Test avec curl
curl -X POST "http://localhost:8000/predict" \
  -F "file=@test_image.jpg"
```

**Dockerfile** : `Dockerfile.api`
```dockerfile
FROM python:3.9-slim

WORKDIR /app

COPY requirements-api.txt .
RUN pip install -r requirements-api.txt

COPY src/api/ ./src/api/

CMD ["uvicorn", "src.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

**2. WebApp Gradio (2-3 jours)**

**Fichier** : `src/webapp/app.py`

Structure de base :
```python
import gradio as gr
import requests
from PIL import Image

API_URL = "http://api:8000"

def predict_image(image):
    # Appeler l'API
    response = requests.post(
        f"{API_URL}/predict",
        files={"file": image}
    )
    return response.json()

demo = gr.Interface(
    fn=predict_image,
    inputs=gr.Image(type="filepath"),
    outputs=gr.JSON(),
    title="Skin Disease Classifier",
    description="Upload an image to classify skin diseases"
)

if __name__ == "__main__":
    demo.launch(server_name="0.0.0.0", server_port=7860)
```

**Features** :
- [ ] Upload d'image
- [ ] Affichage de la prédiction
- [ ] Affichage des probabilités (graphe)
- [ ] Historique des prédictions
- [ ] Exemples d'images
- [ ] Informations sur les classes

**Alternative : Streamlit**
```python
import streamlit as st
import requests

st.title("Skin Disease Classifier")

uploaded_file = st.file_uploader("Choose an image...", type=["jpg", "jpeg", "png"])

if uploaded_file:
    image = Image.open(uploaded_file)
    st.image(image, caption="Uploaded Image")
    
    if st.button("Predict"):
        # Appeler l'API
        pass
```

**Dockerfile** : `Dockerfile.webapp`
```dockerfile
FROM python:3.9-slim

WORKDIR /app

COPY requirements-webapp.txt .
RUN pip install -r requirements-webapp.txt

COPY src/webapp/ ./src/webapp/

CMD ["python", "src/webapp/app.py"]
```

**3. Ajouter au Docker Compose**

```yaml
# Dans docker-compose.yml

  api:
    build:
      context: .
      dockerfile: Dockerfile.api
    container_name: skin_api
    environment:
      - AWS_ACCESS_KEY_ID=${MINIO_ROOT_USER}
      - AWS_SECRET_ACCESS_KEY=${MINIO_ROOT_PASSWORD}
      - MLFLOW_S3_ENDPOINT_URL=http://minio:9000
      - MLFLOW_TRACKING_URI=http://mlflow:5000
    ports:
      - "8000:8000"
    depends_on:
      - minio
      - mlflow

  webapp:
    build:
      context: .
      dockerfile: Dockerfile.webapp
    container_name: skin_webapp
    environment:
      - API_URL=http://api:8000
    ports:
      - "7860:7860"
    depends_on:
      - api
```

#### Livrables
- [ ] API FastAPI fonctionnelle
- [ ] WebApp Gradio/Streamlit fonctionnelle
- [ ] Dockerfiles pour API et WebApp
- [ ] Documentation API (Swagger)
- [ ] Tests basiques (curl, pytest)

---

### Semaine 3 : Tests & CI/CD (Personne #4)

#### Objectif
Mettre en place les tests automatisés et le pipeline CI/CD.

#### Tâches Détaillées

**1. Tests Unitaires (2 jours)**

**Structure** :
```
tests/
├── unit/
│   ├── test_preprocessor.py
│   ├── test_trainer.py
│   └── test_api.py
├── integration/
│   ├── test_pipeline.py
│   └── test_mlflow_integration.py
└── e2e/
    └── test_full_workflow.py
```

**Exemple de tests** :

`tests/unit/test_preprocessor.py` :
```python
import pytest
from src.data_processing.skin_disease_preprocessor import SkinDiseasePreprocessor

def test_class_mapping():
    preprocessor = SkinDiseasePreprocessor(
        source_dir="test_data",
        output_dir="test_output"
    )
    assert preprocessor.map_to_class("Melanoma") == "melanoma"
    assert preprocessor.map_to_class("Basal Cell Carcinoma") == "bcc"

def test_normalize_name():
    assert SkinDiseasePreprocessor.normalize_name("  Test  Name  ") == "test name"
```

`tests/unit/test_api.py` :
```python
from fastapi.testclient import TestClient
from src.api.main import app

client = TestClient(app)

def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}

def test_predict_endpoint():
    # Upload test image
    with open("test_image.jpg", "rb") as f:
        response = client.post(
            "/predict",
            files={"file": ("test.jpg", f, "image/jpeg")}
        )
    assert response.status_code == 200
    assert "prediction" in response.json()
```

**Lancer les tests** :
```bash
# Installation
pip install pytest pytest-cov

# Lancer tous les tests
pytest tests/

# Avec coverage
pytest tests/ --cov=src --cov-report=html
```

**2. GitHub Actions CI/CD (2-3 jours)**

**Fichier** : `.github/workflows/ci.yml`

```yaml
name: CI Pipeline

on:
  push:
    branches: [ main, develop ]
  pull_request:
    branches: [ main ]

jobs:
  test:
    runs-on: ubuntu-latest
    
    steps:
    - uses: actions/checkout@v3
    
    - name: Set up Python
      uses: actions/setup-python@v4
      with:
        python-version: '3.9'
    
    - name: Install dependencies
      run: |
        pip install -r requirements.txt
        pip install pytest pytest-cov
    
    - name: Run tests
      run: |
        pytest tests/ --cov=src --cov-report=xml
    
    - name: Upload coverage
      uses: codecov/codecov-action@v3
      with:
        file: ./coverage.xml

  build-api:
    runs-on: ubuntu-latest
    needs: test
    
    steps:
    - uses: actions/checkout@v3
    
    - name: Build Docker image
      run: |
        docker build -f Dockerfile.api -t skin-api:${{ github.sha }} .
    
    - name: Push to Docker Hub
      if: github.ref == 'refs/heads/main'
      run: |
        echo ${{ secrets.DOCKER_PASSWORD }} | docker login -u ${{ secrets.DOCKER_USERNAME }} --password-stdin
        docker tag skin-api:${{ github.sha }} ${{ secrets.DOCKER_USERNAME }}/skin-api:latest
        docker push ${{ secrets.DOCKER_USERNAME }}/skin-api:latest
```

**Fichier** : `.github/workflows/cd.yml`

```yaml
name: CD Pipeline

on:
  workflow_run:
    workflows: ["CI Pipeline"]
    types:
      - completed
    branches: [main]

jobs:
  deploy:
    runs-on: ubuntu-latest
    if: ${{ github.event.workflow_run.conclusion == 'success' }}
    
    steps:
    - uses: actions/checkout@v3
    
    - name: Deploy to Kubernetes
      run: |
        # kubectl apply -f kubernetes/
        echo "Deployment script here"
```

**3. Tests d'Intégration (1-2 jours)**

Tests end-to-end du workflow complet :

```python
# tests/e2e/test_full_workflow.py
import pytest
import requests
import time

def test_full_pipeline():
    # 1. Trigger Airflow DAG
    response = requests.post(
        "http://localhost:8080/api/v1/dags/skin_disease_training_pipeline/dagRuns",
        auth=("admin", "admin"),
        json={}
    )
    assert response.status_code == 200
    
    # 2. Wait for completion (simplifié)
    time.sleep(60)
    
    # 3. Check MLflow for new run
    response = requests.get("http://localhost:5001/api/2.0/mlflow/experiments/get-by-name?experiment_name=Skin%20Disease%20Classification")
    assert response.status_code == 200
    
    # 4. Test API with new model
    with open("test_image.jpg", "rb") as f:
        response = requests.post(
            "http://localhost:8000/predict",
            files={"file": f}
        )
    assert response.status_code == 200
```

#### Livrables
- [ ] Suite de tests unitaires
- [ ] Tests d'intégration
- [ ] Tests end-to-end
- [ ] GitHub Actions CI configuré
- [ ] GitHub Actions CD configuré
- [ ] Badge coverage dans README

---

### Semaine 4 : Kubernetes & Monitoring (Personne #5)

#### Objectif
Déployer le système sur Kubernetes et mettre en place le monitoring.

#### Tâches Détaillées

**1. Manifests Kubernetes (3 jours)**

**Structure** :
```
kubernetes/
├── base/
│   ├── namespace.yaml
│   ├── postgres/
│   │   ├── statefulset.yaml
│   │   ├── service.yaml
│   │   └── pvc.yaml
│   ├── minio/
│   │   ├── statefulset.yaml
│   │   ├── service.yaml
│   │   └── pvc.yaml
│   ├── mlflow/
│   │   ├── deployment.yaml
│   │   └── service.yaml
│   ├── airflow/
│   │   ├── deployment-webserver.yaml
│   │   ├── deployment-scheduler.yaml
│   │   ├── deployment-worker.yaml
│   │   └── service.yaml
│   ├── api/
│   │   ├── deployment.yaml
│   │   ├── service.yaml
│   │   └── hpa.yaml
│   └── webapp/
│       ├── deployment.yaml
│       └── service.yaml
└── overlays/
    ├── dev/
    ├── staging/
    └── prod/
```

**Exemple** : `kubernetes/base/api/deployment.yaml`
```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: skin-api
  namespace: mlops
spec:
  replicas: 3
  selector:
    matchLabels:
      app: skin-api
  template:
    metadata:
      labels:
        app: skin-api
    spec:
      containers:
      - name: api
        image: your-registry/skin-api:latest
        ports:
        - containerPort: 8000
        env:
        - name: MLFLOW_TRACKING_URI
          value: "http://mlflow:5000"
        resources:
          requests:
            memory: "512Mi"
            cpu: "500m"
          limits:
            memory: "2Gi"
            cpu: "2"
        livenessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 30
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 5
          periodSeconds: 5
```

**HPA** : `kubernetes/base/api/hpa.yaml`
```yaml
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: skin-api-hpa
  namespace: mlops
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: skin-api
  minReplicas: 2
  maxReplicas: 10
  metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: 70
```

**Ingress** : `kubernetes/base/ingress.yaml`
```yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: mlops-ingress
  namespace: mlops
  annotations:
    nginx.ingress.kubernetes.io/rewrite-target: /
spec:
  rules:
  - host: api.mlops.local
    http:
      paths:
      - path: /
        pathType: Prefix
        backend:
          service:
            name: skin-api
            port:
              number: 8000
  - host: app.mlops.local
    http:
      paths:
      - path: /
        pathType: Prefix
        backend:
          service:
            name: skin-webapp
            port:
              number: 7860
  - host: mlflow.mlops.local
    http:
      paths:
      - path: /
        pathType: Prefix
        backend:
          service:
            name: mlflow
            port:
              number: 5000
```

**Déploiement** :
```bash
# Créer le namespace
kubectl create namespace mlops

# Appliquer les manifests
kubectl apply -f kubernetes/base/

# Vérifier
kubectl get all -n mlops

# Port-forward pour tester
kubectl port-forward -n mlops svc/skin-api 8000:8000
```

**2. Helm Charts (Optionnel, 2 jours)**

Alternative aux manifests bruts :

```bash
# Créer un chart
helm create mlops-skin-disease

# Structure
mlops-skin-disease/
├── Chart.yaml
├── values.yaml
├── templates/
│   ├── postgres/
│   ├── minio/
│   ├── mlflow/
│   ├── airflow/
│   ├── api/
│   └── webapp/
```

**3. Monitoring avec Prometheus & Grafana (2-3 jours)**

**Installation Prometheus** :
```bash
# Via Helm
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm install prometheus prometheus-community/kube-prometheus-stack -n monitoring --create-namespace
```

**Exposer des métriques dans l'API** :

`src/api/main.py` :
```python
from prometheus_client import Counter, Histogram, generate_latest
from fastapi import Response

# Métriques
prediction_counter = Counter('predictions_total', 'Total predictions')
prediction_duration = Histogram('prediction_duration_seconds', 'Prediction duration')

@app.get("/metrics")
async def metrics():
    return Response(content=generate_latest(), media_type="text/plain")

@app.post("/predict")
async def predict(file: UploadFile = File(...)):
    with prediction_duration.time():
        # ... prediction logic
        prediction_counter.inc()
        return result
```

**Dashboard Grafana** :
- Créer des dashboards pour :
  - Métriques système (CPU, RAM, I/O)
  - Métriques applicatives (latence API, throughput)
  - Métriques ML (accuracy au fil du temps, drift)
  - Métriques Airflow (DAG runs, task durations)

**ServiceMonitor pour Prometheus** :
```yaml
apiVersion: monitoring.coreos.com/v1
kind: ServiceMonitor
metadata:
  name: skin-api-monitor
  namespace: mlops
spec:
  selector:
    matchLabels:
      app: skin-api
  endpoints:
  - port: metrics
    interval: 30s
```

#### Livrables
- [ ] Manifests Kubernetes complets
- [ ] Scripts de déploiement
- [ ] Documentation Kubernetes
- [ ] Prometheus installé
- [ ] Grafana dashboards
- [ ] Alerting configuré

---

## 🎓 Bonus : Features Avancées (Optionnel)

### 1. Feature Store

**Outil** : Feast

```python
# feature_repo/features.py
from feast import Entity, FeatureView, Field
from feast.types import Int64, Float32

patient_entity = Entity(
    name="patient_id",
    join_keys=["patient_id"]
)

image_features = FeatureView(
    name="image_features",
    entities=[patient_entity],
    schema=[
        Field(name="brightness", dtype=Float32),
        Field(name="contrast", dtype=Float32),
        Field(name="size", dtype=Int64),
    ],
    online=True,
)
```

### 2. Continuous Training

**DAG** : `dags/continuous_training.py`

```python
from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.sensors.external_task import ExternalTaskSensor
from datetime import timedelta

# Trigger hebdomadaire
dag = DAG(
    'continuous_training',
    schedule_interval='@weekly',  # Tous les lundis
    default_args={...}
)

# Trigger sur performance
def check_model_performance():
    # Récupérer les métriques du modèle actuel
    # Si accuracy < threshold, trigger retraining
    pass
```

### 3. Model A/B Testing

```python
# src/api/ab_testing.py
import random

def select_model_version(user_id):
    # Split 50/50
    if hash(user_id) % 2 == 0:
        return "model_v1"
    else:
        return "model_v2"

@app.post("/predict")
async def predict(file: UploadFile, user_id: str):
    model_version = select_model_version(user_id)
    model = load_model(model_version)
    # ... predict with selected model
    # Log which version was used for analytics
```

### 4. Data Drift Detection

```python
# src/monitoring/drift_detection.py
from evidently import ColumnMapping
from evidently.report import Report
from evidently.metric_preset import DataDriftPreset

def detect_drift(reference_data, current_data):
    report = Report(metrics=[DataDriftPreset()])
    report.run(
        reference_data=reference_data,
        current_data=current_data,
        column_mapping=ColumnMapping()
    )
    return report.as_dict()
```

## 📊 Checklist Finale

Avant de considérer le projet terminé :

### Infrastructure
- [ ] Tous les services Docker fonctionnent
- [ ] Airflow accessible et stable
- [ ] MLflow enregistre bien les runs
- [ ] MinIO stocke les modèles
- [ ] Backups configurés

### Pipeline ML
- [ ] Pipeline de training fonctionnel de bout en bout
- [ ] Tracking MLflow complet
- [ ] Modèles sauvegardés dans MinIO
- [ ] Validation automatique des modèles

### API & WebApp
- [ ] API FastAPI déployée
- [ ] WebApp accessible
- [ ] Prédictions fonctionnelles
- [ ] Documentation API (Swagger)

### Tests & CI/CD
- [ ] Tests unitaires (>80% coverage)
- [ ] Tests d'intégration
- [ ] GitHub Actions CI
- [ ] GitHub Actions CD
- [ ] Automated deployment

### Kubernetes
- [ ] Cluster Kubernetes configuré
- [ ] Tous les services déployés sur K8s
- [ ] Ingress configuré
- [ ] Auto-scaling fonctionnel

### Monitoring
- [ ] Prometheus collecte les métriques
- [ ] Grafana dashboards créés
- [ ] Alertes configurées
- [ ] Logs centralisés

### Documentation
- [ ] README à jour
- [ ] Architecture documentée
- [ ] Guides d'utilisation
- [ ] Procédures de déploiement
- [ ] Runbooks pour incidents

### Sécurité
- [ ] Secrets management
- [ ] Network policies
- [ ] Authentication/Authorization
- [ ] TLS/SSL
- [ ] Audit logging

## 🎤 Préparation de la Présentation

### Structure de la Démo (10 min)

**Minute 1-2 : Introduction**
- Contexte du projet
- Problème à résoudre
- Stack technologique choisie

**Minute 3-5 : Architecture**
- Schéma de l'architecture complète
- Flux de données
- Choix techniques justifiés

**Minute 6-8 : Démo Live**
1. Montrer Airflow UI
   - Trigger le DAG
   - Voir l'exécution
2. Montrer MLflow UI
   - Runs enregistrés
   - Métriques trackées
   - Modèles versionnés
3. Montrer l'API
   - Swagger UI
   - Faire une prédiction
4. Montrer la WebApp
   - Upload d'image
   - Résultat de prédiction
5. (Si K8s) Montrer le cluster
   - Pods en cours
   - Scaling automatique
6. (Si Monitoring) Montrer Grafana
   - Dashboards
   - Métriques en temps réel

**Minute 9-10 : Résultats & Conclusion**
- Métriques du modèle
- Objectifs MLOps atteints
- Améliorations futures

### Questions Fréquentes du Jury

Préparer des réponses pour :

**Techniques** :
- Pourquoi ces choix technologiques ?
- Comment gérez-vous le versioning des données ?
- Quelle est votre stratégie de déploiement ?
- Comment gérez-vous les échecs ?

**MLOps** :
- Comment trackez-vous les expériences ?
- Comment assurez-vous la reproductibilité ?
- Comment détectez-vous le data drift ?
- Quelle est votre stratégie de retraining ?

**Pratiques** :
- Comment collaborez-vous en équipe ?
- Comment gérez-vous les branches Git ?
- Quelle est votre stratégie de test ?
- Comment documentez-vous le code ?

## 📧 Checklist avant Soumission

### Email à envoyer à prillard.martin@gmail.com

**Objet** : Projet MLOps - [Nom du groupe]

**Contenu** :
```
Bonjour,

Voici notre projet MLOps de classification de maladies de peau.

Membres du groupe :
1. [Nom 1] - [Rôle]
2. [Nom 2] - [Rôle]
3. [Nom 3] - [Rôle]
4. [Nom 4] - [Rôle]
5. [Nom 5] - [Rôle]

Repository GitHub : https://github.com/...

Images Docker Hub :
- API : https://hub.docker.com/.../skin-api
- WebApp : https://hub.docker.com/.../skin-webapp

[Optionnel] URLs de production :
- API : https://api.mlops-projet.com
- WebApp : https://app.mlops-projet.com
- MLflow : https://mlflow.mlops-projet.com
- Credentials : [user/pass si nécessaire]

Cordialement,
[Nom du groupe]
```

### Vérifications Finales

- [ ] GitHub repository public
- [ ] README.md complet et à jour
- [ ] Toutes les images Docker pushées sur Docker Hub
- [ ] docker-compose.yml fonctionnel
- [ ] Scripts de setup testés
- [ ] Documentation technique complète
- [ ] Tests passants
- [ ] CI/CD fonctionnel
- [ ] (Optionnel) Déploiement accessible

## 🎯 Critères d'Évaluation

Rappel des critères du projet :

1. **Code Quality** (20%)
   - Modularité
   - Documentation
   - Best practices

2. **Pipeline Automation** (25%)
   - Airflow DAGs fonctionnels
   - CI/CD avec GitHub Actions

3. **Model Tracking & Management** (20%)
   - MLflow intégration complète
   - Versioning des modèles

4. **API & WebApp** (15%)
   - Fonctionnalité
   - Utilisabilité
   - Documentation (Swagger)

5. **Architecture & Déploiement** (15%)
   - Cohérence de l'architecture
   - Déploiement Kubernetes

6. **Collaboration & Git** (5%)
   - Utilisation de Git
   - Collaboration d'équipe

---

**Bon courage pour la suite du projet ! 🚀**

N'hésitez pas à vous référer aux autres documents (README.md, INTEGRATION_GUIDE.md, ARCHITECTURE.md) pour plus de détails.