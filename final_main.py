# pip install plotly
# pip install dash

# import modules
import json
import numpy as np
import pandas as pd
import plotly.express as px  # (version 4.7.0 or higher)
import plotly.graph_objects as go
from dash import Dash, dcc, html, Input, Output  # pip install dash (version 2.0.0 or higher)
from numpy import interp
from custom_class_object import Custom_Class_Object

# define dash app
app = Dash(__name__)
server = app.server

# ------------------------------------------------------------------------------
# prepare input data

# import and clean json data
with open('geojson-counties-fips.json') as f:
    counties = json.load(f)
var = counties['features'][0]
polygon_dict = {}
for i in range(len(counties["features"])):
    polygon_dict[counties["features"][i]['id']] = counties["features"][i]['geometry']

# import final dataset with econ indicators and HPI
df= pd.read_csv("merged_housing_econ_data.csv", dtype={"GeoFIPS": str}, index_col=0)
df.rename(
    columns={"Employer contributions for employee pension and insurance funds 5/": "Employer Pension Contributions",
             "Employer contributions for government social insurance": "Employer Social Insurance Contributions",
             "Farm proprietors income": "Farm Proprietors Income",
             "Nonfarm proprietors income": "Non-Farm Proprietors Income",
             "Farm proprietors employment 6/": "Farm Proprietors Employment",
             "Income maintenance benefits 1/": "Income Maintenance Benefits",
             "Nonfarm proprietors employment": "Non-Farm Proprietors Employment",
             "Per capita income maintenance benefits 4/": "Income Maintenance Benefits Per Capita",
             "Per capita retirement and other 4/": "Retirement Per Capita",
             "Per capita unemployment insurance compensation 4/": "Unemployment Insurance Compensation Per Capita",
             "Proprietors income": "Proprietors Income",
             "Retirement and other": "Retirement",
             "Supplements to wages and salaries": "Wages and Salaries Supplements",
             "Unemployment insurance compensation": "Unemployment Insurance Compensation",
             "Wages and salaries": "Wages and Salaries",
             "Average nonfarm proprietors income": "Average Non-Farm Proprietors Income",
             "Average wages and salaries": "Average Wages and Salaries",
             "Dividends, interest, and rent 2/": "Dividends, Interest, and Rent",
             "Earnings by place of work": "Earnings by Place of Work",
             "Net earnings by place of residence": "Net Earnings by Place of Residence",
             "Per capita dividends, interest, and rent 4/": "Dividends, Interest, and Rent Per Capita",
             "Per capita net earnings 4/": "Net Earnings Per Capita",
             "Per capita personal current transfer receipts 4/": "Personal Current Transfer Receipts Per Capita",
             "Per capita personal income 4/": "Personal Income Per Capita",
             "Personal current transfer receipts": "Personal Current Transfer Receipts",
             "Population (persons) 3/": "Population",
             "Proprietors employment": "Proprietors Employment",
             "Wage and salary employment": "Employment",
             "Average earnings per job (dollars)": "Average Earnings ($)",
             "Chain-type quantity indexes for real GDP": "Chain-Type Quantity Indexes",
             "Current-dollar GDP (thousands of current dollars)": "Real GDP (Current $K)",
             "Per capita personal income (dollars) 2/": "Personal Income Per Capita ($)",
             "Personal income (thousands of dollars)": "Personal Income ($K)",
             "Population (persons) 1/": "Population (Persons)",
             "Real GDP (thousands of chained 2012 dollars)": "Real GDP (2012 $K)",
             "Total employment (number of jobs)": "Number of Jobs",
             "Annual Change (%)": "Annual Change (%)",
             "HPI": "HPI",
             "HPI with 1990 base": "HPI (1990 Base)",
             "HPI with 2000 base": "HPI (2000 Base)"},
    inplace=True)

# get dropdown list for indicators
dropdown_list = list(df.columns)[6:]
dropdown_list.sort()

# get dropdown list for years
year = list(df.Year.unique())
year.sort()
df_20 = df[df.Year >= 2000]
# df_20.to_csv('merged_housing_econ_data_10.csv')

# get linear regression model
model = Custom_Class_Object()
print(df)
# model.train_model_save_outputs(df)  # only call once to write necessary objects
df['Housing Price Index'] = 0

# ------------------------------------------------------------------------------
# app layout

