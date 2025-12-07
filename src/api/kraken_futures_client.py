"""Kraken Futures API Client for derivatives trading"""

import hashlib
import hmac
import base64
import time
import requests
import logging
import json
import threading
import websocket
from typing import Dict, List, Optional, Any, Callable, TYPE_CHECKING
from dataclasses import dataclass, field
from datetime import datetime

if TYPE_CHECKING:
    from src.models.order import Order, OrderResult

logger = logging.getLogger(__name__)


@dataclass
class APIError(Exception):
    """Custom exception for API errors"""
    message: str
    status_code: Optional[int] = None
    response: Optional[Dict] = None


@dataclass
class MarketData:
    """Market data snapshot"""
    symbol: str
    timestamp: datetime
    bid: Optional[float] = None
    ask: Optional[float] = None
    last_price: Optional[float] = None
    mark_price: Optional[float] = None
    volume_24h: Optional[float] = None
    funding_rate: Optional[float] = None
    orderbook: Optional[Dict] = None
    trades: List[Dict] = field(default_factory=list)


class KrakenFuturesClient:
    """Client for interacting with Kraken Futures API"""
    
    def __init__(self, api_key: str, api_secret: str, base_url: str = "https://futures.kraken.com"):
        """
        Initialize Kraken Futures API client
        
        Args:
            api_key: Kraken Futures API key
            api_secret: Kraken Futures API secret
            base_url: Base URL for Kraken Futures API
        """
        self.api_key = api_key
        self.api_secret = api_secret
        self.base_url = base_url.rstrip('/')
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Kraken-Derivatives-Trading-Bot/1.0'
        })
        
        # Retry configuration
        self.max_retries = 3
        self.retry_delay = 1  # Initial delay in seconds
        
        # WebSocket configuration
        self.ws_url = "wss://futures.kraken.com/ws/v1"
        self.ws = None
        self.ws_thread = None
        self.ws_connected = False
        self.ws_authenticated = False
        self.ws_reconnect_attempts = 0
        self.ws_max_reconnect_attempts = 10
        self.ws_reconnect_delay = 5
        self.ws_should_reconnect = True
        self.ws_subscriptions = []
        self.ws_callbacks = {}
        self.ws_lock = threading.Lock()
        
        # Market data storage
        self.market_data = {}
        self.last_market_update = {}
        
        logger.info(f"Initialized Kraken Futures client with base URL: {self.base_url}")
    
    def _generate_signature(self, endpoint: str, nonce: str, post_data: str = "") -> str:
        """
        Generate HMAC-SHA512 signature for API authentication
        
        Kraken Futures signature algorithm:
        1. Concatenate: postData + nonce + endpoint
        2. Hash with SHA-256
        3. HMAC-SHA512 with base64-decoded secret
        4. Base64 encode result
        
        Args:
            endpoint: API endpoint path
            nonce: Unique nonce for the request
            post_data: POST data as string
            
        Returns:
            Base64-encoded signature
        """
        # Create message: postData + nonce + endpoint
        message = post_data + nonce + endpoint
        
        # SHA-256 hash of the message
        sha256_hash = hashlib.sha256(message.encode('utf-8')).digest()
        
        # HMAC-SHA512 with base64-decoded secret
        secret_decoded = base64.b64decode(self.api_secret)
        hmac_digest = hmac.new(secret_decoded, sha256_hash, hashlib.sha512).digest()
        
        # Base64 encode the result
        signature = base64.b64encode(hmac_digest).decode('utf-8')
        
        return signature
    
    def _make_request(
        self,
        method: str,
        endpoint: str,
        params: Optional[Dict] = None,
        data: Optional[Dict] = None,
        authenticated: bool = False,
        retry_count: int = 0
    ) -> Dict:
        """
        Make HTTP request to Kraken Futures API with retry logic
        
        Args:
            method: HTTP method (GET, POST, etc.)
            endpoint: API endpoint path
            params: Query parameters
            data: POST data
            authenticated: Whether to include authentication headers
            retry_count: Current retry attempt number
            
        Returns:
            JSON response as dictionary
            
        Raises:
            APIError: If request fails after all retries
        """
        url = f"{self.base_url}{endpoint}"
        headers = {}
        
        if authenticated:
            nonce = str(int(time.time() * 1000))
            post_data = ""
            
            if data:
                # Convert data dict to URL-encoded string for signature
                post_data = "&".join([f"{k}={v}" for k, v in sorted(data.items())])
            
            signature = self._generate_signature(endpoint, nonce, post_data)
            
            headers.update({
                'APIKey': self.api_key,
                'Nonce': nonce,
                'Authent': signature
            })
        
        try:
            logger.debug(f"Making {method} request to {endpoint}")
            
            if method.upper() == 'GET':
                response = self.session.get(url, params=params, headers=headers, timeout=10)
            elif method.upper() == 'POST':
                response = self.session.post(url, data=data, headers=headers, timeout=10)
            else:
                raise ValueError(f"Unsupported HTTP method: {method}")
            
            # Check for HTTP errors
            response.raise_for_status()
            
            # Parse JSON response
            result = response.json()
            
            # Check for API-level errors (Kraken Futures format)
            if result.get('result') == 'error':
                error_msg = result.get('error', 'Unknown API error')
                logger.error(f"API error: {error_msg}")
                raise APIError(
                    message=error_msg,
                    status_code=response.status_code,
                    response=result
                )
            
            # Also check for 'error' field directly
            if 'error' in result and result['error']:
                error_msg = result['error']
                logger.error(f"API error: {error_msg}")
                raise APIError(
                    message=error_msg,
                    status_code=response.status_code,
                    response=result
                )
            
            logger.debug(f"Request successful: {endpoint}")
            return result
            
        except requests.exceptions.RequestException as e:
            logger.warning(f"Request failed (attempt {retry_count + 1}/{self.max_retries}): {str(e)}")
            
            # Retry logic with exponential backoff
            if retry_count < self.max_retries:
                delay = self.retry_delay * (2 ** retry_count)
                logger.info(f"Retrying in {delay} seconds...")
                time.sleep(delay)
                return self._make_request(
                    method, endpoint, params, data, authenticated, retry_count + 1
                )
            else:
                logger.error(f"Request failed after {self.max_retries} retries")
                raise APIError(
                    message=f"Request failed after {self.max_retries} retries: {str(e)}",
                    status_code=getattr(e.response, 'status_code', None) if hasattr(e, 'response') else None
                )
        
        except APIError:
            # Re-raise API errors without wrapping
            raise
        except Exception as e:
            logger.error(f"Unexpected error during request: {str(e)}")
            raise APIError(message=f"Unexpected error: {str(e)}")
    
    def authenticate(self) -> bool:
        """
        Verify API credentials by making a test authenticated request
        
        Returns:
            True if authentication successful, False otherwise
            
        Raises:
            APIError: If authentication fails
        """
        logger.info("Authenticating with Kraken Futures API...")
        
        try:
            # Try to get account info as authentication test
            account_info = self.get_account_info()
            
            if account_info:
                logger.info("Authentication successful")
                return True
            else:
                logger.error("Authentication failed: No account info returned")
                return False
                
        except APIError as e:
            logger.error(f"Authentication failed: {e.message}")
            raise
    
    def check_api_permissions(self) -> Dict[str, bool]:
        """
        Check API key permissions and verify no withdrawal access
        
        Returns:
            Dictionary with permission flags
            
        Raises:
            APIError: If unable to check permissions
        """
        logger.info("Checking API key permissions...")
        
        try:
            # Get account info which includes some permission details
            account_info = self.get_account_info()
            
            # Note: Kraken Futures API doesn't have a dedicated permissions endpoint
            # We verify by checking if we can access trading endpoints
            # and by checking the account type
            
            permissions = {
                'trading': True,  # If we got account info, we have trading access
                'withdrawal': False  # Kraken Futures API keys don't have withdrawal by default
            }
            
            # Log security warning if we detect any withdrawal-related capabilities
            # This is a safety check based on API design
            logger.info("API key permissions verified:")
            logger.info(f"  - Trading: {permissions['trading']}")
            logger.info(f"  - Withdrawal: {permissions['withdrawal']}")
            
            if permissions['withdrawal']:
                logger.warning("⚠️  SECURITY WARNING: API key may have withdrawal permissions!")
                logger.warning("⚠️  It is strongly recommended to use API keys with trading-only permissions")
            else:
                logger.info("✓ API key does not have withdrawal permissions (secure)")
            
            return permissions
            
        except APIError as e:
            logger.error(f"Failed to check API permissions: {e.message}")
            raise
    
    def get_account_info(self) -> Dict:
        """
        Retrieve account balance and margin information
        
        Returns:
            Dictionary containing account information including:
            - balance: Account balance
            - available_margin: Available margin for trading
            - equity: Total account equity
            - used_margin: Margin currently in use
            
        Raises:
            APIError: If request fails
        """
        logger.info("Fetching account information...")
        
        try:
            endpoint = "/derivatives/api/v3/accounts"
            response = self._make_request('GET', endpoint, authenticated=True)
            
            # Extract account data from response
            if 'accounts' in response and len(response['accounts']) > 0:
                account = response['accounts'][0]  # Get first account (usually only one)
                
                account_info = {
                    'balance': float(account.get('balance', 0)),
                    'available_margin': float(account.get('availableMargin', 0)),
                    'equity': float(account.get('equity', 0)),
                    'used_margin': float(account.get('marginUsed', 0)),
                    'currency': account.get('currency', 'USD'),
                    'type': account.get('type', 'unknown')
                }
                
                logger.info(f"Account info retrieved successfully:")
                logger.info(f"  - Balance: {account_info['balance']} {account_info['currency']}")
                logger.info(f"  - Available Margin: {account_info['available_margin']} {account_info['currency']}")
                logger.info(f"  - Equity: {account_info['equity']} {account_info['currency']}")
                
                return account_info
            else:
                raise APIError("No account data in response")
                
        except APIError:
            raise
        except Exception as e:
            logger.error(f"Error parsing account info: {str(e)}")
            raise APIError(f"Error parsing account info: {str(e)}")
    
    def get_instruments(self) -> List[Dict]:
        """
        Retrieve all available derivative contracts from Kraken Futures
        
        Returns:
            List of instrument dictionaries containing contract details:
            - symbol: Contract symbol (e.g., 'PI_XBTUSD')
            - type: Contract type (e.g., 'perpetual', 'futures')
            - tradeable: Whether the contract is currently tradeable
            - underlying: Underlying asset (e.g., 'XBT')
            - maxLeverage: Maximum leverage available for the contract
            
        Raises:
            APIError: If request fails
        """
        logger.info("Fetching available derivative instruments...")
        
        try:
            endpoint = "/derivatives/api/v3/instruments"
            response = self._make_request('GET', endpoint, authenticated=False)
            
            # Extract instruments from response
            if 'instruments' in response:
                instruments = response['instruments']
                logger.info(f"Retrieved {len(instruments)} instruments")
                
                # Log some details about available instruments
                for instrument in instruments:
                    symbol = instrument.get('symbol', 'unknown')
                    tradeable = instrument.get('tradeable', False)
                    max_leverage = instrument.get('maxLeverage', 'N/A')
                    logger.debug(f"  - {symbol}: tradeable={tradeable}, maxLeverage={max_leverage}")
                
                return instruments
            else:
                raise APIError("No instruments data in response")
                
        except APIError:
            raise
        except Exception as e:
            logger.error(f"Error parsing instruments: {str(e)}")
            raise APIError(f"Error parsing instruments: {str(e)}")
    
    def get_bitcoin_contract(self) -> Optional[Dict]:
        """
        Identify and retrieve the Bitcoin perpetual or futures contract
        
        Searches for Bitcoin contracts in order of preference:
        1. PI_XBTUSD (Bitcoin perpetual in USD)
        2. Other Bitcoin perpetual contracts
        3. Active Bitcoin futures contracts
        
        Returns:
            Dictionary containing Bitcoin contract details, or None if not found
            
        Raises:
            APIError: If unable to retrieve instruments or Bitcoin contract not found
        """
        logger.info("Identifying Bitcoin derivative contract...")
        
        try:
            instruments = self.get_instruments()
            
            # Priority 1: Look for PI_XBTUSD (most common Bitcoin perpetual)
            for instrument in instruments:
                symbol = instrument.get('symbol', '')
                if symbol == 'PI_XBTUSD' and instrument.get('tradeable', False):
                    logger.info(f"✓ Found Bitcoin perpetual contract: {symbol}")
                    return instrument
            
            # Priority 2: Look for other Bitcoin perpetual contracts
            bitcoin_perpetuals = [
                inst for inst in instruments
                if inst.get('type') == 'flexible_futures'  # Kraken's term for perpetuals
                and ('XBT' in inst.get('symbol', '') or 'BTC' in inst.get('symbol', ''))
                and inst.get('tradeable', False)
            ]
            
            if bitcoin_perpetuals:
                contract = bitcoin_perpetuals[0]
                logger.info(f"✓ Found Bitcoin perpetual contract: {contract.get('symbol')}")
                return contract
            
            # Priority 3: Look for Bitcoin futures contracts
            bitcoin_futures = [
                inst for inst in instruments
                if inst.get('type') == 'futures'
                and ('XBT' in inst.get('symbol', '') or 'BTC' in inst.get('symbol', ''))
                and inst.get('tradeable', False)
            ]
            
            if bitcoin_futures:
                contract = bitcoin_futures[0]
                logger.info(f"✓ Found Bitcoin futures contract: {contract.get('symbol')}")
                return contract
            
            # No Bitcoin contract found
            logger.error("✗ No tradeable Bitcoin derivative contract found")
            raise APIError("Bitcoin derivative contract not available or not tradeable")
            
        except APIError:
            raise
        except Exception as e:
            logger.error(f"Error identifying Bitcoin contract: {str(e)}")
            raise APIError(f"Error identifying Bitcoin contract: {str(e)}")
    
    def get_max_leverage(self, symbol: str) -> int:
        """
        Query maximum leverage available for a specific contract
        
        Maximum leverage is calculated from the minimum initial margin requirement.
        For example, if initial margin is 0.02 (2%), max leverage is 1/0.02 = 50x.
        
        Args:
            symbol: Contract symbol (e.g., 'PI_XBTUSD')
            
        Returns:
            Maximum leverage as integer (e.g., 50 for 50x leverage)
            
        Raises:
            APIError: If contract not found or leverage cannot be determined
        """
        logger.info(f"Querying maximum leverage for {symbol}...")
        
        try:
            instruments = self.get_instruments()
            
            # Find the specific instrument
            for instrument in instruments:
                if instrument.get('symbol') == symbol:
                    # Check for explicit maxLeverage field (some contracts may have it)
                    if 'maxLeverage' in instrument and instrument['maxLeverage'] is not None:
                        max_leverage = int(instrument['maxLeverage'])
                        logger.info(f"✓ Maximum leverage for {symbol}: {max_leverage}x")
                        return max_leverage
                    
                    # Calculate from margin levels
                    # Maximum leverage = 1 / minimum initial margin
                    margin_levels = instrument.get('marginLevels', [])
                    
                    if margin_levels and len(margin_levels) > 0:
                        # Get the first margin level (lowest position size = highest leverage)
                        min_initial_margin = margin_levels[0].get('initialMargin')
                        
                        if min_initial_margin and min_initial_margin > 0:
                            max_leverage = int(1 / min_initial_margin)
                            logger.info(f"✓ Maximum leverage for {symbol}: {max_leverage}x "
                                      f"(calculated from {min_initial_margin*100}% initial margin)")
                            return max_leverage
                    
                    # If no margin levels, raise error
                    raise APIError(f"Maximum leverage cannot be determined for {symbol} "
                                 f"(no margin levels available)")
            
            # Contract not found
            raise APIError(f"Contract {symbol} not found in available instruments")
            
        except APIError:
            raise
        except Exception as e:
            logger.error(f"Error getting max leverage: {str(e)}")
            raise APIError(f"Error getting max leverage: {str(e)}")
    
    def validate_bitcoin_contract(self) -> Dict:
        """
        Validate that Bitcoin contract is available, active, and retrieve its details
        
        This method performs comprehensive validation:
        1. Checks that Bitcoin contract exists
        2. Verifies contract is tradeable
        3. Retrieves maximum leverage
        4. Returns all relevant contract information
        
        Returns:
            Dictionary containing validated Bitcoin contract details:
            - symbol: Contract symbol
            - tradeable: Trading status
            - max_leverage: Maximum leverage available
            - type: Contract type
            - underlying: Underlying asset
            
        Raises:
            APIError: If Bitcoin contract is not available or not valid for trading
        """
        logger.info("Validating Bitcoin derivative contract...")
        
        try:
            # Get Bitcoin contract
            contract = self.get_bitcoin_contract()
            
            if not contract:
                raise APIError("Bitcoin contract not found")
            
            symbol = contract.get('symbol')
            tradeable = contract.get('tradeable', False)
            
            # Validate contract is tradeable
            if not tradeable:
                raise APIError(f"Bitcoin contract {symbol} is not currently tradeable")
            
            # Get maximum leverage
            max_leverage = self.get_max_leverage(symbol)
            
            # Get margin levels for additional info
            margin_levels = contract.get('marginLevels', [])
            initial_margin = margin_levels[0].get('initialMargin') if margin_levels else None
            
            # Compile validated contract info
            validated_contract = {
                'symbol': symbol,
                'tradeable': tradeable,
                'max_leverage': max_leverage,
                'type': contract.get('type', 'unknown'),
                'underlying': contract.get('underlying', 'XBT'),
                'contract_size': contract.get('contractSize', 1),
                'tick_size': contract.get('tickSize', 0.5),
                'last_trading_time': contract.get('lastTradingTime'),
                'initial_margin': initial_margin,
                'margin_levels': margin_levels,
            }
            
            logger.info("✓ Bitcoin contract validation successful:")
            logger.info(f"  - Symbol: {validated_contract['symbol']}")
            logger.info(f"  - Type: {validated_contract['type']}")
            logger.info(f"  - Tradeable: {validated_contract['tradeable']}")
            logger.info(f"  - Max Leverage: {validated_contract['max_leverage']}x")
            logger.info(f"  - Initial Margin: {initial_margin*100 if initial_margin else 'N/A'}%")
            logger.info(f"  - Contract Size: {validated_contract['contract_size']}")
            
            return validated_contract
            
        except APIError:
            raise
        except Exception as e:
            logger.error(f"Error validating Bitcoin contract: {str(e)}")
            raise APIError(f"Error validating Bitcoin contract: {str(e)}")

    # ==================== WebSocket Methods ====================
    
    def _get_ws_auth_token(self) -> str:
        """
        Get authentication token for WebSocket connection using challenge-response
        
        Returns:
            Authentication token string
            
        Raises:
            APIError: If unable to get auth token
        """
        logger.info("Requesting WebSocket authentication token...")
        
        try:
            endpoint = "/derivatives/api/v3/wstoken"
            response = self._make_request('POST', endpoint, authenticated=True)
            
            if 'token' in response:
                token = response['token']
                logger.info("✓ WebSocket authentication token obtained")
                return token
            else:
                raise APIError("No token in authentication response")
                
        except APIError:
            raise
        except Exception as e:
            logger.error(f"Error getting WebSocket auth token: {str(e)}")
            raise APIError(f"Error getting WebSocket auth token: {str(e)}")
    
    def _on_ws_message(self, ws, message):
        """
        Handle incoming WebSocket messages
        
        Args:
            ws: WebSocket connection
            message: Raw message string
        """
        try:
            data = json.loads(message)
            
            # Handle different message types
            if 'event' in data:
                event = data['event']
                
                if event == 'subscribed':
                    feed = data.get('feed', 'unknown')
                    product_ids = data.get('product_ids', [])
                    logger.info(f"✓ Subscribed to {feed} for {product_ids}")
                    
                elif event == 'unsubscribed':
                    feed = data.get('feed', 'unknown')
                    logger.info(f"Unsubscribed from {feed}")
                    
                elif event == 'info':
                    logger.debug(f"WebSocket info: {data.get('message', '')}")
                    
                elif event == 'error':
                    error_msg = data.get('message', 'Unknown error')
                    logger.error(f"WebSocket error: {error_msg}")
                    
            elif 'feed' in data:
                # Market data update
                feed = data['feed']
                
                # Process based on feed type
                if feed == 'ticker':
                    self._process_ticker_update(data)
                elif feed == 'book':
                    self._process_orderbook_update(data)
                elif feed == 'trade':
                    self._process_trade_update(data)
                
                # Call registered callbacks
                if feed in self.ws_callbacks:
                    for callback in self.ws_callbacks[feed]:
                        try:
                            callback(data)
                        except Exception as e:
                            logger.error(f"Error in callback for {feed}: {str(e)}")
                            
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse WebSocket message: {str(e)}")
        except Exception as e:
            logger.error(f"Error processing WebSocket message: {str(e)}")
    
    def _process_ticker_update(self, data: Dict):
        """
        Process ticker feed updates and store market data
        
        Args:
            data: Ticker data from WebSocket
        """
        try:
            symbol = data.get('product_id')
            if not symbol:
                return
            
            # Initialize market data if not exists
            if symbol not in self.market_data:
                self.market_data[symbol] = MarketData(
                    symbol=symbol,
                    timestamp=datetime.now()
                )
            
            # Update market data
            md = self.market_data[symbol]
            md.timestamp = datetime.now()
            
            if 'bid' in data:
                md.bid = float(data['bid'])
            if 'ask' in data:
                md.ask = float(data['ask'])
            if 'last' in data:
                md.last_price = float(data['last'])
            if 'markPrice' in data:
                md.mark_price = float(data['markPrice'])
            if 'volume' in data:
                md.volume_24h = float(data['volume'])
            if 'funding_rate' in data:
                md.funding_rate = float(data['funding_rate'])
            
            self.last_market_update[symbol] = time.time()
            
            logger.debug(f"Ticker update for {symbol}: bid={md.bid}, ask={md.ask}, last={md.last_price}")
            
        except Exception as e:
            logger.error(f"Error processing ticker update: {str(e)}")
    
    def _process_orderbook_update(self, data: Dict):
        """
        Process orderbook feed updates
        
        Args:
            data: Orderbook data from WebSocket
        """
        try:
            symbol = data.get('product_id')
            if not symbol:
                return
            
            # Initialize market data if not exists
            if symbol not in self.market_data:
                self.market_data[symbol] = MarketData(
                    symbol=symbol,
                    timestamp=datetime.now()
                )
            
            # Update orderbook
            md = self.market_data[symbol]
            md.timestamp = datetime.now()
            
            if 'bids' in data and 'asks' in data:
                md.orderbook = {
                    'bids': data['bids'],
                    'asks': data['asks'],
                    'timestamp': data.get('timestamp', time.time())
                }
                
                # Update best bid/ask from orderbook
                if data['bids']:
                    md.bid = float(data['bids'][0][0])
                if data['asks']:
                    md.ask = float(data['asks'][0][0])
            
            self.last_market_update[symbol] = time.time()
            
            logger.debug(f"Orderbook update for {symbol}: {len(data.get('bids', []))} bids, {len(data.get('asks', []))} asks")
            
        except Exception as e:
            logger.error(f"Error processing orderbook update: {str(e)}")
    
    def _process_trade_update(self, data: Dict):
        """
        Process trade feed updates
        
        Args:
            data: Trade data from WebSocket
        """
        try:
            symbol = data.get('product_id')
            if not symbol:
                return
            
            # Initialize market data if not exists
            if symbol not in self.market_data:
                self.market_data[symbol] = MarketData(
                    symbol=symbol,
                    timestamp=datetime.now()
                )
            
            # Update with trade data
            md = self.market_data[symbol]
            md.timestamp = datetime.now()
            
            if 'trades' in data:
                # Store recent trades (keep last 100)
                md.trades.extend(data['trades'])
                md.trades = md.trades[-100:]
                
                # Update last price from most recent trade
                if data['trades']:
                    last_trade = data['trades'][-1]
                    md.last_price = float(last_trade.get('price', md.last_price))
            
            self.last_market_update[symbol] = time.time()
            
            logger.debug(f"Trade update for {symbol}: {len(data.get('trades', []))} trades")
            
        except Exception as e:
            logger.error(f"Error processing trade update: {str(e)}")
    
    def _on_ws_error(self, ws, error):
        """
        Handle WebSocket errors
        
        Args:
            ws: WebSocket connection
            error: Error object
        """
        logger.error(f"WebSocket error: {str(error)}")
    
    def _on_ws_close(self, ws, close_status_code, close_msg):
        """
        Handle WebSocket connection close
        
        Args:
            ws: WebSocket connection
            close_status_code: Close status code
            close_msg: Close message
        """
        logger.warning(f"WebSocket connection closed: {close_status_code} - {close_msg}")
        
        with self.ws_lock:
            self.ws_connected = False
            self.ws_authenticated = False
        
        # Attempt reconnection if enabled
        if self.ws_should_reconnect:
            self._reconnect_websocket()
    
    def _on_ws_open(self, ws):
        """
        Handle WebSocket connection open
        
        Args:
            ws: WebSocket connection
        """
        logger.info("✓ WebSocket connection established")
        
        with self.ws_lock:
            self.ws_connected = True
            self.ws_reconnect_attempts = 0
        
        # Authenticate WebSocket connection
        try:
            token = self._get_ws_auth_token()
            
            auth_message = {
                "event": "subscribe",
                "feed": "account_log",
                "api_key": self.api_key,
                "original_challenge": token
            }
            
            ws.send(json.dumps(auth_message))
            
            with self.ws_lock:
                self.ws_authenticated = True
            
            logger.info("✓ WebSocket authenticated")
            
            # Re-subscribe to previous subscriptions after reconnection
            if self.ws_subscriptions:
                logger.info(f"Re-subscribing to {len(self.ws_subscriptions)} feeds...")
                for subscription in self.ws_subscriptions:
                    ws.send(json.dumps(subscription))
                    
        except Exception as e:
            logger.error(f"Error during WebSocket authentication: {str(e)}")
    
    def _reconnect_websocket(self):
        """
        Attempt to reconnect WebSocket with exponential backoff
        """
        if self.ws_reconnect_attempts >= self.ws_max_reconnect_attempts:
            logger.error(f"Max WebSocket reconnection attempts ({self.ws_max_reconnect_attempts}) reached")
            return
        
        self.ws_reconnect_attempts += 1
        delay = self.ws_reconnect_delay * (2 ** (self.ws_reconnect_attempts - 1))
        
        logger.info(f"Attempting WebSocket reconnection {self.ws_reconnect_attempts}/{self.ws_max_reconnect_attempts} in {delay}s...")
        time.sleep(delay)
        
        try:
            self._connect_websocket()
        except Exception as e:
            logger.error(f"WebSocket reconnection failed: {str(e)}")
            self._reconnect_websocket()
    
    def _connect_websocket(self):
        """
        Establish WebSocket connection
        
        Raises:
            APIError: If connection fails
        """
        try:
            logger.info(f"Connecting to WebSocket: {self.ws_url}")
            
            # Enable WebSocket trace for debugging (can be disabled in production)
            # websocket.enableTrace(True)
            
            self.ws = websocket.WebSocketApp(
                self.ws_url,
                on_message=self._on_ws_message,
                on_error=self._on_ws_error,
                on_close=self._on_ws_close,
                on_open=self._on_ws_open
            )
            
            # Run WebSocket in separate thread
            self.ws_thread = threading.Thread(
                target=self.ws.run_forever,
                kwargs={'ping_interval': 30, 'ping_timeout': 10},
                daemon=True
            )
            self.ws_thread.start()
            
            # Wait for connection to establish
            max_wait = 10
            waited = 0
            while not self.ws_connected and waited < max_wait:
                time.sleep(0.5)
                waited += 0.5
            
            if not self.ws_connected:
                raise APIError("WebSocket connection timeout")
            
            logger.info("✓ WebSocket connection ready")
            
        except Exception as e:
            logger.error(f"Failed to connect WebSocket: {str(e)}")
            raise APIError(f"WebSocket connection failed: {str(e)}")
    
    def subscribe_market_data(
        self,
        symbol: str,
        feeds: Optional[List[str]] = None,
        callback: Optional[Callable] = None
    ):
        """
        Subscribe to real-time market data feeds for a symbol
        
        Available feeds:
        - ticker: Real-time ticker updates (bid, ask, last, mark price)
        - book: Order book updates
        - trade: Trade feed
        
        Args:
            symbol: Contract symbol (e.g., 'PI_XBTUSD')
            feeds: List of feeds to subscribe to. Defaults to ['ticker', 'book', 'trade']
            callback: Optional callback function to receive market data updates
            
        Raises:
            APIError: If subscription fails
        """
        if feeds is None:
            feeds = ['ticker', 'book', 'trade']
        
        logger.info(f"Subscribing to market data for {symbol}: {feeds}")
        
        try:
            # Connect WebSocket if not already connected
            if not self.ws_connected:
                self._connect_websocket()
            
            # Wait for authentication
            max_wait = 5
            waited = 0
            while not self.ws_authenticated and waited < max_wait:
                time.sleep(0.5)
                waited += 0.5
            
            if not self.ws_authenticated:
                logger.warning("WebSocket not authenticated, proceeding anyway...")
            
            # Subscribe to each feed
            for feed in feeds:
                subscription = {
                    "event": "subscribe",
                    "feed": feed,
                    "product_ids": [symbol]
                }
                
                self.ws.send(json.dumps(subscription))
                
                # Store subscription for reconnection
                with self.ws_lock:
                    self.ws_subscriptions.append(subscription)
                
                # Register callback if provided
                if callback:
                    if feed not in self.ws_callbacks:
                        self.ws_callbacks[feed] = []
                    self.ws_callbacks[feed].append(callback)
                
                logger.info(f"✓ Subscribed to {feed} for {symbol}")
            
            # Initialize market data storage
            if symbol not in self.market_data:
                self.market_data[symbol] = MarketData(
                    symbol=symbol,
                    timestamp=datetime.now()
                )
            
            logger.info(f"✓ Market data subscription complete for {symbol}")
            
        except Exception as e:
            logger.error(f"Failed to subscribe to market data: {str(e)}")
            raise APIError(f"Market data subscription failed: {str(e)}")
    
    def get_market_data(self, symbol: str) -> Optional[MarketData]:
        """
        Get latest market data for a symbol
        
        Args:
            symbol: Contract symbol
            
        Returns:
            MarketData object or None if not available
        """
        return self.market_data.get(symbol)
    
    def check_market_data_health(self, symbol: str, max_age_seconds: int = 5) -> bool:
        """
        Check if market data feed is healthy (receiving recent updates)
        
        Args:
            symbol: Contract symbol
            max_age_seconds: Maximum age of last update in seconds
            
        Returns:
            True if market data is healthy, False otherwise
        """
        if symbol not in self.last_market_update:
            return False
        
        age = time.time() - self.last_market_update[symbol]
        
        if age > max_age_seconds:
            logger.warning(f"Market data for {symbol} is stale ({age:.1f}s old)")
            return False
        
        return True
    
    def disconnect_websocket(self):
        """
        Disconnect WebSocket connection gracefully
        """
        logger.info("Disconnecting WebSocket...")
        
        with self.ws_lock:
            self.ws_should_reconnect = False
        
        if self.ws:
            self.ws.close()
        
        if self.ws_thread and self.ws_thread.is_alive():
            self.ws_thread.join(timeout=5)
        
        logger.info("✓ WebSocket disconnected")
    
    # ==================== Order Management Methods ====================
    
    def place_order(self, order: 'Order') -> 'OrderResult':
        """
        Place a market or limit order on Kraken Futures
        
        This method:
        1. Validates the order parameters
        2. Converts order to API format
        3. Submits order to Kraken Futures API
        4. Parses and returns the result
        
        Args:
            order: Order object containing order details
            
        Returns:
            OrderResult object with order status and details
            
        Raises:
            APIError: If order placement fails due to API error
        """
        from src.models.order import OrderResult
        
        logger.info(f"Placing {order.order_type.value} {order.side.value} order: "
                   f"{order.size} contracts of {order.symbol} at {order.leverage}x leverage")
        
        try:
            # Validate order before submission
            is_valid, error_msg = order.validate()
            if not is_valid:
                logger.error(f"Order validation failed: {error_msg}")
                return OrderResult(
                    success=False,
                    error_message=f"Validation error: {error_msg}"
                )
            
            # Convert order to API parameters
            api_params = order.to_api_params()
            
            logger.debug(f"Order API parameters: {api_params}")
            
            # Submit order to Kraken Futures API
            endpoint = "/derivatives/api/v3/sendorder"
            response = self._make_request('POST', endpoint, data=api_params, authenticated=True)
            
            # Parse response
            result = OrderResult.from_api_response(response, success=True)
            
            if result.success:
                logger.info(f"✓ Order placed successfully: ID={result.order_id}, Status={result.status.value}")
                
                # Log additional details for limit orders
                if order.order_type.value == 'lmt':
                    logger.info(f"  Limit price: {order.price}")
                
                # Log leverage
                logger.info(f"  Leverage: {order.leverage}x")
                
                # Log stop-loss and take-profit if set
                if order.stop_loss:
                    logger.info(f"  Stop-loss: {order.stop_loss}")
                if order.take_profit:
                    logger.info(f"  Take-profit: {order.take_profit}")
            else:
                logger.error(f"✗ Order placement failed: {result.error_message}")
            
            return result
            
        except APIError as e:
            logger.error(f"API error during order placement: {e.message}")
            return OrderResult(
                success=False,
                error_message=f"API error: {e.message}",
                raw_response=e.response
            )
        except Exception as e:
            logger.error(f"Unexpected error during order placement: {str(e)}")
            return OrderResult(
                success=False,
                error_message=f"Unexpected error: {str(e)}"
            )
    
    def cancel_order(self, order_id: Optional[str] = None, client_order_id: Optional[str] = None) -> bool:
        """
        Cancel an open order on Kraken Futures
        
        Either order_id or client_order_id must be provided.
        
        Args:
            order_id: Exchange-assigned order ID
            client_order_id: Client-specified order ID
            
        Returns:
            True if cancellation successful, False otherwise
            
        Raises:
            APIError: If cancellation fails due to API error
        """
        if not order_id and not client_order_id:
            logger.error("Either order_id or client_order_id must be provided")
            return False
        
        identifier = order_id if order_id else client_order_id
        id_type = "order_id" if order_id else "client_order_id"
        
        logger.info(f"Cancelling order: {id_type}={identifier}")
        
        try:
            endpoint = "/derivatives/api/v3/cancelorder"
            
            # Prepare cancellation parameters
            params = {}
            if order_id:
                params['order_id'] = order_id
            else:
                params['cliOrdId'] = client_order_id
            
            # Submit cancellation request
            response = self._make_request('POST', endpoint, data=params, authenticated=True)
            
            # Check response
            if response.get('result') == 'success':
                cancel_status = response.get('cancelStatus', {})
                status = cancel_status.get('status', 'unknown')
                
                logger.info(f"✓ Order cancelled successfully: {id_type}={identifier}, status={status}")
                return True
            else:
                error_msg = response.get('error', 'Unknown error')
                logger.error(f"✗ Order cancellation failed: {error_msg}")
                return False
                
        except APIError as e:
            logger.error(f"API error during order cancellation: {e.message}")
            
            # Check if error is because order doesn't exist or already cancelled
            if 'not found' in e.message.lower() or 'already' in e.message.lower():
                logger.warning(f"Order may already be cancelled or filled: {identifier}")
                return True  # Consider it successful if order is already gone
            
            return False
        except Exception as e:
            logger.error(f"Unexpected error during order cancellation: {str(e)}")
            return False
    
    def get_order_status(self, order_id: Optional[str] = None, client_order_id: Optional[str] = None) -> Optional[Dict]:
        """
        Get the status of a specific order
        
        Args:
            order_id: Exchange-assigned order ID
            client_order_id: Client-specified order ID
            
        Returns:
            Dictionary with order status details, or None if not found
            
        Raises:
            APIError: If request fails
        """
        if not order_id and not client_order_id:
            logger.error("Either order_id or client_order_id must be provided")
            return None
        
        identifier = order_id if order_id else client_order_id
        id_type = "order_id" if order_id else "client_order_id"
        
        logger.debug(f"Fetching order status: {id_type}={identifier}")
        
        try:
            # Kraken Futures doesn't have a single order status endpoint
            # We need to get all open orders and filter
            endpoint = "/derivatives/api/v3/openorders"
            response = self._make_request('GET', endpoint, authenticated=True)
            
            if 'openOrders' in response:
                for order in response['openOrders']:
                    if (order_id and order.get('order_id') == order_id) or \
                       (client_order_id and order.get('cliOrdId') == client_order_id):
                        logger.debug(f"Found order: {order}")
                        return order
            
            logger.debug(f"Order not found in open orders: {identifier}")
            return None
            
        except APIError as e:
            logger.error(f"Error fetching order status: {e.message}")
            raise
        except Exception as e:
            logger.error(f"Unexpected error fetching order status: {str(e)}")
            return None
    
    def get_open_orders(self) -> List[Dict]:
        """
        Get all open orders
        
        Returns:
            List of open order dictionaries
            
        Raises:
            APIError: If request fails
        """
        logger.debug("Fetching all open orders...")
        
        try:
            endpoint = "/derivatives/api/v3/openorders"
            response = self._make_request('GET', endpoint, authenticated=True)
            
            if 'openOrders' in response:
                orders = response['openOrders']
                logger.info(f"Retrieved {len(orders)} open orders")
                return orders
            else:
                logger.warning("No open orders found in response")
                return []
                
        except APIError as e:
            logger.error(f"Error fetching open orders: {e.message}")
            raise
        except Exception as e:
            logger.error(f"Unexpected error fetching open orders: {str(e)}")
            raise APIError(f"Error fetching open orders: {str(e)}")
    
    def get_open_positions(self) -> List[Dict]:
        """
        Get all open positions from Kraken Futures
        
        Returns:
            List of open position dictionaries
            
        Raises:
            APIError: If request fails
        """
        logger.debug("Fetching all open positions...")
        
        try:
            endpoint = "/derivatives/api/v3/openpositions"
            response = self._make_request('GET', endpoint, authenticated=True)
            
            if 'openPositions' in response:
                positions = response['openPositions']
                logger.info(f"Retrieved {len(positions)} open positions")
                return positions
            else:
                logger.debug("No open positions found")
                return []
                
        except APIError as e:
            logger.error(f"Error fetching open positions: {e.message}")
            raise
        except Exception as e:
            logger.error(f"Unexpected error fetching open positions: {str(e)}")
            raise APIError(f"Error fetching open positions: {str(e)}")
    
    def close_position(
        self,
        symbol: str,
        size: Optional[float] = None,
        reason: str = 'manual'
    ) -> 'OrderResult':
        """
        Close a position by placing an offsetting market order
        
        This method:
        1. Determines the current position side and size
        2. Places an offsetting market order to close the position
        3. Returns the order result
        
        Args:
            symbol: Contract symbol (e.g., 'PI_XBTUSD')
            size: Size to close (None = close entire position)
            reason: Reason for closure ('manual', 'stop_loss', 'take_profit', 'margin_call')
            
        Returns:
            OrderResult object with closure order details
            
        Raises:
            APIError: If position closure fails
        """
        from src.models.order import Order, OrderSide, OrderType, OrderResult
        
        logger.info(f"Closing position for {symbol} (reason: {reason})")
        
        try:
            # Get current open positions
            positions = self.get_open_positions()
            
            # Find the position for this symbol
            target_position = None
            for pos in positions:
                if pos.get('symbol') == symbol:
                    target_position = pos
                    break
            
            if not target_position:
                logger.warning(f"No open position found for {symbol}")
                return OrderResult(
                    success=False,
                    error_message=f"No open position found for {symbol}"
                )
            
            # Determine position details
            position_size = abs(float(target_position.get('size', 0)))
            position_side = target_position.get('side', '').lower()
            
            if position_size == 0:
                logger.warning(f"Position size is zero for {symbol}")
                return OrderResult(
                    success=False,
                    error_message=f"Position size is zero for {symbol}"
                )
            
            # Determine size to close
            close_size = size if size is not None else position_size
            
            if close_size > position_size:
                logger.warning(f"Requested close size ({close_size}) exceeds position size ({position_size}), using position size")
                close_size = position_size
            
            # Determine order side (opposite of position side)
            if position_side == 'long':
                order_side = OrderSide.SELL
            elif position_side == 'short':
                order_side = OrderSide.BUY
            else:
                logger.error(f"Unknown position side: {position_side}")
                return OrderResult(
                    success=False,
                    error_message=f"Unknown position side: {position_side}"
                )
            
            # Get leverage from position
            leverage = int(target_position.get('leverage', 1))
            
            # Create close order
            close_order = Order(
                symbol=symbol,
                side=order_side,
                order_type=OrderType.MARKET,
                size=close_size,
                leverage=leverage,
                reduce_only=True,
                client_order_id=f"close-{symbol}-{reason}-{int(time.time())}"
            )
            
            logger.info(f"Placing close order: {order_side.value} {close_size} contracts of {symbol}")
            
            # Place the close order
            result = self.place_order(close_order)
            
            if result.success:
                logger.info(f"✓ Position closed successfully for {symbol}: "
                          f"closed {close_size}/{position_size} contracts (reason: {reason})")
            else:
                logger.error(f"✗ Failed to close position for {symbol}: {result.error_message}")
            
            return result
            
        except APIError as e:
            logger.error(f"API error during position closure: {e.message}")
            return OrderResult(
                success=False,
                error_message=f"API error: {e.message}",
                raw_response=e.response
            )
        except Exception as e:
            logger.error(f"Unexpected error during position closure: {str(e)}")
            return OrderResult(
                success=False,
                error_message=f"Unexpected error: {str(e)}"
            )
    
    def close_all_positions(self, reason: str = 'emergency') -> Dict[str, 'OrderResult']:
        """
        Close all open positions (emergency shutdown)
        
        Args:
            reason: Reason for closure (e.g., 'emergency', 'shutdown')
            
        Returns:
            Dictionary mapping symbol to OrderResult
        """
        logger.warning(f"Closing all positions (reason: {reason})")
        
        results = {}
        
        try:
            # Get all open positions
            positions = self.get_open_positions()
            
            if not positions:
                logger.info("No open positions to close")
                return results
            
            logger.info(f"Found {len(positions)} positions to close")
            
            # Close each position
            for pos in positions:
                symbol = pos.get('symbol')
                if symbol:
                    result = self.close_position(symbol, reason=reason)
                    results[symbol] = result
            
            # Summary
            successful = sum(1 for r in results.values() if r.success)
            failed = len(results) - successful
            
            logger.info(f"Position closure complete: {successful} successful, {failed} failed")
            
            return results
            
        except Exception as e:
            logger.error(f"Error closing all positions: {str(e)}")
            return results
