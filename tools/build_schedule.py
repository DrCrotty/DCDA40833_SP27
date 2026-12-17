"""Rebuild schedule.html and the two student calendar files from schedule.json.

Usage:  python tools/build_schedule.py      (standard library only)

In schedule.html, only the part between the SCHEDULE:START and SCHEDULE:END
comments is replaced. Everything else on that page is edited by hand.
A title starting with "*" in schedule.json marks a major date.
"""
import json
from datetime import date, datetime, timedelta
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = json.loads((ROOT / "tools" / "schedule.json").read_text(encoding="utf-8"))
COURSE = "DCDA 40833"
STAMP = "20261217T000000Z"  # fixed, so re-running gives identical files
D = date.fromisoformat

VTIMEZONE = """BEGIN:VTIMEZONE
TZID:America/Chicago
BEGIN:DAYLIGHT
DTSTART:20070311T020000
RRULE:FREQ=YEARLY;BYMONTH=3;BYDAY=2SU
TZOFFSETFROM:-0600
TZOFFSETTO:-0500
TZNAME:CDT
END:DAYLIGHT
BEGIN:STANDARD
DTSTART:20071104T020000
RRULE:FREQ=YEARLY;BYMONTH=11;BYDAY=1SU
TZOFFSETFROM:-0500
TZOFFSETTO:-0600
TZNAME:CST
END:STANDARD
END:VTIMEZONE""".splitlines()


def check():
    """Stop before writing anything if a date cannot be right."""
    for s in DATA["sessions"]:
        day = D(s["date"])
        assert day.weekday() in (1, 3), f"{s['date']} is not a Tuesday or Thursday"
        for b in DATA["breaks"]:
            if "no classes" in b["title"]:
                assert not D(b["first"]) <= day <= D(b["last"]), f"{s['date']} is in: {b['title']}"
    for w in DATA["weeks"]:
        assert D(w["monday"]).weekday() == 0, f"week {w['n']} does not start on a Monday"


def week_of(day):
    return max((w for w in DATA["weeks"] if D(w["monday"]) <= day), key=lambda w: w["n"])


# ---------- calendar files ----------
def esc(text):
    return text.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


def fold(line):
    """Fold to 75 bytes per line, as the .ics standard requires."""
    out, raw = [], line.encode("utf-8")
    while len(raw) > 75:
        cut = 75
        while (raw[cut] & 0xC0) == 0x80:  # do not split a multi-byte character
            cut -= 1
        out.append(raw[:cut].decode("utf-8"))
        raw = b" " + raw[cut:]
    out.append(raw.decode("utf-8"))
    return out


def event(uid, title, category, note="", day=None, last=None, start=None, end=None, location=""):
    lines = ["BEGIN:VEVENT", f"UID:{uid}@dcda40833-sp27", f"DTSTAMP:{STAMP}"]
    if start:
        lines += [f"DTSTART;TZID=America/Chicago:{day:%Y%m%d}T{start}00",
                  f"DTEND;TZID=America/Chicago:{day:%Y%m%d}T{end}00"]
    else:  # all-day; DTEND is the day after the last day
        lines += [f"DTSTART;VALUE=DATE:{day:%Y%m%d}",
                  f"DTEND;VALUE=DATE:{(last or day) + timedelta(days=1):%Y%m%d}",
                  "TRANSP:TRANSPARENT"]
    lines.append("SUMMARY:" + esc(title))
    if note:
        lines.append("DESCRIPTION:" + esc(note))
    if location:
        lines.append("LOCATION:" + esc(location))
    return lines + ["CATEGORIES:" + category, "END:VEVENT"]


