"""
Common utility functions for PersonalLiberty application.
Provides cross-platform and PyInstaller-compatible helpers.
"""

import sys
import os
from copy import deepcopy
from pathlib import Path
from datetime import datetime, timedelta
from typing import Optional
from uuid import uuid4

# The hour at which daily counters reset (5 AM = activities can span past midnight)
DAILY_RESET_HOUR = 5
BASE_INVENTORY_CAPACITY = 500
STARTING_COINS = 200


def _legacy_gear_match(item: dict, other: dict) -> bool:
    if item.get("obtained_at") or other.get("obtained_at"):
        return (item.get("obtained_at"), item.get("slot")) == (other.get("obtained_at"), other.get("slot"))
    return all(item.get(key) == other.get(key) for key in ("name", "slot", "rarity"))


def identify_inventory(gear: dict) -> list[dict]:
    """Give legacy items stable identities and keep an owned copy of equipped gear."""
    inventory: list[dict] = gear.setdefault("inventory", [])
    identified = {item["item_id"] for item in inventory if item.get("item_id")}
    for equipped in gear.get("equipped", {}).values():
        if not equipped or equipped.get("item_id") in identified:
            continue
        # Older profiles may identify only one of the two copies. Prefer an
        # exact match before falling back to the identifiers old saves recorded.
        candidates = [item for item in inventory
                      if not (equipped.get("item_id") and item.get("item_id"))
                      and _legacy_gear_match(item, equipped)]
        details = {k: v for k, v in equipped.items() if k != "item_id"}
        owned = next((item for item in candidates if
                      {k: v for k, v in item.items() if k != "item_id"} == details), None)
        if owned is None:
            owned = candidates[0] if candidates else deepcopy(equipped)
            if not candidates:
                # Previous overflow handling could leave the equipped copy alone.
                inventory.append(owned)
        item_id = equipped.get("item_id") or owned.get("item_id") or str(uuid4())
        owned["item_id"] = equipped["item_id"] = item_id
        identified.add(item_id)
    seen = set()
    for item in inventory:
        if not item.get("item_id") or item["item_id"] in seen:
            item["item_id"] = str(uuid4())
        seen.add(item["item_id"])
    return inventory


def trim_inventory(gear: dict, capacity: int) -> None:
    """Evict the oldest unequipped items first, preserving inventory order."""
    inventory = identify_inventory(gear)
    excess = len(inventory) - capacity
    if excess <= 0:
        return
    equipped_ids = {item["item_id"] for item in gear.get("equipped", {}).values() if item}
    evicted = [i for i, item in enumerate(inventory) if item["item_id"] not in equipped_ids][:excess]
    removed = set(evicted)
    inventory[:] = [item for i, item in enumerate(inventory) if i not in removed]


def get_activity_date(dt: Optional[datetime] = None) -> str:
    """
    Get the 'activity date' for daily counters, using a 5 AM cutoff.
    
    This means if it's 2:00 AM, the activity date is still 'yesterday' because
    the user's day hasn't ended yet. The new day starts at 5 AM, not midnight.
    
    This is useful for tracking daily activities like water intake, exercise,
    focus time, etc. that may span past midnight.
    
    Args:
        dt: The datetime to calculate for (defaults to now)
        
    Returns:
        Date string in YYYY-MM-DD format representing the activity day
    """
    if dt is None:
        dt = datetime.now()
    
    # If before 5 AM, treat as previous day's activity
    if dt.hour < DAILY_RESET_HOUR:
        dt = dt - timedelta(days=1)
    
    return dt.strftime("%Y-%m-%d")


def get_activity_day_start(dt: Optional[datetime] = None) -> datetime:
    """
    Get the start of the current 'activity day' (5 AM cutoff).
    
    Args:
        dt: The datetime to calculate for (defaults to now)
        
    Returns:
        datetime representing 5 AM of the current activity day
    """
    if dt is None:
        dt = datetime.now()
    
    if dt.hour < DAILY_RESET_HOUR:
        # Before 5 AM - day started at 5 AM yesterday
        day_start = dt.replace(hour=DAILY_RESET_HOUR, minute=0, second=0, microsecond=0) - timedelta(days=1)
    else:
        # After 5 AM - day started at 5 AM today
        day_start = dt.replace(hour=DAILY_RESET_HOUR, minute=0, second=0, microsecond=0)
    
    return day_start


def get_app_dir() -> Path:
    """Find bundled assets in a source checkout, a wheel, or a frozen app."""
    source_dir = Path(__file__).resolve().parent
    extracted_dir = getattr(sys, "_MEIPASS", None)
    if extracted_dir is not None:
        return Path(extracted_dir)
    wheel_assets = source_dir / "personal_liberty_assets"
    return wheel_assets if wheel_assets.is_dir() else source_dir


def get_app_data_dir() -> Path:
    """Keep installed app data in the user's profile and source data in the checkout."""
    source_dir = Path(__file__).resolve().parent
    if getattr(sys, "frozen", False) or (source_dir / "personal_liberty_assets").is_dir():
        app_data = os.environ.get("APPDATA")
        return (Path(app_data) if app_data else Path.home()) / "PersonalLiberty"
    return source_dir


def get_resource_path(*path_parts) -> Path:
    """
    Get full path to a bundled resource file.
    
    Example:
        icon_path = get_resource_path("icons", "entities", "creature.svg")
        voice_path = get_resource_path("voices", "en_US-lessac-medium.onnx")
    
    Args:
        *path_parts: Path components relative to app directory
        
    Returns:
        Full Path to the resource
    """
    return get_app_dir().joinpath(*path_parts)


def resource_exists(*path_parts) -> bool:
    """
    Check if a bundled resource exists.
    
    Args:
        *path_parts: Path components relative to app directory
        
    Returns:
        True if the resource file exists
    """
    return get_resource_path(*path_parts).exists()
