"""
DAG Airflow pour le pipeline d'entraînement du modèle de classification
de maladies de peau
"""
from datetime import datetime, timedelta
from pathlib import Path
import os

from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.operators.bash import BashOperator
from airflow.utils.dates import days_ago


# Configuration des chemins
BASE_DIR = Path("/opt/airflow")
DATA_DIR = BASE_DIR / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"
MODELS_DIR = BASE_DIR / "models"
RUNS_DIR = BASE_DIR / "runs"

# S'assurer que les répertoires existent
for directory in [DATA_DIR, RAW_DATA_DIR, PROCESSED_DATA_DIR, MODELS_DIR, RUNS_DIR]:
    directory.mkdir(parents=True, exist_ok=True)


def download_kaggle_dataset(**context):
    """
    Télécharge le dataset depuis Kaggle
    """
    from kaggle.api.kaggle_api_extended import KaggleApi
    import zipfile
    
    dataset_id = "ismailpromus/skin-diseases-image-dataset"
    download_dir = RAW_DATA_DIR / "temp_download"
    download_dir.mkdir(exist_ok=True)
    
    print(f"Downloading dataset: {dataset_id}")
    
    try:
        api = KaggleApi()
        api.authenticate()
        
        # Télécharger et dézipper
        api.dataset_download_files(
            dataset_id,
            path=str(download_dir),
            unzip=True
        )
        
        print("Dataset downloaded successfully")
        
        # Pousser le chemin vers XCom pour les tâches suivantes
        context['task_instance'].xcom_push(
            key='raw_data_path',
            value=str(download_dir / "IMG_CLASSES")
        )
        
        return str(download_dir / "IMG_CLASSES")
        
    except Exception as e:
        print(f"Error downloading dataset: {e}")
        raise


def preprocess_data(**context):
    """
    Prétraite les données: échantillonnage, équilibrage, split train/val
    """
    import sys
    sys.path.insert(0, '/opt/airflow/src')
    
    from data_processing.skin_disease_preprocessor import SkinDiseasePreprocessor
    import json
    
    # Récupérer le chemin des données depuis XCom
    ti = context['task_instance']
    raw_data_path = ti.xcom_pull(task_ids='download_dataset', key='raw_data_path')
    
    if not raw_data_path:
        raw_data_path = str(RAW_DATA_DIR / "IMG_CLASSES")
    
    print(f"Preprocessing data from: {raw_data_path}")
    
    # Créer le préprocesseur
    preprocessor = SkinDiseasePreprocessor(
        source_dir=raw_data_path,
        output_dir=str(PROCESSED_DATA_DIR),
        per_class=1000,
        train_ratio=0.8,
        seed=42
    )
    
    # Exécuter le prétraitement
    stats = preprocessor.process()
    
    # Sauvegarder les statistiques
    stats_path = PROCESSED_DATA_DIR / "preprocessing_stats.json"
    with open(stats_path, 'w') as f:
        json.dump(stats, f, indent=2)
    
    print(f"Preprocessing complete. Stats saved to: {stats_path}")
    
    # Pousser les chemins vers XCom
    ti.xcom_push(key='train_dir', value=stats['train_dir'])
    ti.xcom_push(key='val_dir', value=stats['val_dir'])
    ti.xcom_push(key='stats', value=stats)
    
    return stats


def train_model(**context):
    """
    Entraîne le modèle de classification
    """
    import sys
    sys.path.insert(0, '/opt/airflow/src')
    
    from training.skin_disease_trainer import SkinDiseaseTrainer
    from datetime import datetime
    
    # Récupérer les chemins depuis XCom
    ti = context['task_instance']
    train_dir = ti.xcom_pull(task_ids='preprocess_data', key='train_dir')
    val_dir = ti.xcom_pull(task_ids='preprocess_data', key='val_dir')
    
    if not train_dir or not val_dir:
        # Fallback sur les chemins par défaut
        train_dir = str(PROCESSED_DATA_DIR / "split" / "train")
        val_dir = str(PROCESSED_DATA_DIR / "split" / "val")
    
    print(f"Training with data from:")
    print(f"  Train: {train_dir}")
    print(f"  Val: {val_dir}")
    
    # Créer le répertoire de run
    run_id = datetime.now().strftime("run_%Y%m%d_%H%M%S")
    run_dir = RUNS_DIR / run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    
    # Configuration MinIO/MLflow (depuis les variables d'environnement)
    mlflow_uri = os.getenv("MLFLOW_TRACKING_URI", "http://mlflow:5000")
    
    # Créer le trainer
    trainer = SkinDiseaseTrainer(
        train_dir=train_dir,
        val_dir=val_dir,
        run_dir=str(run_dir),
        img_size=224,
        batch_size=32,
        epochs_phase1=8,
        epochs_phase2=10,
        unfreeze_last=120,
        seed=42,
        mlflow_tracking_uri=mlflow_uri,
        experiment_name="Skin Disease Classification"
    )
    
    # Créer les générateurs de données
    trainer.create_data_generators()
    
    # Construire le modèle
    trainer.build_model()
    
    # Lancer l'entraînement avec MLflow
    results = trainer.train_with_mlflow()
    
    print("\n" + "=" * 60)
    print("TRAINING RESULTS")
    print("=" * 60)
    print(f"MLflow Run ID: {results['run_id']}")
    print(f"Accuracy: {results['metrics']['accuracy']:.4f}")
    print(f"Macro F1: {results['metrics']['macro_f1']:.4f}")
    print(f"Model saved to: {results['model_path']}")
    print("=" * 60)
    
    # Pousser les résultats vers XCom
    ti.xcom_push(key='mlflow_run_id', value=results['run_id'])
    ti.xcom_push(key='model_path', value=results['model_path'])
    ti.xcom_push(key='accuracy', value=results['metrics']['accuracy'])
    ti.xcom_push(key='macro_f1', value=results['metrics']['macro_f1'])
    
    return results


