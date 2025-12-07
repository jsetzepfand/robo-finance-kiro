# Stop-Loss and Take-Profit Architecture

## Component Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                     Trading Bot Main Loop                        │
└────────────────────────┬────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│                  StopLossTakeProfitManager                       │
│                                                                   │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │ Order Creation Phase                                     │   │
│  │  • add_sl_tp_to_order()                                 │   │
│  │  • calculate_stop_loss_price()                          │   │
│  │  • calculate_take_profit_price()                        │   │
│  └─────────────────────────────────────────────────────────┘   │
│                         │                                         │
│                         ▼                                         │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │ Position Monitoring Phase                                │   │
│  │  • check_position_triggers()                            │   │
│  │  • should_trigger_stop_loss()                           │   │
│  │  • should_trigger_take_profit()                         │   │
│  └─────────────────────────────────────────────────────────┘   │
│                         │                                         │
│                         ▼                                         │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │ Position Closure Phase                                   │   │
│  │  • create_close_order()                                 │   │
│  │  • create_stop_loss_order()                             │   │
│  │  • create_take_profit_order()                           │   │
│  └─────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│                   KrakenFuturesClient                            │
│                   • place_order()                                │
│                   • cancel_order()                               │
└─────────────────────────────────────────────────────────────────┘
```

## Workflow Sequence

### 1. Opening a Position with SL/TP

```
User/Strategy
    │
    ├─> Create Order
    │       │
    │       ├─> StopLossTakeProfitManager.add_sl_tp_to_order()
    │       │       │
    │       │       ├─> calculate_stop_loss_price()
    │       │       └─> calculate_take_profit_price()
    │       │
    │       └─> Order (with SL/TP set)
    │
    └─> KrakenFuturesClient.place_order()
            │
            └─> Position Created (with SL/TP tracked)
```

### 2. Monitoring Positions

```
Market Data Update
    │
    ├─> Update Position.current_price
    │
    └─> StopLossTakeProfitManager.check_position_triggers()
            │
            ├─> should_trigger_stop_loss()
            │       │
            │       └─> Compare current_price with stop_loss
            │
            ├─> should_trigger_take_profit()
            │       │
            │       └─> Compare current_price with take_profit
            │
            └─> Return (should_close, reason)
```

### 3. Closing a Position

```
Trigger Detected
    │
    └─> StopLossTakeProfitManager.create_close_order()
            │
            ├─> Determine opposite side (SELL for LONG, BUY for SHORT)
            │
            ├─> Create MARKET order (immediate execution)
            │
            ├─> Set reduce_only=True (safety)
            │
            └─> Return Order
                    │
                    └─> KrakenFuturesClient.place_order()
                            │
                            └─> Position Closed
```

## Data Flow

### Long Position Example

```
Entry: $50,000
SL %: 5%
TP %: 10%

┌──────────────────────────────────────────────────────────┐
│ Order Creation                                            │
├──────────────────────────────────────────────────────────┤
│ Entry Price:      $50,000                                │
│ Stop-Loss:        $47,500  (50000 * 0.95)               │
│ Take-Profit:      $55,000  (50000 * 1.10)               │
└──────────────────────────────────────────────────────────┘
                    │
                    ▼
┌──────────────────────────────────────────────────────────┐
│ Position Monitoring                                       │
├──────────────────────────────────────────────────────────┤
│ Current Price: $48,000                                   │
│ Check SL: 48000 > 47500 ✓ (no trigger)                  │
│ Check TP: 48000 < 55000 ✓ (no trigger)                  │
│ Action: Continue monitoring                              │
└──────────────────────────────────────────────────────────┘
                    │
                    ▼
┌──────────────────────────────────────────────────────────┐
│ Stop-Loss Triggered                                       │
├──────────────────────────────────────────────────────────┤
│ Current Price: $47,000                                   │
│ Check SL: 47000 <= 47500 ✗ (TRIGGER!)                   │
│ Action: Create close order                               │
│   - Side: SELL (opposite of LONG)                       │
│   - Type: MARKET (immediate)                             │
│   - Size: 1.0 (full position)                           │
│   - Reduce Only: True                                    │
└──────────────────────────────────────────────────────────┘
```

### Short Position Example

```
Entry: $50,000
SL %: 5%
TP %: 10%

┌──────────────────────────────────────────────────────────┐
│ Order Creation                                            │
├──────────────────────────────────────────────────────────┤
│ Entry Price:      $50,000                                │
│ Stop-Loss:        $52,500  (50000 * 1.05)               │
│ Take-Profit:      $45,000  (50000 * 0.90)               │
└──────────────────────────────────────────────────────────┘
                    │
                    ▼
┌──────────────────────────────────────────────────────────┐
│ Take-Profit Triggered                                     │
├──────────────────────────────────────────────────────────┤
│ Current Price: $44,000                                   │
│ Check TP: 44000 <= 45000 ✗ (TRIGGER!)                   │
│ Action: Create close order                               │
│   - Side: BUY (opposite of SHORT)                        │
│   - Type: MARKET (immediate)                             │
│   - Size: 1.0 (full position)                           │
│   - Reduce Only: True                                    │
│ Profit: (50000 - 44000) * 1.0 = $6,000                  │
└──────────────────────────────────────────────────────────┘
```

## Key Design Principles

1. **Separation of Concerns**
   - SL/TP logic isolated in dedicated manager
   - Clear interfaces with other components
   - Easy to test and maintain

2. **Safety First**
   - All close orders are reduce-only
   - Validation ensures SL/TP are correctly positioned
   - Stop-loss checked before take-profit (risk priority)

3. **Flexibility**
   - Supports custom percentages per order
   - Works with both long and short positions
   - Can handle multiple positions simultaneously

4. **Transparency**
   - Comprehensive logging at all stages
   - Clear reason codes for closures
   - Audit trail for all SL/TP actions

## Integration Points

### With Order Management
- `add_sl_tp_to_order()` called before placing orders
- SL/TP values stored in Order dataclass
- Validated before submission to exchange

### With Position Management
- SL/TP values transferred to Position on fill
- Position tracks current SL/TP levels
- Updated on position modifications

### With Risk Management
- Uses RiskConfig for default percentages
- Coordinates with margin monitoring
- Provides additional layer of risk control

### With Trading Strategy
- Strategy decides when to open positions
- SL/TP manager handles exit logic
- Clear separation of entry and exit concerns
