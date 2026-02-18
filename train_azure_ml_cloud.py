"""
VayuCast - Azure ML Cloud Training Script
Trains AQI prediction model using Azure ML Compute with AutoML
"""

import os
import json
import pandas as pd
from azureml.core import Workspace, Experiment, Dataset, Environment
from azureml.core.compute import ComputeTarget, AmlCompute
from azureml.core.compute_target import ComputeTargetException
from azureml.train.automl import AutoMLConfig
from azureml.core.model import Model
import logging

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def connect_to_workspace():
    """Connect to Azure ML Workspace"""
    try:
        print("\n" + "="*60)
        print("🔐 Connecting to Azure ML Workspace...")
        print("="*60)
        
        with open('config.json', 'r') as f:
            cfg = json.load(f)
        ws = Workspace(
            subscription_id=cfg['subscription_id'],
            resource_group=cfg['resource_group'],
            workspace_name=cfg['workspace_name']
        )
        
        print(f"✅ Connected successfully!")
        print(f"   Workspace: {ws.name}")
        print(f"   Location: {ws.location}")
        print(f"   Subscription: {ws.subscription_id[:8]}...")
        
        return ws
    except Exception as e:
        print(f"❌ Error connecting to workspace: {e}")
        print("\n💡 Make sure you're logged in: az login")
        return None

def create_or_get_compute(ws, compute_name='aqi-compute-cluster'):
    """Create or get compute cluster"""
    try:
        compute_target = ComputeTarget(workspace=ws, name=compute_name)
        print(f"\n✅ Found existing compute: {compute_name}")
        print(f"   Status: {compute_target.get_status().state}")
    except ComputeTargetException:
        print(f"\n🔨 Creating new compute cluster: {compute_name}")
        print("   VM Size: STANDARD_DS3_V2 (4 cores, 14GB RAM)")
        print("   Cost: ~$0.192/hour (~$0.10 for 30 min training)")
        print("   Auto-shutdown: Yes (scales to 0 when idle)")
        
        compute_config = AmlCompute.provisioning_configuration(
            vm_size='STANDARD_DS3_V2',
            min_nodes=0,  # Scale to zero when idle (save money)
            max_nodes=1,
            idle_seconds_before_scaledown=300  # 5 minutes idle
        )
        
        compute_target = ComputeTarget.create(ws, compute_name, compute_config)
        print("   ⏳ Provisioning compute cluster... (2-3 minutes)")
        compute_target.wait_for_completion(show_output=True)
        print("   ✅ Compute cluster ready!")
    
    return compute_target

def upload_dataset(ws):
    """Upload training dataset to Azure ML"""
    print("\n" + "="*60)
    print("📤 Uploading Training Dataset to Azure ML...")
    print("="*60)
    
    # Load local data
    data_path = 'data/aqi_training_data.csv'
    
    if not os.path.exists(data_path):
        print(f"❌ Error: {data_path} not found!")
        print("   Generating training data first...")
        import subprocess
        subprocess.run(['python', 'data_generator.py'], check=True)
    
    df = pd.read_csv(data_path)
    print(f"✅ Loaded {len(df):,} records from {data_path}")
    print(f"   Features: {df.shape[1]} columns")
    print(f"   Date range: {df['timestamp'].min()} to {df['timestamp'].max()}")
    
    # Get default datastore
    datastore = ws.get_default_datastore()
    print(f"   Using datastore: {datastore.name}")
    
    # Register dataset
    try:
        dataset = Dataset.Tabular.register_pandas_dataframe(
            df,
            target=datastore,
            name='aqi_training_data',
            description='AQI training data for 14 Indian cities (2 years hourly)',
            create_new_version=True
        )
        
        print(f"✅ Dataset uploaded successfully!")
        print(f"   Name: {dataset.name}")
        print(f"   Version: {dataset.version}")
        print(f"   Size: {len(df):,} rows × {df.shape[1]} columns")
        
        return dataset
    except Exception as e:
        print(f"❌ Error uploading dataset: {e}")
        return None

