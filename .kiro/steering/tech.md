# Technology Stack

## Core Technologies
- **Python 3.x** - Primary programming language
- **Oanda REST API v3** - Forex trading platform integration
- **Environment-based configuration** - Using python-dotenv for settings management

## Key Dependencies
- `requests==2.31.0` - HTTP client for API communication
- `python-dotenv==1.0.0` - Environment variable management
- `pandas==2.1.4` - Data manipulation and analysis
- `numpy==1.24.3` - Numerical computations for indicators
- `schedule==1.2.0` - Task scheduling (likely for automated trading)

## Development Setup
```bash
# Install dependencies
pip install -r requirements.txt

# Copy environment template
cp .env.example .env
# Edit .env with your Oanda API credentials
```

## Configuration
- Environment variables are managed through `.env` file
- API keys and trading parameters are configurable
- Supports both practice and live trading environments
- All sensitive data should be kept in `.env` (never commit this file)

## API Integration
- Uses Oanda REST API v3 for all trading operations
- Implements proper authentication with Bearer tokens
- Handles account info, pricing, orders, and position management