# VayuCast - Azure VM Deployment Guide

## 🚀 Quick Deployment Steps

### Prerequisites
1. ✅ Azure account with active subscription
2. ✅ Azure CLI installed (`az --version` to check)
3. ✅ Docker installed locally (`docker --version` to check)
4. ✅ Logged in to Azure (`az login`)

---

## Option 1: Automated Deployment (Recommended)

### Step 1: Run the deployment script
```bash
cd /home/user/aq_predictor
./deploy_to_azure.sh
```

The script will:
1. ✅ Build Docker image
2. ✅ Test locally
3. ✅ Login to Azure Container Registry
4. ✅ Push image to ACR
5. ✅ Deploy to your Azure VM
6. ✅ Start the application

### Step 2: Access your application
After deployment completes, access VayuCast at:
```
http://YOUR_VM_IP:8000
```

---

## Option 2: Manual Deployment

### Step 1: Build Docker image
```bash
cd /home/user/aq_predictor
docker build -t vayucast-aqi:1.0.0 .
```

### Step 2: Test locally
```bash
docker run -d -p 8001:8000 --name vayucast-test vayucast-aqi:1.0.0
curl http://localhost:8001/api/health
docker stop vayucast-test && docker rm vayucast-test
```

### Step 3: Login to Azure Container Registry
```bash
az acr login --name vayucastcontainer
```

### Step 4: Tag and push to ACR
```bash
docker tag vayucast-aqi:1.0.0 vayucastcontainer.azurecr.io/vayucast-aqi:1.0.0
docker tag vayucast-aqi:1.0.0 vayucastcontainer.azurecr.io/vayucast-aqi:latest
docker push vayucastcontainer.azurecr.io/vayucast-aqi:1.0.0
docker push vayucastcontainer.azurecr.io/vayucast-aqi:latest
```

### Step 5: Create Azure VM (if not exists)
```bash
# Create VM
az vm create \
  --resource-group vayucastrg \
  --name vayucast-vm \
  --image Ubuntu2204 \
  --size Standard_B2s \
  --admin-username azureuser \
  --generate-ssh-keys \
  --public-ip-sku Standard

# Open port 8000
az vm open-port \
  --resource-group vayucastrg \
  --name vayucast-vm \
  --port 8000 \
  --priority 1000

# Get VM IP
az vm show -d \
  --resource-group vayucastrg \
  --name vayucast-vm \
  --query publicIps -o tsv
```

### Step 6: Deploy to VM
```bash
# Get VM IP (replace with your actual IP)
VM_IP="YOUR_VM_IP"

# SSH to VM
ssh azureuser@$VM_IP

# On VM: Install Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh
sudo usermod -aG docker $USER

# On VM: Login to ACR
ACR_PASSWORD=$(az acr credential show --name vayucastcontainer --query "passwords[0].value" -o tsv)
echo $ACR_PASSWORD | sudo docker login vayucastcontainer.azurecr.io -u vayucastcontainer --password-stdin

# On VM: Pull and run container
sudo docker pull vayucastcontainer.azurecr.io/vayucast-aqi:latest

sudo docker run -d \
  --name vayucast-app \
  --restart unless-stopped \
  -p 8000:8000 \
  vayucastcontainer.azurecr.io/vayucast-aqi:latest

# Check status
sudo docker ps
sudo docker logs vayucast-app
```

### Step 7: Verify deployment
```bash
# Test from VM
curl http://localhost:8000/api/health

# Test from your machine
curl http://$VM_IP:8000/api/health
```

---

## 🔧 Management Commands

### View logs
```bash
ssh azureuser@$VM_IP 'sudo docker logs vayucast-app'
```

### Restart application
```bash
ssh azureuser@$VM_IP 'sudo docker restart vayucast-app'
```

### Stop application
```bash
ssh azureuser@$VM_IP 'sudo docker stop vayucast-app'
```

### Update application
```bash
# Build new version
docker build -t vayucast-aqi:1.0.1 .

# Push to ACR
docker tag vayucast-aqi:1.0.1 vayucastcontainer.azurecr.io/vayucast-aqi:1.0.1
docker push vayucastcontainer.azurecr.io/vayucast-aqi:1.0.1

# Update on VM
ssh azureuser@$VM_IP << 'EOF'
sudo docker pull vayucastcontainer.azurecr.io/vayucast-aqi:1.0.1
sudo docker stop vayucast-app
sudo docker rm vayucast-app
sudo docker run -d \
  --name vayucast-app \
  --restart unless-stopped \
  -p 8000:8000 \
  vayucastcontainer.azurecr.io/vayucast-aqi:1.0.1
EOF
```

---

## 📊 Monitoring

### Check container status
```bash
ssh azureuser@$VM_IP 'sudo docker ps -a'
```

### View resource usage
```bash
ssh azureuser@$VM_IP 'sudo docker stats vayucast-app'
```

### Health check
```bash
curl http://$VM_IP:8000/api/health | jq
```

---

## 🔒 Security (Optional but Recommended)

### 1. Setup HTTPS with Let's Encrypt
```bash
# Install nginx on VM
ssh azureuser@$VM_IP
sudo apt update
sudo apt install nginx certbot python3-certbot-nginx

# Configure nginx reverse proxy
# Edit /etc/nginx/sites-available/vayucast

# Get SSL certificate
sudo certbot --nginx -d yourdomain.com
```

### 2. Enable Azure Firewall
```bash
# Restrict port 8000 to specific IPs
az network nsg rule create \
  --resource-group vayucastrg \
  --nsg-name vayucast-vm-nsg \
  --name Allow-8000 \
  --priority 1000 \
  --source-address-prefixes YOUR_IP/32 \
  --destination-port-ranges 8000 \
  --access Allow \
  --protocol Tcp
```

---

## 💰 Cost Estimation

### VM Cost (Standard_B2s)
- **Size:** 2 vCPUs, 4GB RAM
- **Cost:** ~$30/month (with Azure for Students: FREE for 12 months)
- **Storage:** 30GB Premium SSD included

### Container Registry
- **Basic SKU:** $5/month
- **Storage:** 10GB included
- **With Azure for Students:** FREE

### Total Monthly Cost
- **Regular:** ~$35/month
- **With Azure for Students:** $0/month (12 months FREE)

---

## 🆘 Troubleshooting

### Container won't start
```bash
ssh azureuser@$VM_IP 'sudo docker logs vayucast-app'
```

### Port not accessible
```bash
# Check if port is open
az vm open-port --resource-group vayucastrg --name vayucast-vm --port 8000

# Check firewall on VM
ssh azureuser@$VM_IP 'sudo ufw status'
```

### Image pull fails
```bash
# Re-login to ACR
az acr login --name vayucastcontainer

# Get new credentials
az acr credential show --name vayucastcontainer
```

---

## 📝 Next Steps

After successful deployment:

1. ✅ Test all endpoints
2. ✅ Setup custom domain (optional)
3. ✅ Configure HTTPS (recommended)
4. ✅ Setup monitoring/alerts
5. ✅ Configure backups

---

## 🎉 Success!

Your VayuCast application is now running on Azure!

**Access it at:** http://YOUR_VM_IP:8000

**Enjoy predicting air quality! 🌤️**
