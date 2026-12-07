"""
Browser URL Monitor for Light Mode

Monitors active browser windows and detects when users visit blocked sites.
Shows toast notifications instead of blocking. No admin privileges required.

Detection Methods:
1. UI Automation - Reads the actual URL from browser address bar (most reliable)
2. Title fallback - Reads the final site label in a verified browser window
"""

import ctypes
from ctypes import wintypes
import ntpath
import re
import threading
import time
from typing import Optional, Callable, List, Set, Tuple
from functools import lru_cache
from urllib.parse import urlsplit


# Windows API for getting active window title and process info
try:
    user32 = ctypes.windll.user32
    kernel32 = ctypes.windll.kernel32
    user32.GetForegroundWindow.restype = wintypes.HWND
    user32.GetWindowTextLengthW.argtypes = [wintypes.HWND]
    user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel32.OpenProcess.restype = wintypes.HANDLE
    kernel32.QueryFullProcessImageNameW.argtypes = [
        wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD)
    ]
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
    WINDOWS_API_AVAILABLE = True
except Exception:
    WINDOWS_API_AVAILABLE = False
    user32 = None
    kernel32 = None


BROWSER_EXECUTABLES = {
    'chrome.exe': 'chrome', 'msedge.exe': 'edge', 'firefox.exe': 'firefox',
    'brave.exe': 'brave', 'opera.exe': 'opera', 'vivaldi.exe': 'vivaldi',
    'chromium.exe': 'chromium',
}

BROWSER_TITLES = {
    'google chrome', 'chrome', 'microsoft edge', 'edge', 'mozilla firefox',
    'firefox', 'brave', 'opera', 'opera gx', 'vivaldi', 'chromium',
}


# Known site name to domain mappings
# These map page title patterns to their domains
KNOWN_SITE_MAPPINGS = {
    # Social Media
    'youtube': 'youtube.com',
    'reddit': 'reddit.com',
    'twitter': 'twitter.com',
    'x.com': 'x.com',
    'facebook': 'facebook.com',
    'instagram': 'instagram.com',
    'tiktok': 'tiktok.com',
    'linkedin': 'linkedin.com',
    'pinterest': 'pinterest.com',
    'snapchat': 'snapchat.com',
    'tumblr': 'tumblr.com',
    'discord': 'discord.com',
    'twitch': 'twitch.tv',
    'threads': 'threads.net',
    'bluesky': 'bsky.app',
    'mastodon': 'mastodon.social',
    
    # Entertainment / Streaming
    'netflix': 'netflix.com',
    'hulu': 'hulu.com',
    'amazon prime': 'primevideo.com',
    'prime video': 'primevideo.com',
    'disney+': 'disneyplus.com',
    'disney plus': 'disneyplus.com',
    'hbo max': 'max.com',
    'paramount+': 'paramountplus.com',
    'crunchyroll': 'crunchyroll.com',
    'spotify': 'spotify.com',
    'soundcloud': 'soundcloud.com',
    'vimeo': 'vimeo.com',
    'dailymotion': 'dailymotion.com',
    
    # Gaming
    'steam': 'steampowered.com',
    'epic games': 'epicgames.com',
    'itch.io': 'itch.io',
    'roblox': 'roblox.com',
    'miniclip': 'miniclip.com',
    'kongregate': 'kongregate.com',
    'armor games': 'armorgames.com',
    'poki': 'poki.com',
    'crazygames': 'crazygames.com',
    
    # News / Media
    'cnn': 'cnn.com',
    'bbc': 'bbc.com',
    'nytimes': 'nytimes.com',
    'new york times': 'nytimes.com',
    'washington post': 'washingtonpost.com',
    'the guardian': 'theguardian.com',
    'huffpost': 'huffpost.com',
    'buzzfeed': 'buzzfeed.com',
    'vice': 'vice.com',
    
    # Shopping
    'amazon': 'amazon.com',
    'ebay': 'ebay.com',
    'etsy': 'etsy.com',
    'alibaba': 'alibaba.com',
    'aliexpress': 'aliexpress.com',
    'wish': 'wish.com',
    'shopify': 'shopify.com',
    'walmart': 'walmart.com',
    'target': 'target.com',
    
    # Messaging
    'whatsapp': 'web.whatsapp.com',
    'telegram': 'web.telegram.org',
    'messenger': 'messenger.com',
    'slack': 'slack.com',
    'signal': 'signal.org',
    
    # Dating
    'tinder': 'tinder.com',
    'bumble': 'bumble.com',
    'hinge': 'hinge.co',
    'okcupid': 'okcupid.com',
    'match.com': 'match.com',
    
    # Other distractions
    'imgur': 'imgur.com',
    'giphy': 'giphy.com',
    '9gag': '9gag.com',
    'quora': 'quora.com',
    'medium': 'medium.com',
}


