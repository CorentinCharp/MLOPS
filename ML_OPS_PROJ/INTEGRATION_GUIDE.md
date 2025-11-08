# Guide d'Intégration : Du Notebook Kaggle au Pipeline MLOps

Ce document explique comment nous avons adapté le notebook Kaggle de votre collègue pour l'intégrer dans votre architecture MLOps.

## 🎯 Objectif

Transformer un notebook Kaggle expérimental en un pipeline de production automatisé et reproductible.

## 📊 Analyse du Notebook Original

### Points Forts
✅ Pipeline de training fonctionnel
✅ Bonne architecture (EfficientNetB0)
✅ Stratégie de training en 2 phases
✅ Prétraitement et augmentation appropriés
✅ Métriques d'évaluation complètes

### Limitations pour la Production
❌ Code monolithique dans un notebook
❌ Pas de modularité / réutilisabilité
❌ Pas de tracking des expériences
❌ Pas de versioning des modèles
❌ Pas de persistence dans un storage centralisé
❌ Dépendance à l'environnement Kaggle

## 🔄 Stratégie de Transformation

### Étape 1 : Extraction et Modularisation

Nous avons extrait le code du notebook en **modules Python réutilisables** :

#### Module 1 : `SkinDiseasePreprocessor`
**Fichier** : `src/data_processing/skin_disease_preprocessor.py`

**Responsabilités** :
- Mapping des classes sources vers les 5 classes cibles
- Échantillonnage équilibré des images
- Split train/validation
- Organisation des données

**Changements par rapport au notebook** :
- ✨ Encapsulation en classe
- ✨ Configuration via paramètres
- ✨ Logging structuré
- ✨ Gestion d'erreurs robuste
- ✨ Retour de statistiques

**Utilisation** :
```python
preprocessor = SkinDiseasePreprocessor(
    source_dir="/path/to/IMG_CLASSES",
    output_dir="data/processed",
    per_class=1000,
    train_ratio=0.8
)
stats = preprocessor.process()
```

#### Module 2 : `SkinDiseaseTrainer`
**Fichier** : `src/training/skin_disease_trainer.py`

**Responsabilités** :
- Construction du modèle EfficientNetB0
- Création des générateurs de données
- Training en 2 phases (head + fine-tuning)
- Évaluation et métriques
- Sauvegarde du modèle
- **Intégration MLflow**

**Améliorations** :
- ✨ Intégration MLflow automatique
- ✨ Tracking de tous les hyperparamètres
- ✨ Logging des métriques par epoch
- ✨ Sauvegarde automatique des artefacts
- ✨ Versioning des modèles
- ✨ Configuration flexible

**Utilisation** :
```python
trainer = SkinDiseaseTrainer(
    train_dir="data/train",
    val_dir="data/val",
    run_dir="runs/current",
    mlflow_tracking_uri="http://localhost:5001"
)
trainer.create_data_generators()
trainer.build_model()
results = trainer.train_with_mlflow()
```

### Étape 2 : Orchestration avec Airflow

**Fichier** : `dags/skin_disease_training_pipeline.py`

Le DAG Airflow connecte tous les composants :

```
download_dataset → preprocess_data → train_model → upload_to_s3 → validate_model
```

**Avantages** :
- ✅ Reproductibilité totale
- ✅ Monitoring de l'exécution
- ✅ Retry automatique en cas d'échec
- ✅ Scheduling (manuel ou automatique)
- ✅ Parallélisation possible
- ✅ Logs centralisés

### Étape 3 : Intégration MLflow

MLflow est intégré directement dans le `SkinDiseaseTrainer` :

**Ce qui est tracké** :
- ✅ Tous les hyperparamètres
- ✅ Métriques d'entraînement (loss, accuracy par epoch)
- ✅ Métriques de validation
- ✅ Métriques finales (accuracy, F1 par classe)
- ✅ Confusion matrix
- ✅ Classification report
- ✅ Le modèle TensorFlow complet
- ✅ Tous les artefacts (CSV, JSON, etc.)

**Utilisation MLflow UI** :
```bash
# Ouvrir http://localhost:5001
# Vous verrez :
# - Experiment "Skin Disease Classification"
# - Tous les runs avec leurs métriques
# - Possibilité de comparer les runs
# - Télécharger les modèles
```

### Étape 4 : Storage avec MinIO

**Architecture S3** :
```
minio:9000
├── mlflow/              # Artefacts MLflow
│   ├── 0/               # Experiment ID
│   │   ├── run1_id/
│   │   │   ├── artifacts/
│   │   │   │   ├── model/
│   │   │   │   ├── metrics/
│   │   │   │   └── data/
│
├── models/              # Modèles déployables
│   └── skin_disease_classifier/
│       └── {run_id}/
│           └── final_model.keras
│
└── data/               # Datasets (optionnel)
    ├── raw/
    └── processed/
```

