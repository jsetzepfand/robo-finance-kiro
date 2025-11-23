# Project Structure

## Root Level Files
- `config.py` - Centralized configuration management using environment variables
- `oanda_client.py` - Oanda API client wrapper with all trading operations
- `trading_strategy.py` - MomentumStrategy class implementing technical analysis
- `risk_manager.py` - Risk management utilities (currently empty, needs implementation)
- `requirements.txt` - Python dependencies
- `.env.example` - Environment variable template
- `README.md` - Project documentation

## Architecture Patterns

### Configuration Management
- Single `Config` class in `config.py` handles all settings
- Environment-based configuration with sensible defaults
- Separate URLs for practice vs live trading environments

### API Client Pattern
- `OandaClient` class encapsulates all API interactions
- Methods for account info, pricing, orders, and position management
- Consistent error handling and response formatting

### Strategy Pattern
- `MomentumStrategy` class implements trading logic
- Modular design allows for easy strategy swapping
- Technical indicators calculated using numpy for performance

## Code Organization
- Each major component is in its own module
- Clear separation between API client, strategy, and configuration
- Risk management should be implemented as separate concern
- No main execution file present - likely needs `main.py` or similar

## Missing Components
- Main execution/orchestration module
- Proper risk management implementation
- Logging configuration
- Error handling and monitoring utilities