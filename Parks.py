import pandas as pd
import streamlit as st
import plotly.express as px
from pathlib import Path
from urllib.parse import urlencode
import json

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
    st.dataframe(
        results[['park_name', 'borough', 'park_type', 'park_area_acres', 'score']].rename(
            columns={'park_name': 'Park', 'borough': 'Borough', 'park_type': 'Type',
                     'park_area_acres': 'Size (acres)', 'score': 'Preference match'}
        ), hide_index=True
    )

    for _, park in results.iterrows():
        with st.expander(park['park_name'] + ' · ' + park['borough']):
            location = park['location']
            if pd.notna(location) and str(location).strip():
                st.write('**Location:**', location)
            else:
                st.write('**Location:** A street location is not available in this dataset.')
            st.write('**Borough:**', park['borough'])
            st.write('**Type of place:**', park['park_type'])
            st.caption(f"About {park['park_area_acres']:.2f} acres in the park boundary data.")

            # Search by name and location, rather than treating an interior point as an entrance.
            search = park['park_name'] + ', ' + park['borough'] + ', New York City'
            if pd.notna(location):
                search += ', ' + str(location)
            map_url = 'https://www.google.com/maps/search/?' + urlencode({'api': 1, 'query': search})
            st.link_button('Find this park on Google Maps', map_url)

            if st.checkbox('Show what influenced this match', key=park['park_id']):
                st.write('Other park properties within 500 meters:', int(park['nearby_park_count']))
                st.write('Share of the surrounding area covered by other parks:',
                         str(round(park['surrounding_park_coverage_pct'], 1)) + '%')

    st.subheader('Explore the recommended destinations')
    fig = px.scatter_map(results, lat='latitude', lon='longitude',
                         hover_name='park_name', color='score',
                         hover_data=['park_type', 'park_area_acres'],
                         map_style='open-street-map', zoom=9)
    st.plotly_chart(fig)





st.divider()

st.header('A Closer Look at NYC Parks')
st.write('These charts show the full city dataset. They stay the same when you change your recommendation filters.')


st.divider()
# Map
st.markdown('### Where does park land take up more of the neighborhood?')

@st.cache_data
def load_neighborhood_boundaries():
    boundary_file = folder.parent / 'raw' / '2020_Neighborhood_Tabulation_Areas_(NTAs)_20261126.geojson'
    with open(boundary_file) as file:
        return json.load(file)

boundaries = load_neighborhood_boundaries()
regular = neighborhoods[neighborhoods['neighborhood_type'].astype(str) == '0'].copy()
fig = px.choropleth(
    regular, geojson=boundaries,
    locations='neighborhood_id', featureidkey='properties.nta2020',
    color='park_coverage_pct', color_continuous_scale='Greens',
    range_color=(0, regular['park_coverage_pct'].max()),
    hover_name='neighborhood_name',
    hover_data={'neighborhood_id': False, 'park_coverage_pct': ':.1f', 'park_count': True},
    labels={'park_coverage_pct': 'Park land (%)', 'park_count': 'Park properties'},
    projection='mercator'
)
fig.update_geos(fitbounds='locations', visible=False)
fig.update_layout(height=550, margin=dict(l=0, r=0, t=0, b=0))
st.plotly_chart(fig)

st.caption('Darker green means a larger share of the neighborhood is covered by the park properties in this project. Hover over an area to see its name and percentage.')


st.divider()
# Bar graph 1
st.markdown('### How big is a typical park in each borough?')
borough_sizes = parks.groupby('borough')['park_area_acres'].median().reset_index()
borough_sizes = borough_sizes.sort_values('park_area_acres')
fig = px.bar(
    borough_sizes, x='park_area_acres', y='borough', orientation='h',
    text='park_area_acres',
    labels={'park_area_acres': 'Typical size (acres)', 'borough': ''},
    color_discrete_sequence=['#27834b']
)
fig.update_traces(texttemplate='%{text:.2f}', textposition='outside', cliponaxis=False,
                  hovertemplate='%{y}: %{x:.2f} acres<extra></extra>')
fig.update_layout(yaxis={'categoryorder': 'total ascending'},
                  xaxis_range=[0, borough_sizes['park_area_acres'].max() * 1.2], height=350)
st.plotly_chart(fig)



st.divider()
# Bar graph 2
st.markdown('### How much of each borough is covered by park land?')

borough_coverage = neighborhoods.groupby('borough')[
['total_park_area_m2', 'neighborhood_area_m2']
].sum().reset_index()

borough_coverage['park_coverage_pct'] = (
    borough_coverage['total_park_area_m2']
    / borough_coverage['neighborhood_area_m2']
) * 100

fig = px.bar(
    borough_coverage,
    x='park_coverage_pct',
    y='borough',
    orientation='h',
    text='park_coverage_pct',
    labels={
        'park_coverage_pct': 'Borough land covered by parks (%)',
        'borough': ''
    },
    color_discrete_sequence=['#27834b']
)

fig.update_traces(
    texttemplate='%{text:.1f}%',
    textposition='outside',
    cliponaxis=False,
    hovertemplate='%{y}: %{x:.1f}%<extra></extra>'
)

fig.update_layout(
    yaxis={'categoryorder': 'total ascending'},
    xaxis_range=[
        0,
        borough_coverage['park_coverage_pct'].max() * 1.2
    ],
    height=350
)

st.plotly_chart(fig)




st.divider()
# Scatter Plot
st.markdown('### Do more parks always mean more park space?')
st.write('Not necessarily. A neighborhood can have many small playgrounds and gardens, while another has fewer but larger parks.')
st.write('Each dot below is one neighborhood. Dots farther right have more parks and outdoor spaces. Dots higher up have a larger percentage of neighborhood land covered by those spaces. Colors identify the borough. Hover over a dot to see the neighborhood.')

fig = px.scatter(
    regular, x='park_count', y='park_coverage_pct',
    color='borough', hover_name='neighborhood_name',
    hover_data={'park_coverage_pct': ':.2f'},
    labels={'park_count': 'Number of parks and outdoor spaces',
            'park_coverage_pct': 'Neighborhood land covered by parks (%)',
            'borough': 'Borough'}
)
fig.update_traces(marker={'size': 9, 'opacity': 0.8})
fig.update_layout(height=450)
st.plotly_chart(fig)

st.caption('**The takeaway:** counting parks alone does not tell you how much outdoor space a neighborhood has. That is why our recommendations consider size and the kind of place you want to visit, rather than just how many places are nearby.')