def upload_model_to_s3(**context):
    """
    Upload le modèle entraîné vers MinIO (S3)
    """
    import boto3
    from botocore.client import Config
    
    # Récupérer le chemin du modèle depuis XCom
    ti = context['task_instance']
    model_path = ti.xcom_pull(task_ids='train_model', key='model_path')
    mlflow_run_id = ti.xcom_pull(task_ids='train_model', key='mlflow_run_id')
    
    if not model_path:
        print("No model path found in XCom")
        return
    
    print(f"Uploading model from: {model_path}")
    
    # Configuration MinIO
    s3_endpoint = os.getenv("MLFLOW_S3_ENDPOINT_URL", "http://minio:9000")
    aws_access_key = os.getenv("AWS_ACCESS_KEY_ID", "minioadmin")
    aws_secret_key = os.getenv("AWS_SECRET_ACCESS_KEY", "minioadmin")
    bucket_name = "models"
    
    # Créer le client S3
    s3_client = boto3.client(
        's3',
        endpoint_url=s3_endpoint,
        aws_access_key_id=aws_access_key,
        aws_secret_access_key=aws_secret_key,
        config=Config(signature_version='s3v4')
    )
    
    # Créer le bucket s'il n'existe pas
    try:
        s3_client.head_bucket(Bucket=bucket_name)
    except:
        s3_client.create_bucket(Bucket=bucket_name)
        print(f"Created bucket: {bucket_name}")
    
    # Upload du modèle
    model_key = f"skin_disease_classifier/{mlflow_run_id}/final_model.keras"
    
    try:
        s3_client.upload_file(
            model_path,
            bucket_name,
            model_key
        )
        print(f"Model uploaded to s3://{bucket_name}/{model_key}")
        
        # Pousser l'URI S3 vers XCom
        s3_uri = f"s3://{bucket_name}/{model_key}"
        ti.xcom_push(key='model_s3_uri', value=s3_uri)
        
        return s3_uri
        
    except Exception as e:
        print(f"Error uploading model to S3: {e}")
        raise


def validate_model(**context):
    """
    Validation finale du modèle entraîné
    """
    ti = context['task_instance']
    
    accuracy = ti.xcom_pull(task_ids='train_model', key='accuracy')
    macro_f1 = ti.xcom_pull(task_ids='train_model', key='macro_f1')
    
    print("=" * 60)
    print("MODEL VALIDATION")
    print("=" * 60)
    print(f"Accuracy: {accuracy:.4f}")
    print(f"Macro F1: {macro_f1:.4f}")
    
    # Seuils de validation
    MIN_ACCURACY = 0.70
    MIN_F1 = 0.65
    
    if accuracy >= MIN_ACCURACY and macro_f1 >= MIN_F1:
        print("✅ Model validation PASSED")
        print(f"  - Accuracy {accuracy:.4f} >= {MIN_ACCURACY}")
        print(f"  - F1 Score {macro_f1:.4f} >= {MIN_F1}")
        status = "PASSED"
    else:
        print("❌ Model validation FAILED")
        if accuracy < MIN_ACCURACY:
            print(f"  - Accuracy {accuracy:.4f} < {MIN_ACCURACY}")
        if macro_f1 < MIN_F1:
            print(f"  - F1 Score {macro_f1:.4f} < {MIN_F1}")
        status = "FAILED"
    
    print("=" * 60)
    
    ti.xcom_push(key='validation_status', value=status)
    
    return {
        "accuracy": accuracy,
        "macro_f1": macro_f1,
        "status": status
    }


# Configuration par défaut du DAG
default_args = {
    'owner': 'mlops-team',
    'depends_on_past': False,
    'email_on_failure': False,
    'email_on_retry': False,
    'retries': 1,
    'retry_delay': timedelta(minutes=5),
}

# Définition du DAG
dag = DAG(
    'skin_disease_training_pipeline',
    default_args=default_args,
    description='Pipeline complet pour l\'entraînement du classifieur de maladies de peau',
    schedule_interval=None,  # Déclenchement manuel pour commencer
    start_date=days_ago(1),
    catchup=False,
    tags=['ml', 'training', 'skin-disease', 'image-classification'],
)

# Définition des tâches
task_download = PythonOperator(
    task_id='download_dataset',
    python_callable=download_kaggle_dataset,
    dag=dag,
)

task_preprocess = PythonOperator(
    task_id='preprocess_data',
    python_callable=preprocess_data,
    dag=dag,
)

task_train = PythonOperator(
    task_id='train_model',
    python_callable=train_model,
    dag=dag,
)

task_upload = PythonOperator(
    task_id='upload_model_to_s3',
    python_callable=upload_model_to_s3,
    dag=dag,
)

task_validate = PythonOperator(
    task_id='validate_model',
    python_callable=validate_model,
    dag=dag,
)

# Définition de l'ordre des tâches
task_download >> task_preprocess >> task_train >> task_upload >> task_validate