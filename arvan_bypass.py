#!/usr/bin/env python3
"""ArvanCloud Protection Bypass — reusable Selenium module.

Example:
    from arvan_bypass import bypass_arvancloud

    result = bypass_arvancloud("https://arvancloud.ir/")
    if result["success"]:
        print(result["content"][:500])
"""

from __future__ import annotations

import json
import logging
import os
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from selenium import webdriver
from selenium.common.exceptions import TimeoutException, WebDriverException
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

__all__ = ["ArvanCloudBypass", "bypass_arvancloud"]

logger = logging.getLogger(__name__)

DEFAULT_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/120.0.0.0 Safari/537.36"
)

CHALLENGE_INDICATORS = (
    "Transferring to the website",
    "در حال انتقال به سایت مورد نظر هستید",
    "error-section--waiting",
    "__arcsjs",
    "__arcsjsc",
)


class ArvanCloudBypass:
    """Bypass an ArvanCloud challenge page using Selenium WebDriver."""

    def __init__(
        self,
        target_url: str,
        chromedriver_path: Optional[str] = None,
        output_dir: Optional[str | Path] = None,
        headless: bool = True,
        page_load_wait: float = 5.0,
        redirect_wait: float = 10.0,
        user_agent: Optional[str] = None,
    ) -> None:
        self.target_url = target_url
        self.chromedriver_path = chromedriver_path
        self.output_dir = Path(output_dir) if output_dir else None
        self.headless = headless
        self.page_load_wait = page_load_wait
        self.redirect_wait = redirect_wait
        self.user_agent = user_agent or DEFAULT_USER_AGENT

        self.driver: Optional[webdriver.Chrome] = None
        self.content: str = ""
        self.cookies: dict[str, str] = {}
        self.final_url: str = target_url

        if self.output_dir is not None:
            self.output_dir.mkdir(parents=True, exist_ok=True)

    # ------------------------------------------------------------ driver

    def _build_options(self) -> Options:
        options = Options()
        if self.headless:
            options.add_argument("--headless=new")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--disable-gpu")
        options.add_argument("--disable-blink-features=AutomationControlled")
        options.add_argument("--window-size=1920,1080")
        options.add_argument(f"--user-agent={self.user_agent}")
        options.add_experimental_option("excludeSwitches", ["enable-automation"])
        options.add_experimental_option("useAutomationExtension", False)
        return options

    def _build_service(self) -> Optional[Service]:
        if self.chromedriver_path:
            if not os.path.exists(self.chromedriver_path):
                raise FileNotFoundError(
                    f"ChromeDriver not found at: {self.chromedriver_path}"
                )
            logger.info("Using ChromeDriver from: %s", self.chromedriver_path)
            return Service(self.chromedriver_path)

        try:
            from webdriver_manager.chrome import ChromeDriverManager
        except ImportError:
            logger.debug(
                "webdriver-manager not installed; using Selenium Manager"
            )
            return None

        try:
            path = ChromeDriverManager().install()
        except Exception as exc:  # noqa: BLE001
            logger.warning(
                "webdriver-manager failed (%s); using Selenium Manager", exc
            )
            return None
        logger.info("Using ChromeDriver from webdriver-manager: %s", path)
        return Service(path)

    def setup_driver(self) -> webdriver.Chrome:
        """Create and configure the Chrome WebDriver."""
        logger.info("Setting up Chrome WebDriver...")
        options = self._build_options()
        service = self._build_service()
        driver = (
            webdriver.Chrome(service=service, options=options)
            if service is not None
            else webdriver.Chrome(options=options)
        )
        driver.execute_script(
            "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
        )
        logger.info("Chrome WebDriver ready")
        return driver

    # ------------------------------------------------------------ bypass

    def bypass(self) -> dict[str, Any]:
        """Run the bypass and return a result dictionary."""
        try:
            self.driver = self.setup_driver()
            logger.info("Loading target URL: %s", self.target_url)
            self.driver.get(self.target_url)

            time.sleep(self.page_load_wait)

            try:
                WebDriverWait(self.driver, self.redirect_wait).until(
                    EC.url_changes(self.target_url)
                )
                logger.info("URL changed, redirect detected")
            except TimeoutException:
                logger.info("No URL change detected")

            time.sleep(self.page_load_wait)

            self.final_url = self.driver.current_url
            logger.info("Final URL: %s", self.final_url)

            self.content = self.driver.page_source
            logger.info("Retrieved content: %d characters", len(self.content))

            self.cookies = {
                c["name"]: c["value"] for c in self.driver.get_cookies()
            }
            logger.info("Retrieved %d cookies", len(self.cookies))

            challenge = self.is_challenge_page(self.content)
            if challenge:
                logger.warning("Still on challenge page; waiting once more...")
                time.sleep(self.page_load_wait)
                self.content = self.driver.page_source
                challenge = self.is_challenge_page(self.content)

            status = "bypassed" if not challenge else "failed"
            logger.info("Bypass status: %s", status)

            if self.output_dir is not None:
                self.save_output()

            return {
                "success": True,
                "final_url": self.final_url,
                "content": self.content,
                "content_length": len(self.content),
                "cookies": self.cookies,
                "challenge_bypassed": not challenge,
                "status": status,
            }

        except WebDriverException as exc:
            logger.error("WebDriver error: %s", exc)
            return {"success": False, "error": str(exc)}
        except Exception as exc:  # noqa: BLE001
            logger.exception("Bypass failed")
            return {"success": False, "error": str(exc)}
        finally:
            self.cleanup()

    # ------------------------------------------------------------ utils

    @staticmethod
    def is_challenge_page(content: str) -> bool:
        """Return True if the HTML still looks like the challenge page."""
        return any(ind in content for ind in CHALLENGE_INDICATORS)

    def save_output(self) -> None:
        """Persist content, cookies and metadata under output_dir."""
        if self.output_dir is None:
            return
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        html_path = self.output_dir / f"content_{stamp}.html"
        html_path.write_text(self.content, encoding="utf-8")

        cookies_path = self.output_dir / f"cookies_{stamp}.json"
        cookies_path.write_text(
            json.dumps(
                {
                    "cookies": self.cookies,
                    "timestamp": stamp,
                    "url": self.final_url,
                },
                indent=2,
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )

        meta_path = self.output_dir / f"metadata_{stamp}.json"
        meta_path.write_text(
            json.dumps(
                {
                    "url": self.final_url,
                    "content_length": len(self.content),
                    "timestamp": stamp,
                    "cookies_count": len(self.cookies),
                },
                indent=2,
            ),
            encoding="utf-8",
        )
        logger.info(
            "Saved output to %s (content, cookies, metadata)", self.output_dir
        )

    def cleanup(self) -> None:
        """Quit the WebDriver."""
        if self.driver is not None:
            try:
                self.driver.quit()
            except Exception as exc:  # noqa: BLE001
                logger.warning("Cleanup error: %s", exc)
            finally:
                self.driver = None

    def __enter__(self) -> "ArvanCloudBypass":
        return self

    def __exit__(self, *exc: Any) -> None:
        self.cleanup()


def bypass_arvancloud(target_url: str, **kwargs: Any) -> dict[str, Any]:
    """One-call helper. Keyword args are forwarded to ``ArvanCloudBypass``."""
    with ArvanCloudBypass(target_url, **kwargs) as bypasser:
        return bypasser.bypass()