"""Tests for Position Manager functionality"""

import pytest
from datetime import datetime
from src.position.position_manager import PositionManager
from src.models.position import Position, PositionSide


def test_position_creation():
    """Test creating a Position object"""
    position = Position(
        id="pos_1",
        symbol="PI_XBTUSD",
        side=PositionSide.LONG,
        size=100.0,
        entry_price=50000.0,
        current_price=50000.0,
        leverage=10,
        margin_used=500.0
    )
    
    assert position.id == "pos_1"
    assert position.symbol == "PI_XBTUSD"
    assert position.side == PositionSide.LONG
    assert position.size == 100.0
    assert position.entry_price == 50000.0
    assert position.leverage == 10
    assert position.unrealized_pnl == 0.0


def test_position_pnl_calculation_long():
    """Test PnL calculation for long position"""
    position = Position(
        id="pos_1",
        symbol="PI_XBTUSD",
        side=PositionSide.LONG,
        size=100.0,
        entry_price=50000.0,
        current_price=50000.0,
        leverage=10,
        margin_used=500.0
    )
    
    # Price goes up - profit for long
    pnl = position.calculate_pnl(51000.0)
    assert pnl == 100000.0  # (51000 - 50000) * 100
    
    # Price goes down - loss for long
    pnl = position.calculate_pnl(49000.0)
    assert pnl == -100000.0  # (49000 - 50000) * 100


def test_position_pnl_calculation_short():
    """Test PnL calculation for short position"""
    position = Position(
        id="pos_2",
        symbol="PI_XBTUSD",
        side=PositionSide.SHORT,
        size=100.0,
        entry_price=50000.0,
        current_price=50000.0,
        leverage=10,
        margin_used=500.0
    )
    
    # Price goes down - profit for short
    pnl = position.calculate_pnl(49000.0)
    assert pnl == 100000.0  # (50000 - 49000) * 100
    
    # Price goes up - loss for short
    pnl = position.calculate_pnl(51000.0)
    assert pnl == -100000.0  # (50000 - 51000) * 100


def test_position_update_current_price():
    """Test updating position with new mark price"""
    position = Position(
        id="pos_1",
        symbol="PI_XBTUSD",
        side=PositionSide.LONG,
        size=100.0,
        entry_price=50000.0,
        current_price=50000.0,
        leverage=10,
        margin_used=500.0
    )
    
    position.update_current_price(51000.0)
    assert position.current_price == 51000.0
    assert position.unrealized_pnl == 100000.0


def test_position_manager_add_position():
    """Test adding a position to the manager"""
    manager = PositionManager()
    
    position = manager.add_position(
        position_id="pos_1",
        symbol="PI_XBTUSD",
        side="long",
        size=100.0,
        entry_price=50000.0,
        leverage=10,
        margin_used=500.0
    )
    
    assert position.id == "pos_1"
    assert manager.get_position_count() == 1
    assert manager.has_position("pos_1")


def test_position_manager_add_duplicate_position():
    """Test that adding duplicate position raises error"""
    manager = PositionManager()
    
    manager.add_position(
        position_id="pos_1",
        symbol="PI_XBTUSD",
        side="long",
        size=100.0,
        entry_price=50000.0,
        leverage=10,
        margin_used=500.0
    )
    
    with pytest.raises(ValueError, match="already exists"):
        manager.add_position(
            position_id="pos_1",
            symbol="PI_XBTUSD",
            side="short",
            size=50.0,
            entry_price=51000.0,
            leverage=5,
            margin_used=1000.0
        )


def test_position_manager_update_position():
    """Test updating a position with new mark price"""
    manager = PositionManager()
    
    manager.add_position(
        position_id="pos_1",
        symbol="PI_XBTUSD",
        side="long",
        size=100.0,
        entry_price=50000.0,
        leverage=10,
        margin_used=500.0
    )
    
    updated = manager.update_position("pos_1", 51000.0)
    assert updated is not None
    assert updated.current_price == 51000.0
    assert updated.unrealized_pnl == 100000.0


def test_position_manager_remove_position():
    """Test removing a position"""
    manager = PositionManager()
    
    manager.add_position(
        position_id="pos_1",
        symbol="PI_XBTUSD",
        side="long",
        size=100.0,
        entry_price=50000.0,
        leverage=10,
        margin_used=500.0
    )
    
    assert manager.get_position_count() == 1
    
    removed = manager.remove_position("pos_1")
    assert removed is not None
    assert removed.id == "pos_1"
    assert manager.get_position_count() == 0
    assert not manager.has_position("pos_1")


def test_position_manager_get_all_positions():
    """Test getting all positions"""
    manager = PositionManager()
    
    manager.add_position(
        position_id="pos_1",
        symbol="PI_XBTUSD",
        side="long",
        size=100.0,
        entry_price=50000.0,
        leverage=10,
        margin_used=500.0
    )
    
    manager.add_position(
        position_id="pos_2",
        symbol="PI_XBTUSD",
        side="short",
        size=50.0,
        entry_price=51000.0,
        leverage=5,
        margin_used=1000.0
    )
    
    positions = manager.get_all_positions()
    assert len(positions) == 2
    assert positions[0].id in ["pos_1", "pos_2"]
    assert positions[1].id in ["pos_1", "pos_2"]


