"""Small offline exams. Only active sessions need a permutation of the answer key."""
from collections import Counter
from contextlib import closing
from datetime import datetime
import json
from random import SystemRandom
from uuid import uuid4

from . import library, reviews

_random = SystemRandom()


def migrate(db):
    db.execute("""CREATE TABLE IF NOT EXISTS exams (
        seq INTEGER PRIMARY KEY, token TEXT UNIQUE NOT NULL, category TEXT NOT NULL,
        contents TEXT, score INTEGER, total INTEGER NOT NULL, seconds INTEGER, finished TEXT)""")
    db.execute("""CREATE TABLE IF NOT EXISTS mistakes (
        doc TEXT PRIMARY KEY, digest TEXT NOT NULL)""")


def _bank(db):
    from .questions import QUESTIONS
    rows = db.execute("""SELECT c.id,c.digest,d.title,d.category,m.doc AS missed
        FROM cards c JOIN documents d USING(id)
        JOIN sections q ON q.card=c.id AND q.id='caso'
        JOIN sections a ON a.card=c.id AND a.id='resposta'
        LEFT JOIN mistakes m ON m.doc=c.id AND m.digest=c.digest
        ORDER BY d.category,d.title""")
    return {r["id"]: r for r in rows
            if r["id"] in QUESTIONS and QUESTIONS[r["id"]][0] == r["digest"]}


def overview(path):
    with closing(library.connect(path)) as db:
        db.execute("BEGIN")
        bank = _bank(db)
        areas = Counter(r["category"] for r in bank.values())
        errors = [dict(id=r["id"], category=r["category"], title=r["title"])
                  for r in bank.values() if r["missed"]]
        history = db.execute("""SELECT category,score,total,seconds,finished FROM exams
            WHERE finished IS NOT NULL ORDER BY seq DESC LIMIT 20""")
        return dict(total=len(bank), errors=errors, history=[dict(h) for h in history],
                    areas=[dict(category=name, total=count) for name,count in areas.items()])


def _question(db, row, order, correction=False, selected=None):
    from .questions import QUESTIONS
    key = row["id"]
    choices = QUESTIONS[key][1]
    texts = dict(db.execute("SELECT id,body FROM sections WHERE card=? AND id IN ('caso','resposta')", (key,)))
    result = dict(id=key, question=texts["caso"], options=[choices[i][0] for i in order])
    if correction:
        result.update(title=row["title"], explanation=texts["resposta"], selected=selected,
                      reasons=[choices[i][1] for i in order], answer=order.index(0))
    return result


def start(path, category="", limit=5, errors=False, focus=False):
    if (not isinstance(category, str) or type(errors) is not bool or type(focus) is not bool
            or type(limit) is not int or not 1 <= limit <= 100):
        raise ValueError("Escolha de 1 a 100 questões.")
    with closing(library.connect(path, "rw")) as db, db:
        db.execute("BEGIN IMMEDIATE")
        pool = [r for r in _bank(db).values() if (not category or r["category"] == category)
                and (not errors or r["missed"])]
        if focus:
            if category:
                raise ValueError("Para treinar pontos fracos, escolha todas as especialidades.")
            available = {r["category"] for r in pool}
            weak = [r[0] for r in db.execute("""SELECT area FROM exam_areas WHERE correct<attempts
                    ORDER BY 1.0*correct/attempts, attempts DESC, area""") if r[0] in available][:3]
            if not weak:
                raise ValueError("Ainda não há dificuldades registradas neste filtro.")
            pool = [r for r in pool if r["category"] in weak]
        if not pool:
            raise ValueError("Nenhuma questão disponível para este filtro.")
        selected = _random.sample(pool, min(limit, len(pool)))
        token = uuid4().hex
        items, contents = [], []
        for row in selected:
            order = _random.sample(range(3), 3)
            items.append(_question(db, row, order))
            contents.append([row["id"], row["digest"], order])
        name = "Pontos fracos" if focus else category or "Todas as áreas"
        db.execute("""INSERT INTO exams(token,category,contents,total) VALUES (?,?,?,?)""",
                   (token, "Erros · " + name if errors else name, json.dumps(contents), len(items)))
        db.execute("""DELETE FROM exams WHERE seq IN (SELECT seq FROM exams
            WHERE finished IS NULL ORDER BY seq DESC LIMIT -1 OFFSET 5)""")
        return dict(session=token, questions=items)


def _contents(row):
    message = "Sessão inválida. Inicie outro simulado."
    try:
        entries = json.loads(row["contents"])
    except (TypeError, ValueError, RecursionError) as error:
        raise ValueError(message) from error
    if not isinstance(entries, list) or not 1 <= len(entries) == row["total"] <= 100:
        raise ValueError(message)
    seen = set()
    for entry in entries:
        if not isinstance(entry, list) or len(entry) != 3:
            raise ValueError(message)
        key, digest, order = entry
        if (not isinstance(key, str) or key in seen or not isinstance(digest, str)
                or not isinstance(order, list) or len(order) != 3
                or any(type(i) is not int for i in order) or sorted(order) != [0, 1, 2]):
            raise ValueError(message)
        seen.add(key)
    return entries


def finish(path, session, answers, seconds):
    if (not isinstance(session, str) or not isinstance(answers, list)
            or type(seconds) is not int or not 0 <= seconds <= 31536000
            or any(i is not None and (type(i) is not int or i not in range(3)) for i in answers)):
        raise ValueError("Respostas inválidas.")
    with closing(library.connect(path, "rw")) as db, db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("SELECT contents,total FROM exams WHERE token=? AND finished IS NULL",
                         (session,)).fetchone()
        if not row or len(answers) != row["total"]:
            raise ValueError("Simulado encerrado ou incompleto.")
        bank = _bank(db)
        items, score = [], 0
        for (key, digest, order), selected in zip(_contents(row), answers):
            if key not in bank or bank[key]["digest"] != digest:
                raise ValueError("Ficha atualizada. Inicie outro simulado.")
            item = _question(db, bank[key], order, True, selected)
            items.append(item)
            if selected == item["answer"]:
                score += 1
                db.execute("DELETE FROM mistakes WHERE doc=?", (key,))
            else:
                db.execute("INSERT OR REPLACE INTO mistakes VALUES (?,?)", (key, digest))
                reviews.record(db, key, digest, "again")
        from . import learning
        finished = datetime.now().isoformat(timespec="seconds")
        learning.record(db, bank, items, seconds, finished)
        db.execute("""UPDATE exams SET contents=NULL,score=?,seconds=?,finished=?
                       WHERE token=?""", (score, seconds, finished, session))
        db.execute("""DELETE FROM exams WHERE seq IN (SELECT seq FROM exams
            WHERE finished IS NOT NULL ORDER BY seq DESC LIMIT -1 OFFSET 20)""")
        return dict(score=score, total=len(items), items=items)
