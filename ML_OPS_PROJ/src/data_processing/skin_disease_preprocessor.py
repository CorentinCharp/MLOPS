"""
Module pour le prétraitement des données du dataset Skin Diseases
Adapté du notebook Kaggle pour l'intégration MLOps
"""
import os
import shutil
import random
import re
from pathlib import Path
from typing import Dict, List, Tuple
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class SkinDiseasePreprocessor:
    """Préprocesseur pour le dataset de maladies de peau"""
    
    # Configuration des extensions d'images supportées
    VALID_EXTENSIONS = ('.jpg', '.jpeg', '.png', '.bmp', '.tif', '.tiff', '.webp')
    
    # Mapping des classes (adapté du notebook)
    CLASS_MAPPING = {
        "melanoma": ["melanoma"],
        "bcc": ["basal", "carcinoma", "(bcc)", " bcc "],
        "benign": ["melanocytic", "nevi", "(nv)", "keratosis", "seborrheic"],
        "inflammatory": ["eczema", "atopic", "dermatitis", "psoriasis", "lichen"],
        "infectious": ["tinea", "ringworm", "candidiasis", "fungal", "warts", "molluscum", "viral"]
    }
    
    def __init__(
        self, 
        source_dir: str,
        output_dir: str,
        per_class: int = 1000,
        train_ratio: float = 0.8,
        seed: int = 42
    ):
        """
        Args:
            source_dir: Répertoire source contenant les images (IMG_CLASSES)
            output_dir: Répertoire de sortie pour les données préparées
            per_class: Nombre d'images par classe à échantillonner
            train_ratio: Ratio train/val split
            seed: Seed pour la reproductibilité
        """
        self.source_dir = Path(source_dir)
        self.output_dir = Path(output_dir)
        self.per_class = per_class
        self.train_ratio = train_ratio
        self.seed = seed
        
        random.seed(seed)
        
        # Créer les répertoires de sortie
        self.full_root = self.output_dir / "full"
        self.split_root = self.output_dir / "split"
        self.train_dir = self.split_root / "train"
        self.val_dir = self.split_root / "val"
        
        logger.info(f"Preprocessor initialized:")
        logger.info(f"  Source: {self.source_dir}")
        logger.info(f"  Output: {self.output_dir}")
        logger.info(f"  Per class: {self.per_class}")
        logger.info(f"  Train ratio: {self.train_ratio}")
    
    @staticmethod
    def normalize_name(name: str) -> str:
        """Normalise un nom de dossier"""
        return re.sub(r"\s+", " ", name.lower().strip())
    
    def map_to_class(self, folder_name: str) -> str:
        """
        Mappe un nom de dossier source vers une des 5 classes cibles
        
        Args:
            folder_name: Nom du dossier source
            
        Returns:
            Nom de la classe cible ou None si pas de correspondance
        """
        normalized = self.normalize_name(folder_name)
        
        for target_class, keywords in self.CLASS_MAPPING.items():
            # Pour chaque mot-clé associé à la classe
            for keyword in keywords:
                if keyword in normalized:
                    return target_class
        
        return None
    
    def collect_images_by_class(self) -> Dict[str, List[Path]]:
        """
        Parcourt le répertoire source et collecte les chemins d'images par classe
        
        Returns:
            Dictionnaire {classe: [liste de chemins d'images]}
        """
        logger.info("Collecting images by class...")
        
        buckets = {cls: [] for cls in self.CLASS_MAPPING.keys()}
        
        if not self.source_dir.exists():
            raise ValueError(f"Source directory not found: {self.source_dir}")
        
        # Parcourir tous les sous-dossiers
        for class_folder in self.source_dir.iterdir():
            if not class_folder.is_dir():
                continue
            
            # Mapper le nom du dossier à une classe cible
            target_class = self.map_to_class(class_folder.name)
            
            if target_class is None:
                logger.warning(f"Skipping unknown class folder: {class_folder.name}")
                continue
            
            # Collecter toutes les images valides dans ce dossier
            for root, _, files in os.walk(class_folder):
                for file in files:
                    if file.lower().endswith(self.VALID_EXTENSIONS):
                        image_path = Path(root) / file
                        buckets[target_class].append(image_path)
        
        # Log des statistiques
        logger.info("Images collected:")
        for cls, images in buckets.items():
            logger.info(f"  {cls}: {len(images)} images")
        
        return buckets
    
    def sample_and_organize(self, buckets: Dict[str, List[Path]]) -> None:
        """
        Échantillonne et organise les images dans full_root
        
        Args:
            buckets: Dictionnaire {classe: [liste de chemins]}
        """
        logger.info(f"Sampling {self.per_class} images per class...")
        
        self.full_root.mkdir(parents=True, exist_ok=True)
        
        for class_name, image_paths in buckets.items():
            # Mélanger et échantillonner
            random.shuffle(image_paths)
            sampled = image_paths[:self.per_class]
            
            # Créer le dossier de classe
            class_dir = self.full_root / class_name
            class_dir.mkdir(exist_ok=True)
            
            # Nettoyer le dossier si nécessaire
            for existing_file in class_dir.iterdir():
                if existing_file.is_file() or existing_file.is_symlink():
                    existing_file.unlink()
            
            # Copier les images échantillonnées
            for i, src_path in enumerate(sampled):
                ext = src_path.suffix.lower()
                dst_path = class_dir / f"{i:06d}{ext}"
                shutil.copy2(src_path, dst_path)
            
            logger.info(f"  {class_name}: sampled and copied {len(sampled)} images")
    
    def create_train_val_split(self) -> Tuple[Dict[str, int], Dict[str, int]]:
        """
        Crée le split train/val à partir de full_root
        
        Returns:
            Tuple (train_counts, val_counts) avec les comptages par classe
        """
        logger.info(f"Creating train/val split (ratio: {self.train_ratio})...")
        
        self.train_dir.mkdir(parents=True, exist_ok=True)
        self.val_dir.mkdir(parents=True, exist_ok=True)
        
        train_counts = {}
        val_counts = {}
        
        for class_name in self.CLASS_MAPPING.keys():
            src_class_dir = self.full_root / class_name
            
            if not src_class_dir.exists():
                logger.warning(f"Class directory not found: {src_class_dir}")
                continue
            
            # Collecter tous les fichiers d'images
            image_files = [
                f for f in src_class_dir.iterdir()
                if f.suffix.lower() in self.VALID_EXTENSIONS
            ]
            
            random.shuffle(image_files)
            
            # Calculer le split
            n_total = len(image_files)
            n_train = int(self.train_ratio * n_total)
            
            train_files = image_files[:n_train]
            val_files = image_files[n_train:]
            
            # Créer les dossiers de destination
            train_class_dir = self.train_dir / class_name
            val_class_dir = self.val_dir / class_name
            
            train_class_dir.mkdir(exist_ok=True)
            val_class_dir.mkdir(exist_ok=True)
            
            # Nettoyer les dossiers existants
            for d in [train_class_dir, val_class_dir]:
                for f in d.iterdir():
                    if f.is_file() or f.is_symlink():
                        f.unlink()
            
            # Copier les fichiers
            for i, src in enumerate(train_files):
                dst = train_class_dir / f"{i:06d}{src.suffix.lower()}"
                shutil.copy2(src, dst)
            
            for i, src in enumerate(val_files):
                dst = val_class_dir / f"{i:06d}{src.suffix.lower()}"
                shutil.copy2(src, dst)
            
            train_counts[class_name] = len(train_files)
            val_counts[class_name] = len(val_files)
            
            logger.info(f"  {class_name}: {len(train_files)} train, {len(val_files)} val")
        
        return train_counts, val_counts
    
    def process(self) -> Dict[str, any]:
        """
        Exécute tout le pipeline de prétraitement
        
        Returns:
            Dictionnaire avec les statistiques du prétraitement
        """
        logger.info("=" * 60)
        logger.info("Starting preprocessing pipeline")
        logger.info("=" * 60)
        
        # Étape 1: Collecter les images
        buckets = self.collect_images_by_class()
        
        # Vérifier que nous avons assez d'images
        for cls, images in buckets.items():
            if len(images) < self.per_class:
                logger.warning(
                    f"Class '{cls}' has only {len(images)} images, "
                    f"less than requested {self.per_class}"
                )
        
        # Étape 2: Échantillonner et organiser
        self.sample_and_organize(buckets)
        
        # Étape 3: Créer le split train/val
        train_counts, val_counts = self.create_train_val_split()
        
        stats = {
            "source_dir": str(self.source_dir),
            "output_dir": str(self.output_dir),
            "per_class": self.per_class,
            "train_ratio": self.train_ratio,
            "seed": self.seed,
            "train_counts": train_counts,
            "val_counts": val_counts,
            "train_dir": str(self.train_dir),
            "val_dir": str(self.val_dir),
            "total_train": sum(train_counts.values()),
            "total_val": sum(val_counts.values()),
        }
        
        logger.info("=" * 60)
        logger.info("Preprocessing completed successfully!")
        logger.info(f"  Total train images: {stats['total_train']}")
        logger.info(f"  Total val images: {stats['total_val']}")
        logger.info(f"  Train directory: {stats['train_dir']}")
        logger.info(f"  Val directory: {stats['val_dir']}")
        logger.info("=" * 60)
        
        return stats


if __name__ == "__main__":
    # Exemple d'utilisation
    preprocessor = SkinDiseasePreprocessor(
        source_dir="/path/to/IMG_CLASSES",
        output_dir="data/processed",
        per_class=1000,
        train_ratio=0.8,
        seed=42
    )
    
    stats = preprocessor.process()
    print(f"\nPreprocessing stats: {stats}")