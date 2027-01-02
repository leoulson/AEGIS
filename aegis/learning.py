"""Local aggregates for exams, review planning and opt-out search history."""
from collections import Counter
from contextlib import closing
import csv
from datetime import date, datetime, timedelta
from tempfile import NamedTemporaryFile

from . import library, lookup


def migrate(db):
    db.execute("""CREATE TABLE IF NOT EXISTS exam_areas (
        area TEXT PRIMARY KEY, attempts INTEGER NOT NULL, correct INTEGER NOT NULL)""")
    db.execute("""CREATE TABLE IF NOT EXISTS exam_days (
        day TEXT PRIMARY KEY, attempts INTEGER NOT NULL, correct INTEGER NOT NULL,
        seconds INTEGER NOT NULL, sessions INTEGER NOT NULL)""")
    db.execute("""CREATE TABLE IF NOT EXISTS reading_days (
        day TEXT PRIMARY KEY, seconds INTEGER NOT NULL CHECK(seconds>0))""")
    db.execute("""CREATE TABLE IF NOT EXISTS search_terms (
        seq INTEGER PRIMARY KEY, term TEXT NOT NULL UNIQUE)""")


def record(db, bank, items, seconds, finished):
    # Record once, in the same transaction that consumes the session token.
    by_area, hits = Counter(), Counter()
    for item in items:
        area = bank[item["id"]]["category"]
        by_area[area] += 1
        hits[area] += int(item["answer"] == item["selected"])
    db.executemany("""INSERT INTO exam_areas VALUES (?,?,?)
        ON CONFLICT(area) DO UPDATE SET attempts=attempts+excluded.attempts,
        correct=correct+excluded.correct""",
        [(area, total, hits[area]) for area, total in by_area.items()])
    db.execute("""INSERT INTO exam_days VALUES (?,?,?,?,1)
        ON CONFLICT(day) DO UPDATE SET attempts=attempts+excluded.attempts,
        correct=correct+excluded.correct,seconds=seconds+excluded.seconds,sessions=sessions+1""",
        (finished[:10], len(items), sum(hits.values()), seconds))


def search_terms(db, query):
    from .study import settings
    if not isinstance(query, str) or len(query) > 96:
        return []
    prefix = lookup.fold(query.strip())
    recent = []
    if settings(db)["remember"]:
        recent = [r[0] for r in db.execute("SELECT term FROM search_terms ORDER BY seq DESC")
                  if lookup.fold(r[0]).startswith(prefix)]
    if len(prefix) < 2:
        return recent[:6]
    # Match medical aliases, partial titles and area names without loading bodies.
    target = lookup.alias_title(prefix)
    hits = []
    for title, area in db.execute("SELECT title, category FROM documents"):
        normalized = lookup.fold(title)
        rank = (0 if normalized.startswith(target) else 1 if prefix in normalized
                else 2 if prefix in lookup.fold(area) else None)
        if rank is not None:
            hits.append((rank, len(title), title))
    return list(dict.fromkeys(recent[:3] + [row[2] for row in sorted(hits)]))[:6]


def reading_time(db, seconds):
    from .study import settings
    if type(seconds) is not int or not 1 <= seconds <= 1800:
        raise ValueError("Duração de leitura inválida.")
    if settings(db)["remember"]:
        db.execute("""INSERT INTO reading_days VALUES (?,?) ON CONFLICT(day)
            DO UPDATE SET seconds=seconds+excluded.seconds""", (date.today().isoformat(), seconds))


def remember(db, term):
    from .study import settings
    if not isinstance(term, str) or not 2 <= len(term.strip()) <= 96 or not term.isprintable():
        return
    if settings(db)["remember"]:
        db.execute("INSERT OR REPLACE INTO search_terms(term) VALUES (?)", (term.strip(),))
        db.execute("DELETE FROM search_terms WHERE seq NOT IN (SELECT seq FROM search_terms ORDER BY seq DESC LIMIT 12)")


def weekly(series):
    def totals(rows):
        return {key: sum(r[key] for r in rows) for key in
                ("reviews", "correct", "attempts", "sessions", "seconds", "reading")}
    current, previous = totals(series[-7:]), totals(series[-14:-7])
    change = current["reviews"] - previous["reviews"]
    text = (f'{current["reviews"]} revisões ({change:+d} em relação aos 7 dias anteriores)'
            f'  ·  {current["sessions"]} simulados  ·  {current["correct"]}/{current["attempts"]} acertos')
    return dict(current=current, previous=previous, text=text)