def get_active_window_info() -> Tuple[int, str]:
    """
    Get the window handle and title of the currently active window.
    
    Returns:
        Tuple of (hwnd, title)
    """
    if not WINDOWS_API_AVAILABLE:
        return 0, ""
    
    try:
        hwnd = user32.GetForegroundWindow()
        if not hwnd:
            return 0, ""
        
        # Get window title length
        length = user32.GetWindowTextLengthW(hwnd) + 1
        if length <= 1:
            return hwnd, ""
        
        # Get window title
        buffer = ctypes.create_unicode_buffer(length)
        user32.GetWindowTextW(hwnd, buffer, length)
        return hwnd, buffer.value
    except Exception:
        return 0, ""


def get_active_window_title() -> str:
    """Get the title of the currently active window."""
    _, title = get_active_window_info()
    return title


def get_window_browser(hwnd: int) -> Optional[str]:
    """Identify a foreground browser by the executable that owns its window."""
    if not WINDOWS_API_AVAILABLE or not hwnd:
        return None
    pid = wintypes.DWORD()
    if not user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid)):
        return None
    process = kernel32.OpenProcess(0x1000, False, pid.value)  # PROCESS_QUERY_LIMITED_INFORMATION
    if not process:
        return None
    try:
        size = wintypes.DWORD(32768)
        path = ctypes.create_unicode_buffer(size.value)
        if kernel32.QueryFullProcessImageNameW(process, 0, path, ctypes.byref(size)):
            return BROWSER_EXECUTABLES.get(ntpath.basename(path.value).lower())
        return None
    finally:
        kernel32.CloseHandle(process)


@lru_cache(maxsize=1)
def _automation_backends():
    """Resolve the optional address-bar readers once per process."""
    try:
        import uiautomation
    except Exception:  # An optional provider can be installed but fail to initialize.
        uiautomation = None
    try:
        import comtypes.client
    except Exception:
        comtypes = None
    return uiautomation, comtypes


def get_browser_url_from_address_bar(hwnd: int, browser_name: str) -> Optional[str]:
    """
    Try to get the URL from browser address bar using UI Automation.
    
    This is the most reliable method but requires optional dependencies.
    Falls back gracefully if not available.
    
    Args:
        hwnd: Window handle of the browser
        browser_name: Name of the browser (chrome, edge, firefox, etc.)
        
    Returns:
        URL string if found, None otherwise
    """
    if not WINDOWS_API_AVAILABLE or not hwnd:
        return None
    
    # Method 1: Try uiautomation package (most reliable, lightweight)
    auto, comtypes = _automation_backends()
    if auto is not None:
        try:
            control = auto.ControlFromHandle(hwnd)
            if browser_name == 'firefox':
                edit = control.EditControl(searchDepth=10, AutomationId='urlbar-input')
            else:
                edit = control.EditControl(searchDepth=10, AutomationId='addressEditBox')
                if not edit.Exists(0, 0):
                    edit = control.EditControl(searchDepth=10, Name='Address and search bar')
            if edit.Exists(0, 0):
                return edit.GetValuePattern().Value or None
            return None
        except Exception:
            pass
    
    # Method 2: Try comtypes (heavier dependency)
    if comtypes is None:
        return None
    try:
        interfaces = comtypes.client.GetModule('UIAutomationCore.dll')
        uia = comtypes.client.CreateObject(
            "{ff48dba4-60ef-4201-aa87-54103eef594e}",  # CUIAutomation CLSID
            interface=interfaces.IUIAutomation
        )
        
        # Get the element from window handle
        element = uia.ElementFromHandle(hwnd)
        if not element:
            return None
        
        # Ask the provider for the address field, avoiding enumeration of every edit.
        edit_condition = uia.CreatePropertyCondition(30003, 50004)  # UIA_ControlTypePropertyId
        selectors = ((30011, 'urlbar-input'),) if browser_name == 'firefox' else (
            (30011, 'addressEditBox'), (30005, 'Address and search bar')
        )
        for property_id, value in selectors:
            condition = uia.CreateAndCondition(edit_condition, uia.CreatePropertyCondition(property_id, value))
            edit = element.FindFirst(4, condition)  # TreeScope_Descendants
            if edit:
                pattern = edit.GetCurrentPattern(10002)  # UIA_ValuePatternId
                if pattern:
                    return pattern.QueryInterface(interfaces.IUIAutomationValuePattern).CurrentValue or None
        
        return None
        
    except ImportError:
        pass
    except Exception:
        pass
    
    return None


