"""
attendance.py

RFID attendance tracker for a classroom, with a bit of flashy terminal
styling (colors + banners) to make it more fun to look at when it runs.

Your RFID USB scanner works like a keyboard: when a card is tapped, the
scanner "types" the card's ID and hits Enter automatically. That means we
don't need any special driver or library -- we just use Python's normal
input() function, and whatever the scanner types will land right in it.

SETUP (one-time, in PyCharm):
    This version uses a small library called "colorama" to make the colors
    work properly on Windows terminals. Install it once by opening the
    PyCharm terminal (bottom of the window) and running:

        pip install colorama

    If you don't install it, the program still works perfectly fine --
    it just won't be as colorful (see the fallback logic below).

Run this file in PyCharm (right-click -> Run) or from a terminal with:
    python attendance.py

A file called "attendance.db" will be created automatically in the same
folder the first time you run it -- that's where all student and
attendance data is stored, so it's still there next time you run the
program.
"""

import os
import sys
import time
import sqlite3
from datetime import datetime

DB_FILE = "attendance.db"

# ---------------------------------------------------------------------------
# Colors -- uses colorama if it's installed, otherwise falls back to plain
# text so the program never crashes just because a library is missing.
# ---------------------------------------------------------------------------

try:
    from colorama import init, Fore, Back, Style
    init(autoreset=True)
    COLOR_ENABLED = True
except ImportError:
    COLOR_ENABLED = False

    class _NoColor:
        """Swallows any attribute access and returns an empty string,
        so code like Fore.CYAN still works, it just does nothing."""
        def __getattr__(self, name):
            return ""

    Fore = _NoColor()
    Back = _NoColor()
    Style = _NoColor()

CYAN = Fore.CYAN + Style.BRIGHT
GREEN = Fore.GREEN + Style.BRIGHT
YELLOW = Fore.YELLOW + Style.BRIGHT
RED = Fore.RED + Style.BRIGHT
MAGENTA = Fore.MAGENTA + Style.BRIGHT
BLUE = Fore.BLUE + Style.BRIGHT
WHITE = Fore.WHITE + Style.BRIGHT
RESET = Style.RESET_ALL
DIM = Style.DIM


def clear_screen():
    os.system("cls" if os.name == "nt" else "clear")


def type_out(text, delay=0.015, color=""):
    """Prints text one character at a time for a little bit of flair."""
    for char in text:
        sys.stdout.write(color + char + RESET)
        sys.stdout.flush()
        time.sleep(delay)
    print()


def scanning_animation(message="Waiting for card scan", cycles=3):
    """A little animated '...' while we wait for input to be worth staring
    at rather than a static prompt. Purely cosmetic."""
    for _ in range(cycles):
        for dots in range(4):
            sys.stdout.write(f"\r{YELLOW}{message}{'.' * dots}{' ' * (3 - dots)}{RESET}")
            sys.stdout.flush()
            time.sleep(0.15)
    sys.stdout.write("\r" + " " * (len(message) + 5) + "\r")
    sys.stdout.flush()


def print_banner():
    banner = f"""
{CYAN}   ___  _____ ___ ____    ____   ____    _    _   _ 
{CYAN}  |  _||  ___|_ _|  _ \\  / ___| / ___|  / \\  | \\ | |
{CYAN}  | |_ | |_   | || | | | \\___ \\| |     / _ \\ |  \\| |
{CYAN}  |  _||  _|  | || |_| |  ___) | |___ / ___ \\| |\\  |
{CYAN}  |_|  |_|   |___|____/  |____/ \\____/_/   \\_\\_| \\_|
{MAGENTA}      A T T E N D A N C E   T R A C K E R
{RESET}"""
    print(banner)


def print_divider(char="─", length=54, color=BLUE):
    print(color + (char * length) + RESET)


def print_box_line(text, color=WHITE):
    print(f"{color}  {text}{RESET}")


# ---------------------------------------------------------------------------
# Database setup
# ---------------------------------------------------------------------------

def get_connection():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn


def setup_database(conn):
    """Create the tables we need if they don't already exist."""
    conn.execute("""
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            card_id TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS attendance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            timestamp TEXT NOT NULL,
            FOREIGN KEY (student_id) REFERENCES students (id)
        )
    """)
    conn.commit()


# ---------------------------------------------------------------------------
# Menu option 1: Register a new student
# ---------------------------------------------------------------------------

def register_new_student(conn):
    print_divider()
    type_out("  ✦ REGISTER NEW STUDENT ✦", color=MAGENTA)
    print_divider()

    name = input(f"{WHITE}  Enter student's name: {RESET}").strip()

    if not name:
        print(f"{RED}  ✖ Name cannot be empty. Cancelling registration.{RESET}")
        return

    print(f"{CYAN}  Now scan your card on the RFID reader...{RESET}")
    scanning_animation()
    card_id = input("").strip()   # the scanner types the card ID here for us

    if not card_id:
        print(f"{RED}  ✖ No card ID was scanned. Cancelling registration.{RESET}")
        return

    # Check if this card is already registered to someone
    existing = conn.execute(
        "SELECT name FROM students WHERE card_id = ?", (card_id,)
    ).fetchone()

    if existing:
        print(f"{RED}  ✖ This card is already registered to {existing['name']}.{RESET}")
        return

    # Add the new student
    cursor = conn.execute(
        "INSERT INTO students (card_id, name) VALUES (?, ?)",
        (card_id, name),
    )
    conn.commit()
    student_id = cursor.lastrowid

    print(f"{GREEN}  ✔ {name} registered successfully!{RESET}")

    # Registering also marks them present for today, so they immediately
    # show up on the attendance list
    mark_present(conn, student_id, name)