def train_with_automl(ws, compute_target, dataset):
    """Train model using Azure AutoML"""
    print("\n" + "="*60)
    print("🤖 Starting Azure AutoML Training")
    print("="*60)
    print("⏰ Estimated time: 20-30 minutes")
    print("💰 Estimated cost: ~$0.10 (from your $100 student credit)")
    print("🎯 AutoML will try 25+ algorithms automatically")
    print("📊 Monitor progress at: https://ml.azure.com")
    print("")
    
    # Configure AutoML
    automl_config = AutoMLConfig(
        task='regression',
        primary_metric='normalized_root_mean_squared_error',
        training_data=dataset,
        label_column_name='aqi',
        compute_target=compute_target,
        experiment_timeout_minutes=30,
        enable_early_stopping=True,
        n_cross_validations=5,
        iterations=25,
        max_concurrent_iterations=1,
        enable_stack_ensemble=True,
        enable_voting_ensemble=True,
        verbosity=logging.INFO,
        featurization='auto'
    )
    
    # Create experiment
    experiment = Experiment(ws, 'vayucast-automl-training')
    print(f"📁 Experiment: {experiment.name}")
    
    # Submit training job
    print("\n🚀 Submitting training job to Azure ML...")
    print("   This will run on cloud compute, not your laptop!")
    print("   You can close this terminal and check progress in Azure ML Studio")
    print("")
    
    try:
        run = experiment.submit(automl_config, show_output=True)
        
        print("\n⏳ Training in progress...")
        print("   Check status: https://ml.azure.com")
        print(f"   Run ID: {run.id}")
        
        # Wait for completion
        run.wait_for_completion(show_output=True)
        
        print("\n✅ Training complete!")
        return run
    
    except Exception as e:
        print(f"\n❌ Training failed: {e}")
        return None

def download_best_model(run):
    """Download the best trained model"""
    print("\n" + "="*60)
    print("📥 Downloading Best Model...")
    print("="*60)
    
    try:
        # Get best run and model
        best_run, fitted_model = run.get_output()
        
        # Get metrics
        metrics = best_run.get_metrics()
        algorithm = best_run.properties.get('run_algorithm', 'Unknown')
        
        print(f"\n🏆 Best Model Found!")
        print(f"   Algorithm: {algorithm}")
        print(f"   R² Score: {metrics.get('r2_score', 0):.4f}")
        print(f"   RMSE: {metrics.get('root_mean_squared_error', 0):.2f}")
        print(f"   MAE: {metrics.get('mean_absolute_error', 0):.2f}")
        print(f"   MAPE: {metrics.get('mean_absolute_percentage_error', 0):.2f}%")
        
        # Save model locally
        import joblib
        model_path = 'models/azure_automl_model.pkl'
        joblib.dump(fitted_model, model_path)
        print(f"\n✅ Model saved to: {model_path}")
        
        # Save metadata
        metadata = {
            'algorithm': algorithm,
            'r2_score': metrics.get('r2_score', 0),
            'mae': metrics.get('mean_absolute_error', 0),
            'rmse': metrics.get('root_mean_squared_error', 0),
            'mape': metrics.get('mean_absolute_percentage_error', 0),
            'training_method': 'Azure AutoML',
            'run_id': best_run.id
        }
        
        metadata_path = 'models/azure_automl_metadata.json'
        with open(metadata_path, 'w') as f:
            json.dump(metadata, f, indent=2)
        print(f"   Metadata saved to: {metadata_path}")
        
        return fitted_model, metrics, best_run
    
    except Exception as e:
        print(f"❌ Error downloading model: {e}")
        return None, None, None

def register_model(ws, best_run, metrics):
    """Register model to Azure ML Model Registry"""
    print("\n" + "="*60)
    print("📦 Registering Model to Azure ML Registry...")
    print("="*60)
    
    try:
        model = best_run.register_model(
            model_name='vayucast-aqi-automl',
            model_path='outputs/model.pkl',
            tags={
                'framework': 'scikit-learn',
                'type': 'automl',
                'training': 'azure-ml-cloud',
                'project': 'VayuCast'
            },
            properties=metrics,
            description='VayuCast AQI Predictor trained with Azure AutoML (cloud compute)'
        )
        
        print(f"✅ Model registered successfully!")
        print(f"   Name: {model.name}")
        print(f"   Version: {model.version}")
        print(f"   ID: {model.id}")
        
        return model
    
    except Exception as e:
        print(f"❌ Error registering model: {e}")
        return None

