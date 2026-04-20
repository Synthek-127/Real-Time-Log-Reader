import os
import time
from datetime import datetime

# === CONFIG ===
LOG_PATH = r"C:\Game\Logs\network.log"   # schimbă cu path-ul tău real
HIGHLIGHTS_PATH = "net_highlights.txt"
KEYWORDS = ["desync", "timeout", "disconnect", "packetloss", "packet loss", "reconnect", "network"]

POLL_INTERVAL = 0.2   # cât de des verifică dacă apar linii noi
REOPEN_DELAY = 1.0    # cât așteaptă dacă logul nu există / a fost închis
# =================

RED = "\x1b[31m"
CYAN = "\x1b[36m"
YELLOW = "\x1b[33m"
RESET = "\x1b[0m"


def now_hms():
    return datetime.now().strftime("%H:%M:%S")


def has_keyword(line):
    lower = line.lower()
    return any(keyword in lower for keyword in KEYWORDS)


def write_highlight(text):
    with open(HIGHLIGHTS_PATH, "a", encoding="utf-8") as out:
        out.write(text + "\n")


def wait_for_file(path):
    """Așteaptă până când fișierul apare."""
    while not os.path.exists(path):
        print(f"{YELLOW}[{now_hms()}] Waiting for log file: {path}{RESET}")
        time.sleep(REOPEN_DELAY)


def follow_log_resilient(path):
    """
    Urmărește logul live și se recuperează dacă:
    - jocul se închide
    - logul este șters
    - logul este recreat
    - logul este trunchiat/resetat
    """
    current_file = None
    current_inode = None

    while True:
        try:
            wait_for_file(path)

            # Deschide fișierul curent
            current_file = open(path, "r", encoding="utf-8", errors="ignore")

            # Mergem la final ca să citim doar live
            current_file.seek(0, os.SEEK_END)

            # Pe Windows inode nu e mereu foarte util, dar mtime + size ajută
            last_size = os.path.getsize(path)
            last_mtime = os.path.getmtime(path)

            print(f"{CYAN}[{now_hms()}] Attached to log file.{RESET}")

            while True:
                line = current_file.readline()

                if line:
                    yield line.rstrip("\n")
                    last_size = os.path.getsize(path) if os.path.exists(path) else 0
                    last_mtime = os.path.getmtime(path) if os.path.exists(path) else 0
                    continue

                # Dacă nu e linie nouă, verificăm ce s-a întâmplat cu fișierul
                time.sleep(POLL_INTERVAL)

                if not os.path.exists(path):
                    print(f"{YELLOW}[{now_hms()}] Log file disappeared. Waiting for restart...{RESET}")
                    current_file.close()
                    break

                current_size = os.path.getsize(path)
                current_mtime = os.path.getmtime(path)

                # Dacă fișierul a fost resetat / recreat / trunchiat
                if current_size < current_file.tell():
                    print(f"{YELLOW}[{now_hms()}] Log file was reset/recreated. Reattaching...{RESET}")
                    current_file.close()
                    break

                # Unele jocuri recreează logul cu același nume; dacă s-a schimbat mtime și pointerul nu mai avansează
                if current_mtime != last_mtime and current_size < last_size:
                    print(f"{YELLOW}[{now_hms()}] Log rotation detected. Reattaching...{RESET}")
                    current_file.close()
                    break

                last_size = current_size
                last_mtime = current_mtime

        except Exception as e:
            print(f"{YELLOW}[{now_hms()}] Error: {e}. Retrying...{RESET}")
            try:
                if current_file:
                    current_file.close()
            except:
                pass
            time.sleep(REOPEN_DELAY)


def main():
    print(f"{CYAN}=== Realtime Log Reader started ==={RESET}")
    print(f"{CYAN}Watching: {LOG_PATH}{RESET}")
    print(f"{CYAN}Highlights: {HIGHLIGHTS_PATH}{RESET}\n")

    write_highlight(f"=== Highlights started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} ===")

    for line in follow_log_resilient(LOG_PATH):
        ts = now_hms()
        out_line = f"[{ts}] {line}"

        if has_keyword(line):
            print(f"{RED}{out_line}{RESET}")
            write_highlight(out_line)
        else:
            print(out_line)


if __name__ == "__main__":
    main()