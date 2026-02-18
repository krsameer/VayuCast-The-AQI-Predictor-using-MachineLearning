"""
Verify Azure ML Model Registry
"""

try:
    from azureml.core import Workspace, Model
    
    # Connect to workspace
    print("Connecting to Azure ML Workspace...")
    ws = Workspace.from_config('./config.json')
    print(f"✅ Connected to: {ws.name}\n")
    
    # List all registered models
    print("📦 Registered Models:")
    print("-" * 60)
    models = Model.list(ws)
    
    if not models:
        print("   No models registered yet.")
    else:
        for model in models:
            print(f"\n   Model Name: {model.name}")
            print(f"   Version: {model.version}")
            print(f"   ID: {model.id}")
            print(f"   Created: {model.created_time}")
            print(f"   Tags: {model.tags}")
            print(f"   Properties: {model.properties}")
            print("-" * 60)
    
    print(f"\nTotal models: {len(models)}")
    
    print("\n✅ Azure ML Verification Complete!")
    print("   You can also view models at:")
    print(f"   https://ml.azure.com/model/list?wsid=/subscriptions/{ws.subscription_id}/resourceGroups/{ws.resource_group}/providers/Microsoft.MachineLearningServices/workspaces/{ws.name}")

except Exception as e:
    print(f"❌ Error: {e}")
