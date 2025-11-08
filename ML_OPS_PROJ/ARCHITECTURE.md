# 🏗️ Architecture du Projet MLOps

Documentation détaillée de l'architecture du système de classification de maladies de peau.

## 📐 Vue d'Ensemble

```
┌─────────────────────────────────────────────────────────────────┐
│                        DÉVELOPPEMENT                            │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │               Docker Compose (Local)                     │  │
│  │                                                          │  │
│  │  ┌──────────┐  ┌──────────┐  ┌──────────┐              │  │
│  │  │PostgreSQL│  │  MinIO   │  │  MLflow  │              │  │
│  │  │          │  │   (S3)   │  │          │              │  │
│  │  └────┬─────┘  └────┬─────┘  └────┬─────┘              │  │
│  │       │             │             │                     │  │
│  │       └─────────────┴─────────────┘                     │  │
│  │                     │                                    │  │
│  │            ┌────────▼────────┐                          │  │
│  │            │    Airflow      │                          │  │
│  │            │  ┌───────────┐  │                          │  │
│  │            │  │ Webserver │  │                          │  │
│  │            │  │ Scheduler │  │                          │  │
│  │            │  │  Worker   │  │                          │  │
│  │            │  └───────────┘  │                          │  │
│  │            └─────────────────┘                          │  │
│  └──────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│                         PRODUCTION                              │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │              Kubernetes Cluster (K8s)                    │  │
│  │                                                          │  │
│  │  ┌────────────┐  ┌────────────┐  ┌────────────┐        │  │
│  │  │PostgreSQL  │  │   MinIO    │  │   MLflow   │        │  │
│  │  │  StatefulSet│  │StatefulSet│  │ Deployment │        │  │
│  │  └──────┬─────┘  └─────┬──────┘  └──────┬─────┘        │  │
│  │         │              │                │              │  │
│  │  ┌──────▼──────────────▼────────────────▼──────┐       │  │
│  │  │          Airflow on K8s                     │       │  │
│  │  │  (KubernetesExecutor ou CeleryExecutor)     │       │  │
│  │  └──────┬──────────────────────────────────────┘       │  │
│  │         │                                               │  │
│  │  ┌──────▼──────────────────────────────────────┐       │  │
│  │  │            API Serving                      │       │  │
│  │  │  ┌──────────┐  ┌──────────┐  ┌──────────┐  │       │  │
│  │  │  │ FastAPI  │  │ Gradio   │  │Prometheus│  │       │  │
│  │  │  │   Pod    │  │   Pod    │  │  Grafana │  │       │  │
│  │  │  └──────────┘  └──────────┘  └──────────┘  │       │  │
│  │  └─────────────────────────────────────────────┘       │  │
│  │                                                         │  │
│  │  ┌─────────────────────────────────────────────┐       │  │
│  │  │         Ingress / Load Balancer             │       │  │
│  │  └─────────────────────────────────────────────┘       │  │
│  └──────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
```

## 🔧 Composants Principaux

### 1. Data Layer

#### PostgreSQL
- **Rôle** : Base de données relationnelle
- **Usage** :
  - Métadonnées Airflow (DAGs, tasks, runs)
  - Backend store MLflow (experiments, runs, params, metrics)
- **Configuration** :
  - Port : 5432
  - Database : `airflow`, `mlflow`
  - Credentials : Configurables via `.env`
- **Persistence** : Volume Docker `postgres_data`

#### MinIO (S3-compatible)
- **Rôle** : Object storage (alternative S3)
- **Usage** :
  - Artifacts MLflow (modèles, plots, fichiers)
  - Stockage des modèles déployables
  - Datasets prétraités (optionnel)
- **Configuration** :
  - API Port : 9000
  - Console Port : 9001
  - Credentials : `minioadmin` / `minioadmin123`
- **Buckets** :
  - `mlflow/` : Artefacts MLflow
  - `models/` : Modèles pour deployment
  - `data/` : Datasets (optionnel)

### 2. Orchestration Layer

#### Apache Airflow
- **Rôle** : Orchestration des workflows ML
- **Architecture** :
  - **Webserver** : Interface utilisateur (port 8080)
  - **Scheduler** : Planification et déclenchement des DAGs
  - **Worker** : Exécution des tâches (CeleryExecutor)