def test_position_manager_calculate_unrealized_pnl():
    """Test calculating unrealized PnL for a position"""
    manager = PositionManager()
    
    manager.add_position(
        position_id="pos_1",
        symbol="PI_XBTUSD",
        side="long",
        size=100.0,
        entry_price=50000.0,
        leverage=10,
        margin_used=500.0
    )
    
    pnl = manager.calculate_unrealized_pnl("pos_1", 51000.0)
    assert pnl == 100000.0


def test_position_manager_calculate_total_unrealized_pnl():
    """Test calculating total unrealized PnL across all positions"""
    manager = PositionManager()
    
    # Add long position
    manager.add_position(
        position_id="pos_1",
        symbol="PI_XBTUSD",
        side="long",
        size=100.0,
        entry_price=50000.0,
        leverage=10,
        margin_used=500.0
    )
    manager.update_position("pos_1", 51000.0)  # +100,000 PnL
    
    # Add short position
    manager.add_position(
        position_id="pos_2",
        symbol="PI_XBTUSD",
        side="short",
        size=50.0,
        entry_price=51000.0,
        leverage=5,
        margin_used=1000.0
    )
    manager.update_position("pos_2", 50000.0)  # +50,000 PnL
    
    total_pnl = manager.calculate_total_unrealized_pnl()
    assert total_pnl == 150000.0


def test_position_manager_calculate_total_exposure():
    """Test calculating total exposure across all positions"""
    manager = PositionManager()
    
    # Add position 1: 100 contracts @ 50,000 = 5,000,000
    manager.add_position(
        position_id="pos_1",
        symbol="PI_XBTUSD",
        side="long",
        size=100.0,
        entry_price=50000.0,
        leverage=10,
        margin_used=500.0
    )
    
    # Add position 2: 50 contracts @ 51,000 = 2,550,000
    manager.add_position(
        position_id="pos_2",
        symbol="PI_XBTUSD",
        side="short",
        size=50.0,
        entry_price=51000.0,
        leverage=5,
        margin_used=1000.0
    )
    
    total_exposure = manager.calculate_total_exposure()
    # Total = 5,000,000 + 2,550,000 = 7,550,000
    assert total_exposure == 7550000.0


def test_position_manager_calculate_total_margin_used():
    """Test calculating total margin used"""
    manager = PositionManager()
    
    manager.add_position(
        position_id="pos_1",
        symbol="PI_XBTUSD",
        side="long",
        size=100.0,
        entry_price=50000.0,
        leverage=10,
        margin_used=500.0
    )
    
    manager.add_position(
        position_id="pos_2",
        symbol="PI_XBTUSD",
        side="short",
        size=50.0,
        entry_price=51000.0,
        leverage=5,
        margin_used=1000.0
    )
    
    total_margin = manager.calculate_total_margin_used()
    assert total_margin == 1500.0


def test_position_manager_get_positions_summary():
    """Test getting positions summary"""
    manager = PositionManager()
    
    manager.add_position(
        position_id="pos_1",
        symbol="PI_XBTUSD",
        side="long",
        size=100.0,
        entry_price=50000.0,
        leverage=10,
        margin_used=500.0
    )
    manager.update_position("pos_1", 51000.0)
    
    summary = manager.get_positions_summary()
    
    assert summary['total_positions'] == 1
    assert summary['total_exposure'] == 5100000.0
    assert summary['total_margin_used'] == 500.0
    assert summary['total_unrealized_pnl'] == 100000.0
    assert len(summary['positions']) == 1


def test_position_manager_empty_summary():
    """Test getting summary with no positions"""
    manager = PositionManager()
    
    summary = manager.get_positions_summary()
    
    assert summary['total_positions'] == 0
    assert summary['total_exposure'] == 0.0
    assert summary['total_margin_used'] == 0.0
    assert summary['total_unrealized_pnl'] == 0.0
    assert len(summary['positions']) == 0


def test_position_manager_clear_all_positions():
    """Test clearing all positions"""
    manager = PositionManager()
    
    manager.add_position(
        position_id="pos_1",
        symbol="PI_XBTUSD",
        side="long",
        size=100.0,
        entry_price=50000.0,
        leverage=10,
        margin_used=500.0
    )
    
    manager.add_position(
        position_id="pos_2",
        symbol="PI_XBTUSD",
        side="short",
        size=50.0,
        entry_price=51000.0,
        leverage=5,
        margin_used=1000.0
    )
    
    assert manager.get_position_count() == 2
    
    count = manager.clear_all_positions()
    assert count == 2
    assert manager.get_position_count() == 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
