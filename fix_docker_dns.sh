#!/bin/bash

# VayuCast - Fix Docker DNS on Azure VM
# This script fixes the DNS resolution issue that prevents Docker from accessing the internet

set -e

echo "========================================================================"
echo "🔧 Fixing Docker DNS Configuration on Azure VM"
echo "========================================================================"
echo ""

# Check if running with sudo
if [ "$EUID" -ne 0 ]; then 
    echo "❌ This script must be run with sudo"
    echo "Please run: sudo bash fix_docker_dns.sh"
    exit 1
fi

echo "Step 1/5: Creating Docker configuration directory..."
mkdir -p /etc/docker

echo "Step 2/5: Configuring Docker DNS to use Google DNS (8.8.8.8, 8.8.4.4)..."
cat > /etc/docker/daemon.json <<EOF
{
  "dns": ["8.8.8.8", "8.8.4.4"]
}
EOF

echo "✅ DNS configuration written to /etc/docker/daemon.json"
echo ""
cat /etc/docker/daemon.json
echo ""

echo "Step 3/5: Restarting Docker service..."
systemctl restart docker
sleep 5

echo "Step 4/5: Restarting Docker socket..."
systemctl restart docker.socket
systemctl restart docker.service
sleep 3

echo "Step 5/5: Testing DNS resolution inside Docker..."
echo ""
echo "Testing: docker run --rm busybox nslookup google.com"
echo ""

if docker run --rm busybox nslookup google.com > /dev/null 2>&1; then
    echo "✅ SUCCESS! Docker DNS is working correctly!"
    echo ""
    docker run --rm busybox nslookup google.com
    echo ""
    echo "========================================================================"
    echo "🎉 Docker DNS Fix Complete!"
    echo "========================================================================"
    echo ""
    echo "Next steps:"
    echo "1. Clean Docker cache: docker system prune -af"
    echo "2. Run deployment: ./deploy_to_azure.sh"
    echo ""
    echo "Your Docker builds should now work without DNS errors!"
    echo "========================================================================"
    exit 0
else
    echo "❌ DNS test failed. Trying additional fixes..."
    echo ""
    
    # Try restarting one more time
    systemctl stop docker
    sleep 2
    systemctl start docker
    sleep 3
    
    echo "Retrying DNS test..."
    if docker run --rm busybox nslookup google.com; then
        echo "✅ SUCCESS after retry!"
        exit 0
    else
        echo "❌ DNS still not working. Manual intervention may be needed."
        echo ""
        echo "Try these commands manually:"
        echo "  sudo systemctl stop docker"
        echo "  sudo rm /var/lib/docker/network/files/local-kv.db"
        echo "  sudo systemctl start docker"
        exit 1
    fi
fi
