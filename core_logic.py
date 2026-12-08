"""
Core logic for Personal Liberty - Website Blocker
Separated from UI for better architecture.
"""

from __future__ import annotations

import os
import sys
import json
import ctypes
import subprocess
import re
import uuid
import logging
import math
import tempfile
import shutil
import threading
from contextlib import contextmanager
from io import StringIO
from ipaddress import ip_address
from typing import Iterator
from typing import TYPE_CHECKING, Any, Callable, Dict, Optional, TypedDict
from urllib.parse import urlsplit

try:
    import bcrypt
except ImportError:
    bcrypt = None  # type: ignore[assignment]

from pathlib import Path
from datetime import datetime, timedelta
from app_utils import STARTING_COINS, get_app_data_dir
from user_manager import UserManager

if TYPE_CHECKING:
    from bypass_logger import BypassLogger as BypassLoggerType
    from gamification import _LuckPerks

# Setup logger
logger = logging.getLogger(__name__)

# Import AI modules
try:
    from productivity_ai import ProductivityAnalyzer as _ProductivityAnalyzer  # noqa: F401
    from productivity_ai import GamificationEngine as _GamificationEngine  # noqa: F401
    from productivity_ai import FocusGoals as _FocusGoals  # noqa: F401
    AI_AVAILABLE = True
except ImportError:
    AI_AVAILABLE = False
    logger.warning("AI features not available - productivity_ai.py not found")

# GPU-accelerated local AI removed (was experimental, added ~3GB to app size)
# The heavy ML libraries (torch, transformers, sentence-transformers) are no longer bundled.
LOCAL_AI_AVAILABLE = False

# Import bypass logger
BypassLogger: type[BypassLoggerType] | None = None
get_bypass_logger: Callable[[], BypassLoggerType] | None = None
create_bypass_logger_for_user: Callable[[Path], BypassLoggerType] | None = None
try:
    from bypass_logger import BypassLogger as _BypassLogger
    from bypass_logger import create_bypass_logger_for_user as _create_bypass_logger
    from bypass_logger import get_bypass_logger as _get_bypass_logger

    BypassLogger = _BypassLogger
    get_bypass_logger = _get_bypass_logger
    create_bypass_logger_for_user = _create_bypass_logger
    BYPASS_LOGGER_AVAILABLE = True
except ImportError:
    BYPASS_LOGGER_AVAILABLE = False
    logger.info("Bypass logger not available")

# Import gamification hero management (optional)
_ensure_hero_structure: Callable[[dict[str, Any]], dict[str, Any]] | None = None
_get_entity_luck_perks: Callable[[dict[str, Any]], _LuckPerks] | None = None
_recover_unscored_sleep_entries: Callable[[list, str, Optional[int], Optional[int]], None] | None = None
try:
    from gamification import ensure_hero_structure, get_entity_luck_perks, recover_unscored_sleep_entries

    _ensure_hero_structure = ensure_hero_structure
    _get_entity_luck_perks = get_entity_luck_perks
    _recover_unscored_sleep_entries = recover_unscored_sleep_entries
    HERO_MANAGEMENT_AVAILABLE = True
except ImportError:
    HERO_MANAGEMENT_AVAILABLE = False

# Windows hosts file path
system_root = os.environ.get('SystemRoot', r'C:\Windows')
HOSTS_PATH = os.path.join(system_root, r"System32\drivers\etc\hosts")
REDIRECT_IP = "127.0.0.1"
MARKER_START = "# === Personal Liberty BLOCK START ==="
MARKER_END = "# === Personal Liberty BLOCK END ==="
SESSION_MARKER = "# Personal Liberty session: "
OWNER_MARKER = "# Personal Liberty owner: "
HOSTS_MUTEX_NAME = r"Global\PersonalLiberty_HostsTransaction"
_local_hosts_lock = threading.RLock()


@contextmanager
def _hosts_transaction() -> Iterator[None]:
    """Serialize hosts edits and their recovery records, including cleanup_hosts.ps1."""
    if sys.platform != "win32":
        with _local_hosts_lock:
            yield
        return

    from ctypes import wintypes

    api = ctypes.WinDLL("kernel32", use_last_error=True)
    api.CreateMutexW.argtypes = [wintypes.LPVOID, wintypes.BOOL, wintypes.LPCWSTR]
    api.CreateMutexW.restype = wintypes.HANDLE
    api.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    api.WaitForSingleObject.restype = wintypes.DWORD
    api.ReleaseMutex.argtypes = api.CloseHandle.argtypes = [wintypes.HANDLE]
    handle = api.CreateMutexW(None, False, HOSTS_MUTEX_NAME)
    if not handle:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        result = api.WaitForSingleObject(handle, 3000)
        if result == 0x102:  # WAIT_TIMEOUT
            raise OSError("Another hosts update is in progress. Please retry.")
        if result not in (0, 0x80):  # WAIT_OBJECT_0 / WAIT_ABANDONED
            raise ctypes.WinError(ctypes.get_last_error())
        try:
            yield
        finally:
            api.ReleaseMutex(handle)
    finally:
        api.CloseHandle(handle)


def _strip_managed_lines(text: str, owner: Optional[str] = None,
                         owners: Optional[dict[str, tuple[int, str]]] = None) -> str:
    """Drop complete managed sections, retaining every other line verbatim."""
    retained: list[str] = []
    section: list[str] = []
    bom = "\ufeff" if text.startswith("\ufeff") else ""
    for line in StringIO(text[len(bom):], newline=""):
        marker = line.rstrip("\r\n")
        if marker == MARKER_START and not section:
            section.append(line)
        elif marker == MARKER_END and section:
            session = ""
            if len(section) >= 2 and section[1].startswith(SESSION_MARKER):
                session = section[1][len(SESSION_MARKER):].strip()
            if owners is not None and session and len(section) >= 3 and section[2].startswith(OWNER_MARKER):
                pid, _, started = section[2][len(OWNER_MARKER):].strip().partition(" ")
                if pid.isascii() and pid.isdecimal() and len(pid) <= 10:
                    owners[session] = int(pid), started
            if owner and session != owner:
                retained.extend(section)
                retained.append(line)
            section.clear()
        elif marker in (MARKER_START, MARKER_END):
            raise OSError("The hosts file contains mismatched Personal Liberty markers.")
        elif section:
            section.append(line)
        else:
            retained.append(line)
    if section:
        raise OSError("The hosts file contains an incomplete Personal Liberty block.")
    return bom + "".join(retained)


def _clean_hosts_bytes(raw: bytes, owner: Optional[str] = None,
                       owners: Optional[dict[str, tuple[int, str]]] = None) -> bytes:
    # Older releases could append ASCII entries to a UTF-16 file. Remove those
    # first, then handle sections that an external editor converted to UTF-16.
    clean = raw
    if MARKER_START.encode() in raw or MARKER_END.encode() in raw:
        clean = _strip_managed_lines(raw.decode("utf-8", "surrogateescape"), owner, owners).encode("utf-8", "surrogateescape")
    if clean.startswith((b"\xff\xfe", b"\xfe\xff")):
        encoding = "utf-16-le" if clean.startswith(b"\xff\xfe") else "utf-16-be"
        if any(marker.encode(encoding) in clean for marker in (MARKER_START, MARKER_END)):
            try:
                clean = _strip_managed_lines(clean.decode(encoding), owner, owners).encode(encoding)
            except UnicodeError as error:
                raise OSError("The hosts file has invalid UTF-16 data.") from error
    return clean

# Config file paths
APP_DIR = get_app_data_dir()
APP_DIR.mkdir(parents=True, exist_ok=True)

CONFIG_PATH = APP_DIR / "config.json"
STATS_PATH = APP_DIR / "stats.json"
GOALS_PATH = APP_DIR / "goals.json"
SESSION_STATE_PATH = APP_DIR / ".session_state.json"  # Crash recovery file

# Schema version for config migrations
# Increment when config structure changes in a breaking way
CONFIG_SCHEMA_VERSION = 2

# Auto-backup settings
MAX_AUTO_BACKUPS = 5  # Keep this many periodic backups


def ensure_backup_dir(user_dir: Optional[Path] = None) -> Path:
    """Ensure backup directory exists and return its path."""
    base = user_dir if user_dir else APP_DIR
    backup_dir = base / "backups"
    backup_dir.mkdir(parents=True, exist_ok=True)
    return backup_dir


def create_auto_backup(config_path: Path, backup_dir: Path, prefix: str = "auto") -> Optional[Path]:
    """
    Create an automatic backup of the config file.
    
    Returns the path to the backup file, or None if backup failed.
    Automatically removes old backups to keep only MAX_AUTO_BACKUPS.
    """
    if not config_path.exists():
        return None
    
    try:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_path = backup_dir / f"{prefix}_config_{timestamp}.json"
        shutil.copy2(config_path, backup_path)
        
        # Cleanup old backups - keep only MAX_AUTO_BACKUPS
        backups = sorted(
            backup_dir.glob(f"{prefix}_config_*.json"),
            key=lambda p: p.stat().st_mtime,
            reverse=True
        )
        for old_backup in backups[MAX_AUTO_BACKUPS:]:
            try:
                old_backup.unlink()
            except OSError:
                pass
        
        logger.info(f"Created auto-backup: {backup_path.name}")
        return backup_path
    except (IOError, OSError) as e:
        logger.warning(f"Failed to create auto-backup: {e}")
        return None


class BackupInfo(TypedDict):
    path: Path
    name: str
    date: datetime
    size: int


def get_available_backups(backup_dir: Path) -> list[BackupInfo]:
    """Get list of available backups sorted by date (newest first)."""
    backups: list[BackupInfo] = []
    try:
        for backup_file in backup_dir.glob("*_config_*.json"):
            try:
                stat = backup_file.stat()
                backups.append({
                    "path": backup_file,
                    "name": backup_file.name,
                    "date": datetime.fromtimestamp(stat.st_mtime),
                    "size": stat.st_size,
                })
            except OSError:
                continue
        backups.sort(key=lambda x: x["date"], reverse=True)
    except OSError:
        pass
    return backups


def atomic_write_json(filepath: Path, data: object) -> None:
    """
    Atomically write JSON data to a file.
    
    Writes to a temporary file first, then renames to target path.
    This prevents data corruption if the app crashes mid-write.
    """
    # Create temp file in the same directory (to ensure same filesystem for rename)
    fd, temp_path = tempfile.mkstemp(
        suffix='.tmp',
        prefix=filepath.stem + '_',
        dir=filepath.parent
    )
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2)
        os.replace(temp_path, filepath)
    except Exception:
        # Clean up temp file on error
        try:
            os.unlink(temp_path)
        except OSError:
            pass
        raise


