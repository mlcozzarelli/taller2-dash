import json
import numpy as np
import pandas as pd
from dash import Dash, dcc, html, Input, Output
import plotly.express as px

# ====== Datos ======
df = pd.read_csv("data/indicadores_departamento.csv", dtype={"nom_key": str})
with open("data/deptos_simplificado.geojson", "r", encoding="utf-8") as f:
    gjson = json.load(f)

# Asegurar numérico
KPI_COL = "valor"
df[KPI_COL] = pd.to_numeric(df[KPI_COL], errors="coerce").fillna(0)

# Indicadores para tarjetas
total  = int(df[KPI_COL].sum())
maxrow = df.loc[df[KPI_COL].idxmax()]
prom   = int(df[KPI_COL].mean())

# ====== App ======
app = Dash(__name__)
server = app.server  # requerido por Gunicorn/Render

app.layout = html.Div(
    style={"maxWidth": "1100px", "margin": "0 auto", "fontFamily": "Arial, sans-serif"},
    children=[
        html.H2("Taller #2 — Dashboard Georreferenciación"),

        # Controles
        html.Div(
            style={"display": "flex", "gap": "12px", "alignItems": "center", "margin":"8px 0 16px"},
            children=[
                html.Label("KPI:", style={"fontWeight": "bold"}),
                dcc.Dropdown(
                    id="kpi",
                    options=[{"label": "Población (valor)", "value": KPI_COL}],
                    value=KPI_COL, clearable=False, style={"width": "320px"}
                ),
                dcc.Dropdown(
                    id="escala",
                    options=[{"label": "Lineal", "value": "linear"},
                             {"label": "Log",    "value": "log"}],
                    value="linear", clearable=False, style={"width": "160px"}
                ),
            ]
        ),

        # Texto descriptivo y conclusiones
        html.Div(
            style={"display":"grid","gridTemplateColumns":"1fr","gap":"10px","margin":"8px 0 12px"},
            children=[
                html.Div(
                    style={"padding":"12px","border":"1px solid #eee","borderRadius":"10px",
                           "boxShadow":"0 1px 4px rgba(0,0,0,.06)","background":"#fafafa"},
                    children=[
                        html.H4("Descripción del taller"),
                        dcc.Markdown("""
En este taller se **georreferenció** la **población por departamento** de Colombia usando una base del **DANE (CNPV 2018)** y un **shapefile municipal** obtenido en internet.  
El shapefile se **disolvió a nivel departamental** y el cruce **se hizo por nombre** (no por código), porque la tabla del DANE usada **no contenía códigos**.  
Para estandarizar los nombres se aplicó una **normalización** (mayúsculas, sin tildes y ajustes como *Bogotá D.C.*).  
Se exportaron archivos ligeros para **Dash**:  
- `data/indicadores_departamento.csv` (con `dpto_nom`, `nom_key`, `valor`)  
- `data/deptos_simplificado.geojson` (con `properties.NOM_KEY`)
                        """, link_target="_blank")
                    ]
                ),
                html.Div(
                    style={"padding":"12px","border":"1px solid #eee","borderRadius":"10px",
                           "boxShadow":"0 1px 4px rgba(0,0,0,.06)","background":"#fafafa"},
                    children=[
                        html.H4("Conclusiones"),
                        dcc.Markdown("""
- **Alta concentración** en **Bogotá D.C.**, **Antioquia** y **Valle del Cauca**, líderes en mapa y ranking.
- **Contrastes regionales**: Amazonía y Orinoquía con menores valores frente al centro–occidente.
- El **join por nombre** funcionó correctamente tras la normalización; es útil cuando la fuente no trae códigos (aunque siempre es preferible tenerlos).
- El shapefile municipal fue **disuelto** y **simplificado** para un despliegue web eficiente.
- El tablero es **reproducible** y listo para **Render**.  
  *Fuente: DANE – CNPV 2018. Análisis descriptivo (sin proyecciones posteriores).*
                        """)
                    ]
                ),
            ]
        ),

        # Tarjetas KPI
        html.Div(
            style={"display":"grid","gridTemplateColumns":"repeat(3, 1fr)","gap":"12px","margin":"12px 0"},
            children=[
                html.Div(style={"padding":"12px","border":"1px solid #eee","borderRadius":"10px",
                                "boxShadow":"0 1px 4px rgba(0,0,0,.06)"},
                         children=[html.Div("Total", style={"fontSize":"12px","color":"#666"}),
                                   html.Div(f"{total:,}", style={"fontSize":"22px","fontWeight":"bold"})]),
                html.Div(style={"padding":"12px","border":"1px solid #eee","borderRadius":"10px",
                                "boxShadow":"0 1px 4px rgba(0,0,0,.06)"},
                         children=[html.Div("Máximo (dpto)", style={"fontSize":"12px","color":"#666"}),
                                   html.Div(f"{int(maxrow[KPI_COL]):,} — {maxrow['dpto_nom']}",
                                            style={"fontSize":"22px","fontWeight":"bold"})]),
                html.Div(style={"padding":"12px","border":"1px solid #eee","borderRadius":"10px",
                                "boxShadow":"0 1px 4px rgba(0,0,0,.06)"},
                         children=[html.Div("Promedio", style={"fontSize":"12px","color":"#666"}),
                                   html.Div(f"{prom:,}", style={"fontSize":"22px","fontWeight":"bold"})]),
            ]
        ),

        dcc.Graph(id="mapa"),
        dcc.Graph(id="ranking"),

        html.Div(style={"textAlign":"right"}, children=[
            html.Button("Descargar Top 10 CSV", id="btn-dl", n_clicks=0,
                        style={"padding":"8px 12px","borderRadius":"8px"}),
            dcc.Download(id="dl-top10")
        ]),
    ]
)

