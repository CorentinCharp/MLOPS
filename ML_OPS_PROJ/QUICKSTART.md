# 🚀 Quick Start Guide

Guide de démarrage rapide pour lancer le pipeline d'entraînement en **moins de 10 minutes** !

## ⚡ Prérequis Express

Avant de commencer, assurez-vous d'avoir :
- [x] **Docker** et **Docker Compose** installés
- [x] **8 GB RAM minimum** disponible
- [x] **20 GB d'espace disque** libre
- [x] Un compte **Kaggle** (gratuit)

## 📝 Étapes (5-10 minutes)

### 1️⃣ Cloner le Repository (30 sec)

```bash
git clone https://github.com/votre-username/mlops-skin-disease.git
cd mlops-skin-disease
```

### 2️⃣ Configurer Kaggle (2 min)

**A. Obtenir votre API key Kaggle :**

1. Aller sur https://www.kaggle.com/account
2. Scroller jusqu'à "API"
3. Cliquer sur "Create New API Token"
4. Un fichier `kaggle.json` se télécharge

**B. Installer le fichier :**

```bash
# Linux/Mac
mkdir -p ~/.kaggle
mv ~/Downloads/kaggle.json ~/.kaggle/
chmod 600 ~/.kaggle/kaggle.json

# Windows
mkdir %USERPROFILE%\.kaggle
move %USERPROFILE%\Downloads\kaggle.json %USERPROFILE%\.kaggle\
```

### 3️⃣ Configuration de l'Environnement (1 min)

```bash
# Copier le template
cp .env.example .env

# Pas besoin d'éditer pour un premier test !
# Les valeurs par défaut fonctionnent
```

### 4️⃣ Lancer le Setup Automatique (3-5 min)

```bash
# Rendre le script exécutable
chmod +x scripts/setup.sh

# Lancer le setup (patience, ça prend quelques minutes)
./scripts/setup.sh
```

**Ce que fait ce script :**
- ✅ Crée tous les répertoires
- ✅ Initialise Airflow
- ✅ Crée les buckets MinIO
- ✅ Lance tous les services Docker

### 5️⃣ Vérifier que Tout Fonctionne (1 min)

```bash
# Vérifier que tous les conteneurs tournent
docker-compose ps

# Vous devriez voir 7 conteneurs "Up" :
# ✅ postgres (healthy)
# ✅ minio (healthy)  
# ✅ mlflow (Up)
# ✅ redis (healthy)
# ✅ airflow-webserver (Up)
# ✅ airflow-scheduler (Up)
# ✅ airflow-worker (Up)
```

### 6️⃣ Accéder aux Interfaces (30 sec)

Ouvrez votre navigateur :

| Service | URL | Credentials |
|---------|-----|-------------|
| **Airflow** | http://localhost:8080 | admin / admin |
| **MLflow** | http://localhost:5001 | (aucun) |
| **MinIO** | http://localhost:9001 | minioadmin / minioadmin123 |

## 🎯 Lancer Votre Premier Training

### Via l'Interface Airflow (Recommandé)

1. **Ouvrir Airflow** : http://localhost:8080
2. **Se connecter** : admin / admin
3. **Trouver le DAG** : `skin_disease_training_pipeline`
4. **Activer le DAG** : Toggle le switch à ON (à droite)
5. **Lancer** : Cliquer sur le bouton ▶️ "Trigger DAG"

### Via la Ligne de Commande

```bash
docker-compose exec airflow-webserver \
  airflow dags trigger skin_disease_training_pipeline
```

## 📊 Suivre l'Exécution

### Dans Airflow (Temps réel)

1. Cliquer sur le DAG `skin_disease_training_pipeline`
2. Aller dans l'onglet **"Graph"** pour voir le graphe
3. Les tâches deviennent :
   - 🟡 **Jaune** : En cours
   - 🟢 **Vert** : Réussi
   - 🔴 **Rouge** : Échec

4. Pour voir les logs : Cliquer sur une tâche → **"Log"**

### Temps d'Exécution Estimé

| Étape | Durée | Description |
|-------|-------|-------------|
| download_dataset | 3-5 min | Téléchargement depuis Kaggle |
| preprocess_data | 2-3 min | Échantillonnage et split |
| train_model | 15-25 min | Training phase 1 + phase 2 |
| upload_to_s3 | 30 sec | Upload vers MinIO |
| validate_model | 10 sec | Validation finale |
| **TOTAL** | **20-35 min** | Dépend de votre machine |

