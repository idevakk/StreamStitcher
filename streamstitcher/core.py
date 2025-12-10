import threading
import os
import time
import shutil
import requests
from .utils import parse_url_template, prepare_workspace
from .config import load_config


class Stitcher:
    def __init__(self, url, output_name, on_progress=None):
        self.config = load_config()
        self.url_template = parse_url_template(url)
        self.output_path = os.path.join(self.config["output_folder"], output_name)
        self.temp_dir = self.config["temp_folder"]

        # Load Headers from Config
        self.headers = self.config.get("custom_headers", {})

        self.on_progress = on_progress
        self.stop_event = threading.Event()
        self.lock = threading.Lock()

        self.current_idx = 1
        self.lowest_end_index = None
        self.failed_chunks = []
        self.stats = {
            "downloaded": 0, "errors": 0, "total_bytes": 0, "status": "idle"
        }

    def start(self):
        self.stats["status"] = "running"
        prepare_workspace(self.temp_dir, self.config["output_folder"])

        threads = []
        for _ in range(self.config["default_threads"]):
            t = threading.Thread(target=self._worker)
            t.daemon = True
            t.start()
            threads.append(t)

        while any(t.is_alive() for t in threads):
            time.sleep(0.5)
            if self.stop_event.is_set(): pass

        if self.failed_chunks:
            self.stats["status"] = "retrying"
            self._retry_phase()

        self.stats["status"] = "merging"
        self._merge()

        if os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)

        self.stats["status"] = "completed"

    def _worker(self):
        while not self.stop_event.is_set():
            with self.lock:
                idx = self.current_idx
                if self.lowest_end_index and idx >= self.lowest_end_index:
                    return
                self.current_idx += 1

            self._download(idx)
            time.sleep(0.05)

    def _download(self, idx, is_retry=False):
        str_num = str(idx).zfill(3)
        url = self.url_template.format(number=str_num)
        path = os.path.join(self.temp_dir, f"data{str_num}.ts")

        for _ in range(self.config["default_retries"]):
            try:
                # USE CUSTOM HEADERS HERE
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
                    with self.lock:
                        self.stats["downloaded"] += 1
                        self.stats["total_bytes"] += len(r.content)
                        if self.on_progress:
                            self.on_progress(self.stats)
                    return True
            except:
                time.sleep(0.5)

        if not is_retry:
            with self.lock:
                self.failed_chunks.append(idx)
                self.stats["errors"] += 1
        return False

    def _retry_phase(self):
        to_retry = list(self.failed_chunks)
        self.failed_chunks = []
        for idx in to_retry:
            self._download(idx, is_retry=True)

    def _merge(self):
        limit = self.lowest_end_index if self.lowest_end_index else self.current_idx
        with open(self.output_path, 'wb') as outfile:
            for i in range(1, limit):
                fname = os.path.join(self.temp_dir, f"data{str(i).zfill(3)}.ts")
                if os.path.exists(fname):
                    with open(fname, 'rb') as infile:
                        shutil.copyfileobj(infile, outfile)