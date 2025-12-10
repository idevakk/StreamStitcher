import sys
import argparse
from .core import Stitcher
from .utils import format_filename
from .config import load_config, save_config


def progress_bar(stats):
    """Simple console progress bar."""
    sys.stdout.write(
        f"\r>> Status: {stats['status']} | Downloaded: {stats['downloaded']} | Errors: {stats['errors']}   ")
    sys.stdout.flush()


def run_setup():
    """Wizard to configure settings including custom headers."""
    curr = load_config()
    print("\n" + "=" * 40)
    print(" STREAM STITCHER CONFIGURATION")
    print("=" * 40)
    print("Press [Enter] to keep current values.\n")

    # 1. General Settings
    print(f"[*] Current Delimiter: '{curr['filename_delimiter']}'")
    delim = input("    > New Delimiter: ").strip()
    if delim: save_config({"filename_delimiter": delim})

    print(f"\n[*] Threads: {curr['default_threads']}")
    threads = input("    > New Count: ").strip()
    if threads.isdigit(): save_config({"default_threads": int(threads)})

    # 2. Header Setup
    print("\n" + "-" * 40)
    print(" HTTP HEADERS SETUP")
    print("-" * 40)
    headers = curr.get("custom_headers", {})

    print("Current Headers:")
    for k, v in headers.items():
        print(f"  - {k}: {v[:30]}..." if len(v) > 30 else f"  - {k}: {v}")

    print("\nDo you want to modify headers? (yes/no)")
    if input("    > ").lower().startswith('y'):
        while True:
            print("\nEnter Header Key (e.g., 'Referer' or 'Cookie') or leave empty to stop:")
            key = input("    > Key: ").strip()
            if not key:
                break

            val = input(f"    > Value for {key}: ").strip()
            if val:
                headers[key] = val
                print(f"      [+] Added/Updated {key}")
            else:
                # If value is empty, maybe user wants to delete it?
                # For simplicity, we skip empty values.
                print("      [!] Skipped empty value.")

        save_config({"custom_headers": headers})

    print("\n[*] Setup Complete!")


def run_interactive():
    print("--- StreamStitcher Interactive Mode ---")
    url = input("URL: ").strip()
    if not url: return

    raw_name = input("Output Filename: ").strip()
    final_name = format_filename(raw_name)
    print(f"[*] Saving as: {final_name}")

    downloader = Stitcher(url, final_name, on_progress=progress_bar)

    try:
        downloader.start()
        print(f"\n\n[SUCCESS] Video saved to: {downloader.output_path}")
    except KeyboardInterrupt:
        print("\n[!] Stopped by user.")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--setup", action="store_true", help="Run configuration wizard")
    args = parser.parse_args()

    if args.setup:
        run_setup()
    else:
        run_interactive()