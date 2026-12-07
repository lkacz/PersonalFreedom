"""
Bypass Attempt Logger for Personal Liberty
Runs a local HTTP server to log attempts to access blocked sites.

When the hosts file redirects a site to 127.0.0.1, ordinary HTTP on port 80
can reach this listener. HTTPS traffic does not produce an HTTP request here.
We log these attempts to help users understand their distraction patterns.
"""

from __future__ import annotations

import threading
import json
import logging
import os
import sys
from datetime import datetime
from pathlib import Path
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
import socket
import html

logger = logging.getLogger(__name__)

# Path for storing bypass attempts
if getattr(sys, 'frozen', False):
    APP_DIR = Path(sys.executable).parent
else:
    APP_DIR = Path(__file__).parent

BYPASS_LOG_PATH = APP_DIR / "bypass_attempts.json"


class ReminderHTTPServer(ThreadingHTTPServer):
    """Keep the request loop responsive while browsers hold idle connections."""

    allow_reuse_address = sys.platform != "win32"

    def server_bind(self):
        if sys.platform == "win32":
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()


class BypassAttemptHandler(BaseHTTPRequestHandler):
    """HTTP handler that logs bypass attempts and shows a focus reminder."""
    
    # Class variable to store the logger instance
    bypass_logger: BypassLogger | None = None
    blocked_hosts: frozenset[str] | None = None
    timeout = 5
    
    def log_message(self, format, *args):
        """Suppress default HTTP logging."""
        pass
    
    def do_GET(self):
        """Handle GET requests - log the attempt and show reminder page."""
        self._handle_request()
    
    def do_POST(self):
        """Handle POST requests."""
        self._handle_request()
    
    def do_HEAD(self):
        """Handle HEAD requests."""
        self._handle_request()
    
    def _handle_request(self):
        """Log the bypass attempt and return a focus reminder page."""
        try:
            # Extract the host from the request
            host = self.headers.get('Host', '').partition(':')[0].lower().rstrip('.')
            if self.blocked_hosts is not None and host not in self.blocked_hosts:
                self.send_error(404)
                return
            
            # Log the attempt
            if self.bypass_logger and not self.bypass_logger.log_attempt(host, self.path, source=self.server):
                self.send_error(404)
                return
            
            # Send focus reminder page
            self.send_response(200)
            page = self._generate_reminder_page(html.escape(host)).encode('utf-8')
            self.send_header('Content-type', 'text/html; charset=utf-8')
            self.send_header('Content-Length', str(len(page)))
            self._send_no_cache_headers()
            self.end_headers()
            
            if self.command != 'HEAD':
                self.wfile.write(page)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass  # Client disconnected, ignore
        except Exception:
            pass  # Silently handle any other HTTP handler errors

    def _send_no_cache_headers(self) -> None:
        """Prevent browsers from caching the local reminder as site content."""
        self.send_header('Cache-Control', 'no-store, no-cache, must-revalidate, max-age=0')
        self.send_header('Pragma', 'no-cache')
        self.send_header('Expires', '0')
    
    def _generate_reminder_page(self, blocked_site: str) -> str:
        """Generate an HTML page reminding user to stay focused."""
        return f'''<!DOCTYPE html>
<html>
<head>
    <title>🔒 Stay Focused!</title>
    <meta charset="UTF-8">
    <link rel="icon" href="data:,">
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            display: flex;
            align-items: center;
            justify-content: center;
            color: white;
            text-align: center;
            padding: 20px;
        }}
        .container {{
            background: rgba(255,255,255,0.15);
            backdrop-filter: blur(10px);
            border-radius: 20px;
            padding: 40px;
            max-width: 500px;
            box-shadow: 0 8px 32px rgba(0,0,0,0.3);
        }}
        .icon {{ font-size: 80px; margin-bottom: 20px; }}
        h1 {{ font-size: 2.5em; margin-bottom: 15px; }}
        .blocked-site {{
            background: rgba(255,255,255,0.2);
            padding: 10px 20px;
            border-radius: 10px;
            font-family: monospace;
            margin: 20px 0;
            word-break: break-all;
        }}
        p {{ font-size: 1.1em; line-height: 1.6; margin: 15px 0; opacity: 0.9; }}
        .tips {{
            text-align: left;
            background: rgba(0,0,0,0.2);
            padding: 20px;
            border-radius: 10px;
            margin-top: 20px;
        }}
        .tips h3 {{ margin-bottom: 10px; }}
        .tips li {{ margin: 8px 0; padding-left: 10px; }}
        .counter {{
            font-size: 0.9em;
            opacity: 0.7;
            margin-top: 20px;
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="icon">🔒</div>
        <h1>Stay Focused!</h1>
        <p>You tried to access a blocked site:</p>
        <div class="blocked-site">{blocked_site}</div>
        <p>This site is blocked during your focus session to help you stay productive.</p>
        
        <div class="tips">
            <h3>💡 Quick Tips:</h3>
            <ul>
                <li>Take a deep breath - the urge will pass</li>
                <li>Remember why you started this focus session</li>
                <li>Try a quick stretch or walk instead</li>
                <li>Write down what you wanted to check - review it later</li>
            </ul>
        </div>
        
        <p class="counter">This attempt has been logged for your productivity insights.</p>
    </div>
</body>
</html>'''


