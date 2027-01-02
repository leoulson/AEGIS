"""python3 -B os/benchmark.py BASE ATUAL. Isolated warmed reads on temporary fixtures only."""
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
import platform, sqlite3, statistics, subprocess, sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns

ROUNDS = 4
EACH = 50

def worker(directory):
    sys.path.insert(0, str(directory))
    from aegis import library, lookup, panel, study, __version__
    with TemporaryDirectory() as tmp:
        p = Path(tmp)/"test.db"
        total = library.prepare(p, bundled=library.BUNDLED)
        assert total in (63, 83, 103, 123, 153)
        for key in ["offline", "welcome", "pediatria.bronquiolite"]:
            study.change(p, dict(action='open', id=key))
        library.favorite(p,"welcome",True)
        before = sha256(p.read_bytes()).hexdigest()
        def summary():
            data = panel.summary(p)
            assert data['total']==total and data['favorites']==1 and data['cards']==total-3 and len(data['recent'])==3
        def catalog():
            with closing(library.connect(p)) as db:
                assert len(lookup.find(db,"",500))==total
        def search():
            with closing(library.connect(p)) as db:
                assert lookup.find(db,"bronquiolite apneia",500)[0]["id"]=="pediatria.bronquiolite"
        import inspect
        options = {"view": "text"} if "view" in inspect.signature(library.read).parameters else {}
        def read():
            doc = library.read(p, "pediatria.bronquiolite", **options)
            assert "Bronquiolite" in doc["title"] and doc["body"]
            return doc
        def home_data():
            if __version__ == "0.4.3":
                summary()
                catalog()
            else:
                data=panel.summary(p,home=True)
                assert len(data["entries"])==3 and data["total"]==total
        def flashcards():
            rows = panel.flashcards(p) if hasattr(panel, "flashcards") else study.read(p, "cards")
            assert len(rows)==total-3
            return rows
        import tracemalloc
        tracemalloc.start()
        rows = flashcards()
        retained = tracemalloc.get_traced_memory()[0]
        tracemalloc.stop()
        del rows
        # Prime import and SQLite caches before tracing one live Python result.
        read()
        tracemalloc.start()
        doc = read()
        reading, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        del doc
        names = (summary,catalog,home_data,search,read,flashcards)
        results={f.__name__:[] for f in names}
        for i in range(EACH+4):
            for f in names:
                start=perf_counter_ns()
                f()
                elapsed=perf_counter_ns()-start
                if i>=4: results[f.__name__].append(elapsed/10**6)
        assert before==sha256(p.read_bytes()).hexdigest()
        print(json.dumps(dict(version=__version__,retained=retained,reading=reading,peak=peak,size=p.stat().st_size,ms=results)))

def compare(args):
    roots = [Path(a).resolve() for a in args]
    acc = {p:{} for p in roots}
    print("Local", platform.machine(), platform.python_version(), "sqlite",sqlite3.sqlite_version,
          "iterations",ROUNDS*EACH,"per workload. Fresh connection per query, warmed OS cache. No UI.")
    for n in range(ROUNDS):
        for path in roots[::1 if n%2==0 else -1]:
            result=json.loads(subprocess.check_output([sys.executable,"-B","-I",__file__,"--worker",str(path)],text=True))
            if n == 0:
                print(path.name, result["version"], result["size"], "bytes, retained Python flashcard list",
                      result["retained"], "bytes, single GTK read retained / peak (Python bytes)",
                      result["reading"], "/", result["peak"])
            for key,values in result["ms"].items(): acc[path].setdefault(key,[]).extend(values)
    print("ms median / p95",*[p.name for p in roots])
    for key in acc[roots[0]]:
        print(key,*[f"{statistics.median(y):.3f} / {statistics.quantiles(y,n=100)[94]:.3f}" for y in (acc[p][key] for p in roots)])

if __name__=="__main__":
    if sys.argv[1:2]==["--worker"]: worker(Path(sys.argv[2]))
    elif len(sys.argv) == 3: compare(sys.argv[1:])
    else: sys.exit("Uso: python3 os/benchmark.py BASE ATUAL")