# Website categories with common distracting sites
SITE_CATEGORIES = {
    "Social Media": [
        "facebook.com", "www.facebook.com",
        "twitter.com", "www.twitter.com", "x.com", "www.x.com",
        "instagram.com", "www.instagram.com",
        "tiktok.com", "www.tiktok.com",
        "snapchat.com", "www.snapchat.com",
        "linkedin.com", "www.linkedin.com",
        "pinterest.com", "www.pinterest.com",
    ],
    "Video Streaming": [
        "youtube.com", "www.youtube.com",
        "netflix.com", "www.netflix.com",
        "hulu.com", "www.hulu.com",
        "disneyplus.com", "www.disneyplus.com",
        "max.com", "www.max.com",
        "primevideo.com", "www.primevideo.com",
        "twitch.tv", "www.twitch.tv",
        "vimeo.com", "www.vimeo.com",
    ],
    "Gaming": [
        "store.steampowered.com", "steampowered.com",
        "epicgames.com", "www.epicgames.com",
        "roblox.com", "www.roblox.com",
        "itch.io", "www.itch.io",
    ],
    "News & Forums": [
        "reddit.com", "www.reddit.com", "old.reddit.com",
        "news.ycombinator.com",
        "9gag.com", "www.9gag.com",
        "imgur.com", "www.imgur.com",
    ],
    "Shopping": [
        "amazon.com", "www.amazon.com",
        "ebay.com", "www.ebay.com",
        "aliexpress.com", "www.aliexpress.com",
        "etsy.com", "www.etsy.com",
    ],
}


class BlockMode:
    """Blocking mode constants"""
    NORMAL = "normal"
    STRICT = "strict"
    POMODORO = "pomodoro"
    SCHEDULED = "scheduled"
    HARDCORE = "hardcore"


class EnforcementMode:
    """Enforcement level for blocking - how aggressively sites are blocked"""
    FULL = "full"      # Uses hosts file - requires admin, fully blocks sites
    LIGHT = "light"    # Monitor-only mode - no admin needed, just notifications


