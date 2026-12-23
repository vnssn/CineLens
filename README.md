# CineLens

[Open the live dashboard](https://cinelens-vnssn.onrender.com)

Explore 44,907 films by title, cast, director, year and genre. Compare ratings and reported box office results across films, countries and themes.

## Run locally

Use Python 3.12 in a virtual environment from the repository root.

    python -m pip install -r dashboard-requirements.txt
    python -m streamlit run dashboard.py

## Film data

The catalogue uses TMDB metadata from [The Movies Dataset](https://www.kaggle.com/datasets/rounakbanik/the-movies-dataset). It includes released films with a title and release year, deduplicated by movie ID. Search uses this historical catalogue. Streaming availability is outside its scope.

To regenerate the Parquet tables from the downloaded archive, run:

    python prepare.py archive.zip
