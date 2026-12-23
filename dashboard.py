"""CineLens | A film catalogue workbench."""
import os
from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="CineLens", layout="wide")
root = Path(os.getenv("FILM_DATA",Path(__file__).resolve().parent/"data/processed"))
if not (root/"movies.parquet").exists():
    st.error("Set FILM_DATA to your folder of processed Parquet files.")
    st.stop()

@st.cache_resource(max_entries=3)
def read(path,stamp):
    columns = {"actor_bridge":["movie_id","person_name","cast_order"],"keyword_bridge":["movie_id","keyword_name"]}
    columns["movies"]="movie_id release_year title original_title vote_count vote_average popularity genres_display director_display budget revenue overview top_cast_display runtime".split()
    return pd.read_parquet(path, columns=columns.get(path.stem), use_threads=False)

def dataset(key):
    path=root/(key+".parquet")
    return read(path,path.stat().st_mtime)

def chart(fig):
    fig.update_layout(height=390,margin=dict(t=42,b=10,l=5,r=5))
    st.plotly_chart(fig,width="stretch")

def results(rows):
    columns=["title","release_year","vote_average","vote_count","genres_display","director_display","budget","revenue"]
    out=rows[columns].rename(columns=dict(zip(columns,["Film","Year","Rating","Votes","Genres","Director","Budget ($)","Gross ($)"])))
    st.dataframe(out.head(500),hide_index=True,width="stretch")
    st.download_button("Export selection (all rows)",out.to_csv(index=False),"films.csv")

movies=dataset("movies").drop_duplicates("movie_id").dropna(subset=["release_year","title"]).copy()
movies["release_year"]=movies.release_year.astype(int)
movies["label"]=movies.title+" ("+movies.release_year.astype(str)+") #"+movies.movie_id.astype(str)
st.sidebar.caption("[The Movies Dataset](https://www.kaggle.com/datasets/rounakbanik/the-movies-dataset) · TMDB metadata")
st.sidebar.title("CineLens")
view=st.sidebar.radio("Workspace",["Overview","Discover","Box office","Cast & directors","Genres & themes","World cinema","Compare"])
lo,hi=int(movies.release_year.min()),int(movies.release_year.max())
start,end=st.sidebar.slider("Release years",lo,hi,(lo,hi))
votes=st.sidebar.number_input("Minimum votes",0,1000000,0)
genres=dataset("genre_bridge")
genre=st.sidebar.selectbox("Genre",["All"]+sorted(genres.genre_name.dropna().unique()))
films=movies[movies.release_year.between(start,end)&(movies.vote_count.fillna(0)>=votes)]
if genre!="All":
    films=films[films.movie_id.isin(genres.loc[genres.genre_name==genre,"movie_id"])]
films=films.sort_values("vote_count",ascending=False)
st.title(view)
st.caption(f"{len(films):,} films  /  {start}–{end}  /  {genre}  /  Historical dataset")
if films.empty:
    st.info("No titles match. Broaden the year range or lower the vote threshold.")
    st.stop()
if view=="Overview":
    a,b,c=st.columns(3)
    a.metric("Films",f"{len(films):,}")
    b.metric("Reported gross",f"${films.revenue.sum()/1e9:.2f}B")
    c.metric("Mean rating",f"{films.loc[films.vote_count>0,'vote_average'].mean():.2f}")
    annual=films.groupby("release_year").agg(Films=("title","size"),Gross=("revenue","sum"),Rating=("vote_average","mean")).reset_index()
    measure=st.radio("By release year",["Films","Gross","Rating"],horizontal=True)
    chart(px.area(annual,x="release_year",y=measure,color_discrete_sequence=["#db7444"]))
    peak=annual.loc[annual.Films.idxmax()]
    st.write(f"The busiest release year in this selection was {int(peak.release_year)}, with {int(peak.Films):,} films.")
    chart(px.histogram(films[films.vote_count>0],x="vote_average",nbins=30,title="Ratings of films with votes"))
