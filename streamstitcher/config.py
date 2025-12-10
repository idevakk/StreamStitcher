import json
import os
from pathlib import Path

CONFIG_FILE = Path.home() / ".streamstitcher.json"

DEFAULT_CONFIG = {
    "filename_delimiter": " by Teacher On: ",
    "default_threads": 10,
    "default_retries": 3,
    "output_folder": "output",
    "temp_folder": "downloaded_segments",
    "custom_headers": {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "*/*",
        # You can add "Referer", "Cookie", etc. here via the setup wizard
    }
}

def load_config():
    """Loads config from disk or returns defaults."""
    if not CONFIG_FILE.exists():
        return DEFAULT_CONFIG.copy()
    try:
        with open(CONFIG_FILE, "r") as f:
            user_config = json.load(f)
            # Merge defaults to ensure all keys exist
            # Note: For nested dicts like headers, we might want a deeper merge,
            # but simple update is usually fine for this use case.
            config = DEFAULT_CONFIG.copy()
            config.update(user_config)
            return config
    except:
        return DEFAULT_CONFIG.copy()

def save_config(new_settings):
    """Updates and saves configuration."""
    current = load_config()
    current.update(new_settings)
    with open(CONFIG_FILE, "w") as f:
        json.dump(current, f, indent=4)
    print(f"[*] Configuration saved to: {CONFIG_FILE}")