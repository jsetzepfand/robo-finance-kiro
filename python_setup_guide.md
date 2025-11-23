# Python Setup Guide

## The Problem
You're currently using Python 2.7, which is outdated and incompatible with this trading bot. You need Python 3.8 or newer.

## Solution: Install Python 3

### Option 1: Using Homebrew (Recommended for macOS)
```bash
# Install Homebrew if you don't have it
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"

# Install Python 3
brew install python3

# Verify installation
python3 --version  # Should show 3.8+ 
pip3 --version
```

### Option 2: Official Python Installer
1. Go to https://www.python.org/downloads/
2. Download Python 3.11 or 3.12 (latest stable)
3. Run the installer
4. Make sure to check "Add Python to PATH"

### Option 3: Using pyenv (Advanced)
```bash
# Install pyenv
brew install pyenv

# Install Python 3.11
pyenv install 3.11.6
pyenv global 3.11.6

# Add to your shell profile
echo 'export PATH="$HOME/.pyenv/bin:$PATH"' >> ~/.zshrc
echo 'eval "$(pyenv init -)"' >> ~/.zshrc
source ~/.zshrc
```

## After Installing Python 3

### Create a Virtual Environment (Recommended)
```bash
# Create virtual environment
python3 -m venv trading_bot_env

# Activate it
source trading_bot_env/bin/activate  # On macOS/Linux

# Your prompt should change to show (trading_bot_env)
```

### Install Dependencies
```bash
# Make sure you're in the project directory
cd /path/to/your/trading/bot

# Install with Python 3
pip3 install -r requirements.txt

# Or if virtual environment is active:
pip install -r requirements.txt
```

### Run the Bot
```bash
# Use python3 explicitly
python3 web_interface.py

# Or if virtual environment is active:
python web_interface.py
```

## Verify Everything Works
```bash
# Check Python version
python3 --version  # Should be 3.8+

# Test imports
python3 -c "import requests, pandas, numpy, flask; print('All imports successful!')"

# Test Oanda connection (after setting up .env)
python3 -c "
from oanda_client import OandaClient
try:
    client = OandaClient()
    print('Oanda client created successfully')
except Exception as e:
    print(f'Error: {e}')
"
```

## Common Issues

**"python3: command not found"**
- Python 3 isn't installed or not in PATH
- Try `python` instead of `python3`
- Reinstall Python 3 and ensure PATH is set

**"Permission denied"**
- Use `sudo pip3 install` (not recommended)
- Better: use virtual environment as shown above

**Still getting Python 2.7**
- Your system default is Python 2.7
- Always use `python3` and `pip3` explicitly
- Or activate a virtual environment

## Quick Fix Commands
```bash
# If you have Python 3 but pip is still using Python 2:
python3 -m pip install -r requirements.txt

# Force upgrade pip for Python 3:
python3 -m pip install --upgrade pip

# Check which Python pip is using:
pip --version
pip3 --version
```

## Virtual Environment Benefits
- Isolates project dependencies
- Prevents conflicts with system Python
- Easy to delete and recreate if issues arise
- Required for many deployment scenarios

Once you have Python 3.8+ working, the trading bot should install and run without issues!