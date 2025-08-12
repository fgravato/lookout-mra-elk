#!/bin/bash

# Lookout MRA to ELK Stack Integration - Installation Script
# =========================================================

set -e  # Exit on any error

echo "🚀 Installing Lookout MRA to ELK Stack Integration Package"
echo "=========================================================="

# Check requirements
echo "📋 Checking requirements..."

# Check Python version
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is required but not installed"
    exit 1
fi

PYTHON_VERSION=$(python3 -c 'import sys; print(".".join(map(str, sys.version_info[:2])))')
echo "✅ Python $PYTHON_VERSION found"

# Check pip
if ! command -v pip3 &> /dev/null; then
    echo "❌ pip3 is required but not installed"
    exit 1
fi

# Install Python dependencies
echo "📦 Installing Python dependencies..."
pip3 install --user requests python-dateutil

# Set up directories
echo "📁 Setting up directories..."

# Create config from sample if it doesn't exist
if [ ! -f "config/.env" ]; then
    cp config/.env.sample config/.env
    echo "📋 Created config/.env from sample - please edit with your settings"
else
    echo "📋 Found existing config/.env - keeping current settings"
fi

# Make scripts executable
echo "🔧 Making scripts executable..."
chmod +x src/lookout_filebeat_integrated.py
chmod +x src/lookout_direct_api_client.py  
chmod +x src/lookout_event_parser.py

# Test installation
echo "🧪 Testing installation..."

# Test Python imports
python3 -c "
try:
    import requests
    import json  
    import datetime
    print('✅ Python dependencies OK')
except ImportError as e:
    print(f'❌ Import error: {e}')
    exit(1)
"

# Test basic functionality
echo "🔍 Testing basic functionality..."
python3 -c "
import sys
sys.path.append('src')
try:
    from lookout_event_parser import LookoutEventParser
    from lookout_direct_api_client import LookoutMRAClient, LookoutFilebeatForwarder
    print('✅ Package imports OK')
except ImportError as e:
    print(f'❌ Package import error: {e}')
    exit(1)
"

echo ""
echo "✅ Installation completed successfully!"
echo ""
echo "📋 Next steps:"
echo "1. Edit config/.env with your Lookout API settings:"
echo "   - LOOKOUT_APPLICATION_KEY (required)"
echo "   - LOOKOUT_ENTERPRISE (required)" 
echo ""
echo "2. Test authentication:"
echo "   python3 src/lookout_filebeat_integrated.py --test-only"
echo ""
echo "3. Run integration:"
echo "   python3 src/lookout_filebeat_integrated.py"
echo ""
echo "📚 Documentation:"
echo "   - README.md - Quick start guide"
echo "   - docs/CONFIGURATION.md - Configuration options"
echo "   - docs/TROUBLESHOOTING.md - Common issues"
echo "   - docs/API_REFERENCE.md - API documentation"
echo ""
echo "🐳 For Docker deployment, see examples/docker-compose.yml"
echo "🔧 For systemd service, see examples/systemd.service"