## 🎉 Voir les Résultats

### 1. Dans MLflow (http://localhost:5001)

- Cliquer sur **"Skin Disease Classification"**
- Voir le dernier run
- Métriques finales :
  - **Accuracy** : ~73-75%
  - **Macro F1** : ~70-72%

### 2. Dans MinIO (http://localhost:9001)

- Login : minioadmin / minioadmin123
- Aller dans le bucket **"models"**
- Voir votre modèle dans `skin_disease_classifier/{run_id}/`

### 3. Fichiers Locaux

```bash
# Voir tous les runs
ls runs/

# Voir le dernier run
ls -lh runs/run_*/

# Structure :
# runs/run_20250108_143022/
# ├── model/
# │   ├── best_model.keras
# │   └── final_model.keras
# ├── metrics/
# │   ├── train_phase1.csv
# │   ├── train_phase2.csv
# │   └── evaluation.json
# └── data/
#     └── class_index.json
```

## 🐛 Problèmes Courants

### ❌ "Kaggle authentication failed"

**Solution :**
```bash
# Vérifier que kaggle.json existe
ls -la ~/.kaggle/kaggle.json

# Vérifier les permissions
chmod 600 ~/.kaggle/kaggle.json

# Redémarrer Airflow
docker-compose restart airflow-webserver airflow-scheduler airflow-worker
```

### ❌ "Port 8080 already in use"

**Solution :**
```bash
# Éditer docker-compose.yml
# Changer "8080:8080" en "8081:8080"
# Puis relancer
docker-compose down
docker-compose up -d
```

### ❌ "Out of memory"

**Solution :**
```bash
# Augmenter la RAM allouée à Docker
# Docker Desktop → Settings → Resources → Memory
# Mettre au moins 8 GB

# Ou réduire batch_size dans le code
# Éditer dags/skin_disease_training_pipeline.py
# Ligne ~98 : batch_size=16  (au lieu de 32)
```

### ❌ Tout est cassé, je veux recommencer

**Solution - Reset complet :**
```bash
# Tout arrêter et supprimer
docker-compose down -v

# Nettoyer les données locales (ATTENTION : perte de données !)
rm -rf data/ runs/ models/ logs/

# Relancer le setup
./scripts/setup.sh
```

## 📖 Prochaines Étapes

Maintenant que tout fonctionne :

1. **Lire la Documentation Complète** : [README.md](README.md)
2. **Comprendre l'Intégration** : [INTEGRATION_GUIDE.md](INTEGRATION_GUIDE.md)
3. **Expérimenter** :
   - Modifier les hyperparamètres
   - Changer le nombre d'images
   - Tester différents modèles
4. **Développer l'API** : Créer l'API FastAPI pour le serving
5. **Créer la WebApp** : Interface utilisateur avec Gradio/Streamlit

## 💡 Tips

### Commandes Utiles

```bash
# Voir tous les logs
docker-compose logs -f

# Voir les logs d'un service spécifique
docker-compose logs -f airflow-scheduler

# Arrêter tout
docker-compose down

# Redémarrer un service
docker-compose restart mlflow

# Voir l'utilisation des ressources
docker stats

# Nettoyer l'espace disque
docker system prune -a
```

### Accélérer les Tests

Pour des tests rapides, éditer le DAG :

```python
# Dans dags/skin_disease_training_pipeline.py
preprocessor = SkinDiseasePreprocessor(
    source_dir=raw_data_path,
    output_dir=str(PROCESSED_DATA_DIR),
    per_class=100,  # 🔥 Au lieu de 1000 !
    train_ratio=0.8,
    seed=42
)

trainer = SkinDiseaseTrainer(
    # ...
    epochs_phase1=2,  # 🔥 Au lieu de 8
    epochs_phase2=3,  # 🔥 Au lieu de 10
    # ...
)
```

**Temps de training** : ~5 minutes au lieu de 25 !

## 🆘 Besoin d'Aide ?

- **Documentation** : Lire [README.md](README.md) et [INTEGRATION_GUIDE.md](INTEGRATION_GUIDE.md)
- **Issues GitHub** : Ouvrir une issue sur le repository
- **Contact** : Envoyer un email à l'équipe MLOps

---

**Bon training ! 🚀**