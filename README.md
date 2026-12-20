# RFID Attendance Tracker 💳

A colorful command-line attendance system for a class. Students register
with their name and an RFID card, then tap the card to be marked present.
Everything is saved in a local SQLite database, so data is still there the
next time you run the program.

## What you need

- Python 3.8 or newer (works with the PyCharm interpreter)
- A USB RFID scanner (the kind that acts like a keyboard: when you tap a
  card, it "types" the card ID and presses Enter)
- RFID cards or tags
- Optional: the `colorama` package for full color on Windows

No special drivers or hardware libraries are needed. Because the scanner
behaves like a keyboard, the program reads the card ID with Python's normal
`input()` function.

## Setup in PyCharm

1. Put `attendance.py`, `requirements.txt`, and this `README.md` in your
   PyCharm project folder.
2. Open the PyCharm terminal (bottom of the window) and install the
   dependency:

   ```
   pip install -r requirements.txt
   ```

3. Right-click `attendance.py` and choose **Run 'attendance'**.

Click inside the Run window before scanning so the scanner's typing goes
into the program. If the colors show up as strange characters in the Run
window, open **Run > Edit Configurations** and enable **Emulate terminal in
output console**, or run the file from the PyCharm Terminal tab with
`python attendance.py`.

## Using the program

When it starts you'll see a banner and this menu:

| Option | What it does |
|--------|--------------|
| 1 | Register a new student: enter their name, then scan their card. They are saved and marked present immediately. |
| 2 | Scan card to mark attendance for an already-registered student. |
| 3 | View the attendance list (name + time scanned for every check-in). |
| 4 | View all registered students and their card IDs. |
| 5 | Exit. |

### Typical class flow

1. First day: each student picks **1**, types their name, and scans their card.
2. Later days: each student picks **2** and taps their card.
3. Teacher picks **3** to see who has checked in.

## Where the data lives

A file named `attendance.db` is created automatically in the folder you run
the program from. It has two tables:

- `students`: card ID and name
- `attendance`: which student checked in, and when

To start fresh, close the program and delete `attendance.db`.

## Notes and limitations

- Each card can only be registered to one student.
- Every scan adds a new attendance entry, so a student who scans twice
  appears twice on the list.
- Card IDs are whatever your scanner types. If your scanner adds extra
  characters, they will be part of the stored ID, which is fine as long as
  it is consistent.

## Troubleshooting

- **Nothing happens when I scan:** click inside the Run/Terminal window
  first so it has keyboard focus.
- **"Card is not registered":** use option 1 to register it first.
- **No colors:** run `pip install colorama`, then restart the program.
- **`pip` isn't recognized:** use the PyCharm Terminal tab (it uses your
  project's interpreter), or run `python -m pip install -r requirements.txt`.

## Files

- `attendance.py`: the program
- `requirements.txt`: Python dependency list
- `README.md`: this file
- `attendance.db`: created on first run
