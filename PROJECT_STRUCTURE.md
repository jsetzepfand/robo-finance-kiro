# Kraken Derivatives Trading Bot - Project Structure

## Directory Structure

```
.
├── src/                          # Main source code directory
│   ├── __init__.py
│   ├── config/                   # Configuration management
│   │   ├── __init__.py
│   │   └── config_manager.py    # ConfigManager, Config, RiskConfig
│   ├── api/                      # Kraken Futures API client
│   │   └── __init__.py
│   ├── strategy/                 # Trading strategy implementations
│   │   └── __init__.py
│   ├── risk/                     # Risk management
│   │   └── __init__.py
│   ├── position/                 # Position tracking and management
│   │   └── __init__.py
│   └── models/                   # Data models
│       └── __init__.py
├── .env                          # Environment variables (not in git)
├── .env.example                  # Example environment configuration
├── requirements.txt              # Python dependencies
├── test_config.py               # Configuration test script
└── README.md                     # Main documentation

```

## Configuration Management

The configuration system is implemented in `src/config/config_manager.py` and provides:

### Classes

1. **RiskConfig**: Risk management parameters
   - `max_position_size_pct`: Maximum position size as % of available margin
   - `margin_warning_level`: Margin level that triggers warnings
   - `margin_critical_level`: Margin level that triggers auto-reduction
   - `stop_loss_pct`: Stop loss percentage
   - `take_profit_pct`: Take profit percentage

2. **Config**: Main configuration dataclass
   - API credentials and base URL
   - Trading symbol and leverage settings
   - Risk configuration
   - Strategy configuration
   - Logging configuration

3. **ConfigManager**: Configuration loader and validator
   - `load_config()`: Loads configuration from .env file
   - `get_api_credentials()`: Retrieves API credentials
   - `validate_config()`: Validates all configuration parameters

### Environment Variables

All configuration is loaded from environment variables (see `.env.example`):

- `KRAKEN_API_KEY`: Your Kraken Futures API key
- `KRAKEN_PRIVATE_KEY`: Your Kraken Futures private key
- `KRAKEN_API_BASE_URL`: API base URL (default: https://futures.kraken.com)
- `KRAKEN_SYMBOL`: Trading symbol (default: PI_XBTUSD)
- `KRAKEN_USE_MAX_LEVERAGE`: Use maximum available leverage (default: true)
- `RISK_*`: Risk management parameters
- `STRATEGY_TYPE`: Trading strategy type
- `LOG_LEVEL`: Logging level
- `LOG_FILE`: Log file path

### Usage Example

```python
from src.config import ConfigManager

# Initialize and load configuration
config_manager = ConfigManager()
config = config_manager.load_config()

# Access configuration
print(f"Trading symbol: {config.symbol}")
print(f"Stop loss: {config.risk.stop_loss_pct * 100}%")
```

## Testing Configuration

Run the configuration test script:

```bash
source trading_bot_env/bin/activate
python test_config.py
```

This will validate that:
- Configuration loads correctly from .env
- All required fields are present
- All validation rules pass
- API credentials are accessible

## Next Steps

The following components will be implemented in subsequent tasks:
1. Kraken Futures API client
2. Trading strategy framework
3. Risk management system
4. Position tracking
5. Main trading bot orchestration
