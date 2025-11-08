import os
import zipfile
from kaggle.api.kaggle_api_extended import KaggleApi

# --- Configuration ---
# The unique identifier for the Kaggle dataset
KAGGLE_DATASET_ID = "ismailpromus/skin-diseases-image-dataset"

# The 6 classes your group chose to keep
# You can change these to any of the 10 available classes.
CLASSES_TO_KEEP = ['Melanoma', 'Benign Keratosis', 'Eczema', 'Atopic Dermatitis', 'Basal Cell Carcinoma', 'Psoriasis']

# Local directory to save the final processed data
SAVE_DIR = "data/raw"
# Temporary directory to download and unzip the file
DOWNLOAD_DIR = "data/temp_download"
ZIP_FILE_NAME = "skin-diseases-image-dataset.zip"

def download_and_prepare_dataset():
    """
    Downloads the dataset from Kaggle, unzips it, and filters for the desired classes.
    """
    # 1. Create necessary directories
    os.makedirs(SAVE_DIR, exist_ok=True)
    os.makedirs(DOWNLOAD_DIR, exist_ok=True)
    print(f"Directories '{SAVE_DIR}' and '{DOWNLOAD_DIR}' are ready.")

    # 2. Download the dataset using the Kaggle API
    zip_file_path = os.path.join(DOWNLOAD_DIR, ZIP_FILE_NAME)
    if not os.path.exists(zip_file_path):
        print(f"Downloading dataset '{KAGGLE_DATASET_ID}' from Kaggle...")
        try:
            # Initialize the Kaggle API (automatically reads from ~/.kaggle/kaggle.json)
            api = KaggleApi()
            api.authenticate()
            
            # Download the dataset
            api.dataset_download_files(
                KAGGLE_DATASET_ID,
                path=DOWNLOAD_DIR,
                unzip=True
            )
            print("Dataset downloaded and unzipped successfully.")
        except Exception as e:
            print(f"Error downloading from Kaggle: {e}")
            print("Please ensure:")
            print("  1. The Kaggle API package is installed: pip install kaggle")
            print("  2. Your kaggle.json is in the correct location:")
            print("     - Windows: C:\\Users\\<username>\\.kaggle\\kaggle.json")
            print("     - Linux/Mac: ~/.kaggle/kaggle.json")
            print("  3. Your kaggle.json contains valid credentials (username and API key)")
            return
    else:
        print("Dataset already downloaded. Skipping download.")

    # 3. Identify the source directory of the images
    # The Kaggle dataset unzips into a folder named 'IMG_CLASSES'
    unzipped_source_dir = os.path.join(DOWNLOAD_DIR, "IMG_CLASSES")
    if not os.path.isdir(unzipped_source_dir):
        print(f"Error: Expected directory '{unzipped_source_dir}' not found after unzipping.")
        return

    # 4. Filter and move the selected class folders
    # The folder names have format like "2. Melanoma 15.75k" or "8. Seborrheic Keratoses..."
    # We'll match them based on partial name matching
    print(f"Filtering for the {len(CLASSES_TO_KEEP)} selected classes...")
    moved_count = 0
    
    for folder_name in os.listdir(unzipped_source_dir):
        source_class_path = os.path.join(unzipped_source_dir, folder_name)
        
        if not os.path.isdir(source_class_path):
            continue
        
        # Check if this folder matches any of our desired classes
        matched_class = None
        folder_lower = folder_name.lower()
        
        # Try to match each desired class (in order of specificity)
        for desired_class in CLASSES_TO_KEEP:
            class_lower = desired_class.lower()
            class_words = class_lower.split()
            folder_lower = folder_name.lower()
            
            # Simple and flexible matching: check if key words from class appear in folder name
            if len(class_words) == 1:
                # Single word: check if it appears in folder name
                if class_lower in folder_lower:
                    matched_class = desired_class
                    break
            elif len(class_words) == 2:
                # Two words: both should appear (or close variation like singular/plural)
                word1 = class_words[0]
                word2 = class_words[1]
                
                # Check word1
                word1_match = word1 in folder_lower
                
                # Check word2 (handle singular/plural variations)
                word2_match = (word2 in folder_lower or 
                              word2.rstrip('s') in folder_lower or 
                              word2 + 's' in folder_lower)
                
                if word1_match and word2_match:
                    matched_class = desired_class
                    break
            else:
                # Three or more words: at least 2 key words should match
                # Focus on distinctive words (longer words are usually more specific)
                key_words = [w for w in class_words if len(w) >= 4]
                if not key_words:
                    key_words = class_words
                
                # Count how many key words match
                matches = sum(1 for word in key_words if word in folder_lower)
                
                # For 3-word classes, need at least 2 matches
                # For 4+ word classes, need at least 2 matches
                if matches >= 2:
                    matched_class = desired_class
                    break
        
        if matched_class:
            # Create a clean folder name for the destination
            clean_name = matched_class.lower().replace(' ', '_').replace('-', '_')
            destination_class_path = os.path.join(SAVE_DIR, clean_name)
            
            # Move the directory
            if not os.path.exists(destination_class_path):
                os.rename(source_class_path, destination_class_path)
                print(f"  - Moved '{folder_name}' -> '{clean_name}'")
                moved_count += 1
            else:
                print(f"  - Directory '{clean_name}' already exists. Skipping '{folder_name}'.")
    
    if moved_count == 0:
        print("  Warning: No matching classes found! Available folders:")
        for folder_name in os.listdir(unzipped_source_dir):
            if os.path.isdir(os.path.join(unzipped_source_dir, folder_name)):
                print(f"    - {folder_name}")
    else:
        print(f"\n  Successfully moved {moved_count} out of {len(CLASSES_TO_KEEP)} requested classes.")
        if moved_count < len(CLASSES_TO_KEEP):
            print("  Note: Some requested classes may not exist in this dataset.")
            print("  Available folders that weren't matched:")
            for folder_name in os.listdir(unzipped_source_dir):
                if os.path.isdir(os.path.join(unzipped_source_dir, folder_name)):
                    print(f"    - {folder_name}")

    print("\nData preparation complete.")
    print(f"The selected data is now available in the '{SAVE_DIR}' directory.")

if __name__ == "__main__":
    download_and_prepare_dataset()