# define tabs
app.layout = html.Div([
    dcc.Tabs(
        id="tabs-with-classes",
        value='tab-1',
        parent_className='custom-tabs',
        className='custom-tabs-container',
        style={'font-family': 'Open Sans'},
        children=[
            dcc.Tab(
                label='Historical Economic Data',
                value='tab-1',
                className='custom-tab',
                selected_className='custom-tab--selected',
                style={'font-family': 'Open Sans'}
            ),
            dcc.Tab(
                label='Predicted Home Price Index',
                value='tab-2',
                className='custom-tab',
                selected_className='custom-tab--selected',
                style={'font-family': 'Open Sans'}
            ),
        ]),
    html.Div(id='tabs-content-classes')
])


# call more layout on tabs
@app.callback(Output('tabs-content-classes', 'children'),
              Input('tabs-with-classes', 'value'))
def render_content(tab):
    if tab == 'tab-1':
        return html.Div(className='row', children=[
            # TAB 1 - left side map
            html.Div([
                # title
                html.H1('Historical Data',
                        style={'display': 'inline-block', 'text-align': 'center', 'font-family': 'Open Sans',
                               'width': '100%'}),
                # map
                dcc.Graph(id='county_map',
                          style={'display': 'inline-block', 'text-align': 'left', 'font-family': 'Open Sans',
                                 'width': '100%'}),
                # year label and slider
                html.H5('Year',
                        style={'display': 'inline-block', 'text-align': 'left', 'font-family': 'Open Sans',
                               'width': '100%'}),
                dcc.Slider(id="year_slider_tab1", min=min(year), max=max(year), step=1, value=2020,
                           marks=None, tooltip={"placement": "top", "always_visible": True})
            ], style={'display': 'inline-block', 'vertical-align': 'top', 'margin-left': '2vw', 'margin-top': '1vw',
                      'margin-bottom': '3vw', 'font-family': 'Open Sans', 'width': '65%'}),
            # TAB 1 - right side trend bar
            html.Div([
                # title (blank space)
                html.H1('',
                        style={'display': 'inline-block', 'text-align': 'center', 'font-family': 'Open Sans',
                               'width': '100%'}),
                # selection label
                html.H4('Select economic indicator:',
                        style={'display': 'inline-block', 'text-align': 'center', 'font-family': 'Open Sans',
                               'width': '100%'}),
                # economic indicator dropdown
                dcc.Dropdown(id="econ_indicator_dropdown",
                             options=[{'label':x,'value':x} for x in dropdown_list],
                             multi=False, value='HPI', style={'margin': 'auto', 'width': "100%",
                                                              'text-align': 'center', 'font-family': 'Open Sans'}
                             ),
                # trend graph
                dcc.Graph(id="county_trend_bar", style={'display': 'inline-block', 'width': '100%',
                                                        'font-family': 'Open Sans'})
            ], style={'display': 'inline-block', 'vertical-align': 'top', 'margin-left': '2vw', 'margin-top': '1vw',
                      'margin-bottom': '3vw', 'font-family': 'Open Sans', 'width': '30%'})
        ])
    elif tab == 'tab-2':
        return html.Div(className='row', children=[
            # TAB 2 - left side map
            html.Div(className='row', children=[
                html.Div([
                    # title
                    html.H1('Home Price Index',
                            style={'display': 'inline-block', 'text-align': 'center', 'font-family': 'Open Sans',
                                   'width': '100%'}),
                    # map
                    dcc.Graph(id='county_map_prediction',
                              style={'display': 'inline-block', 'text-align': 'left', 'font-family': 'Open Sans',
                                     'width': '100%'}),
                    # year label and slider
                    html.H5('Year',
                            style={'display': 'inline-block', 'text-align': 'left', 'font-family': 'Open Sans',
                                   'width': '100%'}),
                    dcc.Slider(id="year_slider", min=min(year), max=max(year), step=1, value=2020,
                               marks=None, tooltip={"placement": "top", "always_visible": True})
                ], style={'display': 'inline-block', 'vertical-align': 'top', 'margin-left': '2vw', 'margin-top': '1vw',
                          'margin-bottom': '3vw', 'font-family': 'Open Sans', 'width': '65%'}),
                # TAB 2 - right side user inputs
                html.Div([
                    # title (blank space)
                    html.H1('',
                            style={'display': 'inline-block', 'text-align': 'center', 'font-family': 'Open Sans',
                                   'width': '100%'}),
                    # selection label
                    html.H4('Select prediction inputs:',
                            style={'display': 'inline-block', 'text-align': 'center', 'font-family': 'Open Sans',
                                   'width': '100%'}),
                    # view label and radio button
                    html.H5('View',
                            style={'display': 'inline-block', 'text-align': 'left', 'font-family': 'Open Sans',
                                   'width': '100%'}),
                    dcc.RadioItems(id="view_button", options=['Prediction', 'Actual'], value='Prediction',
                                   inputStyle={'margin-left': '15px'},
                                   style={'display': 'inline-block', 'text-align': 'left', 'font-family': 'Open Sans',
                                          'width': '100%'}),
                    # recession indicator label and radio button
                    html.H5('Recession Indicator',
                            style={'display': 'inline-block', 'text-align': 'left', 'font-family': 'Open Sans',
                                   'width': '100%'}),
                    dcc.RadioItems(id="recession_button", options=['None', 'Great Recession', 'COVID-19'], value='None',
                                   inputStyle={'margin-left': '15px', 'font-size': '10px'},
                                   style={'display': 'inline-block', 'font-family': 'Open Sans', 'text-align': 'left',
                                          'width': '100%'}),
                    # population label and slider
                    html.H5('Population',
                            style={'display': 'inline-block', 'text-align': 'left', 'font-family': 'Open Sans',
                                   'width': '100%'}),
                    dcc.Slider(id="pop_slider", min=0, max=4, step=None, value=2,
                               marks={0: 'very low', 1: 'low', 2: 'normal', 3: 'high', 4: 'very high'}),
                    # salary label and slider
                    html.H5('Average Salary',
                            style={'display': 'inline-block', 'text-align': 'left', 'font-family': 'Open Sans',
                                   'width': '100%'}),
                    dcc.Slider(id="wage_slider", min=0, max=4, step=None, value=2,
                               marks={0: 'very low', 1: 'low', 2: 'normal', 3: 'high', 4: 'very high'}),
                    # per capita personal income label and slider
                    html.H5('Per Capita Personal Income',
                            style={'display': 'inline-block', 'text-align': 'left', 'font-family': 'Open Sans',
                                   'width': '100%'}),
                    dcc.Slider(id="pers_income_slider", min=0, max=4, step=None, value=2,
                               marks={0: 'very low', 1: 'low', 2: 'normal', 3: 'high', 4: 'very high'}),
                    # per capita retirement and other label and slider
                    html.H5('Per Capita Retirement',
                            style={'display': 'inline-block', 'text-align': 'left', 'font-family': 'Open Sans',
                                   'width': '100%'}),
                    dcc.Slider(id="retire_slider", min=0, max=4, step=None, value=2,
                               marks={0: 'very low', 1: 'low', 2: 'normal', 3: 'high', 4: 'very high'}),
                    # non-farm proprietors income label and slider
                    html.H5('Non-Farm Proprietors Income',
                            style={'display': 'inline-block', 'text-align': 'left', 'font-family': 'Open Sans',
                                   'width': '100%'}),
                    dcc.Slider(id="non_farm_slider", min=0, max=4, step=None, value=2,
                               marks={0: 'very low', 1: 'low', 2: 'normal', 3: 'high', 4: 'very high'}),
                    # farm proprietors income label and slider
                    html.H5('Farm Proprietors Income',
                            style={'display': 'inline-block', 'text-align': 'left', 'font-family': 'Open Sans',
                                   'width': '100%'}),
                    dcc.Slider(id="farm_inc_slider", min=0, max=4, step=None, value=2,
                               marks={0: 'very low', 1: 'low', 2: 'normal', 3: 'high', 4: 'very high'}),
                    # per capita unemployment insurance compensation label and slider
                    html.H5('Per Capita Unemployment Insurance Compensation',
                            style={'display': 'inline-block', 'text-align': 'left', 'font-family': 'Open Sans',
                                   'width': '100%'}),
                    dcc.Slider(id="un_emp_slider", min=0, max=4, step=None, value=2,
                               marks={0: 'very low', 1: 'low', 2: 'normal', 3: 'high', 4: 'very high'}),
                    # Farm proprietors employment label and slider
                    html.H5('Farm Proprietors Employment',
                            style={'display': 'inline-block', 'text-align': 'left', 'font-family': 'Open Sans',
                                   'width': '100%'}),
                    dcc.Slider(id="farm_emp_slider", min=0, max=4, step=None, value=2,
                               marks={0: 'very low', 1: 'low', 2: 'normal', 3: 'high', 4: 'very high'}),
                    # per capita dividends, interest, and rent label and slider
                    html.H5('Per Capita Dividends, Interest, and Rent',
                            style={'display': 'inline-block', 'text-align': 'left', 'font-family': 'Open Sans',
                                   'width': '100%'}),
                    dcc.Slider(id="div_slider", min=0, max=4, step=None, value=2,
                               marks={0: 'very low', 1: 'low', 2: 'normal', 3: 'high', 4: 'very high'})
                ], style={'display': 'inline-block', 'vertical-align': 'top', 'margin-left': '2vw', 'margin-top': '1vw',
                          'margin-bottom': '3vw', 'font-family': 'Open Sans', 'width': '30%'})
            ])
        ])


