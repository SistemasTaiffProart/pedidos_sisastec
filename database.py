import os

import pandas as pd
import streamlit as st
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.engine import URL
from sqlalchemy.exc import SQLAlchemyError

load_dotenv()


@st.cache_data(ttl=3600)
def carregar_dados() -> pd.DataFrame:
    try:
        settings = {
            "DB_SERVER": st.secrets.get("DB_SERVER", os.getenv("DB_SERVER")),
            "DB_PORT": st.secrets.get("DB_PORT", os.getenv("DB_PORT")),
            "DB_DATABASE": st.secrets.get("DB_DATABASE", os.getenv("DB_DATABASE")),
            "DB_USERNAME": st.secrets.get("DB_USERNAME", os.getenv("DB_USERNAME")),
            "DB_PASSWORD": st.secrets.get("DB_PASSWORD", os.getenv("DB_PASSWORD", "")),
        }
        missing_settings = [
            key for key, value in settings.items()
            if key != "DB_PASSWORD" and not value
        ]
        if missing_settings:
            raise ValueError(
                "Configurações ausentes: " + ", ".join(missing_settings)
            )

        driver = st.secrets.get(
            "DB_DRIVER",
            os.getenv("DB_DRIVER", "ODBC Driver 17 for SQL Server"),
        )
        connection_url = URL.create(
            "mssql+pyodbc",
            username=settings["DB_USERNAME"],
            password=settings["DB_PASSWORD"],
            host=settings["DB_SERVER"],
            port=int(settings["DB_PORT"]),
            database=settings["DB_DATABASE"],
            query={
                "driver": driver,
                "TrustServerCertificate": "yes",
            },
        )
        engine = create_engine(connection_url, fast_executemany=True)

        query = """SELECT
                        C5_NUMOSS as [ordem de servico]
                        ,C5_NUMPED as [numero pedido]
                        ,C6_PRODUTO as [produto]
                        ,B2_QATU as [estoque atual]
                        ,B2_RESERVA as [estoque reservado]
                        ,B2_QACLASS as [estoque a endereçar]
                        ,B2_NAOCLAS as [estoque sem TES]
                        ,isnull(sld_ender52,0) as [saldo no 52]
                        ,C6_QTDVEN as [qtd solicitada]
                    FROM [INTEGRACAOOSS].[dbo].[PEDIDO] PED
                    INNER JOIN DADOSPRO.dbo.SA1030 SA1
                        ON A1_FILIAL='01'
                        AND SA1.D_E_L_E_T_=''
                        AND A1_COD=[C5_CLIENTE]
                        AND A1_LOJA=[C5_LOJACLI]
                    INNER JOIN [INTEGRACAOOSS].[dbo].ITEM_PEDIDO ITEPED
                        ON PED.C5_NUMPED=[C6_NUMPED]
                        AND ISNULL(ITEPED.[D_E_L_E_T_],'')=''
                        AND C5_EMISSAO>='20240401'
                    LEFT OUTER JOIN [DADOSPRO].dbo.SB1030 SB1 WITH (NOLOCK)
                        ON B1_FILIAL='01'
                        AND B1_COD=ITEPED.[C6_PRODUTO]
                        AND SB1.D_E_L_E_T_=''
                    LEFT OUTER JOIN [DADOSPRO].dbo.SB2030 sb2 WITH (NOLOCK)
                        ON B2_FILIAL='01'
                        AND B2_COD=C6_PRODUTO
                        AND B2_LOCAL='52'
                        AND sb2.D_E_L_E_T_=''
                    LEFT OUTER JOIN
                    (
                        SELECT SUM(BF_QUANT) sld_ender52, BF_PRODUTO
                        FROM [DADOSPRO].[dbo].[SBF030] sbf
                        WHERE BF_FILIAL='01'
                            AND BF_LOCAL='52'
                            AND BF_LOCALIZ='OF.INT         '
                            AND sbf.D_E_L_E_T_=''
                        GROUP BY BF_PRODUTO
                    ) aux
                        ON aux.BF_PRODUTO=C6_PRODUTO
                    WHERE ISNULL([C5_DTIMP],'')=''
                        AND ISNULL([C5_IMPPED],'')=''
                        AND C5_EMISSAO>='20261130'
                        AND [C5_CLIENTE]='001497'
                    ORDER BY C5_NUMPED"""

        with engine.connect() as connection:
            return pd.read_sql_query(query, connection)
    except (SQLAlchemyError, KeyError, TypeError, ValueError) as error:
        st.error(f"Erro ao conectar ao banco de dados: {error}")
        return pd.DataFrame()
