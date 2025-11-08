import os
import torch
import numpy as np
import mlflow
import mlflow.pytorch
from datetime import datetime

# --- MinIO/S3 Configuration ---
# Set AWS credentials for MinIO (S3-compatible storage)
# These should match your MinIO configuration in docker-compose.yml
os.environ["AWS_ACCESS_KEY_ID"] = os.getenv("AWS_ACCESS_KEY_ID", "minioadmin")
os.environ["AWS_SECRET_ACCESS_KEY"] = os.getenv("AWS_SECRET_ACCESS_KEY", "minioadmin")
os.environ["MLFLOW_S3_ENDPOINT_URL"] = os.getenv("MLFLOW_S3_ENDPOINT_URL", "http://localhost:9000")

# --- MLflow Configuration ---
# Set the MLflow tracking server URI. This is the address of the MLflow container.
MLFLOW_TRACKING_URI = "http://localhost:5001"
mlflow.set_tracking_uri(MLFLOW_TRACKING_URI)

# Set the experiment name. MLflow will create it if it doesn't exist.
mlflow.set_experiment("Skin Disease Classification")

def train():
    """
    A placeholder function for your model training logic.
    """
    print("Starting a new training run...")

    # Use a 'with' block to start an MLflow run.
    # MLflow will automatically handle starting and ending the run.
    with mlflow.start_run(run_name=f"run_{datetime.now().strftime('%Y%m%d_%H%M%S')}"):

        # --- 1. Log Parameters ---
        # Log hyperparameters that you want to track.
        params = {
            "learning_rate": 0.001,
            "epochs": 10,
            "batch_size": 32,
            "architecture": "ResNet18"
        }
        mlflow.log_params(params)
        print("Logged parameters.")

        # --- 2. Your Model Training Logic Goes Here ---
        # (Load data, define model, set up optimizer, training loop, etc.)
        # For this example, we'll simulate a training process.

        # This would be your actual model object
        # model = # your_pytorch_model

        print("Simulating model training...")
        # In a real scenario, you would loop through epochs and log metrics.
        for epoch in range(params["epochs"]):
            # --- 3. Log Metrics ---
            # Log performance metrics as they are calculated.
            # Here we simulate some dummy metrics.
            accuracy = 0.85 + (epoch * 0.01) # Simulating improvement
            loss = 0.5 - (epoch * 0.02)

            mlflow.log_metric("accuracy", accuracy, step=epoch)
            mlflow.log_metric("loss", loss, step=epoch)

        print("Logged metrics.")

        # --- 4. Log the Model as an Artifact ---
        # After training, log the model itself. MLflow has specific functions
        # for popular frameworks like PyTorch, TensorFlow, scikit-learn, etc. 

        # Create a dummy model for demonstration purposes
        dummy_model = torch.nn.Linear(10, 2)

        # Convert PyTorch tensor to numpy array for input_example
        input_example = torch.randn(1, 10).numpy()
        mlflow.pytorch.log_model(dummy_model, name="model", input_example=input_example)
        print("Model has been logged as an artifact.")

        # --- 5. Log Other Artifacts (Optional) ---
        # You can also log other files like plots or data samples.
        with open("training_summary.txt", "w") as f:
            f.write(f"Training completed with final accuracy: {accuracy}")
        mlflow.log_artifact("training_summary.txt")
        os.remove("training_summary.txt") # Clean up the local file
        print("Logged a summary artifact.")

    print("Training run finished and logged to MLflow.")

if __name__ == "__main__":
    train()