"""Browser and Network Verification Tools for JARVIS."""

from __future__ import annotations

import os
import socket
import urllib.error
import urllib.request
from typing import Any, Dict, List, Optional
from app.tools.web import fetch_url_content


def _get_playwright_browser(p: Any, headless: bool = True) -> Any:
    """Launch Playwright browser using native Edge/Chrome or standard chromium."""
    # 1. Try msedge (native on Windows)
    try:
        return p.chromium.launch(channel="msedge", headless=headless)
    except Exception:
        pass

    # 2. Try chrome
    try:
        return p.chromium.launch(channel="chrome", headless=headless)
    except Exception:
        pass

    # 3. Standard chromium
    return p.chromium.launch(headless=headless)


def browser_open(url: str, headless: bool = True) -> Dict[str, Any]:
    """Open a URL in browser session, verify DOM rendering, and extract title/content."""
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            browser = _get_playwright_browser(p, headless=headless)
            page = browser.new_page()
            response = page.goto(url, timeout=15000, wait_until="load")
            status_code = response.status if response else 200
            title = page.title()
            content = page.content()
            browser.close()
            return {
                "url": url,
                "status_code": status_code,
                "title": title,
                "length": len(content),
                "success": True,
                "provider": "playwright",
            }
    except Exception as e:
        # Fallback to HTTP content fetcher
        res = fetch_url_content(url)
        res["provider"] = "http_fallback"
        res["error_note"] = str(e)
        return res


def browser_screenshot(url: str, output_path: str = "./logs/screenshot.png") -> Dict[str, Any]:
    """Capture real visual screenshot of a running web application page using Playwright."""
    try:
        from playwright.sync_api import sync_playwright
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        with sync_playwright() as p:
            browser = _get_playwright_browser(p, headless=True)
            page = browser.new_page()
            page.goto(url, timeout=15000, wait_until="load")
            page.screenshot(path=output_path, full_page=True)
            title = page.title()
            browser.close()
            return {
                "url": url,
                "title": title,
                "screenshot_path": output_path,
                "success": True,
            }
    except Exception as e:
        return {
            "url": url,
            "error": f"Playwright screenshot error: {str(e)}",
            "success": False,
        }


def check_port_listening(port: int, host: str = "127.0.0.1") -> Dict[str, Any]:
    """Check if a specific port is actively listening for incoming TCP connections."""
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(2.0)
    try:
        res = s.connect_ex((host, port))
        is_open = (res == 0)
        s.close()
        return {
            "host": host,
            "port": port,
            "is_listening": is_open,
            "message": f"Port {port} on {host} is {'ACTIVE / LISTENING' if is_open else 'CLOSED / REFUSED'}",
        }
    except Exception as e:
        return {
            "host": host,
            "port": port,
            "is_listening": False,
            "error": str(e),
        }


def http_health_probe(url: str, timeout_seconds: int = 5) -> Dict[str, Any]:
    """Execute a real HTTP health probe against an endpoint and report actual status code and headers."""
    if not url.startswith("http://") and not url.startswith("https://"):
        url = f"http://{url}"

    req = urllib.request.Request(
        url,
        headers={"User-Agent": "JARVIS-Health-Probe/2.0"},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout_seconds) as response:
            status = response.getcode()
            headers = dict(response.info())
            body_preview = response.read(500).decode("utf-8", errors="replace")
            return {
                "url": url,
                "success": True,
                "status_code": status,
                "body_preview": body_preview,
                "is_online": True,
                "message": f"HTTP {status} OK: Endpoint responded successfully.",
            }
    except urllib.error.HTTPError as e:
        return {
            "url": url,
            "success": False,
            "status_code": e.code,
            "is_online": True,
            "message": f"HTTP {e.code} Error: Server responded with error status.",
        }
    except urllib.error.URLError as e:
        return {
            "url": url,
            "success": False,
            "status_code": None,
            "is_online": False,
            "message": f"Connection Failed: {e.reason}",
        }
    except Exception as e:
        return {
            "url": url,
            "success": False,
            "status_code": None,
            "is_online": False,
            "message": f"Error probing endpoint: {str(e)}",
        }


def register_browser_tools(registry: Any) -> None:
    """Register browser and network verification tools with registry."""
    registry.register("browser_open", browser_open, "Open a URL in browser and verify DOM.", category="browser")
    registry.register("browser_screenshot", browser_screenshot, "Capture a screenshot of a URL.", category="browser")
    registry.register("check_port_listening", check_port_listening, "Check if TCP port is active.", category="network")
    registry.register("http_health_probe", http_health_probe, "Probe HTTP endpoint health.", category="network")
