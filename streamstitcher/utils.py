import re
import os
import shutil
import time
from .config import load_config


def format_bytes(size):
    for unit in ['B', 'KB', 'MB', 'GB']:
        if size < 1024.0:
            return f"{size:.2f} {unit}"
        size /= 1024.0
    return f"{size:.2f} TB"


def format_time(seconds):
    return time.strftime("%H:%M:%S", time.gmtime(seconds))


def sanitize_filename(name: str) -> str:
    """
    Crucial Fix: Removes illegal characters for Windows/Linux filenames.
    Specifically removes ':' which caused the file truncation issue.
    """
    # 1. Replace common separators with underscores
    name = name.replace("/", "_").replace("\\", "_")

    # 2. Remove all illegal characters: < > : " / \ | ? *
    # This ensures "On: 2024" becomes "On 2024"
    clean_name = re.sub(r'[<>:"/\\|?*]', '', name)

    # 3. Strip leading/trailing spaces
    return clean_name.strip()


def format_filename(raw_name: str) -> str:
    config = load_config()
    delimiter = config.get("filename_delimiter", "")
    final_name = raw_name.strip()

    # --- Auto-Formatting Logic ---
    if delimiter and delimiter in raw_name:
        try:
            parts = raw_name.split(delimiter)

            # Assuming format: "Title <delimiter> Date"
            title_part = parts[0].strip()
            date_part = parts[-1].strip()  # Take the last part as date

            # Format as: Date_Title
            # We construct the string first, THEN sanitize the whole thing later
            final_name = f"{date_part}_{title_part}"
        except Exception:
            pass  # If split fails, we just sanitize the original input below

    # --- FINAL SAFETY CHECK ---
    # This fixes your bug. We sanitize the result regardless of whether
    # the auto-formatting succeeded or failed.
    final_name = sanitize_filename(final_name)

    # Ensure .ts extension
    if not final_name.lower().endswith(".ts"):
        final_name += ".ts"

    return final_name


def parse_url_template(url: str) -> str:
    pattern = r"(data)(\d+)(\.ts)"
    match = re.search(pattern, url)
    if match:
        return re.sub(pattern, r"\1{number}\3", url)
    return url


def prepare_workspace(temp_dir, output_dir):
    if os.path.exists(temp_dir):
        shutil.rmtree(temp_dir)
    os.makedirs(temp_dir, exist_ok=True)
    os.makedirs(output_dir, exist_ok=True)