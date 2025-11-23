# Kraken API Keys - Exact Step-by-Step Guide

## 🔍 Where to Find Your API Keys

### **Step 1: Login to Kraken**
1. Go to: **https://www.kraken.com/**
2. Click **"Sign In"** (top right)
3. Enter your **email** and **password**
4. Complete **2FA** if prompted

### **Step 2: Navigate to API Settings**
Once logged in:
1. Click your **profile icon** (top right corner)
2. Select **"Settings"** from dropdown menu
3. In the left sidebar, click **"API"**
4. You'll see the API management page

### **Step 3: Create New API Key**
1. Click **"Generate New Key"** button
2. You'll see a form with various options

### **Step 4: Configure API Permissions**
**IMPORTANT**: Only check these boxes:

✅ **Query Funds** - Check account balances
✅ **Query Open Orders & Trades** - See current trades  
✅ **Query Closed Orders & Trades** - See trade history
✅ **Query Ledger Entries** - Account activity
✅ **Create & Cancel Orders** - Place and cancel trades
✅ **Modify Orders** - Update existing orders

**NEVER CHECK THESE:**
❌ **Withdraw Funds** - SECURITY RISK!
❌ **Export Data** - Not needed
❌ **WebSockets Token** - Not needed for this bot

### **Step 5: Security Settings**
- **Key Description**: Enter "Trading Bot" or similar
- **Start Time**: Leave blank (immediate access)
- **Expiry Time**: Leave blank (no expiry)
- **Nonce Window**: Leave default

### **Step 6: Generate the Keys**
1. Click **"Generate Key"** button
2. **IMMEDIATELY COPY BOTH KEYS:**
   - **API Key**: Starts with letters (e.g., "abc123...")
   - **Private Key**: Long string with +/= characters

⚠️ **CRITICAL**: The private key is shown **ONLY ONCE**! Copy it immediately!

## 📱 Alternative: Kraken Pro (for Futures)

If you want futures trading (higher leverage):

### **Step 1: Go to Kraken Pro**
1. Visit: **https://pro.kraken.com/**
2. Login with same Kraken credentials

### **Step 2: API Settings**
1. Click **gear icon** (settings)
2. Select **"API Keys"**
3. Click **"Create API Key"**

### **Step 3: Futures Permissions**
Check these for futures:
✅ **General API** - Basic access
✅ **Order Management** - Place/cancel orders
✅ **Funds** - Check balances
❌ **Withdraw** - Never check this!

## 🔑 What Your Keys Look Like

### **API Key Example:**
```
abc123def456ghi789jkl012mno345pqr678stu901vwx234yz
```

### **Private Key Example:**
```
ABCdef123GHI456jkl789MNO012pqr345STU678vwx901YZ234abc567DEF890ghi123JKL456mno789PQR012stu345VWX678yz901ABC234def567GHI890==
```

## 📝 Where to Put Your Keys

### **In Your .env File:**
```bash
# Kraken API Configuration
KRAKEN_API_KEY=your_actual_api_key_here
KRAKEN_PRIVATE_KEY=your_actual_private_key_here

# Optional: For Futures Trading
KRAKEN_FUTURES_API_KEY=your_futures_api_key_here
KRAKEN_FUTURES_PRIVATE_KEY=your_futures_private_key_here

# Trading Configuration
STARTING_CAPITAL=5000
DAILY_PROFIT_TARGET=100
RISK_LEVEL=moderate
```

## 🛡️ Security Checklist

### **Before Generating Keys:**
- ✅ **2FA Enabled** - Google Authenticator or similar
- ✅ **Strong Password** - Unique to Kraken
- ✅ **Secure Email** - Protected email account

### **After Generating Keys:**
- ✅ **Copy immediately** - Private key shown once only
- ✅ **Store securely** - In .env file only
- ✅ **Never share publicly** - Keep private
- ✅ **Test connection** - Verify they work

## 🚨 Common Issues & Solutions

### **"API Key Not Found"**
- **Problem**: Copied key incorrectly
- **Solution**: Regenerate new keys, copy carefully

### **"Invalid Signature"**
- **Problem**: Private key copied wrong
- **Solution**: Check for extra spaces, regenerate if needed

### **"Insufficient Permissions"**
- **Problem**: Wrong permissions selected
- **Solution**: Edit key permissions or create new one

### **"Account Not Verified"**
- **Problem**: Account needs higher verification level
- **Solution**: Complete KYC verification in account settings

## 📞 Need Help?

### **If You Get Stuck:**
1. **Double-check permissions** - Only trading permissions
2. **Copy keys carefully** - No extra spaces
3. **Try regenerating** - Delete old key, create new one
4. **Check account level** - May need verification upgrade

### **Kraken Support:**
- **Help Center**: https://support.kraken.com/
- **Live Chat**: Available in your account
- **Email**: support@kraken.com

## 🎯 Quick Summary

**What you need to do:**
1. **Login to Kraken** → Settings → API
2. **Create new key** with trading permissions only
3. **Copy both keys** immediately
4. **Send them to me** via secure method
5. **Done!** Bot can start trading in 30 minutes

**What I need from you:**
```
KRAKEN_API_KEY=your_key_here
KRAKEN_PRIVATE_KEY=your_private_key_here
STARTING_CAPITAL=5000
```

Ready to get those API keys? The whole process takes about 5 minutes! 🚀