class BypassLogger:
    """Logs and tracks bypass attempts during focus sessions."""
    
    def __init__(self, log_path: Path | None = None):
        """Initialize the bypass logger.
        
        Args:
            log_path: Optional path for storing bypass attempts. 
                      If None, uses the default app-level path.
                      For per-user isolation, pass user_dir / 'bypass_attempts.json'.
        """
        self._lock = threading.Lock()  # Thread safety for shared state
        self._server_lock = threading.Lock()  # Serialize start/stop across complete lifetimes.
        self._log_path = log_path if log_path else BYPASS_LOG_PATH
        self.attempts = self._load_attempts()
        self.server: ReminderHTTPServer | None = None
        self.server_thread: threading.Thread | None = None
        self.current_session_attempts: list[dict[str, str]] = []
        # Retain the completed session's result after stop_server clears its working list.
        self.session_was_clean: bool | None = None
        self._running = False
    
    def _load_attempts(self) -> dict:
        """Load existing bypass attempts from file."""
        defaults = {
            "total_attempts": 0,
            "attempts_by_site": {},
            "attempts_by_hour": {str(i): 0 for i in range(24)},
            "daily_attempts": {},
            "session_history": []
        }
        loaded = {}
        if self._log_path.exists():
            try:
                with open(self._log_path, 'r', encoding='utf-8') as f:
                    loaded = json.load(f)
            except (ValueError, OSError):
                loaded = {}
        if not isinstance(loaded, dict):
            loaded = {}

        # Merge and normalize schema
        data = {**defaults, **loaded}
        if not isinstance(data.get("attempts_by_site"), dict):
            data["attempts_by_site"] = {}
        if not isinstance(data.get("attempts_by_hour"), dict):
            data["attempts_by_hour"] = {}
        if not isinstance(data.get("daily_attempts"), dict):
            data["daily_attempts"] = {}
        if not isinstance(data.get("session_history"), list):
            data["session_history"] = []

        # Ensure all hour buckets exist
        for hour in range(24):
            data["attempts_by_hour"].setdefault(str(hour), 0)

        return data
    
    def _save_attempts(self):
        """Save bypass attempts to file atomically."""
        temp_path = self._log_path.with_suffix('.tmp')
        # Serialize snapshots and replacement as one operation so simultaneous
        # HTTP requests cannot overwrite a newer count with an older one.
        with self._lock:
            try:
                with temp_path.open('w', encoding='utf-8') as output:
                    json.dump(self.attempts, output, indent=2)
                os.replace(temp_path, self._log_path)
            except OSError as exc:
                logger.warning("Could not save bypass attempts: %s", exc)
                try:
                    temp_path.unlink(missing_ok=True)
                except OSError:
                    pass

    def log_attempt(self, site: str, path: str = "/", *, source=None) -> bool:
        """Log a single bypass attempt."""
        now = datetime.now()
        today = now.strftime("%Y-%m-%d")
        hour = str(now.hour)
        
        # Clean up site name
        site = site.split(':')[0].lower()  # Remove port if present
        
        attempt = {
            "timestamp": now.isoformat(),
            "site": site,
            "path": path
        }
        
        with self._lock:
            # Skip logging if server was started (server_thread exists) but is now stopping
            # This prevents race condition during shutdown
            if source is not None and (source is not self.server or not self._running):
                return False
            if self.server_thread is not None and not self._running:
                return False
            
            # Update statistics
            self.attempts["total_attempts"] += 1
            
            # By site
            self.attempts["attempts_by_site"].setdefault(site, 0)
            self.attempts["attempts_by_site"][site] += 1
            
            # By hour
            self.attempts["attempts_by_hour"].setdefault(hour, 0)
            self.attempts["attempts_by_hour"][hour] += 1
            
            # By day
            self.attempts["daily_attempts"].setdefault(today, 0)
            self.attempts["daily_attempts"][today] += 1
            
            # Current session
            self.session_was_clean = False
            self.current_session_attempts.append(attempt)
            
            # Save periodically (every 5 attempts)
            should_save = self.attempts["total_attempts"] % 5 == 0
        
        if should_save:
            self._save_attempts()
        
        logger.info("HTTP attempt logged for %s", site)
        return True
    
    def start_server(self, port: int = 80, *, blocked_sites=None) -> bool:
        """Listen for requests to the exact hostnames redirected by this session."""
        with self._server_lock:
            if self._running:
                return True
            if self.server is not None:
                self._stop_server()
            self.session_was_clean = None

            class ProfileAttemptHandler(BypassAttemptHandler):
                bypass_logger = self
                blocked_hosts = frozenset(blocked_sites) if blocked_sites is not None else None

            try:
                server = ReminderHTTPServer(('127.0.0.1', port), ProfileAttemptHandler)
            except OSError as exc:
                # The hosts file changes addresses, not ports. A listener on a
                # different port would incorrectly report a clean session.
                logger.warning("HTTP attempt monitoring unavailable on port %d: %s", port, exc)
                return False

            with self._lock:
                self.server = server
                self.session_was_clean = True
                self._running = True
            try:
                self.server_thread = threading.Thread(target=self._run_server, args=(server,), daemon=True)
                self.server_thread.start()
            except RuntimeError as exc:
                with self._lock:
                    self._running = False
                    self.session_was_clean = None
                server.server_close()
                self.server = None
                self.server_thread = None
                logger.warning("Could not start bypass logger thread: %s", exc)
                return False
            return True

    def _run_server(self, server: ReminderHTTPServer):
        try:
            server.serve_forever(poll_interval=0.1)
        except Exception as exc:
            logger.error("Bypass logger server error: %s", exc)
        finally:
            with self._lock:
                if self._running and self.session_was_clean is True:
                    self.session_was_clean = None
                self._running = False

    def stop_server(self):
        with self._server_lock:
            if self.server is not None:
                self._stop_server()

    def _stop_server(self):
        server = self.server
        with self._lock:
            self._running = False
        if self.server_thread is None or self.server_thread.is_alive():
            server.shutdown()
        if self.server_thread:
            self.server_thread.join(timeout=1.0)
        server.server_close()
        self.server = None
        self.server_thread = None

        with self._lock:
            # Save session summary
            if self.current_session_attempts:
                session_summary = {
                    "date": datetime.now().isoformat(),
                    "attempt_count": len(self.current_session_attempts),
                    "sites": list(set(a["site"] for a in self.current_session_attempts))
                }
                self.attempts["session_history"].append(session_summary)

                # Keep only last 100 sessions
                if len(self.attempts["session_history"]) > 100:
                    self.attempts["session_history"] = self.attempts["session_history"][-100:]

            # Prune daily_attempts to prevent unbounded growth (keep last 90 days)
            if len(self.attempts["daily_attempts"]) > 90:
                sorted_days = sorted(self.attempts["daily_attempts"].keys())
                days_to_remove = sorted_days[:-90]
                for day in days_to_remove:
                    del self.attempts["daily_attempts"][day]

            self.current_session_attempts = []

        self._save_attempts()

        logger.info("Bypass logger server stopped")

    def get_statistics(self) -> dict:
        """Get bypass attempt statistics for display."""
        with self._lock:
            attempts_copy = {
                "total_attempts": self.attempts["total_attempts"],
                "attempts_by_site": dict(self.attempts["attempts_by_site"]),
                "attempts_by_hour": dict(self.attempts["attempts_by_hour"]),
                "daily_attempts": dict(self.attempts["daily_attempts"]),
            }
            current_session_copy = list(self.current_session_attempts)
        
        # Top distraction sites
        sorted_sites = sorted(
            attempts_copy["attempts_by_site"].items(),
            key=lambda x: x[1],
            reverse=True
        )[:10]
        
        # Peak distraction hours
        sorted_hours = sorted(
            attempts_copy["attempts_by_hour"].items(),
            key=lambda x: x[1],
            reverse=True
        )[:5]
        
        # Recent trend (last 7 days)
        from datetime import timedelta
        recent_days = []
        for i in range(7):
            date = (datetime.now() - timedelta(days=i)).strftime("%Y-%m-%d")
            count = attempts_copy["daily_attempts"].get(date, 0)
            recent_days.append((date, count))
        
        return {
            "total_attempts": attempts_copy["total_attempts"],
            "top_sites": sorted_sites,
            "peak_hours": sorted_hours,
            "recent_trend": list(reversed(recent_days)),
            "current_session": len(current_session_copy),
            "session_sites": list(set(a["site"] for a in current_session_copy))
        }
    
    def get_insights(self) -> list:
        """Generate insights about distraction patterns."""
        insights = []
        stats = self.get_statistics()
        
        if stats["total_attempts"] == 0:
            return ["No bypass attempts recorded yet. Great focus! 🎉"]
        
        # Top distraction site
        if stats["top_sites"]:
            top_site, count = stats["top_sites"][0]
            insights.append(f"🎯 Your #1 distraction: {top_site} ({count} attempts)")
        
        # Peak distraction time
        if stats["peak_hours"]:
            peak_hour, count = stats["peak_hours"][0]
            hour_int = int(peak_hour)
            time_str = f"{hour_int}:00-{hour_int+1}:00"
            if hour_int < 12:
                period = "morning"
            elif hour_int < 17:
                period = "afternoon"
            else:
                period = "evening"
            insights.append(f"⏰ Most distracted in the {period} ({time_str})")
        
        # Trend analysis
        recent = stats["recent_trend"]
        if len(recent) >= 7:
            first_half = sum(d[1] for d in recent[:3])
            second_half = sum(d[1] for d in recent[4:])
            if second_half < first_half * 0.7:
                insights.append("📉 Great progress! Distractions down this week!")
            elif second_half > first_half * 1.3:
                insights.append("📈 Distraction attempts increasing - stay vigilant!")
        
        return insights


# Singleton instance with thread-safe initialization
_bypass_logger_instance = None
_bypass_logger_lock = threading.Lock()

def get_bypass_logger() -> BypassLogger:
    """Get the singleton bypass logger instance (thread-safe)."""
    global _bypass_logger_instance
    if _bypass_logger_instance is None:
        with _bypass_logger_lock:
            # Double-check after acquiring lock
            if _bypass_logger_instance is None:
                _bypass_logger_instance = BypassLogger()
    return _bypass_logger_instance


def create_bypass_logger_for_user(user_dir: Path) -> BypassLogger:
    """Create a bypass logger for a specific user directory.
    
    This creates a user-isolated bypass logger that stores attempts
    in the user's profile directory for privacy.
    
    Args:
        user_dir: The user's profile directory path.
        
    Returns:
        A new BypassLogger instance with user-specific storage.
    """
    if user_dir:
        log_path = user_dir / "bypass_attempts.json"
    else:
        log_path = BYPASS_LOG_PATH
    return BypassLogger(log_path=log_path)
