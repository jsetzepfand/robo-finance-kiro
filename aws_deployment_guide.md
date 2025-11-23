# AWS App Runner Deployment Guide

## Overview

Your trading bot can run on AWS App Runner with the web interface wrapper I've created. This makes it accessible via HTTP endpoints while running the trading logic in the background.

## Deployment Options

### Option 1: Direct from GitHub (Recommended)

1. **Push code to GitHub repository**
2. **Create App Runner service:**
   - Go to AWS App Runner console
   - Click "Create service"
   - Choose "Source code repository"
   - Connect your GitHub repo
   - Use the included `apprunner.yaml` configuration

### Option 2: Container Image

1. **Build and push Docker image:**
   ```bash
   # Build image
   docker build -t oanda-trading-bot .
   
   # Tag for ECR
   docker tag oanda-trading-bot:latest YOUR_ECR_URI:latest
   
   # Push to ECR
   docker push YOUR_ECR_URI:latest
   ```

2. **Create App Runner service from ECR image**

## Environment Variables

Set these in App Runner service configuration:

```
OANDA_API_KEY=your_demo_api_key
OANDA_ACCOUNT_ID=your_demo_account_id
OANDA_ENVIRONMENT=practice
DAILY_PROFIT_TARGET=100
RISK_PER_TRADE=0.02
MAX_DAILY_TRADES=10
```

## Web Interface Endpoints

Once deployed, your bot will have these endpoints:

- `GET /health` - Health check (required by App Runner)
- `GET /status` - Current bot status and daily summary
- `POST /start` - Start the trading bot
- `POST /stop` - Stop the trading bot
- `GET /config` - View current configuration

## Usage Examples

```bash
# Check if bot is running
curl https://your-app-url.region.awsapprunner.com/status

# Start trading
curl -X POST https://your-app-url.region.awsapprunner.com/start

# Stop trading
curl -X POST https://your-app-url.region.awsapprunner.com/stop
```

## Cost Considerations

**App Runner Pricing (approximate):**
- $0.064 per hour for 1 vCPU, 2GB RAM
- ~$46/month for continuous running
- Plus data transfer costs

**Alternative: AWS Lambda + EventBridge**
- Much cheaper for periodic execution
- Run every 5 minutes instead of continuously
- ~$5-10/month

## Important Notes

1. **Data Persistence**: App Runner is stateless
   - Daily trades data will reset on restarts
   - Consider using AWS RDS or DynamoDB for persistence

2. **Security**: 
   - Store API keys in AWS Systems Manager Parameter Store
   - Use IAM roles instead of hardcoded credentials

3. **Monitoring**:
   - App Runner provides basic logs
   - Consider CloudWatch for advanced monitoring

4. **Demo Account Only**:
   - This setup is for demo trading only
   - Never use with real money without proper testing

## Troubleshooting

**Service won't start:**
- Check environment variables are set
- Verify Oanda API credentials
- Check App Runner logs

**Bot stops trading:**
- Check daily profit target reached
- Verify account balance sufficient
- Review trading logs via `/status` endpoint