"""Build movie and credit tables directly from The Movies Dataset."""
import ast
import csv
import io
import sys
import zipfile
from pathlib import Path
import pandas as pd

csv.field_size_limit(16_000_000)
root = Path(__file__).parent / "data" / "processed"
root.mkdir(parents=True, exist_ok=True)

def records(z, member):
    with z.open(member + ".csv") as stream:
        for row in csv.DictReader(io.TextIOWrapper(stream, encoding="utf-8-sig", newline="")):
            if row["id"].isdigit():
                yield int(row["id"]), row

def items(value):
    return ast.literal_eval(value or "[]")

def write(name, rows, columns):
    df = pd.DataFrame.from_records(rows, columns=columns.split()).drop_duplicates()
    df.to_parquet(root / (name + "_bridge.parquet"), compression="zstd", index=False)
    print(name, len(df), flush=True)

with zipfile.ZipFile(sys.argv[1]) as z:
    films, genres, countries, cast, directors, keywords = {}, [], [], [], [], []
    for mid, row in records(z, "movies_metadata"):
        year = (row["release_date"] or "")[:4]
        if mid in films or not year.isdigit() or not row["title"] or row["status"] != "Released":
            continue
        fields = "title original_title overview budget revenue vote_average vote_count popularity runtime".split()
        film = {k: row[k] for k in fields}
        labels = [v["name"] for v in items(row["genres"])]
        genres.extend((mid, label) for label in labels)
        countries.extend((mid,v["name"]) for v in items(row["production_countries"]))
        film.update(movie_id=mid, release_year=int(year), genres_display=", ".join(labels),
                    director_display="", top_cast_display="")
        films[mid] = film
    for mid, row in records(z,"credits"):
        if mid not in films:
            continue
        leads = sorted(items(row["cast"]),key=lambda v:v["order"])[:10]
        names = [v["name"] for v in items(row["crew"]) if v["job"]=="Director"]
        directors.extend((mid,name) for name in names)
        cast.extend((mid,v["name"],v["order"]) for v in leads)
        films[mid]["director_display"] = ", ".join(names)
        films[mid]["top_cast_display"] = ", ".join(v["name"] for v in leads[:5])
    for mid, row in records(z,"keywords"):
        if mid in films:
            keywords.extend((mid,v["name"]) for v in items(row["keywords"]))
    frame = pd.DataFrame(list(films.values()))
    for key in ["budget","revenue","vote_average","vote_count","popularity","runtime"]:
        frame[key] = pd.to_numeric(frame[key],errors="coerce")
    for key in ["budget","revenue","runtime"]:
        frame.loc[frame[key]<=0,key] = None
    frame.to_parquet(root/"movies.parquet",index=False,compression="zstd")
    print("Films",len(frame))
    write("actor",cast,"movie_id person_name cast_order")
    write("director",directors,"movie_id person_name")
    write("genre",genres,"movie_id genre_name")
    write("country",countries,"movie_id country_name")
    write("keyword",keywords,"movie_id keyword_name")