## 🚀 Workflow Complet

### 1. Préparation Initiale (Une fois)

```bash
# 1. Configurer Kaggle credentials
mkdir -p ~/.kaggle
# Copier kaggle.json dans ~/.kaggle/
chmod 600 ~/.kaggle/kaggle.json

# 2. Setup de l'environnement
cp .env.example .env
# Éditer .env avec vos credentials

# 3. Lancer le setup
chmod +x scripts/setup.sh
./scripts/setup.sh

# 4. Vérifier que tout tourne
docker-compose ps
```

### 2. Lancement du Training

**Option A : Via Airflow UI (Recommandé)**
1. Ouvrir http://localhost:8080 (admin/admin)
2. Activer le DAG `skin_disease_training_pipeline`
3. Cliquer sur "Trigger DAG"
4. Suivre l'exécution en temps réel

**Option B : Via CLI**
```bash
docker-compose exec airflow-webserver \
  airflow dags trigger skin_disease_training_pipeline
```

### 3. Suivi de l'Exécution

**Dans Airflow** (http://localhost:8080) :
- Graph View : État de chaque tâche
- Task Logs : Logs détaillés de chaque étape
- XCom : Données passées entre tâches

**Dans MLflow** (http://localhost:5001) :
- Experiment : Tous les runs
- Metrics : Graphes d'entraînement
- Artifacts : Modèle et fichiers

**Dans MinIO** (http://localhost:9001) :
- Buckets : Vérifier les uploads
- Objects : Télécharger les artefacts

### 4. Analyse des Résultats

```bash
# Voir les logs du training
docker-compose logs -f airflow-scheduler

# Voir les métriques MLflow
# Ouvrir http://localhost:5001
# → Experiments → Skin Disease Classification
# → Sélectionner le dernier run
# → Voir les métriques et le modèle
```

## 🔍 Comparaison : Avant / Après

### Avant (Notebook Kaggle)

```python
# Code dans des cellules de notebook
# Exécution manuelle
# Pas de reproductibilité garantie
# Résultats locaux uniquement

import tensorflow as tf
# ... 200 lignes de code monolithique ...

model.fit(train_gen, ...)  # Pas de tracking
model.save("model.h5")     # Sauvegarde locale
```

**Problèmes** :
- ❌ Impossible de ré-exécuter exactement
- ❌ Pas de comparaison entre runs
- ❌ Pas de versioning automatique
- ❌ Pas de storage centralisé
- ❌ Difficile à déployer en production

### Après (Pipeline MLOps)

```python
# Code modulaire et réutilisable
# Orchestration automatisée
# Reproductibilité garantie
# Storage centralisé

# Dans le DAG Airflow
def train_model(**context):
    trainer = SkinDiseaseTrainer(...)
    trainer.create_data_generators()
    trainer.build_model()
    results = trainer.train_with_mlflow()  # ✅ Auto-tracking
    # ✅ Auto-upload vers MinIO
    # ✅ Auto-versioning
    return results
```

**Avantages** :
- ✅ Reproductibilité totale (seed, versions, config)
- ✅ Comparaison facile entre expériences
- ✅ Versioning automatique
- ✅ Storage centralisé et accessible
- ✅ Prêt pour la production

## 🎓 Comprendre le Flux de Données

```
[Kaggle] 
   ↓ download_dataset
[/opt/airflow/data/raw/IMG_CLASSES/]
   ↓ preprocess_data
[/opt/airflow/data/processed/split/]
   ├─ train/
   │   ├─ melanoma/
   │   ├─ bcc/
   │   ├─ benign/
   │   ├─ inflammatory/
   │   └─ infectious/
   └─ val/
       └─ ...
   ↓ train_model
[Model Training avec MLflow]
   ├─ Phase 1: Head training (8 epochs)
   └─ Phase 2: Fine-tuning (10 epochs)
   ↓
[/opt/airflow/runs/{timestamp}/]
   ├─ model/
   │   ├─ best_model.keras
   │   └─ final_model.keras
   ├─ metrics/
   │   ├─ train_phase1.csv
   │   ├─ train_phase2.csv
   │   └─ evaluation.json
   └─ data/
       └─ class_index.json
   ↓ upload_to_s3
[MinIO: s3://models/skin_disease_classifier/{run_id}/]
   ↓ validate_model
[✅ Model Ready for Deployment]
```

## 🔧 Personnalisation

### Modifier les Hyperparamètres

**Dans le DAG** (`dags/skin_disease_training_pipeline.py`) :

```python
trainer = SkinDiseaseTrainer(
    train_dir=train_dir,
    val_dir=val_dir,
    run_dir=str(run_dir),
    
    # MODIFIEZ ICI ⬇️
    img_size=224,           # 192, 256, 384, 512
    batch_size=32,          # 16, 64, 128
    epochs_phase1=8,        # Nombre d'epochs phase 1
    epochs_phase2=10,       # Nombre d'epochs phase 2
    unfreeze_last=120,      # Couches à débloquer (80, 150, 200)
    seed=42,                # Seed pour reproductibilité
    
    mlflow_tracking_uri=mlflow_uri,
    experiment_name="Skin Disease Classification"
)
```

### Changer le Nombre d'Images par Classe

**Dans le DAG** (fonction `preprocess_data`) :

```python
preprocessor = SkinDiseasePreprocessor(
    source_dir=raw_data_path,
    output_dir=str(PROCESSED_DATA_DIR),
    
    # MODIFIEZ ICI ⬇️
    per_class=1000,         # 500, 1500, 2000
    train_ratio=0.8,        # 0.7, 0.85, 0.9
    seed=42
)
```

### Utiliser un Autre Modèle

**Dans le Trainer** (`src/training/skin_disease_trainer.py`) :

```python
# Remplacer EfficientNetB0 par autre chose
from tensorflow.keras.applications import (
    EfficientNetB0,    # Actuel
    # EfficientNetB1,  # Plus grand
    # ResNet50,        # Alternative
    # MobileNetV2,     # Plus léger
)

# Dans build_model() :
base = EfficientNetB0(  # Changer ici
    weights="imagenet",
    include_top=False,
    input_shape=(self.img_size, self.img_size, 3)
)
```

## 📝 Checklist d'Intégration

Pour l'équipe qui reprend le projet :

### Phase 1 : Setup Initial (Jour 1)
- [ ] Cloner le repository
- [ ] Configurer Kaggle credentials
- [ ] Créer et éditer `.env`
- [ ] Lancer `scripts/setup.sh`
- [ ] Vérifier que tous les services sont UP
- [ ] Accéder à Airflow UI (8080)
- [ ] Accéder à MLflow UI (5001)
- [ ] Accéder à MinIO Console (9001)

### Phase 2 : Premier Training (Jour 1-2)
- [ ] Trigger le DAG dans Airflow
- [ ] Vérifier le download du dataset
- [ ] Vérifier le prétraitement
- [ ] Suivre le training dans les logs
- [ ] Vérifier les métriques dans MLflow
- [ ] Vérifier l'upload dans MinIO
- [ ] Analyser les résultats

### Phase 3 : Développement API (Semaine 2)
- [ ] Créer l'API FastAPI dans `src/api/`
- [ ] Charger le modèle depuis MinIO
- [ ] Endpoints : `/predict`, `/health`, `/models`
- [ ] Dockeriser l'API
- [ ] Tester localement

### Phase 4 : WebApp (Semaine 2)
- [ ] Créer la WebApp (Gradio/Streamlit)
- [ ] Interface de prédiction d'images
- [ ] Connexion à l'API
- [ ] Dockeriser la WebApp

### Phase 5 : Tests (Semaine 3)
- [ ] Tests unitaires (pytest)
- [ ] Tests d'intégration
- [ ] Tests end-to-end
- [ ] CI avec GitHub Actions

### Phase 6 : Déploiement K8s (Semaine 4)
- [ ] Manifests Kubernetes
- [ ] Déploiement sur cluster local
- [ ] Tests de scalabilité
- [ ] Monitoring (Prometheus/Grafana)

## 🆘 Support et Questions

### FAQ

**Q : Pourquoi ne pas simplement exécuter le notebook Kaggle ?**
R : Les notebooks ne sont pas adaptés à la production : pas de versioning automatique, pas de tracking, pas de déploiement possible, pas de reproductibilité garantie.

**Q : Peut-on modifier le code du notebook et l'intégrer ?**
R : Oui ! Nous avons créé une structure modulaire. Vous pouvez facilement modifier les classes `SkinDiseasePreprocessor` et `SkinDiseaseTrainer` pour adapter le code.

**Q : Comment comparer plusieurs runs ?**
R : Dans MLflow UI (http://localhost:5001), sélectionnez plusieurs runs et cliquez sur "Compare". Vous verrez un tableau comparatif de toutes les métriques.

**Q : Le training est trop long, comment accélérer ?**
R : 
- Réduire `per_class` (ex: 500 images au lieu de 1000)
- Réduire `epochs_phase1` et `epochs_phase2`
- Utiliser un GPU (ajouter `runtime: nvidia` dans docker-compose)
- Réduire `img_size` (ex: 192 au lieu de 224)

**Q : Comment réentraîner avec de nouvelles données ?**
R : Il suffit de retrigger le DAG ! Le pipeline télécharge automatiquement les dernières données de Kaggle.

### Contact

Pour toute question sur l'intégration, contacter l'équipe MLOps.

---

**Note** : Ce guide est un document vivant. N'hésitez pas à l'enrichir au fur et à mesure de votre utilisation du système !