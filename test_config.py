"""Test script for configuration management"""

import logging
import sys
from src.config import ConfigManager

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)


def main():
    """Test configuration loading and validation"""
    try:
        logger.info("Testing configuration management...")
        
        # Initialize config manager
        config_manager = ConfigManager()
        
        # Load configuration
        config = config_manager.load_config()
        
        # Display loaded configuration
        logger.info("Configuration loaded successfully!")
        logger.info(f"API Base URL: {config.api_base_url}")
        logger.info(f"Symbol: {config.symbol}")
        logger.info(f"Use Max Leverage: {config.use_max_leverage}")
        logger.info(f"Strategy Type: {config.strategy_type}")
        logger.info(f"Log Level: {config.log_level}")
        
        logger.info("\nRisk Configuration:")
        logger.info(f"  Max Position Size: {config.risk.max_position_size_pct * 100}%")
        logger.info(f"  Margin Warning Level: {config.risk.margin_warning_level * 100}%")
        logger.info(f"  Margin Critical Level: {config.risk.margin_critical_level * 100}%")
        logger.info(f"  Stop Loss: {config.risk.stop_loss_pct * 100}%")
        logger.info(f"  Take Profit: {config.risk.take_profit_pct * 100}%")
        
        logger.info("\n✓ Configuration test passed!")
        return 0
        
    except ValueError as e:
        logger.error(f"Configuration error: {e}")
        return 1
    except Exception as e:
        logger.error(f"Unexpected error: {e}", exc_info=True)
        return 1


if __name__ == "__main__":
    sys.exit(main())
