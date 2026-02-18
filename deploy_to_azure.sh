#!/bin/bash
# VayuCast Deployment Script for Azure VM
# This script automates the deployment process

set -e  # Exit on error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${BLUE}======================================================================${NC}"
echo -e "${BLUE}🚀 VayuCast - AQI Predictor Deployment Script${NC}"
echo -e "${BLUE}======================================================================${NC}"

# Configuration
REGISTRY_NAME="vayucastcontainer"
IMAGE_NAME="vayucast-aqi"
VERSION="1.0.0"
RESOURCE_GROUP="vayucastrg"
LOCATION="centralindia"

# Full image name
FULL_IMAGE_NAME="${REGISTRY_NAME}.azurecr.io/${IMAGE_NAME}:${VERSION}"
LATEST_IMAGE_NAME="${REGISTRY_NAME}.azurecr.io/${IMAGE_NAME}:latest"

echo ""
echo -e "${YELLOW}📋 Configuration:${NC}"
echo "   Registry: ${REGISTRY_NAME}.azurecr.io"
echo "   Image: ${IMAGE_NAME}"
echo "   Version: ${VERSION}"
echo "   Resource Group: ${RESOURCE_GROUP}"
echo "   Location: ${LOCATION}"
echo ""

# Step 1: Build Docker image
echo -e "${GREEN}Step 1/6: Building Docker image...${NC}"
docker build -t ${IMAGE_NAME}:${VERSION} -t ${IMAGE_NAME}:latest .

if [ $? -eq 0 ]; then
    echo -e "${GREEN}✅ Docker image built successfully${NC}"
else
    echo -e "${RED}❌ Failed to build Docker image${NC}"
    exit 1
fi

# Step 2: Test Docker image locally (optional)
echo ""
echo -e "${GREEN}Step 2/6: Testing Docker image locally...${NC}"
echo "Starting container for testing..."
docker run -d --name vayucast-test -p 8001:8000 ${IMAGE_NAME}:${VERSION}

echo "Waiting for container to start (10 seconds)..."
sleep 10

# Test health endpoint
if curl -f http://localhost:8001/api/health &> /dev/null; then
    echo -e "${GREEN}✅ Container is healthy${NC}"
    docker stop vayucast-test
    docker rm vayucast-test
else
    echo -e "${RED}❌ Container health check failed${NC}"
    docker logs vayucast-test
    docker stop vayucast-test
    docker rm vayucast-test
    exit 1
fi

# Step 3: Login to Azure Container Registry
echo ""
echo -e "${GREEN}Step 3/6: Logging in to Azure Container Registry...${NC}"
az acr login --name ${REGISTRY_NAME}

if [ $? -eq 0 ]; then
    echo -e "${GREEN}✅ Logged in to ACR${NC}"
else
    echo -e "${RED}❌ Failed to login to ACR${NC}"
    echo "Run: az login"
    exit 1
fi

# Step 4: Tag and Push to ACR
echo ""
echo -e "${GREEN}Step 4/6: Tagging and pushing to Azure Container Registry...${NC}"
docker tag ${IMAGE_NAME}:${VERSION} ${FULL_IMAGE_NAME}
docker tag ${IMAGE_NAME}:${VERSION} ${LATEST_IMAGE_NAME}

echo "Pushing version ${VERSION}..."
docker push ${FULL_IMAGE_NAME}

echo "Pushing latest..."
docker push ${LATEST_IMAGE_NAME}

if [ $? -eq 0 ]; then
    echo -e "${GREEN}✅ Image pushed to ACR successfully${NC}"
else
    echo -e "${RED}❌ Failed to push image to ACR${NC}"
    exit 1
fi

# Step 5: Get VM information
echo ""
echo -e "${GREEN}Step 5/6: Checking Azure VM...${NC}"
echo ""
echo -e "${YELLOW}Please provide your Azure VM details:${NC}"
read -p "VM Name: " VM_NAME
read -p "Admin Username (default: azureuser): " VM_USER
VM_USER=${VM_USER:-azureuser}

# Check if VM exists
VM_EXISTS=$(az vm show --name ${VM_NAME} --resource-group ${RESOURCE_GROUP} --query "name" -o tsv 2>/dev/null)

if [ -z "$VM_EXISTS" ]; then
    echo -e "${YELLOW}⚠️  VM '${VM_NAME}' not found. Would you like to create it? (y/n)${NC}"
    read -p "> " CREATE_VM
    
    if [ "$CREATE_VM" = "y" ]; then
        echo -e "${GREEN}Creating VM...${NC}"
        az vm create \
            --resource-group ${RESOURCE_GROUP} \
            --name ${VM_NAME} \
            --image Ubuntu2204 \
            --size Standard_B2s \
            --admin-username ${VM_USER} \
            --generate-ssh-keys \
            --public-ip-sku Standard \
            --output table
        
        # Open port 8000
        echo "Opening port 8000..."
        az vm open-port --resource-group ${RESOURCE_GROUP} --name ${VM_NAME} --port 8000 --priority 1000
        
        echo -e "${GREEN}✅ VM created${NC}"
    else
        echo -e "${RED}❌ Deployment cancelled${NC}"
        exit 1
    fi