- **Executor** : CeleryExecutor (avec Redis comme broker)
- **DAGs Principaux** :
  - `skin_disease_training_pipeline` : Pipeline d'entraînement complet

#### Redis
- **Rôle** : Message broker pour Celery
- **Usage** : Communication entre scheduler et workers
- **Configuration** :
  - Port : 6379
  - Mode : Standalone

### 3. ML Tracking & Registry

#### MLflow
- **Rôle** : Tracking des expériences et registry de modèles
- **Composants** :
  - **Tracking Server** : API pour logger métriques et artefacts
  - **Backend Store** : PostgreSQL (métadonnées)
  - **Artifact Store** : MinIO (fichiers)
  - **Model Registry** : Gestion des versions de modèles
- **Configuration** :
  - Port : 5001 (mappé depuis 5000 interne)
  - Backend : `postgresql://...`
  - Artifacts : `s3://mlflow/`

### 4. Training Pipeline

#### Workflow Standard

```
┌────────────────────────────────────────────────────────┐
│           skin_disease_training_pipeline               │
└────────────────────────────────────────────────────────┘
         │
         ▼
┌────────────────────────────────────────────────────────┐
│  1. download_dataset                                   │
│     • Kaggle API                                       │
│     • Download ismailpromus/skin-diseases-image-dataset│
│     • Extract to data/raw/IMG_CLASSES/                 │
│     • Output: XCom['raw_data_path']                    │
└────────────────┬───────────────────────────────────────┘
                 │
                 ▼
┌────────────────────────────────────────────────────────┐
│  2. preprocess_data                                    │
│     • SkinDiseasePreprocessor                          │
│     • Map folders → 5 classes                          │
│     • Sample per_class images                          │
│     • 80/20 train/val split                            │
│     • Output: XCom['train_dir', 'val_dir', 'stats']    │
└────────────────┬───────────────────────────────────────┘
                 │
                 ▼
┌────────────────────────────────────────────────────────┐
│  3. train_model                                        │
│     • SkinDiseaseTrainer                               │
│     • EfficientNetB0 (ImageNet pretrained)             │
│     • Phase 1: Head training (SGD, 8 epochs)           │
│     • Phase 2: Fine-tuning (Adam, 10 epochs)           │
│     • MLflow tracking (auto)                           │
│     • Output: XCom['mlflow_run_id', 'model_path', ...]│
└────────────────┬───────────────────────────────────────┘
                 │
                 ▼
┌────────────────────────────────────────────────────────┐
│  4. upload_model_to_s3                                 │
│     • Boto3 S3 client                                  │
│     • Upload to MinIO                                  │
│     • Bucket: models/                                  │
│     • Key: skin_disease_classifier/{run_id}/...        │
│     • Output: XCom['model_s3_uri']                     │
└────────────────┬───────────────────────────────────────┘
                 │
                 ▼
┌────────────────────────────────────────────────────────┐
│  5. validate_model                                     │
│     • Check accuracy ≥ 70%                             │
│     • Check macro F1 ≥ 65%                             │
│     • Status: PASSED / FAILED                          │
│     • Output: XCom['validation_status']                │
└────────────────────────────────────────────────────────┘
```

#### Modules Python

##### SkinDiseasePreprocessor
**Fichier** : `src/data_processing/skin_disease_preprocessor.py`

**Responsabilités** :
- Mapping intelligent des classes sources vers 5 classes cibles
- Échantillonnage équilibré
- Train/Val split

**Classe Mapping** :
```python
{
    "melanoma": ["melanoma"],
    "bcc": ["basal", "carcinoma"],
    "benign": ["melanocytic", "nevi", "keratosis"],
    "inflammatory": ["eczema", "dermatitis", "psoriasis"],
    "infectious": ["tinea", "candidiasis", "fungal"]
}
```

##### SkinDiseaseTrainer
**Fichier** : `src/training/skin_disease_trainer.py`

**Architecture du Modèle** :
```python
Sequential([
    EfficientNetB0(pretrained='imagenet', trainable=False),  # Phase 1
    GlobalAveragePooling2D(),
    Dropout(0.30),
    Dense(256, activation='relu'),
    Dropout(0.30),
    Dense(5, activation='softmax')
])
```

