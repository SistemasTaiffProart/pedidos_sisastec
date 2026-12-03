import pandas as pd
import plotly.graph_objects as go

AZUL = "#347DBB"
VERMELHO = "#C00000"
CINZA = "rgba(255,255,255,0.12)"


def _sem_estoque(df: pd.DataFrame) -> pd.Series:
    """True para itens sem estoque (estoque nulo, zero ou negativo)."""
    return pd.to_numeric(df["estoque atual"], errors="coerce").fillna(0) <= 0


def _altura(qtd_linhas: int) -> int:
    """Altura proporcional ao número de barras, para não ficarem gigantes."""
    return max(320, 140 + 55 * qtd_linhas)


def _layout_padrao(fig: go.Figure, titulo: str, altura: int = 400) -> go.Figure:
    """Título centralizado e legenda horizontal logo abaixo dele, igual em todos os gráficos."""
    fig.update_layout(
        title={"text": titulo, "x": 0.5, "xanchor": "center", "xref": "paper", "font": {"size": 18}},
        legend={
            "orientation": "h",
            "x": 0.5,
            "xanchor": "center",
            "y": 1.02,
            "yanchor": "bottom",
            "traceorder": "normal",
        },
        height=altura,
        margin={"t": 90, "b": 50, "l": 20, "r": 20},
        hoverlabel={"font_size": 13},
    )
    return fig


def chart_rosca_estoque(df: pd.DataFrame) -> go.Figure:
    sem_estoque = int(_sem_estoque(df).sum())
    com_estoque = len(df) - sem_estoque

    fig = go.Figure(
        go.Pie(
            labels=["Com estoque", "Sem estoque"],
            values=[com_estoque, sem_estoque],
            hole=0.5,
            textinfo="value+percent",
            textposition="inside",
            textfont={"color": "white", "size": 16},
            marker={"colors": [AZUL, VERMELHO]},
            sort=False,
            hovertemplate="%{label}: %{value} itens (%{percent})<extra></extra>",
        )
    )
    fig.add_annotation(text=f"<b>{len(df)}</b><br>itens", showarrow=False, font={"size": 18})
    return _layout_padrao(fig, "Itens pendentes: com x sem estoque", 420)


def pedidos_estoque(df: pd.DataFrame) -> go.Figure:
    sem = _sem_estoque(df)
    pedidos = (
        df.assign(com_estoque=(~sem).astype(int), sem_estoque=sem.astype(int))
        .groupby("numero pedido", as_index=False, sort=False)[["com_estoque", "sem_estoque"]]
        .sum()
    )
    numeros = pedidos["numero pedido"].astype(str)
    total = pedidos["com_estoque"] + pedidos["sem_estoque"]

    fig = go.Figure()
    for coluna, nome, cor in [
        ("com_estoque", "Com estoque", AZUL),
        ("sem_estoque", "Sem estoque", VERMELHO),
    ]:
        fig.add_bar(
            name=nome,
            x=pedidos[coluna],
            y=numeros,
            orientation="h",
            marker_color=cor,
            # esconde o rótulo quando o valor é 0, para não poluir a barra
            text=pedidos[coluna].where(pedidos[coluna] > 0, "").astype(str),
            textposition="inside",
            insidetextanchor="middle",
            textfont={"color": "white", "size": 14},
            customdata=total,
            hovertemplate=f"Pedido %{{y}}<br>{nome}: %{{x}} de %{{customdata}} itens<extra></extra>",
        )

    _layout_padrao(fig, "Itens por pedido: com x sem estoque", _altura(len(pedidos)))
    fig.update_layout(
        barmode="stack",
        bargap=0.45,
        xaxis={"title": "Quantidade de itens", "rangemode": "tozero", "dtick": 1, "gridcolor": CINZA},
        yaxis={"title": None, "type": "category", "autorange": "reversed"},
    )
    return fig


def grafico_pedidos_bloqueados(df: pd.DataFrame) -> go.Figure:
    ruptura = (
        df[_sem_estoque(df)]
        .assign(produto=lambda d: d["produto"].astype(str).str.strip())
        .groupby("produto", as_index=False)
        .agg(pedidos_bloqueados=("numero pedido", "nunique"))
        .sort_values("pedidos_bloqueados", ascending=False)
    )

    fig = go.Figure(
        go.Bar(
            name="Pedidos bloqueados",
            x=ruptura["pedidos_bloqueados"],
            y=ruptura["produto"],
            orientation="h",
            marker_color=VERMELHO,
            text=ruptura["pedidos_bloqueados"].map(lambda n: f"{n} pedido" + ("s" if n > 1 else "")),
            textposition="inside",
            insidetextanchor="end",
            textfont={"color": "white", "size": 14},
            hovertemplate="Produto %{y}<br>Bloqueia %{x} pedido(s)<extra></extra>",
            showlegend=True,
        )
    )

    _layout_padrao(fig, "Produtos sem estoque: pedidos bloqueados", _altura(len(ruptura)))
    fig.update_layout(
        bargap=0.45,
        xaxis={"title": "Pedidos bloqueados", "rangemode": "tozero", "dtick": 1, "gridcolor": CINZA},
        yaxis={"title": "Produto", "type": "category", "autorange": "reversed"},
    )
    if ruptura.empty:
        fig.add_annotation(text="Nenhum produto sem estoque 🎉", showarrow=False, font={"size": 16})
        fig.update_layout(showlegend=False, xaxis_visible=False, yaxis_visible=False)
    return fig