else
    echo -e "${GREEN}✅ VM '${VM_NAME}' found${NC}"
fi

# Get VM public IP
VM_IP=$(az vm show -d --resource-group ${RESOURCE_GROUP} --name ${VM_NAME} --query publicIps -o tsv)
echo "VM Public IP: ${VM_IP}"

# Step 6: Deploy to VM
echo ""
echo -e "${GREEN}Step 6/6: Deploying to Azure VM...${NC}"
echo ""
echo -e "${YELLOW}Creating deployment script for VM...${NC}"

# Create deployment script for VM
cat > /tmp/deploy_on_vm.sh << 'EOFVM'
#!/bin/bash
set -e

echo "🚀 Starting VayuCast deployment on VM..."

# Install Docker if not present
if ! command -v docker &> /dev/null; then
    echo "Installing Docker..."
    curl -fsSL https://get.docker.com -o get-docker.sh
    sudo sh get-docker.sh
    sudo usermod -aG docker $USER
    rm get-docker.sh
    echo "✅ Docker installed"
fi

# Login to ACR
echo "Logging in to Azure Container Registry..."
REGISTRY_NAME="__REGISTRY_NAME__"
IMAGE_NAME="__IMAGE_NAME__"
VERSION="__VERSION__"

# Get ACR password
ACR_PASSWORD=$(az acr credential show --name ${REGISTRY_NAME} --query "passwords[0].value" -o tsv)

echo ${ACR_PASSWORD} | sudo docker login ${REGISTRY_NAME}.azurecr.io -u ${REGISTRY_NAME} --password-stdin

# Stop and remove old container
echo "Stopping old container if exists..."
sudo docker stop vayucast-app 2>/dev/null || true
sudo docker rm vayucast-app 2>/dev/null || true

# Pull latest image
echo "Pulling latest image..."
sudo docker pull ${REGISTRY_NAME}.azurecr.io/${IMAGE_NAME}:${VERSION}

# Run new container
echo "Starting new container..."
sudo docker run -d \
    --name vayucast-app \
    --restart unless-stopped \
    -p 8000:8000 \
    ${REGISTRY_NAME}.azurecr.io/${IMAGE_NAME}:${VERSION}

# Wait for container to start
echo "Waiting for container to start..."
sleep 10

# Check if container is running
if sudo docker ps | grep vayucast-app > /dev/null; then
    echo "✅ Container is running"
    
    # Test health endpoint
    if curl -f http://localhost:8000/api/health &> /dev/null; then
        echo "✅ Application is healthy"
    else
        echo "⚠️  Application started but health check failed"
    fi
else
    echo "❌ Container failed to start"
    sudo docker logs vayucast-app
    exit 1
fi

echo ""
echo "🎉 Deployment successful!"
echo "Access your application at: http://$(curl -s ifconfig.me):8000"
EOFVM

# Replace placeholders
sed -i "s/__REGISTRY_NAME__/${REGISTRY_NAME}/g" /tmp/deploy_on_vm.sh
sed -i "s/__IMAGE_NAME__/${IMAGE_NAME}/g" /tmp/deploy_on_vm.sh
sed -i "s/__VERSION__/${VERSION}/g" /tmp/deploy_on_vm.sh

# Copy script to VM and execute
echo "Copying deployment script to VM..."
scp -o StrictHostKeyChecking=no /tmp/deploy_on_vm.sh ${VM_USER}@${VM_IP}:~/

echo "Executing deployment on VM..."
ssh -o StrictHostKeyChecking=no ${VM_USER}@${VM_IP} 'bash ~/deploy_on_vm.sh'

# Cleanup
rm /tmp/deploy_on_vm.sh

echo ""
echo -e "${BLUE}======================================================================${NC}"
echo -e "${GREEN}🎉 DEPLOYMENT COMPLETE!${NC}"
echo -e "${BLUE}======================================================================${NC}"
echo ""
echo -e "${GREEN}✅ Your application is now live!${NC}"
echo ""
echo -e "${YELLOW}Access VayuCast at:${NC}"
echo -e "${BLUE}   http://${VM_IP}:8000${NC}"
echo ""
echo -e "${YELLOW}API Endpoints:${NC}"
echo "   Health: http://${VM_IP}:8000/api/health"
echo "   Cities: http://${VM_IP}:8000/api/cities"
echo "   Predict: http://${VM_IP}:8000/api/predict/Delhi"
echo ""
echo -e "${YELLOW}Management Commands:${NC}"
echo "   SSH to VM: ssh ${VM_USER}@${VM_IP}"
echo "   View logs: ssh ${VM_USER}@${VM_IP} 'sudo docker logs vayucast-app'"
echo "   Restart: ssh ${VM_USER}@${VM_IP} 'sudo docker restart vayucast-app'"
echo "   Stop: ssh ${VM_USER}@${VM_IP} 'sudo docker stop vayucast-app'"
echo ""
echo -e "${BLUE}======================================================================${NC}"