# ------------------------------------------------------------------------------
# connect the Plotly graphs with Dash components

# --- historical economic indicator visualization tab
# choropleth map with hovering
@app.callback(
    Output(component_id='county_map', component_property='figure'),
    [Input(component_id='year_slider_tab1', component_property='value'),
     Input(component_id='econ_indicator_dropdown', component_property='value')]
)
def update_graph(year_slider_choice, econ_indicator_choice):
    # get selected year data
    plot_data = df[df.Year == year_slider_choice].copy()

    # update historical map
    fig = px.choropleth(plot_data, geojson=counties,
                        locations='GeoFIPS',
                        hover_name='County',
                        hover_data=['County', 'State', econ_indicator_choice],
                        color=econ_indicator_choice,
                        color_continuous_scale="dense",
                        range_color=(min(plot_data[econ_indicator_choice]), max(plot_data[econ_indicator_choice])),
                        scope="usa")
    fig.update_layout(margin={"r": 0, "t": 0, "l": 0, "b": 0},
                      coloraxis_colorbar=dict(
                          title=None)
                      )
    return fig


# trend line chart and diff bar chart
@app.callback(
    Output(component_id='county_trend_bar', component_property='figure'),
    [Input(component_id='econ_indicator_dropdown', component_property='value'),
     Input(component_id='county_map', component_property='hoverData')]
)
def update_trend_bar(econ_indicator_choice, hover_data):
    if hover_data is not None:
        # get data
        county = hover_data['points'][0]['customdata'][0]
        state = hover_data['points'][0]['customdata'][1]
        df_trend = df_20.loc[(df_20['County'] == county) & (df_20['State'] == state)]
        title = "Historical " + econ_indicator_choice + " Trend<br>" + county + " County, " + state
    else:
        # create data
        df_trend = pd.DataFrame(columns=df_20.columns)
        df_trend['Year'] = np.arange(2000, 2021, 1)
        df_trend[econ_indicator_choice] = 0
        title = "Historical " + econ_indicator_choice + " Trend<br>"

    # create trend line and bar plot
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=df_trend['Year'], y=df_trend[econ_indicator_choice], mode='markers+lines',
                             name=econ_indicator_choice, showlegend=False,
                             marker={'color': df_trend[econ_indicator_choice],
                                     'colorscale': 'dense',
                                     'size': 8}))
    fig.add_trace(go.Bar(x=df_trend['Year'], y=df_trend[econ_indicator_choice].diff(),
                         name='Difference from Previous Year', showlegend=True,
                         marker={'color': df_trend[econ_indicator_choice].diff(),
                                 'colorscale': 'mint'}))

    # update plot
    fig.update_layout(title_text=title,
                      title_x=0.5,
                      plot_bgcolor='white',
                      autosize=False,
                      margin=dict(l=0, r=0, t=80, b=0),
                      showlegend=True,
                      legend=dict(
                          orientation="h",
                          yanchor="bottom",
                          y=-0.25, x=0.27
                      ))

    return fig