class BlockerCore:
    """Core blocking engine with enhanced features"""

    _SESSION_COUNTERS = ("sessions_completed", "sessions_cancelled", "best_streak", "streak_days",
                         "early_sessions", "night_sessions", "strict_sessions", "pomodoro_sessions")

    def __init__(self, username: Optional[str] = None):
        # Initialize paths
        self.user_manager = UserManager(APP_DIR)
        self.username = username  # Store for later validation
        self.user_dir: Optional[Path]
        
        if username:
            try:
                self.user_dir = self.user_manager.get_user_dir(username)
                self.user_dir.mkdir(parents=True, exist_ok=True)
                self.config_path = self.user_dir / "config.json"
                self.stats_path = self.user_dir / "stats.json"
                self.goals_path = self.user_dir / "goals.json"
                self.session_state_path = self.user_dir / ".session_state.json"
            except (ValueError, OSError) as e:
                logger.error(f"Failed to initialize user profile '{username}': {e}")
                raise RuntimeError(f"Cannot initialize user profile '{username}'. The user directory may have been deleted or is inaccessible.") from e
        else:
            self.user_dir = None
            self.config_path = CONFIG_PATH
            self.stats_path = STATS_PATH
            self.goals_path = GOALS_PATH
            self.session_state_path = SESSION_STATE_PATH

        self.blacklist: list[str] = []
        self.whitelist: list[str] = []
        self.categories_enabled: dict[str, bool] = {}
        self.is_blocking = False
        self.end_time = None
        self.mode = BlockMode.NORMAL
        self.active_enforcement_mode: Optional[str] = None
        self.password_hash: Optional[str] = None
        self.session_id: Optional[str] = None

        # Pomodoro settings
        self.pomodoro_work: int | float = 25
        self.pomodoro_break: int | float = 5
        self.pomodoro_long_break: int | float = 15
        self.pomodoro_sessions_before_long = 4
        self.pomodoro_current_session = 0
        self.is_break = False
        self.last_session_mode = BlockMode.NORMAL
        self.last_session_duration = 25
        self.last_notify_mode = "both"

        # Schedule
        self.schedules: list[dict[str, Any]] = []
        
        # Priorities (My Priorities feature)
        self.priorities: list[dict[str, Any]] = []
        self.show_priorities_on_startup = False
        self.ask_priority_on_session_start = True  # Ask which priority to work on when starting
        self.priority_checkin_enabled = False
        self.priority_checkin_interval: int | float = 30  # minutes
        
        # UI preferences
        self.minimize_to_tray = True  # Close button minimizes to tray
        self.notify_on_complete = True  # Notify when session ends
        self.toggle_hotkey = ""  # Global hotkey for show/hide window
        self.startup_sound_enabled = True  # Play sound when app starts minimized
        self.lottery_sound_enabled = True  # Play win/lose sounds after lottery animations
        
        # Enforcement mode: "full" (hosts file) or "light" (monitor + notifications only)
        self.enforcement_mode = EnforcementMode.FULL
        
        # System permission preferences (for "Don't ask again" dialogs)
        self.system_permissions: dict[str, bool] = {}  # Dict of action -> True/False
        
        # ADHD Buster gamification
        self.adhd_buster: dict[str, Any] = {"inventory": [], "equipped": {}, "coins": STARTING_COINS}
        
        # Weight tracking
        self.weight_entries: list[dict[str, Any]] = []  # List of {"date": "YYYY-MM-DD", "weight": float, "note": str}
        self.weight_unit = "kg"  # or "lbs"
        self.weight_goal = None  # Target weight
        self.weight_milestones: list[str] = []  # List of achieved milestone IDs
        self.weight_height = None  # Height in cm for BMI calculation
        self.weight_reminder_enabled = False  # Daily reminder
        self.weight_reminder_time = "08:00"  # Reminder time HH:MM
        self.weight_last_reminder_date = None  # Last reminder shown
        
        # User profile for age/sex-specific norms
        self.user_birth_year: Optional[int] = None  # Year of birth (e.g., 2010)
        self.user_birth_month: Optional[int] = None  # Month of birth (1-12)
        self.user_gender = None  # "M" or "F"
        
        # Activity tracking
        self.activity_entries: list[dict[str, Any]] = []  # List of {"date": "YYYY-MM-DD", "duration": int, "activity_type": str, "intensity": str, "note": str}
        self.activity_milestones: list[str] = []  # List of achieved milestone IDs
        self.activity_reminder_enabled = False  # Daily reminder
        self.activity_reminder_time = "18:00"  # Reminder time HH:MM
        self.activity_last_reminder_date = None  # Last reminder shown
        
        # Sleep tracking
        self.sleep_entries: list[dict[str, Any]] = []  # List of {"date": "YYYY-MM-DD", "sleep_hours": float, "bedtime": "HH:MM", "wake_time": "HH:MM", "quality": str, "disruptions": list, "score": int, "note": str}
        self.sleep_milestones: list[str] = []  # List of achieved milestone IDs
        self.sleep_chronotype = "moderate"  # early_bird, moderate, night_owl
        self.sleep_reminder_enabled = False  # Daily reminder
        self.sleep_reminder_time = "21:00"  # Reminder time HH:MM (bedtime reminder)
        self.sleep_last_reminder_date = None  # Last reminder shown
        
        # Hydration tracking
        self.water_entries: list[dict[str, Any]] = []  # List of {"date": "YYYY-MM-DD", "time": "HH:MM", "glasses": 1}
        self.water_reminder_enabled = False  # Periodic hydration reminder
        self.water_reminder_interval: int | float = 60  # Minutes between reminders
        self.water_last_reminder_time = None  # Last reminder timestamp
        self.water_lottery_attempts = 0  # Cumulative lottery rolls (win chance +1% per attempt)
        
        # Eye & Breath tracking
        self.eye_reminder_enabled = False  # Periodic eye routine reminder
        self.eye_reminder_interval: int | float = 60  # Minutes between reminders (default 1 hour)
        self.eye_last_reminder_time = None  # Last reminder timestamp
        
        # Developer mode (hidden by default)
        self.dev_mode_enabled = False
        self._unmodeled_config: dict[str, Any] = {}

        # Statistics
        self.stats = self._default_stats()
        
        # Bypass logger - use per-user storage for privacy
        self.bypass_logger: BypassLoggerType | None = None
        if BYPASS_LOGGER_AVAILABLE:
            if self.user_dir and create_bypass_logger_for_user is not None:
                # User-specific bypass logger for privacy isolation
                self.bypass_logger = create_bypass_logger_for_user(self.user_dir)
            elif get_bypass_logger is not None:
                # Fallback to global singleton
                self.bypass_logger = get_bypass_logger()

        self.load_config()
        self.load_stats()

    def _default_stats(self) -> Dict[str, Any]:
        return {
            "total_focus_time": 0,
            "sessions_completed": 0,
            "sessions_cancelled": 0,
            "daily_stats": {},
            "streak_days": 0,
            "last_session_date": None,
            "best_streak": 0,
            "shutdown_times": [],  # List of {timestamp, type} when computer shuts down
            "startup_times": [],   # List of {timestamp} when app starts
        }

    @staticmethod
    def _custom_blacklist(config: dict) -> list[str]:
        sites = config.get("blacklist", [])
        if not isinstance(sites, list) or not all(isinstance(site, str) for site in sites):
            raise ValueError("Invalid blacklist in profile settings.")
        if config.get("_schema_version") in (None, 1):
            # Old profiles were initialized with every built-in site on the custom list.
            # Preserve partial lists, which may contain deliberately selected overrides.
            built_in = {site for category in SITE_CATEGORIES.values() for site in category}
            if built_in.issubset(sites):
                return [site for site in sites if site not in built_in]
        return sites

    @staticmethod
    def _pomodoro_minutes(value: object, default: int, maximum: int) -> int | float:
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0 < value <= maximum:
            return default
        return int(value) if int(value) == value else value

    def load_config(self, *, strict: bool = False) -> None:
        """Load configuration, propagating read failures during backup restore."""

        def tracking_rows(document: dict, key: str) -> list:
            rows = document.get(key)
            return rows if isinstance(rows, list) else []

        if strict or self.config_path.exists():
            try:
                with open(self.config_path, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                    if not isinstance(config, dict):
                        raise ValueError("Expected a JSON object in profile settings.")
                    self.blacklist = self._normalized_rules(self._custom_blacklist(config))
                    self.whitelist = self._normalized_rules(config.get('whitelist', []))
                    # Merge loaded categories with current defaults (for new categories)
                    default_categories = {cat: True for cat in SITE_CATEGORIES}
                    loaded_categories = config.get('categories_enabled', {})
                    if not isinstance(loaded_categories, dict):
                        loaded_categories = {}
                    self.categories_enabled = {
                        **default_categories,
                        **{name: enabled for name, enabled in loaded_categories.items()
                           if name in SITE_CATEGORIES and isinstance(enabled, bool)},
                    }
                    self.password_hash = config.get('password_hash')
                    # Validate numeric config values to prevent crashes from corrupted config
                    self.pomodoro_work = self._pomodoro_minutes(config.get('pomodoro_work'), 25, 120)
                    self.pomodoro_break = self._pomodoro_minutes(config.get('pomodoro_break'), 5, 60)
                    self.pomodoro_long_break = self._pomodoro_minutes(config.get('pomodoro_long_break'), 15, 60)
                    mode = config.get('last_session_mode')
                    timer_modes = (BlockMode.NORMAL, BlockMode.STRICT, BlockMode.HARDCORE, BlockMode.POMODORO)
                    self.last_session_mode = mode if mode in timer_modes else BlockMode.NORMAL
                    duration = config.get('last_session_duration')
                    self.last_session_duration = duration if type(duration) is int and 5 <= duration <= 240 else 25
                    notify = config.get('last_notify_mode')
                    self.last_notify_mode = notify if notify in ('none', 'dialog', 'sound', 'both') else 'both'
                    self.schedules = self._load_schedules(config.get('schedules', []), strict=strict)
                    self.priorities = config.get('priorities', [])
                    self.show_priorities_on_startup = config.get('show_priorities_on_startup', False)
                    self.ask_priority_on_session_start = config.get('ask_priority_on_session_start', True)
                    self.priority_checkin_enabled = config.get('priority_checkin_enabled', False)
                    checkin_interval = config.get('priority_checkin_interval', 30)
                    self.priority_checkin_interval = checkin_interval if isinstance(checkin_interval, (int, float)) and checkin_interval > 0 else 30
                    self.minimize_to_tray = config.get('minimize_to_tray', True)
                    toggle_hotkey = config.get('toggle_hotkey', "")
                    self.toggle_hotkey = toggle_hotkey if isinstance(toggle_hotkey, str) else ""
                    self.startup_sound_enabled = config.get('startup_sound_enabled', True)
                    self.lottery_sound_enabled = config.get('lottery_sound_enabled', True)
                    # Load enforcement mode (full = hosts file, light = notifications only)
                    enforcement = config.get('enforcement_mode', EnforcementMode.FULL)
                    self.enforcement_mode = enforcement if enforcement in (EnforcementMode.FULL, EnforcementMode.LIGHT) else EnforcementMode.FULL
                    # Load system permission preferences
                    self.system_permissions = config.get('system_permissions', {})
                    if not isinstance(self.system_permissions, dict):
                        self.system_permissions = {}
                    self.adhd_buster = config.get('adhd_buster', {})
                    if not isinstance(self.adhd_buster, dict):
                        self.adhd_buster = {}
                    if config.get("enforcement_mode_set_by_installer") is True:
                        self.adhd_buster["enforcement_mode_configured"] = True
                    # Ensure all required adhd_buster fields exist with correct types
                    adhd_defaults = {
                        "inventory": [],
                        "equipped": {},
                        "coins": STARTING_COINS,
                        "total_xp": 0,
                        "xp_history": []
                    }
                    for key, default in adhd_defaults.items():
                        if key not in self.adhd_buster:
                            self.adhd_buster[key] = default
                    # Type validation for critical fields
                    if not isinstance(self.adhd_buster.get("inventory"), list):
                        self.adhd_buster["inventory"] = []
                    if not isinstance(self.adhd_buster.get("equipped"), dict):
                        self.adhd_buster["equipped"] = {}
                    if not isinstance(self.adhd_buster.get("coins"), (int, float)):
                        self.adhd_buster["coins"] = STARTING_COINS
                    if not isinstance(self.adhd_buster.get("total_xp"), (int, float)):
                        self.adhd_buster["total_xp"] = 0
                    # Weight tracking - validate entries on load
                    raw_entries = tracking_rows(config, 'weight_entries')
                    self.weight_entries = [
                        e for e in raw_entries
                        if isinstance(e, dict) 
                        and e.get("date") 
                        and isinstance(weight := e.get("weight"), (int, float))
                        and weight > 0
                    ]
                    self.weight_unit = config.get('weight_unit', 'kg')
                    self.weight_goal = config.get('weight_goal', None)
                    self.weight_milestones = config.get('weight_milestones', [])
                    self.weight_height = config.get('weight_height', None)
                    self.weight_reminder_enabled = config.get('weight_reminder_enabled', False)
                    self.weight_reminder_time = config.get('weight_reminder_time', '08:00')
                    self.weight_last_reminder_date = config.get('weight_last_reminder_date', None)
                    # User profile for age/sex-specific norms
                    birth_year = config.get('user_birth_year', None)
                    self.user_birth_year = birth_year if isinstance(birth_year, int) and 1900 <= birth_year <= 2100 else None
                    birth_month = config.get('user_birth_month', None)
                    self.user_birth_month = birth_month if isinstance(birth_month, int) and 1 <= birth_month <= 12 else None
                    gender = config.get('user_gender', None)
                    self.user_gender = gender if gender in ("M", "F") else None
                    # Activity tracking - validate entries on load
                    raw_activity = tracking_rows(config, 'activity_entries')
                    self.activity_entries = [
                        e for e in raw_activity
                        if isinstance(e, dict)
                        and e.get("date")
                        and isinstance(duration := e.get("duration"), (int, float))
                        and duration > 0
                    ]
                    self.activity_milestones = config.get('activity_milestones', [])
                    self.activity_reminder_enabled = config.get('activity_reminder_enabled', False)
                    self.activity_reminder_time = config.get('activity_reminder_time', '18:00')
                    self.activity_last_reminder_date = config.get('activity_last_reminder_date', None)
                    # Sleep tracking - validate entries on load
                    raw_sleep = tracking_rows(config, 'sleep_entries')
                    self.sleep_entries = [
                        e for e in raw_sleep
                        if isinstance(e, dict)
                        and e.get("date")
                        and isinstance(hours := e.get("sleep_hours"), (int, float))
                        and hours > 0
                    ]
                    self.sleep_milestones = config.get('sleep_milestones', [])
                    self.sleep_chronotype = config.get('sleep_chronotype', 'moderate')
                    if _recover_unscored_sleep_entries is not None:
                        _recover_unscored_sleep_entries(
                            self.sleep_entries, self.sleep_chronotype, self.user_birth_year, self.user_birth_month
                        )
                    self.sleep_reminder_enabled = config.get('sleep_reminder_enabled', False)
                    self.sleep_reminder_time = config.get('sleep_reminder_time', '21:00')
                    self.sleep_last_reminder_date = config.get('sleep_last_reminder_date', None)
                    # Hydration tracking - validate entries on load
                    raw_water = tracking_rows(config, 'water_entries')
                    self.water_entries = [
                        e for e in raw_water
                        if isinstance(e, dict)
                        and e.get("date")
                    ]
                    self.water_reminder_enabled = config.get('water_reminder_enabled', False)
                    water_interval = config.get('water_reminder_interval', 60)
                    self.water_reminder_interval = water_interval if isinstance(water_interval, (int, float)) and water_interval > 0 else 60
                    self.water_last_reminder_time = config.get('water_last_reminder_time', None)
                    self.water_lottery_attempts = config.get('water_lottery_attempts', 0)
                    # Eye & Breath reminder settings
                    self.eye_reminder_enabled = config.get('eye_reminder_enabled', False)
                    eye_interval = config.get('eye_reminder_interval', 60)
                    self.eye_reminder_interval = eye_interval if isinstance(eye_interval, (int, float)) and eye_interval > 0 else 60
                    self.eye_last_reminder_time = config.get('eye_last_reminder_time', None)
                    self.eye_reminder_notification_type = config.get('eye_reminder_notification_type', 'Toast')
                    self.eye_reminder_message_index = config.get('eye_reminder_message_index', 0)
                    # Hydration reminder notification type
                    self.water_reminder_notification_type = config.get('water_reminder_notification_type', 'Toast')
                    self.water_reminder_message_index = config.get('water_reminder_message_index', 0)
                    # Developer mode (hidden by default, enabled by tapping version 7 times)
                    self.dev_mode_enabled = config.get('dev_mode_enabled', False)
                    # Initialize/migrate hero management structure
                    if HERO_MANAGEMENT_AVAILABLE and _ensure_hero_structure is not None:
                        _ensure_hero_structure(self.adhd_buster)
                    self._remember_unmodeled_config(config)
            except (ValueError, OSError) as e:
                if strict:
                    raise
                # Backup corrupted config to aid recovery/debugging
                try:
                    if self.config_path.exists():
                        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                        backup_path = self.config_path.with_suffix(f".corrupted.{timestamp}.bak")
                        shutil.copy2(self.config_path, backup_path)
                        logger.error(f"Config corrupted, backed up to {backup_path}")
                except Exception as backup_error:
                    logger.warning(f"Failed to back up corrupted config: {backup_error}")
                
                logger.warning(f"Could not load config ({e}), using defaults")
                self.blacklist = []
                self.categories_enabled = {cat: True for cat in SITE_CATEGORIES}
        else:
            self._unmodeled_config.clear()
            self.blacklist = []
            self.categories_enabled = {cat: True for cat in SITE_CATEGORIES}
            if getattr(sys, "frozen", False):
                self._apply_installer_defaults()
            self.save_config()

    def _apply_installer_defaults(self) -> None:
        """Apply the Windows setup choice when creating an installed profile."""
        defaults_path = Path(sys.executable).with_name("installer_defaults.json")
        try:
            defaults = json.loads(defaults_path.read_text(encoding="utf-8-sig"))
        except FileNotFoundError:
            return  # A portable copy prompts on first launch.
        except (OSError, ValueError) as error:
            logger.warning("Cannot read installer defaults: %s", error)
            return
        mode = defaults.get("enforcement_mode") if isinstance(defaults, dict) else None
        if mode in (EnforcementMode.FULL, EnforcementMode.LIGHT):
            self.enforcement_mode = mode
            self.adhd_buster["enforcement_mode_configured"] = True

    def save_config(self, create_backup: bool = False) -> bool:
        """Save configuration to file atomically (crash-safe)
        
        Args:
            create_backup: If True, create an auto-backup before saving.
                          Use for significant events like level-ups or session completion.
        """
        try:
            self.config_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Create auto-backup if requested (e.g., on significant changes)
            if create_backup:
                backup_dir = ensure_backup_dir(self.user_dir)
                create_auto_backup(self.config_path, backup_dir)
            
            atomic_write_json(self.config_path, self._unmodeled_config | self._config_data())
            return True
        except (IOError, OSError) as e:
            logger.error(f"Could not save config: {e}")
            return False

    def _config_data(self) -> dict[str, Any]:
        """Return the persisted profile settings, including tracking history."""
        return {
            # Schema metadata for future migrations
            '_schema_version': CONFIG_SCHEMA_VERSION,
            '_last_modified': datetime.now().isoformat(),
            # Settings
            'blacklist': self.blacklist,
            'whitelist': self.whitelist,
            'categories_enabled': self.categories_enabled,
            'password_hash': self.password_hash,
            'pomodoro_work': self.pomodoro_work,
            'pomodoro_break': self.pomodoro_break,
            'pomodoro_long_break': self.pomodoro_long_break,
            'last_session_mode': self.last_session_mode,
            'last_session_duration': self.last_session_duration,
            'last_notify_mode': self.last_notify_mode,
            'schedules': self.schedules,
            'priorities': self.priorities,
            'show_priorities_on_startup': self.show_priorities_on_startup,
            'ask_priority_on_session_start': self.ask_priority_on_session_start,
            'priority_checkin_enabled': self.priority_checkin_enabled,
            'priority_checkin_interval': self.priority_checkin_interval,
            'minimize_to_tray': self.minimize_to_tray,
            'toggle_hotkey': self.toggle_hotkey,
            'startup_sound_enabled': self.startup_sound_enabled,
            'lottery_sound_enabled': self.lottery_sound_enabled,
            'enforcement_mode': self.enforcement_mode,
            'system_permissions': self.system_permissions,
            'adhd_buster': self.adhd_buster,
            'weight_entries': self.weight_entries,
            'weight_unit': self.weight_unit,
            'weight_goal': self.weight_goal,
            'weight_milestones': self.weight_milestones,
            'weight_height': self.weight_height,
            'weight_reminder_enabled': self.weight_reminder_enabled,
            'weight_reminder_time': self.weight_reminder_time,
            'weight_last_reminder_date': self.weight_last_reminder_date,
            'user_birth_year': self.user_birth_year,
            'user_birth_month': self.user_birth_month,
            'user_gender': self.user_gender,
            'activity_entries': self.activity_entries,
            'activity_milestones': self.activity_milestones,
            'activity_reminder_enabled': self.activity_reminder_enabled,
            'activity_reminder_time': self.activity_reminder_time,
            'activity_last_reminder_date': self.activity_last_reminder_date,
            'sleep_entries': self.sleep_entries,
            'sleep_milestones': self.sleep_milestones,
            'sleep_chronotype': self.sleep_chronotype,
            'sleep_reminder_enabled': self.sleep_reminder_enabled,
            'sleep_reminder_time': self.sleep_reminder_time,
            'sleep_last_reminder_date': self.sleep_last_reminder_date,
            'water_entries': self.water_entries,
            'water_reminder_enabled': self.water_reminder_enabled,
            'water_reminder_interval': self.water_reminder_interval,
            'water_last_reminder_time': self.water_last_reminder_time,
            'water_lottery_attempts': self.water_lottery_attempts,
            'eye_reminder_enabled': self.eye_reminder_enabled,
            'eye_reminder_interval': self.eye_reminder_interval,
            'eye_last_reminder_time': self.eye_last_reminder_time,
            'eye_reminder_notification_type': getattr(self, 'eye_reminder_notification_type', 'Toast'),
            'eye_reminder_message_index': getattr(self, 'eye_reminder_message_index', 0),
            'water_reminder_notification_type': getattr(self, 'water_reminder_notification_type', 'Toast'),
            'water_reminder_message_index': getattr(self, 'water_reminder_message_index', 0),
            'dev_mode_enabled': self.dev_mode_enabled,
        }

    def _remember_unmodeled_config(self, document: dict[str, Any]) -> None:
        """Keep older profile records through future settings and gameplay saves."""
        known_keys = self._config_data().keys() | {"enforcement_mode_set_by_installer"}
        self._unmodeled_config = {key: value for key, value in document.items() if key not in known_keys}

    def load_stats(self):
        """Load statistics from file"""
        if self.stats_path.exists():
            try:
                with open(self.stats_path, 'r', encoding='utf-8') as f:
                    loaded = json.load(f)
                if not isinstance(loaded, dict):
                    raise ValueError("Expected a JSON object in profile statistics.")
                # Older restore versions accepted quoted counts. Recover numeric
                # values in place so the next session can add to them.
                for key in ("total_focus_time", *self._SESSION_COUNTERS):
                    value = loaded.get(key)
                    if isinstance(value, str) and value.isascii() and value.isdecimal():
                        loaded[key] = int(value)
                self.stats = {**self._default_stats(), **loaded}
            except (ValueError, OSError) as e:
                logger.warning(f"Could not load stats ({e}), using defaults")

    def save_stats(self):
        """Save statistics to file atomically (crash-safe)"""
        try:
            atomic_write_json(self.stats_path, self.stats)
        except (IOError, OSError) as e:
            logger.error(f"Could not save stats: {e}")

    def create_profile_backup(self, backup_path: Path, version: str) -> None:
        """Save the profile's settings, statistics and goals to a JSON backup."""
        config = self._config_data()
        config.pop("password_hash")
        goals = json.loads(self.goals_path.read_text(encoding="utf-8")) if self.goals_path.exists() else []
        atomic_write_json(backup_path, {
            "backup_version": version,
            "backup_date": datetime.now().isoformat(),
            "config": config,
            "stats": self.stats,
            "goals": goals,
        })

    def _restored_stats(self, stats: dict[str, Any]) -> dict[str, Any]:
        """Validate fields used by the session recorder before replacing profile files."""
        restored = {**self._default_stats(), **stats}

        def check_number(value: object, key: str, *, integer: bool = False) -> None:
            if (isinstance(value, bool) or not isinstance(value, (int, float))
                    or value < 0 or (isinstance(value, float) and (integer or not math.isfinite(value)))):
                raise ValueError(f"The backup contains an invalid value for {key}.")

        check_number(restored["total_focus_time"], "total_focus_time")
        for key in self._SESSION_COUNTERS:
            if key in restored:
                check_number(restored[key], key, integer=True)
        if restored["last_session_date"] is not None:
            if not isinstance(restored["last_session_date"], str):
                raise ValueError("The backup contains an invalid last_session_date.")
            datetime.strptime(restored["last_session_date"], "%Y-%m-%d")
        for key in ("startup_times", "shutdown_times"):
            if not isinstance(restored[key], list) or not all(isinstance(item, dict) for item in restored[key]):
                raise ValueError(f"The backup contains an invalid value for {key}.")
        unlocked = restored.get("achievements_unlocked", [])
        if not isinstance(unlocked, list) or not all(isinstance(item, str) for item in unlocked):
            raise ValueError("The backup contains invalid achievements_unlocked.")

        days = restored["daily_stats"]
        if not isinstance(days, dict):
            raise ValueError("The backup contains invalid daily_stats.")
        daily_stats = {}
        for day, record in days.items():
            if not isinstance(record, dict):
                raise ValueError(f"The backup contains an invalid daily_stats entry for {day}.")
            day_stats = {"focus_time": 0, "sessions": 0, "hourly": {}, **record}
            check_number(day_stats["focus_time"], "daily focus_time")
            check_number(day_stats["sessions"], "daily sessions", integer=True)
            for key in ("completed_sessions", "pomodoro_cycles", "longest_completed_session"):
                if key in day_stats:
                    check_number(day_stats[key], key, integer=key != "longest_completed_session")
            if not isinstance(day_stats["hourly"], dict):
                raise ValueError("The backup contains invalid hourly statistics.")
            for value in day_stats["hourly"].values():
                check_number(value, "hourly focus time")
            daily_stats[day] = day_stats
        restored["daily_stats"] = daily_stats
        return restored

    def restore_profile_backup(self, backup: object) -> None:
        """Restore saved profile files, preserving fields omitted by older backups."""
        if self.is_blocking:
            raise RuntimeError("End the active focus session before restoring a backup.")
        if not isinstance(backup, dict) or not isinstance(backup.get("backup_version"), str):
            raise ValueError("This is not a valid Personal Liberty backup.")

        config = self._config_data()
        settings = backup.get("config")
        stats = backup.get("stats", self.stats)
        if not isinstance(settings, dict) or not isinstance(stats, dict):
            raise ValueError("The backup contains invalid settings or statistics.")
        nullable_types = {
            "weight_goal": float, "weight_height": float,
            "user_birth_year": int, "user_birth_month": int, "user_gender": str,
            "weight_last_reminder_date": str, "activity_last_reminder_date": str,
            "sleep_last_reminder_date": str, "water_last_reminder_time": str,
            "eye_last_reminder_time": str,
        }
        restorable_keys = (config.keys() & settings.keys()) - {"password_hash", "_schema_version", "_last_modified"}
        for key in restorable_keys:
            restored_value = settings[key]
            expected_type = nullable_types.get(key, type(config[key]))
            if restored_value is None and key in nullable_types:
                valid = True
            elif expected_type in (int, float):
                valid = isinstance(restored_value, (int, float)) and not isinstance(restored_value, bool)
            else:
                valid = isinstance(restored_value, expected_type)
            if not valid:
                raise ValueError(f"The backup contains an invalid value for {key}.")
            config[key] = self._custom_blacklist(settings) if key == "blacklist" else restored_value

        restored_stats = self._restored_stats(stats)

        files: dict[Path, object] = {
            self.config_path: self._unmodeled_config | config, self.stats_path: restored_stats,
        }
        if "goals" in backup:
            goals = backup["goals"]
            if not isinstance(goals, list) or not all(isinstance(goal, dict) for goal in goals):
                raise ValueError("The backup contains invalid goals.")
            files[self.goals_path] = goals

        hero_data = self.adhd_buster
        # Preserve the last good files during replacement and reload.
        backups = self.config_path.parent.resolve() / "backups"
        if backups.resolve() != backups:
            raise OSError("Could not verify the profile backup directory.")
        backups.mkdir(exist_ok=True)
        originals_dir = Path(tempfile.mkdtemp(prefix="restore_", dir=backups))
        preserve_originals = False
        try:
            originals: dict[Path, Path] = {}
            for path in files:
                if path.exists():
                    original = originals_dir / path.name
                    shutil.copyfile(path, original)
                    originals[path] = original

            updated: list[Path] = []
            reloading = False
            try:
                for path, data in files.items():
                    atomic_write_json(path, data)
                    updated.append(path)
                reloading = True
                self.load_config(strict=True)
            except Exception as restore_error:
                for path in reversed(updated):
                    try:
                        if path in originals:
                            os.replace(originals[path], path)
                        else:
                            path.unlink(missing_ok=True)
                    except OSError:
                        preserve_originals = True
                        logger.exception("Could not roll back profile file %s", path)
                if preserve_originals:
                    raise OSError(
                        f"Could not roll back all changes. The remaining originals are in {originals_dir}."
                    ) from restore_error
                if reloading:
                    self.load_config()
                    self.adhd_buster = hero_data
                raise
        finally:
            if not preserve_originals:
                shutil.rmtree(originals_dir, ignore_errors=True)

        # Keep live views such as the city tab attached to the restored hero data.
        hero_data.clear()
        hero_data.update(self.adhd_buster)
        self.adhd_buster = hero_data
        self.stats = restored_stats

    def reset_adventure(self) -> bool:
        """Replace only the active profile's game progress and hydration lottery counter."""
        if self.is_blocking:
            return False

        from gamification import fresh_adventure_data

        # Edit the saved document in place so even legacy tracker data or settings
        # that the current config loader does not model survive the reset.
        try:
            config = json.loads(self.config_path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            config = self._unmodeled_config | self._config_data()
        if not isinstance(config, dict):
            raise ValueError("Invalid profile settings. Adventure progress was not reset.")
        saved_game = config.get("adhd_buster")
        if saved_game is not None and not isinstance(saved_game, dict):
            raise ValueError("Invalid adventure data. Adventure progress was not reset.")

        hero_data = self.adhd_buster
        fresh = fresh_adventure_data((saved_game or {}) | hero_data)
        config.update(adhd_buster=fresh, water_lottery_attempts=0, _last_modified=datetime.now().isoformat())
        atomic_write_json(self.config_path, config)

        # Live views such as the city tab hold a reference to the existing dictionary.
        self._remember_unmodeled_config(config)
        hero_data.clear()
        hero_data.update(fresh)
        self.water_lottery_attempts = 0
        return True

    def reset_profile_data(self) -> None:
        """Delete the current profile's data files while retaining the profile name."""
        if self.is_blocking or self._has_active_blocks():
            raise RuntimeError("End blocking or finish crash recovery before resetting this profile.")

        profile_dir = self.config_path.parent.resolve()
        if self.user_dir and profile_dir != self.user_manager.users_dir.resolve() / self.user_dir.name:
            raise OSError("Could not verify the profile directory.")
        backups = profile_dir / "backups"
        if backups.resolve() != backups:
            raise OSError("Could not verify the profile backup directory.")
        if backups.exists():
            shutil.rmtree(backups)

        paths = [
            self.goals_path, self.stats_path, profile_dir / "bypass_attempts.json",
            profile_dir / "bypass_attempts.tmp", *profile_dir.glob("config.corrupted.*.bak"),
            self.config_path,
        ]
        for filename in (self.config_path.stem, self.stats_path.stem, self.goals_path.stem):
            paths.extend(profile_dir.glob(f"{filename}_*.tmp"))
        for path in paths:
            path.unlink(missing_ok=True)
        self._unmodeled_config.clear()

    def export_all_data(self, export_path: Path) -> dict:
        """
        Export all user data to a ZIP file for backup or GDPR compliance.
        
        Args:
            export_path: Path to write the ZIP file
            
        Returns:
            dict with 'success' (bool), 'message' (str), and 'files' (list of exported filenames)
        """
        import zipfile
        
        try:
            export_path = Path(export_path)
            exported_files = []
            
            with zipfile.ZipFile(export_path, 'w', zipfile.ZIP_DEFLATED) as zf:
                # Add metadata
                metadata = {
                    "export_date": datetime.now().isoformat(),
                    "app_version": "PersonalLiberty",
                    "schema_version": CONFIG_SCHEMA_VERSION,
                    "username": self.username or "Default",
                }
                zf.writestr("_export_metadata.json", json.dumps(metadata, indent=2))
                exported_files.append("_export_metadata.json")
                
                # Redact password hashes from both the live config and backup snapshots.
                backup_dir = self.config_path.parent / "backups"
                configs = [(self.config_path, "config.json")] if self.config_path.exists() else []
                configs.extend((path, f"backups/{path.name}") for path in sorted(backup_dir.glob("*.json")))
                for config_path, filename in configs:
                    try:
                        config_data = json.loads(config_path.read_text(encoding="utf-8"))
                        if not isinstance(config_data, dict):
                            raise ValueError("Expected a JSON object")
                        config_data.pop("password_hash", None)
                        zf.writestr(filename, json.dumps(config_data, indent=2))
                        exported_files.append(filename)
                    except (OSError, ValueError) as e:
                        logger.warning("Config snapshot %s omitted from data export: %s", config_path.name, e)
                
                # Export stats
                if self.stats_path.exists():
                    zf.write(self.stats_path, "stats.json")
                    exported_files.append("stats.json")
                
                # Export goals if exists
                if self.goals_path.exists():
                    zf.write(self.goals_path, "goals.json")
                    exported_files.append("goals.json")
                
                # Create human-readable summary
                summary = self._create_export_summary()
                zf.writestr("_summary.txt", summary)
                exported_files.append("_summary.txt")
            
            return {
                "success": True,
                "message": f"Exported {len(exported_files)} files to {export_path.name}",
                "files": exported_files,
            }
            
        except Exception as e:
            logger.error(f"Export failed: {e}")
            return {
                "success": False,
                "message": str(e),
                "files": [],
            }

    def _create_export_summary(self) -> str:
        """Create a human-readable summary of exported data."""
        lines = [
            "=" * 60,
            "PERSONAL LIBERTY - DATA EXPORT SUMMARY",
            "=" * 60,
            f"Export Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            f"User Profile: {self.username or 'Default'}",
            "",
            "STATISTICS",
            "-" * 40,
            f"Total Focus Time: {self.stats.get('total_focus_time', 0) // 60} minutes",
            f"Sessions Completed: {self.stats.get('sessions_completed', 0)}",
            f"Best Streak: {self.stats.get('best_streak', 0)} days",
            f"Current Streak: {self.stats.get('streak_days', 0)} days",
            "",
            "HEALTH TRACKING",
            "-" * 40,
            f"Weight Entries: {len(self.weight_entries)}",
            f"Sleep Entries: {len(self.sleep_entries)}",
            f"Activity Entries: {len(self.activity_entries)}",
            f"Water Entries: {len(self.water_entries)}",
            "",
            "GAME DATA",
            "-" * 40,
            f"Coins: {self.adhd_buster.get('coins', 0)}",
            f"Total XP: {self.adhd_buster.get('total_xp', 0)}",
            f"Inventory Items: {len(self.adhd_buster.get('inventory', []))}",
            f"Entities Collected: {len(self.adhd_buster.get('entitidex', {}))}",
            "",
            "=" * 60,
            "This export contains all your Personal Liberty data.",
            "Keep this file safe for backup or data portability.",
            "=" * 60,
        ]
        return "\n".join(lines)

    def record_shutdown_time(self, event_type: str = "shutdown") -> None:
        """Record the current time as a shutdown event.
        
        Args:
            event_type: Type of shutdown - 'shutdown', 'logoff', 'sleep', or 'app_close'
        """
        shutdown_record = {
            "timestamp": datetime.now().isoformat(),
            "type": event_type
        }
        if "shutdown_times" not in self.stats:
            self.stats["shutdown_times"] = []
        self.stats["shutdown_times"].append(shutdown_record)
        # Keep only last 30 shutdown records to avoid bloat
        self.stats["shutdown_times"] = self.stats["shutdown_times"][-30:]
        self.save_stats()

    def record_startup_time(self) -> None:
        """Record the current time as a startup event."""
        startup_record = {
            "timestamp": datetime.now().isoformat()
        }
        if "startup_times" not in self.stats:
            self.stats["startup_times"] = []
        self.stats["startup_times"].append(startup_record)
        # Keep only last 30 startup records to avoid bloat
        self.stats["startup_times"] = self.stats["startup_times"][-30:]
        self.save_stats()

    # === Crash Recovery Methods ===

    def save_session_state(self, duration_seconds: int, *, mode: Optional[str] = None) -> None:
        """Persist the recovery record before installing any hosts entries."""
        state = {
            "session_id": self.session_id,
            "start_time": datetime.now().astimezone().isoformat(),
            "planned_duration": duration_seconds,
            "mode": self.mode if mode is None else mode,
            "pid": os.getpid(),
        }
        atomic_write_json(self.session_state_path, state)

    def clear_session_state(self) -> None:
        """Remove the session record after the hosts entries are gone."""
        self._clear_session_state_file(self.session_state_path)

    @staticmethod
    def _clear_session_state_file(path: Path) -> None:
        try:
            path.unlink(missing_ok=True)
        except OSError as e:
            logger.warning("Could not clear session state at %s: %s", path, e)

    def check_orphaned_session(self) -> Optional[Dict[str, Any]]:
        """Check if there's an orphaned session from a crash.
        
        Returns session info if orphaned session found, None otherwise.
        """
        if self.is_blocking:
            return None
        try:
            with _hosts_transaction():
                return self._orphaned_session()
        except OSError as error:
            logger.warning("Could not check for an abandoned hosts update: %s", error)
            return None

    def _orphaned_session(self) -> Optional[Dict[str, Any]]:
        # Hosts entries are system-wide. A crash may belong to another profile
        # or an older version that failed to write a journal.
        owners: dict[str, tuple[int, str]] = {}
        has_blocks = self._has_active_blocks(owners)
        if any(self._session_owner_running(pid, started) for pid, started in owners.values()):
            return None
        unknown = {"unknown": True, "start_time": "unknown"}
        orphaned = None
        paths = dict.fromkeys((
            self.session_state_path,
            SESSION_STATE_PATH,
            *self.user_manager.users_dir.glob("*/.session_state.json"),
        ))
        for path in paths:
            try:
                state = json.loads(path.read_text(encoding="utf-8"))
                if not isinstance(state, dict):
                    raise ValueError("Expected a JSON object")
            except FileNotFoundError:
                continue
            except (OSError, ValueError) as e:
                logger.warning("Could not read session state at %s: %s", path, e)
                state = unknown

            old_pid = state.get("pid")
            if has_blocks is False:
                # The transaction lock prevents this from clearing a journal
                # between another instance's journal write and its hosts write.
                self._clear_session_state_file(path)
                continue
            if owners and state.get("session_id") not in owners:
                continue
            if not owners and isinstance(old_pid, int) and old_pid > 0 and self._session_owner_running(
                old_pid, state.get("start_time")
            ):
                return None
            if orphaned is None or orphaned.get("unknown"):
                orphaned = state

        return orphaned or (unknown if has_blocks else None)

    def _session_owner_running(self, pid: int, start_time: object) -> bool:
        """Check that the live PID was already running when the session started."""
        if not self._is_process_running(pid):
            return False
        if not isinstance(start_time, str):
            return True
        try:
            session_started = datetime.fromisoformat(start_time).timestamp()
        except (ValueError, OverflowError, OSError):
            return True
        try:
            process_created = self._get_process_creation_timestamp(pid)
        except (AttributeError, OSError):
            return True
        return process_created is None or process_created <= session_started

    @staticmethod
    def _get_process_creation_timestamp(pid: int) -> Optional[float]:
        """Read a Windows process creation time as a Unix timestamp."""
        if sys.platform != "win32":
            return None

        from ctypes import wintypes

        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        open_process = kernel32.OpenProcess
        open_process.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        open_process.restype = wintypes.HANDLE
        close_handle = kernel32.CloseHandle
        close_handle.argtypes = [wintypes.HANDLE]
        close_handle.restype = wintypes.BOOL
        get_process_times = kernel32.GetProcessTimes
        get_process_times.argtypes = [wintypes.HANDLE] + [ctypes.POINTER(wintypes.FILETIME)] * 4
        get_process_times.restype = wintypes.BOOL

        process_query_limited_information = 0x1000
        handle = open_process(process_query_limited_information, False, pid)
        if not handle:
            return None
        try:
            created = wintypes.FILETIME()
            exited = wintypes.FILETIME()
            kernel_time = wintypes.FILETIME()
            user_time = wintypes.FILETIME()
            if not get_process_times(
                handle, ctypes.byref(created), ctypes.byref(exited),
                ctypes.byref(kernel_time), ctypes.byref(user_time),
            ):
                return None
            ticks = (created.dwHighDateTime << 32) | created.dwLowDateTime
            return (ticks - 116_444_736_000_000_000) / 10_000_000
        finally:
            close_handle(handle)

    def _is_process_running(self, pid: int) -> bool:
        """Check if a process with given PID is running."""
        try:
            # On Windows, check if process exists
            if sys.platform == 'win32':
                import ctypes
                from ctypes import wintypes
                kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
                kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
                kernel32.OpenProcess.restype = wintypes.HANDLE
                kernel32.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
                kernel32.WaitForSingleObject.restype = wintypes.DWORD
                kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
                SYNCHRONIZE = 0x00100000
                handle = kernel32.OpenProcess(SYNCHRONIZE, False, pid)
                if handle:
                    try:
                        return bool(kernel32.WaitForSingleObject(handle, 0) != 0)
                    finally:
                        kernel32.CloseHandle(handle)
                return ctypes.get_last_error() == 5  # access denied, possibly a live owner
            else:
                os.kill(pid, 0)
                return True
        except PermissionError:
            return True
        except (OSError, OverflowError):
            return False

    def _has_active_blocks(self, owners: Optional[dict[str, tuple[int, str]]] = None) -> Optional[bool]:
        """Return whether hosts markers are present, or None if unreadable."""
        try:
            raw = Path(HOSTS_PATH).read_bytes()
            try:
                return _clean_hosts_bytes(raw, owners=owners) != raw
            except OSError:  # an incomplete or damaged section still requires attention
                return True
        except OSError as e:
            logger.debug("Could not check hosts file for active blocks: %s", e)
            return None

    def recover_from_crash(self) -> tuple:
        """Clean up after a crash - remove all blocks.
        
        Returns tuple (success, message)
        """
        return self._cleanup_hosts(recover=True)

    def session_streak_options(self, today: str) -> tuple[int, int]:
        """Return the ordinary next streak and the percent chance of saving a broken streak."""
        try:
            last = datetime.strptime(self.stats.get("last_session_date") or "", "%Y-%m-%d")
        except (ValueError, TypeError):
            return 1, 0
        days_gap = (datetime.strptime(today, "%Y-%m-%d") - last).days
        current = self.stats.get("streak_days", 0)
        if days_gap <= 1:
            return current + int(days_gap == 1), 0
        if days_gap == 2 and _get_entity_luck_perks is not None:
            perks = _get_entity_luck_perks(self.adhd_buster)
            return 1, int(perks.get("streak_save", 0))
        return 1, 0

    def update_stats(self, focus_seconds, completed=True, *, ended_at=None, mode=None):
        """Record elapsed work in its local clock hours and count the session once at its end."""
        end_timestamp = int(datetime.now().timestamp() if ended_at is None else ended_at)
        end = datetime.fromtimestamp(end_timestamp)
        today = end.date().isoformat()
        current_hour = end.hour
        session_mode = self.mode if mode is None else mode
        daily = self.stats.setdefault("daily_stats", {})
        finish_day = daily.setdefault(today, {"focus_time": 0, "sessions": 0, "hourly": {}})
        if "completed_sessions" not in finish_day:
            # Legacy daily counts include cancellations. Only carry over provable completions.
            finish_day["completed_sessions"] = max(0, finish_day["sessions"] - self.stats["sessions_cancelled"])
        finish_day["sessions"] += 1

        self.stats["total_focus_time"] += focus_seconds

        if completed:
            self.stats["sessions_completed"] += 1
            finish_day["completed_sessions"] += 1
            finish_day["longest_completed_session"] = max(finish_day.get("longest_completed_session", 0), focus_seconds)
            if session_mode == BlockMode.POMODORO:
                finish_day["pomodoro_cycles"] = finish_day.get("pomodoro_cycles", 0) + 1
        else:
            self.stats["sessions_cancelled"] += 1

        # Track session types for achievements (AI feature)
        if AI_AVAILABLE and completed:
            # Track early morning sessions (5 AM - 9 AM)
            if 5 <= current_hour < 9:
                self.stats["early_sessions"] = self.stats.get("early_sessions", 0) + 1

            # Track night sessions (9 PM - 1 AM)
            if current_hour >= 21 or current_hour < 1:
                self.stats["night_sessions"] = self.stats.get("night_sessions", 0) + 1

            # Track strict mode sessions
            if session_mode == BlockMode.STRICT:
                self.stats["strict_sessions"] = self.stats.get("strict_sessions", 0) + 1

            # Track pomodoro sessions
            if session_mode == BlockMode.POMODORO:
                self.stats["pomodoro_sessions"] = self.stats.get("pomodoro_sessions", 0) + 1

        cursor = end_timestamp - focus_seconds
        while cursor < end_timestamp:
            local = datetime.fromtimestamp(cursor)
            day = daily.setdefault(local.date().isoformat(), {"focus_time": 0, "sessions": 0, "hourly": {}})
            next_hour = math.floor(cursor) + 3600 - local.minute * 60 - local.second
            stop = min(end_timestamp, next_hour)
            seconds = stop - cursor
            day["focus_time"] += seconds
            hourly = day.setdefault("hourly", {})
            hour = str(local.hour)
            hourly[hour] = hourly.get(hour, 0) + seconds
            cursor = stop
        
        # Cap daily_stats to last 365 days to prevent unbounded growth
        MAX_DAILY_STATS_DAYS = 365
        if len(self.stats["daily_stats"]) > MAX_DAILY_STATS_DAYS:
            sorted_dates = sorted(self.stats["daily_stats"].keys())
            for old_date in sorted_dates[:-MAX_DAILY_STATS_DAYS]:
                del self.stats["daily_stats"][old_date]

        streak, save_chance = self.session_streak_options(today)
        self.stats["entity_streak_saved"] = False
        if save_chance:
            import random
            if random.randint(1, 100) <= save_chance:
                streak = self.stats.get("streak_days", 0) + 1
                self.adhd_buster["entity_streak_saves"] = self.adhd_buster.get("entity_streak_saves", 0) + 1
                self.stats["entity_streak_saved"] = True
        self.stats["streak_days"] = streak

        # Update best streak
        if self.stats["streak_days"] > self.stats.get("best_streak", 0):
            self.stats["best_streak"] = self.stats["streak_days"]

        self.stats["last_session_date"] = today
        self.save_stats()

    def get_stats_summary(self):
        """Get a summary of statistics"""
        total_hours = self.stats["total_focus_time"] / 3600
        return {
            "total_hours": round(total_hours, 1),
            "sessions_completed": self.stats["sessions_completed"],
            "current_streak": self.stats.get("streak_days", 0),
            "best_streak": self.stats.get("best_streak", 0),
        }

    def get_bypass_statistics(self):
        """Get bypass attempt statistics"""
        if self.bypass_logger:
            return self.bypass_logger.get_statistics()
        return None

    def get_bypass_insights(self):
        """Get bypass attempt insights"""
        if self.bypass_logger:
            return self.bypass_logger.get_insights()
        return []

    def set_password(self, password: Optional[str]) -> bool:
        """Set a password for strict mode using bcrypt

        Args:
            password: The password to set, or None to remove password
        """
        if self.is_blocking and self.mode == BlockMode.STRICT:
            return False
        previous = self.password_hash
        if password:
            encoded = password.encode('utf-8')
            if bcrypt is None or len(encoded) > 72:
                return False
            self.password_hash = bcrypt.hashpw(encoded, bcrypt.gensalt()).decode('utf-8')
        else:
            self.password_hash = None
        if self.save_config():
            return True
        self.password_hash = previous
        return False

    def verify_password(self, password: str) -> bool:
        """Verify the password"""
        if not self.password_hash:
            return True

        try:
            if bcrypt:
                result = bcrypt.checkpw(
                    password.encode('utf-8'),
                    self.password_hash.encode('utf-8')
                )
                return bool(result)
            else:
                logger.warning("Cannot verify the stored password because bcrypt is unavailable.")
                return False
        except Exception as e:
            logger.error(f"Password verification error: {e}")
            return False

    def is_admin(self) -> bool:
        """Check if running with administrator privileges"""
        try:
            return bool(ctypes.windll.shell32.IsUserAnAdmin())
        except (AttributeError, OSError):
            return False

    def _is_valid_hostname(self, hostname):
        """Validate hostname format"""
        if not hostname or len(hostname) > 253:
            return False
        hostname = hostname.rstrip('.').lower()
        if '..' in hostname or '.' not in hostname:
            return False
        labels = hostname.split('.')
        for label in labels:
            if not label or len(label) > 63:
                return False
            if not re.match(r'^[a-z0-9]([a-z0-9\-]*[a-z0-9])?$|^[a-z0-9]$', label):
                return False
        return True

    def _flush_dns(self) -> None:
        """Flush DNS cache safely"""
        try:
            subprocess.run([os.path.join(system_root, 'System32', 'ipconfig.exe'), '/flushdns'],
                           capture_output=True, check=True, timeout=5,
                           creationflags=subprocess.CREATE_NO_WINDOW)
        except Exception as e:
            logger.debug(f"DNS flush failed (non-critical): {e}")

    def _write_hosts_file(self, content: str | bytes, *, expected: Optional[bytes] = None) -> None:
        """Replace the file atomically, retaining its Windows access permissions."""
        hosts_dir = os.path.dirname(HOSTS_PATH)
        fd, temp_path = tempfile.mkstemp(dir=hosts_dir, prefix='hosts.', suffix='.tmp')
        try:
            with os.fdopen(fd, 'wb') as f:
                f.write(content.encode('utf-8', 'surrogateescape') if isinstance(content, str) else content)
                f.flush()
                os.fsync(f.fileno())
            # Other hosts editors do not participate in our transaction mutex.
            if expected is not None and Path(HOSTS_PATH).read_bytes() != expected:
                raise OSError("The hosts file changed during this update. Retry to include the latest edits.")
            if sys.platform == "win32":
                from ctypes import wintypes
                replace = ctypes.WinDLL("kernel32", use_last_error=True).ReplaceFileW
                replace.argtypes = [wintypes.LPCWSTR] * 3 + [wintypes.DWORD, wintypes.LPVOID, wintypes.LPVOID]
                replace.restype = wintypes.BOOL
                backup = temp_path + ".bak"
                if not replace(os.fspath(HOSTS_PATH), temp_path, backup, 0, None, None):
                    error = ctypes.WinError(ctypes.get_last_error())
                    if os.path.exists(backup) and not os.path.exists(HOSTS_PATH):
                        os.replace(backup, HOSTS_PATH)
                    raise error
                try:
                    os.unlink(backup)
                except OSError:
                    logger.warning("Could not remove temporary hosts backup at %s", backup)
            else:
                shutil.copymode(HOSTS_PATH, temp_path)
                os.replace(temp_path, HOSTS_PATH)
        finally:
            Path(temp_path).unlink(missing_ok=True)

    def _remove_hosts_blocks(self, owner: Optional[str] = None) -> bool:
        raw = Path(HOSTS_PATH).read_bytes()
        owners: dict[str, tuple[int, str]] = {}
        clean = _clean_hosts_bytes(raw, owner, owners)
        if owner is None:
            for session, (pid, started) in owners.items():
                if session != self.session_id and self._session_owner_running(pid, started):
                    raise OSError("Another running session owns these hosts entries.")
        if raw == clean:
            return False
        self._write_hosts_file(clean, expected=raw)
        return True

    def _normalized_rules(self, entries: object) -> list[str]:
        if not isinstance(entries, list):
            return []
        return list(dict.fromkeys(host for entry in entries
                                  if (host := self._normalize_site(entry, keep_www=True))))

    def get_effective_blacklist(self) -> list[str]:
        """Get the effective blacklist considering categories and whitelist"""
        effective = set()

        for category, enabled in self.categories_enabled.items():
            if enabled and category in SITE_CATEGORIES:
                effective.update(SITE_CATEGORIES[category])

        effective.update(self._normalized_rules(self.blacklist))
        effective.difference_update(self._normalized_rules(self.whitelist))

        return sorted(effective)

    def block_sites(self, duration_seconds: int = 0, *, mode: Optional[str] = None) -> tuple[bool, str]:
        """Add blocked sites to hosts file (full mode) or start monitoring (light mode)
        
        Args:
            duration_seconds: Planned session duration for crash recovery
            mode: Kind of session to activate once blocking succeeds
        """
        # State validation: prevent double-blocking
        if self.is_blocking:
            return False, "Already blocking! Stop the current session first."
        
        sites_to_block = self.get_effective_blacklist()
        if not sites_to_block:
            return False, "No sites to block! Add some sites in the Sites or Categories tab first."

        selected_mode = self.mode if mode is None else mode
        if selected_mode == BlockMode.STRICT and (not self.password_hash or bcrypt is None):
            return False, "Strict Mode needs a working password. Set a password in Settings first."
        enforcement_mode = self.enforcement_mode
        if enforcement_mode == EnforcementMode.LIGHT:
            self.mode = selected_mode
            self.active_enforcement_mode = enforcement_mode
            self.is_blocking = True
            self.session_id = str(uuid.uuid4())
            return True, f"🔔 Light Mode: Monitoring {len(sites_to_block)} sites (no blocking)"
        
        # Full mode: requires admin privileges to modify hosts file
        if not self.is_admin():
            return False, "Administrator privileges required!\\n\\nPlease restart the app as administrator:\\n• Right-click the app → Run as administrator\\n• Or use the 'run_as_admin.bat' script\\n\\n💡 Tip: Switch to Light Mode in Settings if you prefer not to run as admin."

        try:
            with _hosts_transaction():
                raw = Path(HOSTS_PATH).read_bytes()
                if b'\x00' in raw or raw.startswith((b'\xff\xfe', b'\xfe\xff')):
                    return False, "Full Mode needs an ASCII or UTF-8 hosts file. Check its encoding first."
                if _clean_hosts_bytes(raw) != raw:
                    return False, "Previous blocks are still in place. Use Emergency Cleanup to remove them first."

                targets = set(sites_to_block)
                conflicts = set()
                for line in raw.removeprefix(b'\xef\xbb\xbf').decode('utf-8', 'surrogateescape').splitlines():
                    fields = line.partition('#')[0].lower().split()
                    aliases = targets.intersection(name.removesuffix('.') for name in fields[1:])
                    if aliases:
                        try:
                            address = ip_address(fields[0])
                        except ValueError:
                            continue
                        if not (address.is_loopback or address.is_unspecified):
                            conflicts.update(aliases)
                if conflicts:
                    return False, "Existing hosts mappings conflict with these sites: " + ", ".join(sorted(conflicts))

                newline = '\r\n' if b'\r\n' in raw else '\n'
                # Insert before an unterminated final line so removing the block
                # restores the exact original bytes, including its EOF and BOM.
                insertion = max(raw.rfind(b'\n'), raw.rfind(b'\r')) + 1
                if insertion == 0 and raw.startswith(b'\xef\xbb\xbf'):
                    insertion = 3
                self.session_id = str(uuid.uuid4())
                started = datetime.now().astimezone().isoformat()
                block_entries = [MARKER_START, SESSION_MARKER + self.session_id, f"{OWNER_MARKER}{os.getpid()} {started}"]
                for site in sites_to_block:
                    block_entries.extend((f"{REDIRECT_IP} {site}", f"::1 {site}"))
                block_entries.extend((MARKER_END, ''))
                try:
                    self.save_session_state(duration_seconds, mode=selected_mode)
                except OSError as e:
                    self.session_id = None
                    return False, f"Could not save the crash recovery record: {e}"
                try:
                    self._write_hosts_file(raw[:insertion] + newline.join(block_entries).encode('ascii') + raw[insertion:],
                                           expected=raw)
                except Exception:
                    self.session_id = None
                    self.clear_session_state()
                    raise
                self.mode = selected_mode
                self.active_enforcement_mode = enforcement_mode
                self.is_blocking = True
            self._flush_dns()

            if self.bypass_logger:
                try:
                    self.bypass_logger.start_server(blocked_sites=sites_to_block)
                except Exception:
                    logger.exception("Could not start the bypass attempt logger")

            return True, f"Blocking {len(sites_to_block)} sites!"

        except PermissionError:
            return False, "Permission denied! Run as Administrator."
        except FileNotFoundError:
            return False, "Hosts file not found!"
        except Exception as e:
            return False, f"Error: {str(e)}"

    def unblock_sites(self, password=None, force=False) -> tuple[bool, str]:
        """Remove blocked sites from hosts file

        Args:
            password: Password for strict mode
            force: If True, bypass password check (used for natural timer completion)
        """
        if not self.is_blocking:
            return True, "Session ended!"

        if self.mode == BlockMode.STRICT and not force:
            if not self.password_hash or not self.verify_password(password or ""):
                return False, "Incorrect password!"

        if self.active_enforcement_mode == EnforcementMode.LIGHT:
            self.is_blocking = False
            self.active_enforcement_mode = None
            self.session_id = None
            self.end_time = None
            return True, "Session ended!"

        return self._cleanup_hosts(owner=self.session_id)

    def add_site(self, site):
        """Add a site to the blacklist"""
        return self._add_site_to_list(self.blacklist, site)

    def _add_site_to_list(self, sites: list[str], site: object) -> bool:
        base = self._normalize_site(site)
        if base is None:
            return False

        additions = [host for host in (base, f"www.{base}") if len(host) <= 253 and host not in sites]
        if not additions:
            return False
        sites.extend(additions)
        if self.save_config():
            return True
        del sites[-len(additions):]
        return False

    def remove_site(self, site):
        """Remove a site from the blacklist"""
        return self.remove_sites([site])

    def remove_sites(self, sites: list[str], *, whitelist: bool = False) -> bool:
        """Persist a multi-selection as one profile edit, preserving exact-host rules."""
        existing = self.whitelist if whitelist else self.blacklist
        selected = set(sites)
        remaining = [entry for entry in existing if entry not in selected]
        if remaining == existing:
            return False
        previous = existing[:]
        existing[:] = remaining
        if self.save_config():
            return True
        existing[:] = previous
        return False

    def add_to_whitelist(self, site):
        """Add a site to the whitelist"""
        return self._add_site_to_list(self.whitelist, site)

    def remove_from_whitelist(self, site):
        """Remove a site from whitelist"""
        return self.remove_sites([site], whitelist=True)

    def emergency_cleanup(self) -> tuple[bool, str]:
        """
        Emergency system cleanup - removes ALL traces of the app's activity:
        - Removes all blocked sites from hosts file
        - Stops any active session
        - Clears DNS cache
        Returns tuple (success, message)
        """
        return self._cleanup_hosts()

    def _cleanup_hosts(self, owner: Optional[str] = None, *, recover: bool = False) -> tuple[bool, str]:
        if not self.is_admin():
            return False, "Administrator privileges required!"

        try:
            with _hosts_transaction():
                if recover and (self.is_blocking or self._orphaned_session() is None):
                    return False, "No abandoned session to recover. The hosts file was left alone."
                hosts_changed = self._remove_hosts_blocks(owner)
                if owner is None:
                    self.clear_session_state()
                else:
                    # Preserve a replacement session's journal even when both
                    # instances share the same profile.
                    try:
                        journal = json.loads(self.session_state_path.read_text(encoding="utf-8"))
                        if isinstance(journal, dict) and journal.get("session_id") == owner:
                            self.clear_session_state()
                    except FileNotFoundError:
                        pass
                    except (OSError, ValueError) as error:
                        logger.warning("Could not verify session journal ownership: %s", error)
                self.is_blocking = False
                self.active_enforcement_mode = None
                self.session_id = None
                self.end_time = None
                if recover:
                    self._orphaned_session()
        except OSError as e:
            return False, f"Could not clean the hosts file: {e}"

        try:
            if self.bypass_logger:
                self.bypass_logger.stop_server()
        except Exception as e:
            logger.warning("Could not stop the bypass attempt logger: %s", e)

        if hosts_changed:
            self._flush_dns()
        return True, "Session ended!" if owner else "System cleanup complete! All blocks removed."

    def export_config(self, filepath):
        """Export configuration to file"""
        try:
            config = {
                'blacklist': self.blacklist,
                'whitelist': self.whitelist,
                'categories_enabled': self.categories_enabled,
            }
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(config, f, indent=2)
            return True
        except (IOError, OSError, TypeError) as e:
            logger.warning(f"Failed to export config: {e}")
            return False

    def _normalize_site(self, site: object, *, keep_www: bool = False) -> Optional[str]:
        """Normalize a site entry to a bare hostname; None if invalid."""
        if not site or not isinstance(site, str):
            return None
        site = site.lower().strip()
        try:
            address = urlsplit(site if site.startswith(('https://', 'http://')) else '//' + site)
            if address.username is not None or (address.port is None and address.netloc.endswith(':')):
                return None
            site = (address.hostname or '').removesuffix('.')
            if not site.isascii():
                ascii_host = site.encode('idna').decode('ascii')
                # The standard codec can map distinct names to plain ASCII.
                # Only keep a conversion that identifies the original hostname.
                if ascii_host.encode('ascii').decode('idna') != site:
                    return None
                site = ascii_host
        except (ValueError, UnicodeError):
            return None
        if not keep_www:
            site = site.removeprefix('www.')
        if not site or site.rsplit('.', 1)[-1].isdigit() or not self._is_valid_hostname(site):
            return None
        return site

    def import_config(self, filepath):
        """Merge site rules and apply category settings from a site-list export."""
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                config = json.load(f)
            if not isinstance(config, dict) or 'backup_version' in config:
                return False
            imported: dict[str, list[str]] = {}
            for key in ('blacklist', 'whitelist'):
                entries = config.get(key, [])
                if not isinstance(entries, list):
                    return False
                sites = []
                for entry in entries:
                    host = self._normalize_site(entry, keep_www=True)
                    if host:
                        # Exported hostnames are exact rules. Pasted URLs follow the Add dialog.
                        if entry.lower().strip().startswith(('http://', 'https://')):
                            base = host.removeprefix('www.')
                            sites.extend((base, f'www.{base}'))
                        else:
                            sites.append(host)
                imported[key] = sites
            categories = config.get('categories_enabled', {})
            if not isinstance(categories, dict):
                return False
            category_updates = {name: flag for name, flag in categories.items() if name in SITE_CATEGORIES}
            if any(not isinstance(flag, bool) for flag in category_updates.values()):
                return False
            if not (imported['blacklist'] or imported['whitelist'] or category_updates):
                return False

            blacklist = list(dict.fromkeys([*self.blacklist, *imported['blacklist']]))
            whitelist = list(dict.fromkeys([*self.whitelist, *imported['whitelist']]))
            categories_enabled = {**self.categories_enabled, **category_updates}
            settings = self._unmodeled_config | self._config_data()
            settings.update(blacklist=blacklist, whitelist=whitelist, categories_enabled=categories_enabled)
            atomic_write_json(self.config_path, settings)
            self.blacklist = blacklist
            self.whitelist = whitelist
            self.categories_enabled = categories_enabled
            return True
        except (OSError, ValueError, TypeError) as e:
            logger.warning(f"Failed to import config: {e}")
            return False

    @staticmethod
    def _schedule_time(value: object) -> str:
        if not isinstance(value, str) or not re.fullmatch(r"(?:[01]?[0-9]|2[0-3]):[0-5][0-9]", value):
            raise ValueError("Schedule times must use HH:MM.")
        return value.zfill(5)

    @classmethod
    def _normalize_schedule(cls, rule: object, *, legacy: bool = False) -> dict[str, Any]:
        if not isinstance(rule, dict):
            raise ValueError("Expected a schedule object.")
        days = rule.get("days")
        if not isinstance(days, list) or not days or not all(type(day) is int and 0 <= day < 7 for day in days):
            raise ValueError("A schedule needs at least one valid weekday.")
        enabled = rule.get("enabled", True)
        if not isinstance(enabled, bool):
            raise ValueError("Invalid schedule enabled flag.")

        start = cls._schedule_time(rule.get("start_time"))
        end = cls._schedule_time(rule.get("end_time"))
        if start == end:
            if not legacy:
                raise ValueError("The start and end times must be different.")
            # Older versions treated identical times as a single active minute.
            minute = (int(start[:2]) * 60 + int(start[3:]) + 1) % 1440
            end = f"{minute // 60:02d}:{minute % 60:02d}"

        identifier = rule.get("id")
        if not isinstance(identifier, str) or not identifier:
            identifier = uuid.uuid4().hex
        return {**rule, "id": identifier, "days": sorted(set(days)), "start_time": start, "end_time": end, "enabled": enabled}

    def _load_schedules(self, value: object, *, strict: bool) -> list[dict[str, Any]]:
        if not isinstance(value, list):
            if strict:
                raise ValueError("Expected a list of blocking schedules.")
            logger.warning("Ignoring invalid blocking schedule list.")
            return []
        schedules = []
        ids: set[str] = set()
        for rule in value:
            try:
                schedule = self._normalize_schedule(rule, legacy=True)
            except ValueError as exc:
                if strict:
                    raise
                logger.warning("Ignoring invalid blocking schedule: %s", exc)
                continue
            if schedule["id"] in ids:
                schedule["id"] = uuid.uuid4().hex
            schedules.append(schedule)
            ids.add(schedule["id"])
        return schedules

    def _save_schedules(self, updated: list[dict[str, Any]]) -> bool:
        previous = self.schedules
        self.schedules = updated
        if self.save_config():
            return True
        self.schedules = previous
        return False

    def add_schedule(self, days: list[int], start_time: str, end_time: str) -> Optional[str]:
        try:
            rule = self._normalize_schedule({"days": days, "start_time": start_time, "end_time": end_time})
        except ValueError as exc:
            logger.warning("Invalid blocking schedule: %s", exc)
            return None
        return str(rule["id"]) if self._save_schedules([*self.schedules, rule]) else None

    def remove_schedule(self, schedule_id: str) -> bool:
        remaining = [rule for rule in self.schedules if rule["id"] != schedule_id]
        return len(remaining) < len(self.schedules) and self._save_schedules(remaining)

    def toggle_schedule(self, schedule_id: str) -> Optional[bool]:
        updated = self.schedules.copy()
        for index, rule in enumerate(updated):
            if rule["id"] == schedule_id:
                enabled = not rule["enabled"]
                updated[index] = {**rule, "enabled": enabled}
                return enabled if self._save_schedules(updated) else None
        return None

    def get_scheduled_block_end(self, now: Optional[datetime] = None) -> Optional[datetime]:
        """End of the continuous active period in local time (end minute excluded)."""
        if not self.schedules:
            return None
        now = now or datetime.now()
        day_minutes = 24 * 60
        week_minutes = 7 * day_minutes
        current = now.weekday() * day_minutes + now.hour * 60 + now.minute
        windows = []
        for rule in self.schedules:
            if not rule["enabled"]:
                continue
            start_time, end_time = rule["start_time"], rule["end_time"]
            start = int(start_time[:2]) * 60 + int(start_time[3:])
            end = int(end_time[:2]) * 60 + int(end_time[3:])
            duration = (end - start) % day_minutes
            for day in rule["days"]:
                start_of_window = day * day_minutes + start
                windows.append((start_of_window, start_of_window + duration))

        # Merge touching windows, including Sunday night into the following week.
        # A continuous seven days repeats indefinitely.
        windows.sort()
        covered_until = current
        for offset in (-week_minutes, 0, week_minutes):
            for start, end in windows:
                if start + offset > covered_until:
                    break
                covered_until = max(covered_until, end + offset)
            if covered_until < offset + week_minutes:
                break
        if covered_until == current:
            return None
        if covered_until - current >= week_minutes:
            return datetime.max.replace(tzinfo=now.tzinfo)
        return now.replace(second=0, microsecond=0) + timedelta(minutes=covered_until - current)

    def is_scheduled_block_time(self) -> bool:
        return self.get_scheduled_block_end() is not None
