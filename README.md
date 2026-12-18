# arvan_bypass

Small reusable Selenium module that bypasses ArvanCloud's challenge page and
returns the final HTML, cookies and metadata.

## Requirements

```bash
pip install selenium
```

Recommended (auto-downloads a matching ChromeDriver):

```bash
pip install webdriver-manager
```

A recent Google Chrome must be installed.

## Quick start

```python
from arvan_bypass import bypass_arvancloud

result = bypass_arvancloud("https://arvancloud.ir/")
if result["success"]:
    print(result["content"][:500])
```

## Return value

A `dict` with:

| Key | Type | Notes |
|---|---|---|
| `success` | `bool` | `False` on error (then `error` is set) |
| `content` | `str` | Final HTML page source |
| `final_url` | `str` | URL after redirects |
| `cookies` | `dict[str, str]` | Name → value |
| `content_length` | `int` | Character count of `content` |
| `challenge_bypassed` | `bool` | `True` if no challenge marker was found |
| `status` | `str` | `"bypassed"` or `"failed"` |
| `error` | `str` | Only present when `success` is `False` |

## Advanced usage

```python
from arvan_bypass import ArvanCloudBypass

bypasser = ArvanCloudBypass(
    "https://example.com/",
    chromedriver_path=None,     # None -> auto (webdriver-manager / Selenium Manager)
    output_dir="./output",      # optional: save HTML/cookies/metadata
    headless=True,
    page_load_wait=5.0,
    redirect_wait=10.0,
)
result = bypasser.bypass()

# Or use as a context manager:
with ArvanCloudBypass("https://example.com/") as b:
    result = b.bypass()
    # driver is closed automatically on exit
```

## Parameters

| Argument | Default | Description |
|---|---|---|
| `target_url` | (required) | URL of the protected page |
| `chromedriver_path` | `None` | Explicit ChromeDriver path. If `None`, the module tries `webdriver-manager` first, then Selenium's built-in driver manager. |
| `output_dir` | `None` | Save `content_*.html`, `cookies_*.json`, `metadata_*.json` here. `None` disables file output. |
| `headless` | `True` | Run Chrome without a window |
| `page_load_wait` | `5.0` | Seconds to wait after each page load |
| `redirect_wait` | `10.0` | Max seconds to wait for a URL redirect |
| `user_agent` | Chrome UA | Override the User-Agent string |

## Logging

The module uses the standard `logging` library. Configure it in your app:

```python
import logging
logging.basicConfig(level=logging.INFO)
```

## Notes

- If you get `session not created ... only supports Chrome version X`, your
  ChromeDriver mismatches Chrome. Leave `chromedriver_path=None` so the module
  auto-resolves a matching driver, or `pip install webdriver-manager`.