# --- HPI model prediction tab
# choropleth map for model prediction
@app.callback(
    Output(component_id='county_map_prediction', component_property='figure'),
    [Input(component_id='year_slider', component_property='value'),
     Input(component_id='pop_slider', component_property='value'),
     Input(component_id='wage_slider', component_property='value'),
     Input(component_id='pers_income_slider', component_property='value'),
     Input(component_id='retire_slider', component_property='value'),
     Input(component_id='non_farm_slider', component_property='value'),
     Input(component_id='farm_inc_slider', component_property='value'),
     Input(component_id='un_emp_slider', component_property='value'),
     Input(component_id='farm_emp_slider', component_property='value'),
     Input(component_id='div_slider', component_property='value'),
     Input(component_id='recession_button', component_property='value'),
     Input(component_id='view_button', component_property='value')]
)
def update_graph(year_slider_choice, pop_change, wage_change, pers_income_change, retire_change, non_farm_change,
                 farm_inc_change, un_emp_change, farm_emp_change, div_change, recession_choice, view_choice):
    # get selected year data
    plot_data = df[df.Year == year_slider_choice].copy()
    plot_data = plot_data.reset_index()

    # shock values based on input (very low = 50% lower, very high = 50% higher)
    shock_val = 0.75
    plot_data.loc[:, 'Population'] += np.abs(plot_data.loc[:, 'Population']) * interp(
        pop_change, [0, 4], [-shock_val, shock_val])
    plot_data.loc[:, 'Average Wages and Salaries'] += np.abs(plot_data.loc[:, 'Average Wages and Salaries']) * interp(
        wage_change, [0, 4], [-shock_val, shock_val])
    plot_data.loc[:, 'Personal Income Per Capita'] += np.abs(
        plot_data.loc[:, 'Personal Income Per Capita']) * interp(pers_income_change, [0, 4], [-shock_val, shock_val])
    plot_data.loc[:, 'Retirement Per Capita'] += np.abs(
        plot_data.loc[:, 'Retirement Per Capita']) * interp(retire_change, [0, 4], [-shock_val, shock_val])
    plot_data.loc[:, 'Non-Farm Proprietors Income'] += np.abs(plot_data.loc[:, 'Non-Farm Proprietors Income']) * interp(
        non_farm_change, [0, 4], [-shock_val, shock_val])
    plot_data.loc[:, 'Farm Proprietors Income'] += np.abs(plot_data.loc[:, 'Farm Proprietors Income']) * interp(
        farm_inc_change, [0, 4], [-shock_val, shock_val])
    plot_data.loc[:, 'Unemployment Insurance Compensation Per Capita'] += np.abs(
        plot_data.loc[:, 'Unemployment Insurance Compensation Per Capita']) * interp(un_emp_change, [0, 4],
                                                                                        [-shock_val, shock_val])
    plot_data.loc[:, 'Farm Proprietors Employment'] += np.abs(
        plot_data.loc[:, 'Farm Proprietors Employment']) * interp(farm_emp_change, [0, 4], [-shock_val, shock_val])
    plot_data.loc[:, 'Dividends, Interest, and Rent Per Capita'] += np.abs(
        plot_data.loc[:, 'Dividends, Interest, and Rent Per Capita']) * interp(div_change, [0, 4],
                                                                                  [-shock_val, shock_val])

    # select recession indicator
    plot_data['GR'] = 1 if recession_choice == 'Great Recession' else 0
    plot_data['CR'] = 1 if recession_choice == 'COVID-19' else 0

    # get view
    if view_choice == "Prediction":
        # call model
        predictions = model.load_saved_model_and_predict_all_counties(plot_data)
        plot_data.loc[:, 'Housing Price Index'] = predictions
    else:
        plot_data.loc[:, 'Housing Price Index'] = plot_data['HPI'].copy()

    # update map
    fig = px.choropleth(plot_data,
                        geojson=counties,
                        locations='GeoFIPS',
                        hover_name='County',
                        hover_data=['State', 'County', 'Housing Price Index'],
                        color='Housing Price Index',
                        color_continuous_scale='OrRd',
                        range_color=(min(plot_data['Housing Price Index']), max(plot_data['Housing Price Index'])),
                        scope='usa')
    fig.update_layout(margin={"r": 0, "t": 0, "l": 0, "b": 0},
                      coloraxis_colorbar=dict(
                          title=None,
                          tickvals=[min(plot_data['Housing Price Index']),
                                    (max(plot_data['Housing Price Index']) + min(plot_data['Housing Price Index'])) / 2,
                                    max(plot_data['Housing Price Index'])],
                          ticktext=["Low", "Average", "High"]
                      ))
    return fig


# ------------------------------------------------------------------------------
if __name__ == '__main__':
    app.run_server(debug=True)