def _title_site_label(title: str) -> str:
    """Get the final site label, after removing a browser name at the end."""
    parts = re.split(r'\s+[-|–—]\s+', title.strip().lower())
    if parts[-1] in BROWSER_TITLES:
        parts.pop()
    return parts[-1].strip() if parts else ''


def match_title_to_known_site(title: str) -> Optional[str]:
    """Recognize a complete site label, such as 'Video title - YouTube'."""
    return KNOWN_SITE_MAPPINGS.get(_title_site_label(title))


def extract_domain_from_title(title: str) -> Optional[str]:
    """Recognize a complete hostname or URL in the final title segment."""
    label = _title_site_label(title)
    if any(char.isspace() for char in label):
        return None
    if label.startswith(('http://', 'https://')) or not any(c in label for c in '/?#@:'):
        return _clean_domain(label) or None
    return None


def _clean_domain(address: str) -> str:
    """Extract the exact HTTP(S) hostname from an address or domain rule."""
    if not isinstance(address, str):
        return ''
    address = address.strip()
    if not address:
        return ''
    try:
        parts = urlsplit(address if '://' in address else '//' + address)
        if parts.scheme and parts.scheme not in ('http', 'https'):
            return ''
        if not parts.scheme and '@' in parts.netloc:
            return ''
        if parts.port is None and parts.netloc.endswith(':'):
            return ''
        host = (parts.hostname or '').lower().removesuffix('.')
        if not host.isascii():
            ascii_host = host.encode('idna').decode('ascii')
            if ascii_host.encode('ascii').decode('idna') != host:
                return ''
            host = ascii_host
    except ValueError:
        return ''
    if '.' not in host or len(host) > 253 or host.rsplit('.', 1)[-1].isdigit():
        return ''
    if not all(re.fullmatch(r'[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?', label)
               for label in host.split('.')):
        return ''
    return host


