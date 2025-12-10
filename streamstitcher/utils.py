import re
import os
import shutil
import time
import threading
from .config import load_config


class DownloadStats:
    def __init__(self):
        self.start_time = time.time()
        self.total_bytes = 0
        self.chunks_downloaded = 0
        self.errors = 0
        self.status = "Idle"
        self.current_index = 0
        self.lock = threading.Lock()

    def add_success(self, size_in_bytes):
        with self.lock:
            self.total_bytes += size_in_bytes
            self.chunks_downloaded += 1

    def add_error(self):
        with self.lock:
            self.errors += 1

    def update_status(self, status, index=None):
        with self.lock:
            self.status = status
            if index is not None:
                self.current_index = index

    def get_formatted_stats(self):
        with self.lock:
            elapsed = time.time() - self.start_time
            time_str = time.strftime("%H:%M:%S", time.gmtime(elapsed))

            # Format bytes
            size = self.total_bytes
            for unit in ['B', 'KB', 'MB', 'GB']:
                if size < 1024.0:
                    break
                size /= 1024.0
            size_str = f"{size:.2f} {unit}"

            return {
                "phase": self.status,
                "index": str(self.current_index).zfill(3),
                "ok": self.chunks_downloaded,
                "errors": self.errors,
                "total_size": size_str,
                "time": time_str
            }


def sanitize_filename(name: str) -> str:
    """Removes illegal characters for Windows/Linux filenames."""
    name = name.replace("/", "_").replace("\\", "_")
    clean_name = re.sub(r'[<>:"/\\|?*]', '', name)
    return clean_name.strip()


def format_filename(raw_name: str) -> str:
    config = load_config()
    delimiter = config.get("filename_delimiter", "")
    final_name = raw_name.strip()

    if delimiter and delimiter in raw_name:
        try:
            parts = raw_name.split(delimiter)
            title_part = parts[0].strip()
            date_part = parts[-1].strip()
            final_name = f"{date_part}_{title_part}"
        except Exception:
            pass

    final_name = sanitize_filename(final_name)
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