elif view=="Discover":
    q=st.text_input("Search titles, directors, cast or plot",placeholder="Try Christopher Nolan")
    rating=st.slider("Minimum rating",0.,10.,0.,0.5)
    found=films[films.vote_average.fillna(0)>=rating]
    if q.strip():
        mask=pd.Series(False,index=found.index)
        for col in ["title","original_title","director_display","top_cast_display","overview"]:
            mask |= found[col].astype("string").str.contains(q.strip(),case=False,na=False,regex=False)
        found=found[mask]
    if found.empty:
        st.info("No matches. Try a shorter search.")
        st.stop()
    page=st.number_input(f"{len(found):,} results · page",1,(len(found)+24)//25,1)
    subset=found.iloc[(page-1)*25:page*25]
    pick=st.selectbox("Inspect a film",subset.label)
    row=subset[subset.label==pick].iloc[0]
    st.subheader(row.title)
    st.write(row.overview if pd.notna(row.overview) else "Synopsis unavailable")
    st.caption(f"Directed by {row.director_display}  ·  Cast: {row.top_cast_display}")
    results(subset)
elif view=="Box office":
    valid=films[(films.budget>=1000000)&(films.revenue>0)].copy()
    valid["Gross / budget"]=valid.revenue/valid.budget
    st.caption("Films with reported revenue and a budget of at least $1 million. Gross multiples exclude marketing and distribution costs.")
    if valid.empty:
        st.info("No qualifying budgets.")
        st.stop()
    sort=st.radio("Rank by",["revenue","Gross / budget","vote_average"],horizontal=True)
    chart(px.scatter(valid,x="budget",y="revenue",color="vote_average",hover_name="title",log_x=True,log_y=True))
    st.dataframe(valid.nlargest(30,sort)[["title","budget","revenue","Gross / budget","vote_average"]],hide_index=True,width="stretch")
elif view=="Compare":
    picks=st.multiselect("Choose up to three films",films.label.tolist(),default=films.label.head(2).tolist(),max_selections=3)
    if picks:
        selection=films.set_index("label").loc[picks]
        st.dataframe(selection[["release_year","director_display","genres_display","vote_average","vote_count","runtime","budget","revenue"]].T.astype(str),width="stretch")
        chart(px.bar(selection.reset_index(),x="label",y=["budget","revenue"],barmode="group",title="Reported budget and gross"))
    st.subheader("Highly rated, less popular")
    st.caption("At least 50 votes, top 10% by rating and below median popularity within the selected release year cohort.")
    pool=films[films.vote_count>=50]
    groups=pool.groupby("release_year")
    results(pool[(groups.vote_average.rank(pct=True)>=.9)&(pool.popularity<groups.popularity.transform("median"))].nlargest(20,"vote_average"))
else:
    if view=="Cast & directors":
        dim=st.radio("Role",["director","actor"],horizontal=True)
    elif view=="Genres & themes":
        dim=st.radio("Group by",["genre","keyword"],horizontal=True)
    else:
        dim="country"
    key="person_name" if dim in ("director","actor") else dim+"_name"
    bridge=dataset(dim+"_bridge")
    if dim=="actor":
        bridge=bridge[bridge.cast_order<10]
    joined=bridge[["movie_id",key]].drop_duplicates().merge(films[["movie_id","revenue","vote_average"]],on="movie_id")
    summary=joined.groupby(key,observed=True).agg(Films=("movie_id","size"),Rating=("vote_average","mean"),Gross=("revenue","sum")).reset_index()
    if summary.empty:
        st.info("No matching credits.")
        st.stop()
    measure=st.radio("Order by",["Films","Rating","Gross"],horizontal=True)
    summary=summary.sort_values(measure,ascending=False)
    chart(px.bar(summary.head(15).iloc[::-1],x=measure,y=key,orientation="h",color_discrete_sequence=["#db7444"]))
    st.caption("A film counts once per group. Totals across groups can overlap.")
    chosen=st.selectbox("Explore catalogue",summary[key].tolist())
    results(films[films.movie_id.isin(joined.loc[joined[key]==chosen,"movie_id"])])