# ---------------------------------------------------------------------------
# Menu option 2: Mark attendance for a student who is already registered
# ---------------------------------------------------------------------------

def scan_for_attendance(conn):
    print_divider()
    type_out("  ✦ SCAN CARD FOR ATTENDANCE ✦", color=MAGENTA)
    print_divider()

    print(f"{CYAN}  Scan your card on the RFID reader...{RESET}")
    scanning_animation()
    card_id = input("").strip()

    if not card_id:
        print(f"{RED}  ✖ No card ID was scanned.{RESET}")
        return

    student = conn.execute(
        "SELECT id, name FROM students WHERE card_id = ?", (card_id,)
    ).fetchone()

    if not student:
        print(f"{RED}  ✖ This card is not registered. Use option 1 to register it first.{RESET}")
        return

    mark_present(conn, student["id"], student["name"])


def mark_present(conn, student_id, name):
    """Insert an attendance record with the current date/time."""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn.execute(
        "INSERT INTO attendance (student_id, timestamp) VALUES (?, ?)",
        (student_id, timestamp),
    )
    conn.commit()
    print(f"{GREEN}  ✔ {name} marked present at {timestamp} {RESET}")


# ---------------------------------------------------------------------------
# Menu option 3: View the attendance list
# ---------------------------------------------------------------------------

def view_attendance_list(conn):
    print_divider()
    type_out("  ✦ ATTENDANCE LIST ✦", color=MAGENTA)
    print_divider()

    rows = conn.execute("""
        SELECT students.name AS name, attendance.timestamp AS timestamp
        FROM attendance
        JOIN students ON students.id = attendance.student_id
        ORDER BY attendance.timestamp
    """).fetchall()

    if not rows:
        print(f"{YELLOW}  No attendance has been recorded yet.{RESET}")
        return

    print(f"{WHITE}  {'Name':<25} {'Time Scanned':<20}{RESET}")
    print_divider(char="·")
    for row in rows:
        print(f"{CYAN}  {row['name']:<25} {DIM}{row['timestamp']:<20}{RESET}")
    print_divider()
    print(f"{GREEN}  Total check-ins: {len(rows)}{RESET}")


# ---------------------------------------------------------------------------
# Menu option 4: View all registered students (not just today's attendance)
# ---------------------------------------------------------------------------

def view_registered_students(conn):
    print_divider()
    type_out("  ✦ ALL REGISTERED STUDENTS ✦", color=MAGENTA)
    print_divider()

    rows = conn.execute("SELECT name, card_id FROM students ORDER BY name").fetchall()

    if not rows:
        print(f"{YELLOW}  No students have been registered yet.{RESET}")
        return

    print(f"{WHITE}  {'Name':<25} {'Card ID':<15}{RESET}")
    print_divider(char="·")
    for row in rows:
        print(f"{CYAN}  {row['name']:<25} {DIM}{row['card_id']:<15}{RESET}")
    print_divider()
    print(f"{GREEN}  Total students: {len(rows)}{RESET}")


# ---------------------------------------------------------------------------
# Main menu loop
# ---------------------------------------------------------------------------

def print_menu():
    print()
    print_divider(char="═", color=CYAN)
    print_box_line(f"{YELLOW}1{WHITE}  →  Register a new student")
    print_box_line(f"{YELLOW}2{WHITE}  →  Scan card to mark attendance")
    print_box_line(f"{YELLOW}3{WHITE}  →  View attendance list")
    print_box_line(f"{YELLOW}4{WHITE}  →  View all registered students")
    print_box_line(f"{YELLOW}5{WHITE}  →  Exit")
    print_divider(char="═", color=CYAN)


def main():
    conn = get_connection()
    setup_database(conn)

    clear_screen()
    print_banner()
    if not COLOR_ENABLED:
        print(f"  (Tip: run 'pip install colorama' in the terminal for full color.)")
    time.sleep(0.3)

    while True:
        print_menu()
        choice = input(f"{WHITE}  Enter your choice (1-5): {RESET}").strip()

        if choice == "1":
            register_new_student(conn)
        elif choice == "2":
            scan_for_attendance(conn)
        elif choice == "3":
            view_attendance_list(conn)
        elif choice == "4":
            view_registered_students(conn)
        elif choice == "5":
            print()
            type_out("  ✦ Goodbye! ✦", color=MAGENTA)
            print()
            break
        else:
            print(f"{RED}  ✖ Invalid choice. Please enter a number from 1 to 5.{RESET}")

    conn.close()


if __name__ == "__main__":
    main()