def calendar(key):
    sec, ev = DATA["sections"][key], []
    for w in DATA["weeks"]:
        ev += event(f"week-{w['n']:02d}", f"{COURSE} Week {w['n']}: {w['theme']}", "Week", day=D(w["monday"]))
    for s in DATA["sessions"]:
        day = D(s["date"])
        ev += event(f"class-{day:%m%d}-{key}", f"{COURSE} W{week_of(day)['n']}: {s['title']}", "Class",
                    s["note"], day=day, start=sec["start"], end=sec["end"], location=sec["room"])
    xd, xs, xe = sec["exam"]
    ev += event(f"exam-{key}", f"{COURSE} final exam slot (demo day plan TBD)", "Class",
                "Registrar's exam slot for this section. Demo day date and place are not set.",
                day=D(xd), start=xs, end=xe, location=sec["room"])
    for s in DATA["due_allday"]:
        ev += event(f"due-{D(s['date']):%m%d}", f"DUE {COURSE}: {s['title']}", "Due", s["note"], day=D(s["date"]))
    for s in DATA["due_timed"]:
        end = s["time"]
        start = (datetime(2027, 1, 1, int(end[:2]), int(end[2:])) - timedelta(minutes=29)).strftime("%H%M")
        ev += event(f"due-{D(s['date']):%m%d}", f"DUE {COURSE}: {s['title']}", "Due", s["note"],
                    day=D(s["date"]), start=start, end=end)
    for b in DATA["breaks"]:
        ev += event(f"tcu-{D(b['first']):%m%d}", f"TCU: {b['title']}", "University", day=D(b["first"]), last=D(b["last"]))
    for r in DATA["registrar"]:
        ev += event(f"reg-{D(r['date']):%m%d}", f"TCU: {r['title']}", "University", day=D(r["date"]))
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//DCDA 40833//Spring 2027//EN", "CALSCALE:GREGORIAN",
             "METHOD:PUBLISH", "X-WR-CALNAME:" + esc(f"DCDA 40833 SP27 ({sec['label']} section)"),
             "X-WR-TIMEZONE:America/Chicago"] + VTIMEZONE + ev + ["END:VCALENDAR"]
    return "\r\n".join(f for line in lines for f in fold(line)) + "\r\n"


# ---------- schedule.html ----------
def short(day):
    return f"{day:%b} {day.day}"


def cell(s):
    if not s:
        return "<td>No class: study days are May 6 and 7</td>"
    major = s["title"].startswith("*")
    title = escape(s["title"].lstrip("* "), quote=False)
    tag = '<span class="due-tag">Major date</span> ' if major else ""
    extra = "".join(f'<br><strong>Due Wed {short(D(t["date"]))}, 11:59 pm:</strong> {escape(t["title"], quote=False)}'
                    for t in DATA["due_timed"] if D(t["date"]) == D(s["date"]) + timedelta(days=1))
    return (f'<td>{tag}<strong>{short(D(s["date"]))}: {title}</strong><br>'
            f'{escape(s["note"], quote=False)}{extra}</td>')


def table():
    rows = []
    for w in DATA["weeks"]:
        mon = D(w["monday"])
        by_day = {D(s["date"]): s for s in DATA["sessions"]}
        if w["n"] == 9:
            rows.append('          <tr class="highlight-row"><td>Break</td><td colspan="3">March 15 to 19: spring break, no class</td></tr>')
        rows.append(f'          <tr><td><span class="week-word">Week </span>{w["n"]}</td><td><a href="{w["link"]}">{escape(w["theme"], quote=False)}</a></td>'
                    f'{cell(by_day.get(mon + timedelta(days=1)))}{cell(by_day.get(mon + timedelta(days=3)))}</tr>')
    return "\n".join(["      <table class=\"schedule-table\">",
                      "        <thead><tr><th>Week</th><th>Focus</th><th>Tuesday</th><th>Thursday</th></tr></thead>",
                      "        <tbody>", *rows, "        </tbody>", "      </table>"])


if __name__ == "__main__":
    check()
    for key in DATA["sections"]:
        path = ROOT / "calendars" / f"DCDA40833_SP27_students_{key}.ics"
        path.write_bytes(calendar(key).encode("utf-8"))
        print("wrote", path.name)
    page = ROOT / "schedule.html"
    text = page.read_text(encoding="utf-8")
    a, b = "<!-- SCHEDULE:START -->", "<!-- SCHEDULE:END -->"
    assert text.count(a) == 1 and text.count(b) == 1, "schedule.html has lost its SCHEDULE markers"
    head, rest = text.split(a)
    page.write_text(head + a + "\n" + table() + "\n      " + b + rest.split(b)[1], encoding="utf-8", newline="\n")
    print("wrote schedule.html:", len(DATA["sessions"]), "class sessions")