**Training Strategy** :
- **Phase 1** (8 epochs) :
  - Backbone gelé
  - SGD(lr=0.01, momentum=0.9, nesterov=True)
  - Label smoothing = 0.0
  
- **Phase 2** (10 epochs) :
  - Unfreeze last 120 layers
  - Adam(lr=2e-5)
  - Label smoothing = 0.05

**Data Augmentation** (Train only) :
```python
ImageDataGenerator(
    preprocessing_function=preprocess_input,  # EfficientNet specific
    rotation_range=20,
    width_shift_range=0.10,
    height_shift_range=0.10,
    zoom_range=0.20,
    horizontal_flip=True
)
```

## 🔄 Data Flow

### Training Data Flow

```
[Kaggle Dataset]
    ↓ HTTP Download (Kaggle API)
[data/raw/IMG_CLASSES/]
    ├─ 1. Melanoma 15.75k/
    ├─ 2. Basal Cell Carcinoma (BCC) 12.9k/
    ├─ 3. Melanocytic Nevi (NV) 35.2k/
    ├─ ...
    ↓ Preprocessing & Mapping
[data/processed/full/]
    ├─ melanoma/ (1000 images)
    ├─ bcc/ (1000 images)
    ├─ benign/ (1000 images)
    ├─ inflammatory/ (1000 images)
    └─ infectious/ (1000 images)
    ↓ Train/Val Split (80/20)
[data/processed/split/]
    ├─ train/
    │   ├─ melanoma/ (800)
    │   ├─ bcc/ (800)
    │   ├─ benign/ (800)
    │   ├─ inflammatory/ (800)
    │   └─ infectious/ (800)
    └─ val/
        ├─ melanoma/ (200)
        ├─ bcc/ (200)
        ├─ benign/ (200)
        ├─ inflammatory/ (200)
        └─ infectious/ (200)
    ↓ Training with ImageDataGenerator
[Model Training]
    ├─ Phase 1 (8 epochs)
    └─ Phase 2 (10 epochs)
    ↓ Evaluation on Validation Set
[runs/{timestamp}/]
    ├─ model/
    │   ├─ best_model_phase1.keras
    │   ├─ best_model.keras
    │   └─ final_model.keras
    ├─ metrics/
    │   ├─ train_phase1.csv
    │   ├─ train_phase2.csv
    │   └─ evaluation.json
    └─ data/
        └─ class_index.json
    ↓ Upload to MinIO
[s3://models/skin_disease_classifier/{run_id}/]
    └─ final_model.keras
```

### MLflow Tracking Flow

```
[Training Script]
    ↓ mlflow.start_run()
[MLflow Tracking Server]
    ↓ Log Params
[PostgreSQL - mlflow DB]
    • run_id
    • experiment_id
    • params: {img_size, batch_size, ...}
    ↓ Log Metrics (each epoch)
[PostgreSQL - mlflow DB]
    • metrics: {loss, accuracy, val_loss, val_accuracy}
    ↓ Log Model & Artifacts
[MinIO - s3://mlflow/]
    └─ {experiment_id}/
        └─ {run_id}/
            ├─ artifacts/
            │   ├─ model/
            │   │   ├─ data/
            │   │   ├─ keras_metadata.pb
            │   │   └─ saved_model.pb
            │   ├─ metrics/
            │   │   ├─ train_log.csv
            │   │   └─ evaluation.json
            │   └─ data/
            │       └─ class_index.json
            └─ meta.yaml
```

## 🌐 Network Architecture

### Docker Compose Network

```
┌──────────────────────────────────────────────────────┐
│           Bridge Network: default                    │
│                                                      │
│  ┌────────────┐      ┌────────────┐                │
│  │ PostgreSQL │◄─────┤  Airflow   │                │
│  │  :5432     │      │  Services  │                │
│  └────────────┘      └──────┬─────┘                │
│                             │                        │
│  ┌────────────┐             │                        │
│  │   MinIO    │◄────────────┤                        │
│  │  :9000     │             │                        │
│  │  :9001     │             │                        │
│  └────────────┘             │                        │
│                             │                        │
│  ┌────────────┐             │                        │
│  │  MLflow    │◄────────────┘                        │
│  │  :5000     │                                      │
│  └────────────┘                                      │
│                                                      │
│  ┌────────────┐                                      │
│  │   Redis    │◄──────(Celery Broker)                │
│  │  :6379     │                                      │
│  └────────────┘                                      │
└──────────────────────────────────────────────────────┘
         │
         │ Port Mappings to Host
         ▼
┌──────────────────────────────────────────────────────┐
│               Host Machine                           │
│                                                      │
│  localhost:8080  → Airflow Webserver                │
│  localhost:5001  → MLflow UI                        │
│  localhost:9001  → MinIO Console                    │
│  localhost:5432  → PostgreSQL (optional)            │
│  localhost:9000  → MinIO API (internal)             │
└──────────────────────────────────────────────────────┘
```

