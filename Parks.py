import pandas as pd
import streamlit as st
import plotly.express as px
from pathlib import Path

st.set_page_config(page_title='NYC Scenic Spots', layout='wide')
folder = Path(__file__).parent / 'data' / 'processed'
parks = pd.read_csv(folder / 'park_features.csv')
neighborhoods = pd.read_csv(folder / 'neighborhood_stats.csv')

st.title('NYC Scenic Spot Explorer')

profiles = ['Escape Into Nature', 'Relax Outdoors', 'Outdoor Activities',
            'Explore Somewhere New', 'Quick Outdoor Break']
profile = st.sidebar.selectbox('Experience', profiles)
borough = st.sidebar.selectbox('Borough', ['All'] + sorted(parks['borough'].unique()))
park_type = st.sidebar.selectbox('Park type', ['All'] + sorted(parks['park_type'].unique()))
size = st.sidebar.selectbox('Park size', ['Any', 'Under 1 acre', '1 to 10 acres', 'Over 10 acres'])

st.sidebar.caption('Start with the profile, then optionally add emphasis. Zero keeps the original profile.')
nature = st.sidebar.slider('Extra nature emphasis', 0.0, 1.0, 0.0, 0.1)
activities = st.sidebar.slider('Extra activities emphasis', 0.0, 1.0, 0.0, 0.1)
exploration = st.sidebar.slider('Extra exploration emphasis', 0.0, 1.0, 0.0, 0.1)

results = parks.copy()
results['score'] = (
    results[profile]
    + nature * results['Escape Into Nature']
    + activities * results['Outdoor Activities']
    + exploration * results['Explore Somewhere New']
) / (1 + nature + activities + exploration)

if borough != 'All':
    results = results[results['borough'] == borough]
if park_type != 'All':
    results = results[results['park_type'] == park_type]
if size == 'Under 1 acre':
    results = results[results['park_area_acres'] < 1]
elif size == '1 to 10 acres':
    results = results[results['park_area_acres'].between(1, 10)]
elif size == 'Over 10 acres':
    results = results[results['park_area_acres'] > 10]

results = results.sort_values(['score', 'park_id'], ascending=[False, True]).head(10)

st.subheader('Your recommendations')

if results.empty:
    st.info('No parks match these filters. Try another park type or size.')
else:
    st.dataframe(results[['park_name', 'borough', 'park_type', 'park_area_acres', 'score']],
                 hide_index=True)
    for _, park in results.iterrows():
        with st.expander(park['park_name']):
            st.write('Classification:', park['park_type'])
            st.write('Mapped acres:', round(park['park_area_acres'], 2))
            st.write('Other properties within 500 m:', int(park['nearby_park_count']))
            st.write('Surrounding park land (%):', round(park['surrounding_park_coverage_pct'], 1))

    st.subheader('Explore the recommended destinations')
    fig = px.scatter_map(results, lat='latitude', lon='longitude',
                         hover_name='park_name', color='score',
                         hover_data=['park_type', 'park_area_acres'],
                         map_style='open-street-map', zoom=9)
    st.plotly_chart(fig)

# st.subheader('Our research')
# regular = neighborhoods[neighborhoods['neighborhood_type'].astype(str) == '0']
# correlation = regular['park_count'].corr(regular['park_coverage_pct'], method='spearman')
# st.write('Park count and park coverage correlation:', round(correlation, 3))
# fig = px.scatter(regular, x='park_count', y='park_coverage_pct',
#                  color='borough', hover_name='neighborhood_name',
#                  labels={'park_count': 'Number of selected properties',
#                          'park_coverage_pct': 'Park coverage (%)'})
# st.plotly_chart(fig)
