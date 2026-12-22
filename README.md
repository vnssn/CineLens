# CineLens

[Open the live dashboard](https://cinelens-vnssn.onrender.com)

Explore 45,004 films by title, cast, director, year and genre. Compare ratings and reported box office results across films, countries and themes.

## Run locally

Use Python 3.12 in a virtual environment from the repository root.

    python -m pip install -r dashboard-requirements.txt
    python -m streamlit run dashboard.py

## Data and scope

The historical film catalogue and credit tables come from [AyushRaj2506/CineLens](https://github.com/AyushRaj2506/CineLens/tree/dc5e22daf557c6c7d9fdb44a7497b289c9928507/data/processed). The dashboard searches the offline catalogue and does not provide live streaming availability.
