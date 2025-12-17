import streamlit as st
import pandas as pd
import plotly.graph_objects as go

# Page config
st.set_page_config(page_title="Spotify Churn Visualization", layout="wide")

# Load data
@st.cache_data
def load_data():
    return pd.read_csv('cleaned_spotify_churn_dataset.csv')

df = load_data()

df['churn_status'] = [0 if status=="Retained" else 1 for status in df['churn_status'].values]

# ISO 3166-1 alpha-3 codes for choropleth
country_iso_map = {
    'US': 'USA',
    'CA': 'CAN',
    'UK': 'GBR',
    'DE': 'DEU',
    'FR': 'FRA',
    'AU': 'AUS',
    'IN': 'IND',
    'PK': 'PAK'
}

country_names = {
    'US': 'United States',
    'CA': 'Canada',
    'UK': 'United Kingdom',
    'DE': 'Germany',
    'FR': 'France',
    'AU': 'Australia',
    'IN': 'India',
    'PK': 'Pakistan'
}

st.title("Spotify Churn Visualization")

# Sidebar filters
with st.sidebar:
    st.header("Filters")
    
    age_range = st.slider("Age", int(df['age'].min()), int(df['age'].max()), 
                          (int(df['age'].min()), int(df['age'].max())))
    
    listening_range = st.slider("Listening Time (hrs)", int(df['listening_time'].min()), 
                               int(df['listening_time'].max()), 
                               (int(df['listening_time'].min()), int(df['listening_time'].max())))
    
    songs_range = st.slider("Songs/Day", int(df['songs_played_per_day'].min()), 
                           int(df['songs_played_per_day'].max()), 
                           (int(df['songs_played_per_day'].min()), int(df['songs_played_per_day'].max())))
    
    skip_range = st.slider("Skip Rate", float(df['skip_rate'].min()), 
                          float(df['skip_rate'].max()), 
                          (float(df['skip_rate'].min()), float(df['skip_rate'].max())), 
                          step=0.01)
    
    ads_range = st.slider("Ads/Week", int(df['ads_listened'].min()), 
                         int(df['ads_listened'].max()), 
                         (int(df['ads_listened'].min()), int(df['ads_listened'].max())))
    
    st.divider()
    
    gender_filter = st.selectbox("Gender", ['All'] + sorted(df['gender'].unique().tolist()))
    sub_filter = st.selectbox("Subscription", ['All'] + sorted(df['subscription_type'].unique().tolist()))
    device_filter = st.selectbox("Device", ['All'] + sorted(df['device_type'].unique().tolist()))
    
    st.divider()
    
    metric_option = st.selectbox("Map Metric", 
                                 ['Churn Rate (%)', 'Churned Users', 'Non-Churned Users', 'Total Users'])

# Apply filters
filtered_df = df[
    (df['age'].between(age_range[0], age_range[1])) &
    (df['listening_time'].between(listening_range[0], listening_range[1])) &
    (df['songs_played_per_day'].between(songs_range[0], songs_range[1])) &
    (df['skip_rate'].between(skip_range[0], skip_range[1])) &
    (df['ads_listened'].between(ads_range[0], ads_range[1]))
]

if gender_filter != 'All':
    filtered_df = filtered_df[filtered_df['gender'] == gender_filter]
if sub_filter != 'All':
    filtered_df = filtered_df[filtered_df['subscription_type'] == sub_filter]
if device_filter != 'All':
    filtered_df = filtered_df[filtered_df['device_type'] == device_filter]

# Aggregate by country
country_data = filtered_df.groupby('country').agg({
    'user_id': 'count',
    'churn_status': 'sum'
}).reset_index()
country_data.columns = ['country', 'total_users', 'churned_users']
country_data['non_churned_users'] = country_data['total_users'] - country_data['churned_users']
country_data['churn_rate'] = (country_data['churned_users'] / country_data['total_users'] * 100).round(2)
country_data['iso3'] = country_data['country'].map(country_iso_map)
country_data['country_name'] = country_data['country'].map(country_names)

# Determine which metric to display
metric_map = {
    'Churn Rate (%)': ('churn_rate', 'Reds', 0, 100, ':.1f', '%'),
    'Churned Users': ('churned_users', 'Reds', 0, None, ':,', ''),
    'Non-Churned Users': ('non_churned_users', 'Greens', 0, None, ':,', ''),
    'Total Users': ('total_users', 'Blues', 0, None, ':,', '')
}

metric_col, colorscale, zmin, zmax, format_spec, suffix = metric_map[metric_option]
if zmax is None:
    zmax = country_data[metric_col].max()

# Summary metrics
col1, col2, col3, col4 = st.columns(4)
with col1:
    st.metric("Total Users", f"{len(filtered_df):,}")
with col2:
    st.metric("Churned Users", f"{int(filtered_df['churn_status'].sum()):,}")
with col3:
    churn_pct = (filtered_df['churn_status'].sum() / len(filtered_df) * 100) if len(filtered_df) > 0 else 0
    st.metric("Churn Rate", f"{churn_pct:.1f}%")
with col4:
    st.metric("Countries", filtered_df['country'].nunique())

# Choropleth map
fig = go.Figure(data=go.Choropleth(
    locations=country_data['iso3'],
    z=country_data[metric_col],
    text=country_data['country_name'],
    colorscale=colorscale,
    autocolorscale=False,
    reversescale=False,
    marker_line_color='white',
    marker_line_width=1.5,
    colorbar=dict(
        title=metric_option,
        thickness=15,
        len=0.7,
        x=1.02
    ),
    customdata=country_data[['total_users', 'churned_users', 'non_churned_users', 'churn_rate']],
    hovertemplate='<b>%{text}</b><br>' +
                  'Total Users: %{customdata[0]:,}<br>' +
                  'Churned: %{customdata[1]:,}<br>' +
                  'Non-Churned: %{customdata[2]:,}<br>' +
                  'Churn Rate: %{customdata[3]:.1f}%<br>' +
                  '<extra></extra>',
    zmin=zmin,
    zmax=zmax
))

fig.update_geos(
    projection_type='robinson',
    showocean=True,
    oceancolor='#E8F4F8',
    showland=True,
    landcolor='#F5F5F5',
    showcountries=True,
    countrycolor='white',
    showcoastlines=True,
    coastlinecolor='white',
    showlakes=True,
    lakecolor='#E8F4F8',
    center=dict(lat=20, lon=0),
    projection_scale=1.0
)

fig.update_layout(
    height=500,
    margin=dict(l=0, r=0, t=10, b=0),
    geo=dict(bgcolor='#FAFAFA')
)

st.plotly_chart(fig, use_container_width=True)

# Country breakdown table
st.subheader("Country Breakdown")
display_data = country_data[['country_name', 'total_users', 'churned_users', 'non_churned_users', 'churn_rate']].copy()
display_data.columns = ['Country', 'Total Users', 'Churned Users', 'Non-Churned Users', 'Churn Rate (%)']
display_data = display_data.sort_values('Churn Rate (%)', ascending=False)
st.dataframe(display_data, use_container_width=True, hide_index=True)