class BrowserMonitor:
    """
    Monitors browser windows for blocked site access in Light Mode.
    
    Usage:
        monitor = BrowserMonitor(blocked_sites, on_violation_callback)
        monitor.start()
        # ... later ...
        monitor.stop()
    """
    
    def __init__(
        self,
        blocked_sites: List[str],
        on_violation: Callable[[str], None],
        check_interval: float = 2.0,
        cooldown_seconds: int = 30,
        *,
        allowed_sites: Optional[List[str]] = None,
    ):
        """
        Initialize the browser monitor.
        
        Args:
            blocked_sites: List of domains to watch for
            on_violation: Callback when user visits a blocked site (receives domain)
            check_interval: How often to check (seconds)
            cooldown_seconds: Don't re-notify for same site within this period
            allowed_sites: Explicit allow rules that take precedence at the same hostname
        """
        self._lock = threading.Lock()  # Must be first - used by update_blocked_sites
        self._stop_event: Optional[threading.Event] = None
        self._thread: Optional[threading.Thread] = None
        self._last_notifications: dict = {}  # domain -> last notification time
        
        self.blocked_sites: Set[str] = set()
        self.allowed_sites = {host for site in allowed_sites or [] if (host := _clean_domain(site))}
        self.update_blocked_sites(blocked_sites)
        self.on_violation = on_violation
        self.check_interval = check_interval
        self.cooldown_seconds = cooldown_seconds
    
    def update_blocked_sites(self, sites: List[str]) -> None:
        """Update the list of blocked sites."""
        cleaned = {host for site in sites if site and (host := _clean_domain(site))}
        with self._lock:
            self.blocked_sites = cleaned
    
    def start(self) -> None:
        """Start monitoring browser windows."""
        if not WINDOWS_API_AVAILABLE:
            raise RuntimeError("Browser monitoring requires Windows foreground-window APIs.")
        with self._lock:
            if self._thread is not None:
                return
            stop_event = threading.Event()
            thread = threading.Thread(target=self._monitor_loop, args=(stop_event,), daemon=True)
            thread.start()
            self._stop_event = stop_event
            self._thread = thread
    
    def stop(self) -> None:
        """Stop monitoring."""
        with self._lock:
            if self._stop_event is not None:
                self._stop_event.set()
            thread = self._thread
            self._thread = None
            self._stop_event = None
            self._last_notifications.clear()
        if thread and thread is not threading.current_thread():
            # A slow accessibility provider may still be returning from a native call.
            thread.join(timeout=0.1)
    
    def _monitor_loop(self, stop_event: threading.Event) -> None:
        """Main monitoring loop."""
        _, comtypes = _automation_backends()
        initialized = False
        try:
            if comtypes is not None:
                try:
                    comtypes.CoInitializeEx()
                    initialized = True
                except OSError:
                    pass  # Title-based monitoring remains available.
            while not stop_event.is_set():
                try:
                    self._check_active_window(stop_event)
                except Exception:
                    pass  # A browser can disappear during a window query.
                stop_event.wait(self.check_interval)
        finally:
            if initialized:
                comtypes.CoUninitialize()
    
    def _check_active_window(self, stop_event: Optional[threading.Event] = None) -> None:
        """
        Check if the active window is visiting a blocked site.
        
        Uses multiple detection methods:
        1. UI Automation to read actual URL from address bar (most reliable)
        2. Known site name matching (e.g., "YouTube" → youtube.com)
        3. Domain extraction from window title (fallback)
        """
        hwnd, title = get_active_window_info()
        if not hwnd:
            return
        
        browser_name = get_window_browser(hwnd)
        if not browser_name:
            return
        
        url = get_browser_url_from_address_bar(hwnd, browser_name)
        if url:
            domain = _clean_domain(url)
        else:
            domain = extract_domain_from_title(title)
            if not domain:
                domain = match_title_to_known_site(title)
                # A brand label cannot distinguish an allowed subdomain from the blocked site.
                if domain and any(site.endswith('.' + domain) for site in self.allowed_sites):
                    return
        
        if not domain:
            return
        
        # Check if this domain (or parent domain) is blocked
        with self._lock:
            blocked_sites = self.blocked_sites
        
        matched_site = self._matches_blocked(domain, blocked_sites)
        if not matched_site:
            return
        
        # Check cooldown
        with self._lock:
            if stop_event is not None and stop_event.is_set():
                return
            now = time.monotonic()
            last_notify = self._last_notifications.get(matched_site)
            if last_notify is not None and now - last_notify < self.cooldown_seconds:
                return
            self._last_notifications[matched_site] = now
        if self.on_violation:
            try:
                self.on_violation(matched_site)
            except Exception:
                pass
    
    def _matches_blocked(self, domain: str, blocked_sites: Set[str]) -> Optional[str]:
        """Resolve the closest domain rule, with an explicit allow winning ties."""
        candidate = domain
        while '.' in candidate:
            if candidate in self.allowed_sites:
                return None
            if candidate in blocked_sites:
                return candidate
            candidate = candidate.partition('.')[2]
        return None


# Singleton instance for app-wide use
_monitor_instance: Optional[BrowserMonitor] = None


def get_browser_monitor() -> Optional[BrowserMonitor]:
    """Get the global browser monitor instance."""
    return _monitor_instance


def create_browser_monitor(
    blocked_sites: List[str],
    on_violation: Callable[[str], None],
    *,
    allowed_sites: Optional[List[str]] = None,
) -> BrowserMonitor:
    """Create and register the global browser monitor."""
    global _monitor_instance
    
    if _monitor_instance:
        _monitor_instance.stop()
    
    _monitor_instance = BrowserMonitor(blocked_sites, on_violation, allowed_sites=allowed_sites)
    return _monitor_instance
