# MLOps Skin Disease Classification Project

![Project Status](https://img.shields.io/badge/status-in%20development-yellow)
![Python](https://img.shields.io/badge/python-3.9+-blue)
![TensorFlow](https://img.shields.io/badge/TensorFlow-2.15-orange)
![License](https://img.shields.io/badge/license-MIT-green)

Classification automatique de maladies de peau à partir d'images, avec pipeline MLOps complet intégrant Airflow, MLflow, MinIO et Kubernetes.

## 📋 Table des matières

- [Aperçu du Projet](#aperçu-du-projet)
- [Architecture](#architecture)
- [Prérequis](#prérequis)
- [Installation](#installation)
- [Utilisation](#utilisation)
- [Structure du Projet](#structure-du-projet)
- [Pipeline de Training](#pipeline-de-training)
- [Déploiement](#déploiement)
- [Monitoring](#monitoring)
- [Contribution](#contribution)

## 🎯 Aperçu du Projet

Ce projet implémente une solution MLOps complète pour la classification de 5 types de maladies de peau :

1. **Melanoma** - Mélanome (cancer de la peau)
2. **BCC (Basal Cell Carcinoma)** - Carcinome basocellulaire
3. **Benign Keratosis** - Kératose bénigne
4. **Inflammatory** - Maladies inflammatoires (eczéma, psoriasis)
5. **Infectious** - Infections cutanées (champignons, virus)

### 🎓 Modèle

- **Architecture** : EfficientNetB0 (pré-entraîné sur ImageNet)
- **Stratégie** : Transfer learning avec fine-tuning en 2 phases
- **Performance attendue** : ~73-75% accuracy, ~70% macro F1-score

### 🛠️ Stack Technologique

- **ML Framework** : TensorFlow/Keras
- **Orchestration** : Apache Airflow
- **Experiment Tracking** : MLflow
- **Model Storage** : MinIO (S3-compatible)
- **Containerization** : Docker, Docker Compose
- **Deployment** : Kubernetes (à venir)
- **CI/CD** : GitHub Actions (à venir)

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     Kaggle Dataset                          │
│              (Skin Diseases Image Dataset)                  │
└────────────────────────┬────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────┐
│                    Apache Airflow                           │
│  ┌───────────────────────────────────────────────────────┐  │
│  │  DAG: skin_disease_training_pipeline                 │  │
│  │                                                       │  │
│  │  1. download_dataset     ──────────────┐            │  │
│  │  2. preprocess_data      ──────────────┤            │  │
│  │  3. train_model          ──────────────┤            │  │
│  │  4. upload_model_to_s3   ──────────────┤            │  │
│  │  5. validate_model       ──────────────┘            │  │
│  └───────────────────────────────────────────────────────┘  │
└─────────────────────────┬───────────────────────────────────┘
                          │
                          ▼
            ┌─────────────────────────┐
            │       MLflow            │
            │  - Experiment Tracking  │
            │  - Model Registry       │
            │  - Metrics Logging      │
            └────────┬────────────────┘
                     │
                     ▼
            ┌─────────────────────────┐
            │    MinIO (S3)           │
            │  - Model Artifacts      │
            │  - Training Data        │
            │  - Metrics/Logs         │
            └─────────────────────────┘
```

## 📦 Prérequis

### Logiciels Requis

- **Docker** (≥ 20.10)
- **Docker Compose** (≥ 2.0)
- **Python** (≥ 3.9) - pour développement local
- **Git**

### Comptes Requis

- **Kaggle Account** : pour télécharger le dataset
  - Créer un compte sur [kaggle.com](https://www.kaggle.com)
  - Obtenir une API key depuis [kaggle.com/account](https://www.kaggle.com/account)

### Configuration Minimale

- **RAM** : 8 GB minimum (16 GB recommandé)
- **Stockage** : 20 GB disponible
- **CPU** : 4 cores minimum
- **GPU** : Optionnel (accélère le training)

## 🚀 Installation

### 1. Cloner le Repository

```bash
git clone https://github.com/votre-username/mlops-skin-disease.git
cd mlops-skin-disease
```

### 2. Configurer Kaggle API

```bash
# Créer le répertoire Kaggle
mkdir -p ~/.kaggle

# Télécharger kaggle.json depuis https://www.kaggle.com/account
# Placer le fichier dans ~/.kaggle/
mv ~/Downloads/kaggle.json ~/.kaggle/

# Définir les permissions
chmod 600 ~/.kaggle/kaggle.json
```

### 3. Configuration de l'Environnement

```bash
# Copier le fichier d'exemple
cp .env.example .env

# Éditer .env avec vos credentials Kaggle
nano .env
```

### 4. Lancer le Script de Setup

```bash
# Rendre le script exécutable
chmod +x scripts/setup.sh

# Exécuter le setup
./scripts/setup.sh
```

Ce script va :
- Créer tous les répertoires nécessaires
- Initialiser la base de données Airflow
- Créer les buckets MinIO
- Démarrer tous les services Docker

### 5. Vérifier les Services

```bash
# Vérifier que tous les conteneurs tournent
docker-compose ps

# Devrait afficher :
# - postgres (healthy)
# - minio (healthy)
# - mlflow (running)
# - redis (healthy)
# - airflow-webserver (running)
# - airflow-scheduler (running)
```

## 💻 Utilisation

### Accès aux Interfaces Web

#### Airflow Web UI
- **URL** : http://localhost:8080
- **Username** : `admin`
- **Password** : `admin`

#### MLflow UI
- **URL** : http://localhost:5001

#### MinIO Console
- **URL** : http://localhost:9001
- **Username** : `minioadmin`
- **Password** : `minioadmin123`

### Lancer le Pipeline de Training

1. **Via l'interface Airflow** :
   - Ouvrir http://localhost:8080
   - Se connecter avec admin/admin
   - Trouver le DAG `skin_disease_training_pipeline`
   - Cliquer sur le bouton "Play" (trigger)

2. **Via CLI** :
   ```bash
   docker-compose exec airflow-webserver airflow dags trigger skin_disease_training_pipeline
   ```

### Suivre l'Exécution

#### Dans Airflow
- Graph View : Visualiser le graphe des tâches
- Tree View : Voir l'historique des runs
- Logs : Consulter les logs de chaque tâche

#### Dans MLflow
- Experiments : Voir tous les runs d'entraînement
- Models : Voir les modèles enregistrés
- Metrics : Comparer les performances

## 📁 Structure du Projet

```
mlops-skin-disease/
│
├── dags/                                    # DAGs Airflow
│   └── skin_disease_training_pipeline.py   # Pipeline principal
│
├── src/                                     # Code source
│   ├── api/                                 # API de serving (à venir)
│   ├── data_processing/
│   │   ├── download_data.py                # Script Kaggle download
│   │   └── skin_disease_preprocessor.py    # Prétraitement des données
│   └── training/
│       ├── train_model.py                  # Script standalone
│       └── skin_disease_trainer.py         # Classe Trainer complète
│
├── kubernetes/                              # Manifests K8s (à venir)
│   ├── deployments/
│   ├── services/
│   └── ingress/
│
├── scripts/                                 # Scripts utilitaires
│   └── setup.sh                            # Script d'installation
│
├── .github/
│   └── workflows/                          # GitHub Actions (à venir)
│
├── postgres_init/                          # Init scripts PostgreSQL
│   └── init.sql
│
├── docker-compose.yml                      # Orchestration locale
├── Dockerfile.mlflow                       # Image MLflow custom
├── requirements.txt                        # Dépendances Python
├── .env.example                            # Template configuration
└── README.md                               # Ce fichier
```

## 🔄 Pipeline de Training

Le pipeline est composé de 5 étapes principales :

### 1. **Download Dataset** (`download_dataset`)
- Télécharge le dataset depuis Kaggle
- Dataset : `ismailpromus/skin-diseases-image-dataset`
- Extraction dans `data/raw/`

### 2. **Preprocess Data** (`preprocess_data`)
- Mapping des classes vers les 5 catégories cibles
- Échantillonnage équilibré (1000 images/classe par défaut)
- Split train/val (80/20)
- Sortie : `data/processed/split/{train,val}/`

### 3. **Train Model** (`train_model`)

**Phase 1 : Head Training**
- Backbone EfficientNetB0 gelé
- Entraînement de la tête de classification
- Optimizer : SGD (lr=0.01, momentum=0.9, nesterov=True)
- Epochs : 8

**Phase 2 : Fine-tuning**
- Unfreeze des 120 dernières couches du backbone
- Optimizer : Adam (lr=2e-5)
- Label smoothing : 0.05
- Epochs : 10

**Callbacks**
- EarlyStopping (patience=8)
- ReduceLROnPlateau (patience=3, factor=0.3)
- ModelCheckpoint (save best)
- CSVLogger (metrics)

### 4. **Upload to S3** (`upload_model_to_s3`)
- Upload du modèle dans MinIO
- Bucket : `models/`
- Path : `skin_disease_classifier/{run_id}/final_model.keras`

### 5. **Validate Model** (`validate_model`)
- Vérification des seuils de performance :
  - Accuracy ≥ 70%
  - Macro F1 ≥ 65%
- Status : PASSED / FAILED

## 🎯 Performances Attendues

### Métriques Cibles

| Métrique | Baseline | Objectif | Best |
|----------|----------|----------|------|
| Accuracy | 65% | 70% | 75% |
| Macro F1 | 60% | 65% | 72% |
| Training Time | - | < 30 min | - |

### Par Classe

| Classe | Precision | Recall | F1-Score |
|--------|-----------|--------|----------|
| Melanoma | 0.75 | 0.72 | 0.73 |
| BCC | 0.78 | 0.74 | 0.76 |
| Benign | 0.71 | 0.75 | 0.73 |
| Inflammatory | 0.68 | 0.70 | 0.69 |
| Infectious | 0.72 | 0.69 | 0.70 |

## 🔧 Configuration Avancée

### Personnaliser les Hyperparamètres

Éditer le fichier `dags/skin_disease_training_pipeline.py` :

```python
trainer = SkinDiseaseTrainer(
    train_dir=train_dir,
    val_dir=val_dir,
    run_dir=str(run_dir),
    img_size=224,           # Taille des images
    batch_size=32,          # Batch size
    epochs_phase1=8,        # Epochs phase 1
    epochs_phase2=10,       # Epochs phase 2
    unfreeze_last=120,      # Couches à débloquer
    seed=42,                # Seed
    mlflow_tracking_uri=mlflow_uri
)
```

### Ajuster le Prétraitement

Éditer `src/data_processing/skin_disease_preprocessor.py` :

```python
preprocessor = SkinDiseasePreprocessor(
    source_dir=raw_data_path,
    output_dir=str(PROCESSED_DATA_DIR),
    per_class=1000,         # Images par classe
    train_ratio=0.8,        # Ratio train/val
    seed=42
)
```

## 🐛 Troubleshooting

### Problème : "Kaggle authentication failed"

**Solution** :
```bash
# Vérifier que kaggle.json existe
ls -la ~/.kaggle/kaggle.json

# Vérifier les permissions
chmod 600 ~/.kaggle/kaggle.json

# Tester l'authentification
docker-compose exec airflow-webserver \
  kaggle datasets list
```

### Problème : "Out of memory during training"

**Solution** :
- Réduire `batch_size` à 16 ou 8
- Réduire `img_size` à 192 ou 160
- Activer le garbage collector

### Problème : "Cannot connect to MLflow"

**Solution** :
```bash
# Vérifier que MLflow tourne
docker-compose logs mlflow

# Redémarrer MLflow
docker-compose restart mlflow

# Vérifier la connectivité
curl http://localhost:5001/health
```

### Problème : "MinIO bucket creation failed"

**Solution** :
```bash
# Se connecter au conteneur MinIO
docker-compose exec minio bash

# Créer les buckets manuellement
mc alias set myminio http://localhost:9000 minioadmin minioadmin123
mc mb myminio/mlflow
mc mb myminio/models
mc mb myminio/data
```

## 📊 Monitoring (À Venir)

- **Prometheus** : Métriques système et application
- **Grafana** : Dashboards de monitoring
- **Elasticsearch + Kibana** : Logs centralisés

## 🚢 Déploiement Kubernetes (À Venir)

- Manifests Kubernetes
- Helm Charts
- Ingress configuration
- Auto-scaling
- Health checks

## 🔄 Continuous Training (À Venir)

DAGs additionnels pour :
- Retraining hebdomadaire
- Trigger sur nouvelles données
- Trigger sur baisse de performance
- A/B testing de modèles

## 📝 TODO List

- [ ] API FastAPI pour le serving
- [ ] WebApp Gradio/Streamlit
- [ ] Tests unitaires
- [ ] Tests d'intégration
- [ ] CI/CD avec GitHub Actions
- [ ] Déploiement Kubernetes
- [ ] Monitoring avec Prometheus/Grafana
- [ ] Feature store
- [ ] Continuous Training DAGs
- [ ] Documentation API (Swagger)
- [ ] Load testing avec Locust

## 🤝 Contribution

Nous acceptons les contributions ! Voir [CONTRIBUTING.md](CONTRIBUTING.md) pour les guidelines.

## 📄 License

Ce projet est sous licence MIT. Voir [LICENSE](LICENSE) pour plus de détails.

## 👥 Équipe

- **Chef de Projet** : [Nom]
- **Data Scientist** : [Nom]
- **MLOps Engineer** : [Nom]
- **DevOps Engineer** : [Nom]
- **Backend Developer** : [Nom]

## 📚 Ressources

### Dataset
- [Skin Diseases Image Dataset sur Kaggle](https://www.kaggle.com/datasets/ismailpromus/skin-diseases-image-dataset)

### Documentation
- [Apache Airflow](https://airflow.apache.org/docs/)
- [MLflow](https://mlflow.org/docs/latest/index.html)
- [TensorFlow](https://www.tensorflow.org/api_docs)
- [MinIO](https://min.io/docs/minio/kubernetes/upstream/)

### Références Académiques
- EfficientNet: [Tan & Le, 2019](https://arxiv.org/abs/1905.11946)
- Transfer Learning: [Yosinski et al., 2014](https://arxiv.org/abs/1411.1792)

## 📧 Contact

Pour toute question, contacter : prillard.martin@gmail.com

---

**Note** : Ce projet est en cours de développement actif. Certaines fonctionnalités sont encore en construction.