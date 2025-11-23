#!/usr/bin/env python3
"""
Oanda Robo Trader - Main Entry Point
Automated forex trading bot targeting €100 daily profit
"""

import sys
import logging
from trading_bot import TradingBot

def setup_logging():
    """Configure logging for the application"""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler('trading_bot.log'),
            logging.StreamHandler(sys.stdout)
        ]
    )

def main():
    """Main entry point"""
    setup_logging()
    logger = logging.getLogger(__name__)
    
    logger.info("=" * 50)
    logger.info("OANDA ROBO TRADER STARTING")
    logger.info("Target: €100 daily profit")
    logger.info("=" * 50)
    
    try:
        bot = TradingBot()
        bot.start()
    except KeyboardInterrupt:
        logger.info("Bot stopped by user")
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()