def plan(db, now, goal, done, areas):
    """Rank visible cards by overdue interval, error rate and weak areas.

    This is a local ordering heuristic, not a calibrated probability of recall.
    """
    weak = [r["area"] for r in areas if r["correct"] < r["attempts"]][:3]
    ranked = []
    due = 0
    for row in db.execute("""SELECT c.id,d.title,d.category,s.due_at,s.interval,s.errors,s.attempts
         FROM cards c JOIN documents d USING(id)
         LEFT JOIN review_schedule s ON s.doc=c.id AND s.digest=c.digest"""):
        seen = row["due_at"] is not None
        late = now - row["due_at"] if seen else None
        area = row["category"]
        if seen and late >= 0:
            due += 1
            pressure = late / max(600, row["interval"]) + row["errors"] / max(1, row["attempts"])
            rank = (0, -pressure)
            reason = "Revisão prioritária" if pressure >= 1 else "Revisar agora"
        elif area in weak and not seen:
            rank, reason = (1, weak.index(area)), "Área com erros"
        elif not seen:
            rank, reason = (2, 0), "Nova leitura"
        else:
            continue
        ranked.append((rank, row["title"], row["id"], area, reason))
    left = max(0, goal - done)
    selected = []
    for _, title, doc, area, reason in sorted(ranked)[:min(3, max(left, due))]:
        selected.append(dict(id=doc, title=title, category=area, reason=reason))
    return dict(due=due, remaining=left, readings=selected)


def summary(path):
    now = datetime.now()
    today = now.date()
    first = (today - timedelta(days=29)).isoformat()
    with closing(library.connect(path)) as db:
        db.execute("BEGIN")
        row = db.execute("SELECT goal FROM learning_goal WHERE id=1").fetchone()
        goal = row[0] if row else 5
        days = {r["day"]: dict(r) for r in db.execute("SELECT * FROM exam_days WHERE day>=?", (first,))}
        reading = dict(db.execute("SELECT day,seconds FROM reading_days WHERE day>=?", (first,)))
        counts = dict(db.execute("SELECT day,answers FROM review_days WHERE day>=?", (first,)))
        series = []
        for i in reversed(range(30)):
            day = (today - timedelta(days=i)).isoformat()
            entry = dict(day=day, attempts=0, correct=0, seconds=0, sessions=0, reviews=counts.get(day, 0), reading=reading.get(day, 0))
            entry.update(days.get(day, {}))
            series.append(entry)
        totals = dict(db.execute("""SELECT coalesce(sum(seconds),0) AS seconds,
            coalesce(sum(sessions),0) AS sessions,coalesce(sum(attempts),0) AS attempts,
            coalesce(sum(correct),0) AS correct FROM exam_days""").fetchone())
        totals["reading"] = db.execute("SELECT coalesce(sum(seconds),0) FROM reading_days").fetchone()[0]
        areas = [dict(r, accuracy=round(100 * r["correct"] / r["attempts"]))
                 for r in db.execute("""SELECT area,attempts,correct FROM exam_areas WHERE attempts>0
                     ORDER BY 1.0*correct/attempts, attempts DESC, area""")]
        due = Counter()
        for row in db.execute("""SELECT s.due_at FROM review_schedule s
            JOIN cards c ON c.id=s.doc AND c.digest=s.digest"""):
            day = datetime.fromtimestamp(row[0]).date()
            due[max(day, today)] += 1
        calendar = [dict(day=d.isoformat(), cards=due[d])
                    for d in (today + timedelta(days=i) for i in range(7))]
        missed = db.execute("""SELECT count(*) FROM mistakes m
            JOIN cards c ON c.digest=m.digest AND (m.doc=c.id OR m.doc=c.id||'#2')""").fetchone()[0]
        agenda = plan(db, now.timestamp(), goal, series[-1]["reviews"], areas)
        return dict(series=series, totals=totals, areas=areas, calendar=calendar, goal=goal, errors=missed,
                    weekly=weekly(series), plan=agenda)


def export(path):
    data = summary(path)
    with NamedTemporaryFile(mode="w", dir=path.parent, prefix="desempenho-", suffix=".csv",
                            encoding="utf-8-sig", newline="", delete=False) as out:
        writer = csv.writer(out, delimiter=";")
        writer.writerow(["Período", "Data ou área", "Questões", "Acertos", "Simulados", "Segundos de simulado", "Revisões", "Segundos de leitura"])
        for r in data["series"]:
            writer.writerow(["Dia",r["day"],r["attempts"],r["correct"],r["sessions"],r["seconds"],r["reviews"],r["reading"]])
        for r in data["areas"]:
            name = r["area"]
            if name.lstrip().startswith(("=", "+", "-", "@")):
                name = "'" + name
            writer.writerow(["Área desde 0.4.9", name, r["attempts"], r["correct"], "", "", "", ""])
        t = data["totals"]
        writer.writerow(["Desde 0.4.9", "", t["attempts"], t["correct"], t["sessions"], t["seconds"], "", t["reading"]])
    return {"file": out.name}
