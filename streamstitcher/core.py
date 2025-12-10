import threading
import os
import time
import shutil
import requests
import re
from .utils import parse_url_template, prepare_workspace, DownloadStats
from .config import load_config


class Stitcher:
    def __init__(self, url, output_name, on_progress=None):
        self.config = load_config()
        self.url_template = parse_url_template(url)
        self.output_path = os.path.join(self.config["output_folder"], output_name)
        self.temp_dir = self.config["temp_folder"]
        self.headers = self.config.get("custom_headers", {})

        self.on_progress = on_progress
        self.stop_event = threading.Event()
        self.lock = threading.Lock()

        self.current_idx = 1
        self.lowest_end_index = None
        self.failed_chunks = []

        # Use the new Stats class
        self.stats = DownloadStats()

    def start(self):
        self.stats.update_status("Downloading")
        prepare_workspace(self.temp_dir, self.config["output_folder"])

        threads = []
        for _ in range(self.config["default_threads"]):
            t = threading.Thread(target=self._worker)
            t.daemon = True
            t.start()
            threads.append(t)

        while any(t.is_alive() for t in threads):
            time.sleep(0.1)
            # Force a progress update in the main loop to keep the timer ticking on screen
            if self.on_progress:
                self.on_progress(self.stats.get_formatted_stats())

        if self.failed_chunks:
            self.stats.update_status("Retrying")
            self._retry_phase()

        self._merge()

        if os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)

        self.stats.update_status("Completed")
        if self.on_progress:
            self.on_progress(self.stats.get_formatted_stats())

    def _worker(self):
        while not self.stop_event.is_set():
            with self.lock:
                idx = self.current_idx
                if self.lowest_end_index and idx >= self.lowest_end_index:
                    return
                self.current_idx += 1

            self._download(idx)
            # Sleep slightly to prevent CPU spinning
            time.sleep(0.02)

    def _download(self, idx, is_retry=False):
        str_num = str(idx).zfill(3)
        url = self.url_template.format(number=str_num)
        path = os.path.join(self.temp_dir, f"data{str_num}.ts")

        # Update stats for display
        self.stats.update_status("Retrying" if is_retry else "Downloading", idx)
        if self.on_progress:
            self.on_progress(self.stats.get_formatted_stats())

        for _ in range(self.config["default_retries"]):
            try:
                r = requests.get(url, headers=self.headers, timeout=10)

                if "<Code>NoSuchKey</Code>" in r.text or r.status_code == 404:
                    with self.lock:
                        if self.lowest_end_index is None or idx < self.lowest_end_index:
                            self.lowest_end_index = idx
                    self.stop_event.set()
                    return False

                if r.status_code == 200:
                    with open(path, "wb") as f:
                        f.write(r.content)

                    self.stats.add_success(len(r.content))
                    return True
            except:
                time.sleep(0.5)

        if not is_retry:
            with self.lock:
                self.failed_chunks.append(idx)
                self.stats.add_error()
        return False

    def _retry_phase(self):
        to_retry = list(self.failed_chunks)
        self.failed_chunks = []
        for idx in to_retry:
            self._download(idx, is_retry=True)

    def _merge(self):
        self.stats.update_status("Verifying")
        if self.on_progress: self.on_progress(self.stats.get_formatted_stats())

        limit = self.lowest_end_index if self.lowest_end_index else self.current_idx

        # 1. Validation Phase
        valid_files = []
        missing_count = 0

        # Scan folder for valid .ts files
        for i in range(1, limit):
            fname = f"data{str(i).zfill(3)}.ts"
            fpath = os.path.join(self.temp_dir, fname)
            if os.path.exists(fpath) and os.path.getsize(fpath) > 0:
                valid_files.append(fpath)
            else:
                missing_count += 1

        if missing_count > 0:
            print(f"\n[!] Warning: Missing {missing_count} segments. Merging what we have...")

        # 2. Sort by number to ensure correct video order
        valid_files.sort(key=lambda x: int(re.search(r"data(\d+)", x).group(1)))

        # 3. Merge Phase
        total_files = len(valid_files)
        with open(self.output_path, 'wb') as outfile:
            for idx, fpath in enumerate(valid_files, 1):
                # Update status to "Merging chunk X/Y"
                self.stats.update_status(f"Merging {idx}/{total_files}")
                if self.on_progress:
                    self.on_progress(self.stats.get_formatted_stats())

                with open(fpath, 'rb') as infile:
                    shutil.copyfileobj(infile, outfile)