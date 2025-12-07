"""Configuration management for Kraken Derivatives Trading Bot"""

import os
from dataclasses import dataclass, field
from typing import Dict, Optional, Tuple
from dotenv import load_dotenv
import logging

logger = logging.getLogger(__name__)


@dataclass
class RiskConfig:
    """Risk management configuration parameters"""
    max_position_size_pct: float = 0.95  # Use 95% of available margin
    margin_warning_level: float = 0.30  # Warn at 30% margin
    margin_critical_level: float = 0.20  # Auto-reduce at 20% margin
    stop_loss_pct: float = 0.05  # 5% stop loss
    take_profit_pct: float = 0.10  # 10% take profit

    def validate(self) -> bool:
        """Validate risk configuration parameters"""
        errors = []
        
        if not 0 < self.max_position_size_pct <= 1.0:
            errors.append("max_position_size_pct must be between 0 and 1.0")
        
        if not 0 < self.margin_warning_level <= 1.0:
            errors.append("margin_warning_level must be between 0 and 1.0")
        
        if not 0 < self.margin_critical_level <= 1.0:
            errors.append("margin_critical_level must be between 0 and 1.0")
        
        if self.margin_critical_level >= self.margin_warning_level:
            errors.append("margin_critical_level must be less than margin_warning_level")
        
        if not 0 < self.stop_loss_pct <= 1.0:
            errors.append("stop_loss_pct must be between 0 and 1.0")
        
        if not 0 < self.take_profit_pct <= 1.0:
            errors.append("take_profit_pct must be between 0 and 1.0")
        
        if errors:
            for error in errors:
                logger.error(f"Risk config validation error: {error}")
            return False
        
        return True


@dataclass
class Config:
    """Main configuration for the trading bot"""
    # API Configuration
    api_key: str
    api_secret: str
    api_base_url: str = "https://futures.kraken.com"
    
    # Trading Configuration
    symbol: str = "PI_XBTUSD"  # Bitcoin perpetual
    use_max_leverage: bool = True
    
    # Risk Configuration
    risk: RiskConfig = field(default_factory=RiskConfig)
    
    # Strategy Configuration
    strategy_type: str = "momentum"
    strategy_params: Dict = field(default_factory=dict)
    
    # Logging Configuration
    log_level: str = "INFO"
    log_file: str = "trading_bot.log"

    def validate(self) -> bool:
        """Validate all configuration parameters"""
        errors = []
        
        # Validate required fields
        if not self.api_key:
            errors.append("api_key is required")
        
        if not self.api_secret:
            errors.append("api_secret is required")
        
        if not self.api_base_url:
            errors.append("api_base_url is required")
        
        if not self.symbol:
            errors.append("symbol is required")
        
        # Validate log level
        valid_log_levels = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
        if self.log_level.upper() not in valid_log_levels:
            errors.append(f"log_level must be one of {valid_log_levels}")
        
        # Validate strategy type
        valid_strategies = ["momentum", "mean_reversion", "simple"]
        if self.strategy_type not in valid_strategies:
            errors.append(f"strategy_type must be one of {valid_strategies}")
        
        # Validate risk config
        if not self.risk.validate():
            errors.append("risk configuration validation failed")
        
        if errors:
            for error in errors:
                logger.error(f"Config validation error: {error}")
            return False
        
        return True


class ConfigManager:
    """Manages loading and validation of configuration"""
    
    def __init__(self, config_path: Optional[str] = None):
        """
        Initialize ConfigManager
        
        Args:
            config_path: Path to .env file. If None, uses default .env in current directory
        """
        self.config_path = config_path or ".env"
        self._config: Optional[Config] = None
    
    def load_config(self) -> Config:
        """
        Load configuration from environment variables
        
        Returns:
            Config object with all parameters
            
        Raises:
            ValueError: If configuration is invalid or required fields are missing
        """
        # Load environment variables from .env file
        load_dotenv(self.config_path)
        
        logger.info(f"Loading configuration from {self.config_path}")
        
        # Load API credentials
        api_key, api_secret = self.get_api_credentials()
        
        # Load API base URL
        api_base_url = os.getenv("KRAKEN_API_BASE_URL", "https://futures.kraken.com")
        
        # Load trading configuration
        symbol = os.getenv("KRAKEN_SYMBOL", "PI_XBTUSD")
        use_max_leverage = os.getenv("KRAKEN_USE_MAX_LEVERAGE", "true").lower() == "true"
        
        # Load risk configuration
        risk_config = RiskConfig(
            max_position_size_pct=float(os.getenv("RISK_MAX_POSITION_SIZE_PCT", "0.95")),
            margin_warning_level=float(os.getenv("RISK_MARGIN_WARNING_LEVEL", "0.30")),
            margin_critical_level=float(os.getenv("RISK_MARGIN_CRITICAL_LEVEL", "0.20")),
            stop_loss_pct=float(os.getenv("RISK_STOP_LOSS_PCT", "0.05")),
            take_profit_pct=float(os.getenv("RISK_TAKE_PROFIT_PCT", "0.10"))
        )
        
        # Load strategy configuration
        strategy_type = os.getenv("STRATEGY_TYPE", "momentum")
        strategy_params = {}  # Can be extended to load from env or JSON
        
        # Load logging configuration
        log_level = os.getenv("LOG_LEVEL", "INFO")
        log_file = os.getenv("LOG_FILE", "trading_bot.log")
        
        # Create config object
        config = Config(
            api_key=api_key,
            api_secret=api_secret,
            api_base_url=api_base_url,
            symbol=symbol,
            use_max_leverage=use_max_leverage,
            risk=risk_config,
            strategy_type=strategy_type,
            strategy_params=strategy_params,
            log_level=log_level,
            log_file=log_file
        )
        
        # Validate configuration
        if not self.validate_config(config):
            raise ValueError("Configuration validation failed. Check logs for details.")
        
        self._config = config
        logger.info("Configuration loaded and validated successfully")
        
        return config
    
    def get_api_credentials(self) -> Tuple[str, str]:
        """
        Load API credentials from environment variables
        
        Returns:
            Tuple of (api_key, api_secret)
            
        Raises:
            ValueError: If credentials are not found
        """
        api_key = os.getenv("KRAKEN_API_KEY")
        api_secret = os.getenv("KRAKEN_PRIVATE_KEY")
        
        if not api_key:
            raise ValueError("KRAKEN_API_KEY not found in environment variables")
        
        if not api_secret:
            raise ValueError("KRAKEN_PRIVATE_KEY not found in environment variables")
        
        logger.info("API credentials loaded successfully")
        
        return api_key, api_secret
    
    def validate_config(self, config: Config) -> bool:
        """
        Validate configuration object
        
        Args:
            config: Config object to validate
            
        Returns:
            True if valid, False otherwise
        """
        return config.validate()
    
    @property
    def config(self) -> Optional[Config]:
        """Get the loaded configuration"""
        return self._config
