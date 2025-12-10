import re
import os
import shutil
from .config import load_config


def format_filename(raw_name: str) -> str:
    """
    Auto-formats a filename using the delimiter stored in config.
    Example: 'Subject by Teacher: 2024/01/01' -> '2024_01_01_Physics.ts'
    """
    config = load_config()
    delimiter = config.get("filename_delimiter", "")
    final_name = raw_name.strip()

    if delimiter and delimiter in raw_name:
        try:
            parts = raw_name.split(delimiter)
            # Clean title
            title = re.sub(r'[<>:"/\\|?*]', '', parts[0].strip())
            # Clean date
            date = parts[1].strip().replace("/", "_")

            final_name = f"{date}_{title}"
        except Exception:
            pass  # Keep original name if formatting fails

    if not final_name.lower().endswith(".ts"):
        final_name += ".ts"

    return final_name


def parse_url_template(url: str) -> str:
    """Detects 'data001.ts' pattern and converts to 'data{number}.ts'"""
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