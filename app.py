from pathlib import Path

import pandas as pd
import streamlit as st

from componentes.graficos import (
    chart_rosca_estoque,
    grafico_pedidos_bloqueados,
    pedidos_estoque,
)
from database import carregar_dados

# Configuração da página
st.set_page_config(
    page_title="Pedidos SISASTEC",
    page_icon="📦",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    p, .stMarkdown, h1, h2, h3, h4, h5, h6, [data-testid="stMetric"] {
        text-align: center;
    }
    [data-testid="stMetricLabel"],
    [data-testid="stMetricValue"],
    [data-testid="stMetricDelta"] {
        display: flex;
        justify-content: center;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    '<p style="font-size: 30px; font-weight: bold; ">Pedidos SISASTEC - Posto interno</p>',
    unsafe_allow_html=True,
)

# O cache dura 1h; o botão limpa o cache para buscar dados novos do banco.
if st.button("🔄 Atualizar Dados"):
    carregar_dados.clear()

with st.spinner("Carregando dados..."):
    df = carregar_dados()

if df.empty:
    st.warning("Nenhum dado encontrado. Verifique a conexão com o banco de dados.")
    st.stop()

logo_path = Path(__file__).resolve().parent / "imagem" / "logo-taiff.png"
st.logo(str(logo_path), size="large")

# Normaliza o estoque uma única vez (valores nulos viram 0)
df["estoque atual"] = pd.to_numeric(df["estoque atual"], errors="coerce").fillna(0)
sem_estoque = df["estoque atual"] <= 0

cards = [
    ("Pedidos pendentes", df["numero pedido"].nunique()),
    ("Itens pendentes", len(df)),
    ("Quantidade Solicitada", f"{df['qtd solicitada'].sum():,.0f}".replace(",", ".")),
    ("Produtos distintos", df["produto"].nunique()),
    ("Itens sem estoque", int(sem_estoque.sum())),
    ("% Itens sem estoque", f"{sem_estoque.mean() * 100:.1f}%"),
]

grid = st.grid(6)
for label, value in cards:
    grid.metric(label, value, border=True)

tab1, tab2 = st.tabs(["📋 Tabela de Dados","📊 Dashboard"])

with tab1:
    st.dataframe(df, width="stretch", hide_index=True)

with tab2:
    col1, col2 = st.columns(2)
    col1.plotly_chart(chart_rosca_estoque(df), width="stretch")
    col2.plotly_chart(pedidos_estoque(df), width="stretch")
    st.plotly_chart(grafico_pedidos_bloqueados(df), width="stretch")