### Service Communication

| From | To | Protocol | Purpose |
|------|----|---------| ---------|
| Airflow | PostgreSQL | TCP:5432 | Metadata storage |
| Airflow | Redis | TCP:6379 | Task queue |
| Airflow | MLflow | HTTP:5000 | Tracking API |
| Airflow | MinIO | HTTP:9000 | S3 uploads |
| MLflow | PostgreSQL | TCP:5432 | Backend store |
| MLflow | MinIO | HTTP:9000 | Artifact storage |
| Browser | Airflow | HTTP:8080 | Web UI |
| Browser | MLflow | HTTP:5001 | Web UI |
| Browser | MinIO | HTTP:9001 | Console |

## 🔐 Security Considerations

### Current State (Development)

⚠️ **Note** : Configuration actuelle pour développement local uniquement !

- **Passwords** : Default/weak (minioadmin, admin)
- **Network** : Bridge network exposé
- **No TLS** : Communications en clair
- **No Auth** : MLflow sans authentification

### Production Recommendations

✅ À implémenter pour la production :

1. **Secrets Management**
   - Utiliser Kubernetes Secrets
   - Ou HashiCorp Vault
   - Rotation automatique des credentials

2. **Network Security**
   - Network Policies Kubernetes
   - Isoler les namespaces
   - Firewall rules

3. **Authentication & Authorization**
   - OAuth2 pour Airflow
   - Basic Auth pour MLflow
   - IAM policies pour MinIO

4. **Encryption**
   - TLS/SSL pour toutes les communications
   - Encryption at rest (MinIO)
   - Encryption in transit

5. **Audit Logging**
   - Log tous les accès
   - Centralized logging (ELK)
   - Alerting sur événements suspicieux

## 📦 Deployment Strategies

### Development (Current)

```bash
docker-compose up -d
```

**Caractéristiques** :
- Single machine
- Persistent volumes
- Hot reload possible
- Debug facile

### Staging/Production (Kubernetes)

**Namespace Structure** :
```
├─ mlops-dev/
│   ├─ airflow-*
│   ├─ mlflow
│   ├─ minio
│   └─ postgres
│
├─ mlops-staging/
│   └─ ... (same)
│
└─ mlops-prod/
    └─ ... (same)
```

**Deployment Tools** :
- Helm Charts (recommandé)
- Kustomize
- Terraform (infrastructure)

**Scaling Strategy** :
- HPA (Horizontal Pod Autoscaler) sur workers Airflow
- StatefulSet pour bases de données
- PersistentVolumeClaims pour storage

## 🔮 Future Enhancements

### Short Term
- [ ] FastAPI serving endpoint
- [ ] Gradio/Streamlit WebApp
- [ ] CI/CD avec GitHub Actions
- [ ] Tests unitaires et d'intégration

### Medium Term
- [ ] Kubernetes deployment
- [ ] Monitoring (Prometheus + Grafana)
- [ ] Logging centralisé (ELK)
- [ ] Feature Store
- [ ] Model A/B testing

### Long Term
- [ ] Multi-region deployment
- [ ] Auto-scaling avancé
- [ ] Continuous Training
- [ ] Model drift detection
- [ ] Federated Learning

## 📚 References

- [Apache Airflow Docs](https://airflow.apache.org/docs/)
- [MLflow Docs](https://mlflow.org/docs/latest/)
- [MinIO Docs](https://min.io/docs/)
- [TensorFlow/Keras Docs](https://www.tensorflow.org/)
- [Kubernetes Best Practices](https://kubernetes.io/docs/concepts/)

---

**Version** : 1.0  
**Dernière mise à jour** : 2025-01-08  
**Maintainer** : MLOps Team