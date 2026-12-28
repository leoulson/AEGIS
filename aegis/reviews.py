"""Offline flashcard scheduling. Store aggregates, not a log of answers."""
from datetime import date, timedelta
from time import time

DAY = 86400
INITIAL = {"again": 600, "hard": DAY, "known": 3 * DAY, "easy": 7 * DAY}


def migrate(db):
    db.execute("""CREATE TABLE IF NOT EXISTS review_schedule (
        doc TEXT PRIMARY KEY, digest TEXT NOT NULL,
        attempts INTEGER NOT NULL CHECK(attempts > 0),
        errors INTEGER NOT NULL CHECK(errors BETWEEN 0 AND attempts),
        interval INTEGER NOT NULL CHECK(interval >= 0), due_at INTEGER NOT NULL)""")
    db.execute("""CREATE TABLE IF NOT EXISTS review_days (
        day TEXT PRIMARY KEY, answers INTEGER NOT NULL CHECK(answers > 0))""")
    # 0.4.6 only stored the last answer. Give it credit without inventing a
    # review date or a streak. Already graded cards are ready to revisit.
    db.execute("""INSERT OR IGNORE INTO review_schedule
        SELECT doc, digest, 1, grade='again', 0, 0 FROM study_progress
        WHERE grade IN ('again', 'known')""")
    # Both clients INSERT OR REPLACE the last grade. Count the answer here
    # so even a session in 0.4.6 after rollback invalidates a future due date.
    # Only the new client sets a dated interval, in the same transaction.
    db.execute("""CREATE TRIGGER IF NOT EXISTS review_after_grade
        AFTER INSERT ON study_progress
        BEGIN
            INSERT INTO review_schedule(doc,digest,attempts,errors,interval,due_at)
            VALUES(NEW.doc,NEW.digest,1,NEW.grade='again',0,0)
            ON CONFLICT(doc) DO UPDATE SET
                attempts=CASE WHEN digest=NEW.digest THEN attempts+1 ELSE 1 END,
                errors=CASE WHEN digest=NEW.digest THEN errors ELSE 0 END + (NEW.grade='again'),
                digest=NEW.digest, interval=0, due_at=0;
        END""")


def _interval(grade, previous):
    if grade == "again":
        return INITIAL[grade]
    # Grow by 1.25, 2 or 3, rounding up to a whole day. A lapse starts over.
    factor = {"hard": 1.25, "known": 2, "easy": 3}[grade]
    days = int((previous * factor + DAY - 1) // DAY)
    return max(INITIAL[grade], min(days, 365) * DAY)


def record(db, identifier, digest, grade):
    """Called in the same write transaction as the legacy last answer."""
    previous = db.execute("""SELECT interval FROM review_schedule
        WHERE doc=? AND digest=?""", (identifier, digest)).fetchone()
    saved = db.execute("""INSERT OR REPLACE INTO study_progress(doc,digest,grade)
        SELECT c.id,c.digest,? FROM cards c
        JOIN sections q ON q.card=c.id AND q.id='caso'
        JOIN sections a ON a.card=c.id AND a.id='resposta'
        WHERE c.id=? AND c.digest=?""", (grade, identifier, digest))
    if not saved.rowcount:
        raise ValueError("Ficha alterada. Reabra os flashcards.")
    interval = _interval(grade, previous[0] if previous else 0)
    now = int(time())
    db.execute("UPDATE review_schedule SET interval=?,due_at=? WHERE doc=? AND digest=?",
               (interval, now + interval, identifier, digest))
    db.execute("""INSERT INTO review_days(day,answers) VALUES (?,1)
        ON CONFLICT(day) DO UPDATE SET answers=answers+1""", (date.fromtimestamp(now).isoformat(),))
    return dict(ok=True, interval=interval, due_at=now + interval)


def _activity(db, today):
    # Keep yesterday's streak until today's local day is over.
    streak = count = 0
    expected = today
    for day, answers in db.execute("""SELECT day,answers FROM review_days
            WHERE day <= ? ORDER BY day DESC""", (today.isoformat(),)):
        if day == today.isoformat():
            count = answers
        elif not streak:
            expected -= timedelta(days=1)
        if day != expected.isoformat():
            break
        streak += 1
        expected -= timedelta(days=1)
    return count, streak


def summary(db):
    """Return overdue cards first, then unseen cards. Keep all texts on disk."""
    db.execute("BEGIN")
    now = int(time())
    today, streak = _activity(db, date.fromtimestamp(now))
    rows = db.execute("""SELECT c.id, d.title, d.category, c.digest,
        f.id IS NOT NULL AS saved, p.grade, s.attempts, s.errors, s.due_at
        FROM cards c JOIN documents d ON d.id=c.id
        JOIN sections q ON q.card=c.id AND q.id='caso'
        JOIN sections a ON a.card=c.id AND a.id='resposta'
        LEFT JOIN favorites f ON f.id=c.id
        LEFT JOIN study_progress p ON p.doc=c.id AND p.digest=c.digest
        LEFT JOIN review_schedule s ON s.doc=c.id AND s.digest=c.digest
        ORDER BY s.due_at IS NULL, s.due_at, d.category, d.title, c.id""")
    queue, difficult, categories = [], [], {}
    new_count = 0
    for row in rows:
        name = row["category"]
        group = categories.setdefault(name, dict(category=name, attempts=0, correct=0, due=0))
        new = row["due_at"] is None
        if not new:
            group["attempts"] += row["attempts"]
            group["correct"] += row["attempts"] - row["errors"]
            if row["errors"]:
                difficult.append(dict(id=row["id"], title=row["title"], category=name, errors=row["errors"]))
            if row["due_at"] > now:
                continue
            group["due"] += 1
        else:
            new_count += 1
        queue.append(dict(id=row["id"], title=row["title"], category=name, digest=row["digest"],
                          saved=bool(row["saved"]), grade=row["grade"], due=not new,
                          new=new, due_at=row["due_at"]))
    for group in categories.values():
        group["accuracy"] = round(100 * group["correct"] / group["attempts"]) if group["attempts"] else None
    difficult.sort(key=lambda r: (-r["errors"], r["title"]))
    return dict(queue=queue, new=new_count, due=len(queue)-new_count, today=today, streak=streak,
                categories=[categories[k] for k in sorted(categories)], difficult=difficult[:5])