# ====== Callbacks ======
@app.callback(
    Output("mapa", "figure"),
    Output("ranking", "figure"),
    Input("kpi", "value"),
    Input("escala", "value")
)
def actualizar(kpi, escala):
    # Serie de color (lineal o log10)
    color_series = df[kpi].astype(float).copy()
    if escala == "log":
        color_series = color_series.where(color_series > 0)
        color_series = np.log10(color_series)

    # Mapa por NOMBRE
    fig_map = px.choropleth_mapbox(
        df.assign(_color=color_series),
        geojson=gjson,
        locations="nom_key",                  # clave en CSV
        featureidkey="properties.NOM_KEY",    # clave en GeoJSON
        color="_color",                       # serie transformada o lineal
        hover_name="dpto_nom",
        mapbox_style="carto-positron",
        center={"lat": 4.5, "lon": -74.2}, zoom=4.3, opacity=0.85,
        color_continuous_scale="Viridis"
    )
    # Título de barra y hover con valor original
    colorbar_title = ("log10(" + kpi + ")") if escala == "log" else kpi
    fig_map.update_coloraxes(colorbar_title=colorbar_title)
    fig_map.update_traces(
        hovertemplate="<b>%{customdata[0]}</b><br>" + kpi + ": %{customdata[1]:,}<extra></extra>",
        customdata=df[["dpto_nom", kpi]].values,
        marker_line_width=0.6,
        marker_line_color="white",
    )
    fig_map.update_layout(margin={"l":0,"r":0,"t":0,"b":0}, template="plotly_white")

    # Ranking Top 10 (valor original)
    top = df.sort_values(kpi, ascending=False).head(10)
    fig_rank = px.bar(top, x="dpto_nom", y=kpi, title="Top 10 departamentos")
    fig_rank.update_traces(hovertemplate="<b>%{x}</b><br>" + kpi + ": %{y:,}<extra></extra>")
    fig_rank.update_layout(template="plotly_white", xaxis_title="", yaxis_title=kpi, xaxis_tickangle=-30)

    return fig_map, fig_rank

@app.callback(
    Output("dl-top10", "data"),
    Input("btn-dl", "n_clicks"),
    Input("kpi", "value"),
    prevent_initial_call=True
)
def descargar_top(n, kpi):
    top = df.sort_values(kpi, ascending=False).head(10)
    return dcc.send_data_frame(top.to_csv, "top10_departamentos.csv", index=False)

# ====== Run (Dash 3) ======
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8050, debug=True)