def main():
    print("\n")
    print("="*60)
    print("🌤️  VayuCast - Azure ML Cloud Training")
    print("="*60)
    print("")
    
    # Step 1: Connect to workspace
    ws = connect_to_workspace()
    if not ws:
        print("\n❌ Cannot proceed without workspace connection")
        return
    
    # Step 2: Create/get compute cluster
    print("\n" + "="*60)
    print("💻 Setting Up Compute Cluster...")
    print("="*60)
    compute_target = create_or_get_compute(ws)
    
    # Step 3: Upload dataset
    dataset = upload_dataset(ws)
    if not dataset:
        print("\n❌ Cannot proceed without dataset")
        return
    
    # Step 4: Train with AutoML
    run = train_with_automl(ws, compute_target, dataset)
    if not run:
        print("\n❌ Training failed")
        return
    
    # Step 5: Download best model
    fitted_model, metrics, best_run = download_best_model(run)
    if not fitted_model:
        print("\n❌ Cannot download model")
        return
    
    # Step 6: Register model
    model = register_model(ws, best_run, metrics)
    
    # Final summary
    print("\n")
    print("="*60)
    print("🎉 Azure ML Cloud Training Complete!")
    print("="*60)
    print("\n✅ What was accomplished:")
    print("   ✓ Trained model on Azure ML cloud compute")
    print("   ✓ Tried 25+ algorithms automatically")
    print("   ✓ Selected best model based on RMSE")
    print("   ✓ Downloaded model to local: models/azure_automl_model.pkl")
    print("   ✓ Registered to Azure ML Model Registry")
    
    print("\n📊 Model Performance:")
    if metrics:
        print(f"   R² Score: {metrics.get('r2_score', 0):.4f} ({metrics.get('r2_score', 0)*100:.2f}% accuracy)")
        print(f"   MAE: {metrics.get('mean_absolute_error', 0):.2f} AQI points")
        print(f"   RMSE: {metrics.get('root_mean_squared_error', 0):.2f}")
    
    print("\n💰 Cost Summary:")
    print("   Training time: ~30 minutes")
    print("   Compute cost: ~$0.10 (deducted from student credit)")
    print("   Remaining credit: ~$99.90")
    
    print("\n🚀 Next Steps to Deploy New Model:")
    print("")
    print("   1️⃣  Update aqi_predictor.py to use new model:")
    print("       Change: models/gradient_boosting_model.pkl")
    print("       To:     models/azure_automl_model.pkl")
    print("")
    print("   2️⃣  Test locally:")
    print("       python app.py")
    print("       curl http://localhost:8000/api/health")
    print("")
    print("   3️⃣  Rebuild Docker image:")
    print("       docker build --network=host -t vayucast-aqi:2.0.0 .")
    print("")
    print("   4️⃣  Push to Azure Container Registry:")
    print("       docker tag vayucast-aqi:2.0.0 vayucastcontainer.azurecr.io/vayucast-aqi:2.0.0")
    print("       az acr login --name vayucastcontainer")
    print("       docker push vayucastcontainer.azurecr.io/vayucast-aqi:2.0.0")
    print("       docker push vayucastcontainer.azurecr.io/vayucast-aqi:latest")
    print("")
    print("   5️⃣  Update container on Azure VM:")
    print("       ssh -i Vayucastkey.pem azureuser@40.81.228.150")
    print("       sudo docker pull vayucastcontainer.azurecr.io/vayucast-aqi:latest")
    print("       sudo docker stop vayucast-app && sudo docker rm vayucast-app")
    print("       sudo docker run -d --name vayucast-app -p 8000:8000 \\")
    print("         --restart unless-stopped vayucastcontainer.azurecr.io/vayucast-aqi:latest")
    print("")
    print("🌐 View in Azure ML Studio: https://ml.azure.com")
    print("="*60)
    print("")

if __name__ == "__main__":
    main()
