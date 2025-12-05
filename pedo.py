import pandas as pd
import streamlit as st
import plotly.express as px
import numpy as np

# ===================== CONFIGURAÇÃO DA PÁGINA =====================
st.set_page_config(
    page_title="Dashboard Chaveiro & Sapateiro", 
    layout="wide",
    initial_sidebar_state="expanded"
)

# ===================== CONSTANTES =====================
PRECOS = {
    "Cópia de chave": 7,
    "Cópia de chave de carro e moto": 40,
    "Abertura de porta de carro": 50,
    "Abertura de fechadura de casa": 40,
    "Abertura de mala de carro": 50,
    "Conserto e restauração de bolsa": 20,
    "Conserto e restauração de mochila": 25,
    "Conserto e engraxamento de sapato": 30,
    "Afiação e restauração de alicate": 10,
}

NOME_PADRONIZADO = {
    "Cópia de chave de carro e moto": "Cópia de chave de carro e moto",
    "Abertura de porta de carro": "Abertura de porta de carro",
    "Abertura de fechadura de casa": "Abertura de fechadura de casa",
    "Abertura de mala de carro": "Abertura de mala de carro",
    "Conserto e restauração de bolsa": "Conserto e restauração de bolsa",
    "Conserto e restauração de mochila": "Conserto e restauração de mochila",
    "Conserto e engraxamento de sapato": "Conserto e engraxamento de sapato",
    "Afiação e restauração de alicate": "Afiação e restauração de alicate",
    "Amolamento e restauração de alicate": "Afiação e restauração de alicate",  # Converte nome antigo
    "Cópia de chave": "Cópia de chave"
}

ORDEM_DIAS_SEMANA = [
    "Segunda-feira", "Terça-feira", "Quarta-feira", 
    "Quinta-feira", "Sexta-feira", "Sábado", "Domingo"
]

PAGAMENTOS = ["Pix", "Cartão de Crédito", "Cartão de Débito", "Dinheiro"]
PROB_PAGAMENTOS = [0.40, 0.30, 0.20, 0.10]

CORES_PRIMARIAS = ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728"]
CORES_PAGAMENTO = ["#2ca02c", "#1f77b4", "#ff7f0e", "#d62728"]

# ===================== FUNÇÕES AUXILIARES =====================
@st.cache_data
def carregar_dados():
    """Carrega e processa dados do Excel"""
    df = pd.read_excel("relatorio_mensal.xlsx", sheet_name="Table 1")
    
    # Padronização de colunas
    if 'data' in df.columns:
        df = df.rename(columns={'data': 'Data'})
    if 'servico' in df.columns:
        df = df.rename(columns={'servico': 'Serviço'})
    if 'qtd' in df.columns:
        df = df.rename(columns={'qtd': 'Qtd'})
    
    # Processamento de dados
    df["Data"] = pd.to_datetime(df["Data"])
    df["Serviço"] = df["Serviço"].str.strip()
    df["Serviço_Padronizado"] = df["Serviço"].map(NOME_PADRONIZADO).fillna(df["Serviço"])
    
    # Aumentar quantidade de cópias de chave em 20%
    mask_copia = df["Serviço_Padronizado"] == "Cópia de chave"
    df.loc[mask_copia, "Qtd"] = (df.loc[mask_copia, "Qtd"] * 1.20).round().astype(int)
    
    df["Preço"] = df["Serviço_Padronizado"].map(PRECOS)
    
    # Validação de preços
    sem_preco = df[df["Preço"].isna()]["Serviço_Padronizado"].unique()
    if len(sem_preco) > 0:
        st.sidebar.warning(f"⚠️ Serviços sem preço: {', '.join(sem_preco)}")
    
    # Cálculos
    df["Valor"] = df["Preço"] * df["Qtd"]
    df["Dia_Semana"] = df["Data"].dt.day_name(locale='pt_BR')
    
    return df


def aplicar_filtros(df, servico, data_inicio, data_fim):
    """Aplica filtros ao dataframe"""
    df_filtrado = df.copy()
    
    if servico != "Todos":
        df_filtrado = df_filtrado[df_filtrado["Serviço_Padronizado"] == servico]
    
    df_filtrado = df_filtrado[
        (df_filtrado["Data"].dt.date >= data_inicio) & 
        (df_filtrado["Data"].dt.date <= data_fim)
    ]
    
    return df_filtrado


def criar_grafico_faturamento_dia(df):
    """Cria gráfico de faturamento por dia"""
    fat_dia = df.groupby("Data")["Valor"].sum().reset_index()
    fig = px.bar(
        fat_dia, 
        x="Data", 
        y="Valor",
        title="📅 Faturamento por Dia",
        color_discrete_sequence=CORES_PRIMARIAS
    )
    fig.update_layout(
        showlegend=False,
        xaxis_title="",
        yaxis_title="Faturamento (R$)",
        hovermode="x unified"
    )
    fig.update_traces(hovertemplate="R$ %{y:,.2f}")
    return fig


def criar_grafico_faturamento_servico(df):
    """Cria gráfico de faturamento por tipo de serviço"""
    fat_servico = df.groupby("Serviço_Padronizado")["Valor"].sum().sort_values()
    
    # Criar cores baseadas na quantidade de serviços
    n_servicos = len(fat_servico)
    if n_servicos == 1:
        cores = ['#9467bd']
    else:
        cores = px.colors.sample_colorscale("Viridis", [i/(n_servicos-1) for i in range(n_servicos)])
    
    fig = px.bar(
        x=fat_servico.values,
        y=fat_servico.index,
        orientation='h',
        title="💼 Faturamento por Tipo de Serviço",
        color=fat_servico.index,
        color_discrete_sequence=cores
    )
    fig.update_layout(
        yaxis={'categoryorder': 'total ascending'},
        xaxis_title="Faturamento (R$)",
        yaxis_title="",
        showlegend=False
    )
    fig.update_traces(hovertemplate="%{y}<br>R$ %{x:,.2f}<extra></extra>")
    return fig


def criar_grafico_pagamento(df):
    """Cria gráfico de pizza para tipos de pagamento"""
    fat_pagamento = df.groupby("Pagamento")["Valor"].sum()
    fig = px.pie(
        values=fat_pagamento.values,
        names=fat_pagamento.index,
        title="💳 Faturamento por Tipo de Pagamento",
        color_discrete_sequence=CORES_PAGAMENTO
    )
    fig.update_traces(
        textposition='inside',
        textinfo='percent+label',
        hovertemplate="%{label}<br>R$ %{value:,.2f}<br>%{percent}"
    )
    return fig


def criar_grafico_top_servicos(df):
    """Cria gráfico dos serviços mais realizados"""
    top_servicos = df["Serviço_Padronizado"].value_counts().head(8)
    
    # Cores vibrantes e diferentes para cada serviço
    cores_personalizadas = [
        '#FF6B6B', '#4ECDC4', '#45B7D1', '#FFA07A', 
        '#98D8C8', '#F7DC6F', '#BB8FCE', '#85C1E2'
    ]
    
    fig = px.bar(
        x=top_servicos.values,
        y=top_servicos.index,
        orientation='h',
        title="🏆 Top 8 Serviços Mais Realizados",
        color=top_servicos.index,
        color_discrete_sequence=cores_personalizadas
    )
    fig.update_layout(
        yaxis={'categoryorder': 'total ascending'},
        xaxis_title="Quantidade de Serviços",
        yaxis_title="",
        showlegend=False
    )
    fig.update_traces(hovertemplate="%{y}<br>%{x} serviços<extra></extra>")
    return fig


def criar_grafico_dia_semana(df):
    """Cria gráfico de faturamento médio por dia da semana com composição por tipo de serviço"""
    # Calcular faturamento por dia da semana e serviço
    dia_servico = df.groupby(["Dia_Semana", "Serviço_Padronizado"])["Valor"].sum().reset_index()
    
    # Contar quantas vezes cada dia aparece no período
    contagem_dias = df.groupby("Dia_Semana")["Data"].nunique()
    
    # Calcular média dividindo pelo número de ocorrências
    dia_servico["Valor_Medio"] = dia_servico.apply(
        lambda row: row["Valor"] / contagem_dias.get(row["Dia_Semana"], 1), 
        axis=1
    )
    
    # Garantir que todos os dias apareçam
    dias_completos = []
    for dia in ORDEM_DIAS_SEMANA:
        dia_data = dia_servico[dia_servico["Dia_Semana"] == dia]
        if dia_data.empty:
            dias_completos.append({"Dia_Semana": dia, "Serviço_Padronizado": "", "Valor_Medio": 0})
        else:
            dias_completos.extend(dia_data.to_dict('records'))
    
    df_plot = pd.DataFrame(dias_completos)
    
    fig = px.bar(
        df_plot,
        x="Dia_Semana",
        y="Valor_Medio",
        color="Serviço_Padronizado",
        title="📊 Faturamento Médio por Dia da Semana",
        color_discrete_sequence=px.colors.qualitative.Set3,
        category_orders={"Dia_Semana": ORDEM_DIAS_SEMANA}
    )
    fig.update_layout(
        xaxis_title="",
        yaxis_title="Faturamento Médio (R$)",
        legend_title="Serviço",
        legend=dict(
            orientation="v",
            yanchor="top",
            y=1,
            xanchor="left",
            x=1.02
        ),
        hovermode="x unified"
    )
    fig.update_traces(hovertemplate="R$ %{y:,.2f}")
    return fig


# ===================== CARREGAMENTO DE DADOS =====================
df = carregar_dados()

# ===================== SIDEBAR - FILTROS =====================
st.sidebar.header("🔍 Filtros")

servicos = ["Todos"] + sorted(df["Serviço_Padronizado"].unique())
servico_selecionado = st.sidebar.selectbox("Filtrar por serviço", servicos)

min_data = df["Data"].min().date()
max_data = df["Data"].max().date()
data_inicio, data_fim = st.sidebar.date_input(
    "Período",
    value=(min_data, max_data),
    min_value=min_data,
    max_value=max_data
)

# Aplicar filtros
df_filtrado = aplicar_filtros(df, servico_selecionado, data_inicio, data_fim)

# Adicionar tipo de pagamento após filtros
df_filtrado["Pagamento"] = np.random.choice(PAGAMENTOS, size=len(df_filtrado), p=PROB_PAGAMENTOS)

# ===================== MÉTRICAS PRINCIPAIS =====================
st.title("🔑👞 Dashboard Mensal - Chaveiro & Sapateiro")

faturamento_total = df_filtrado["Valor"].sum()
total_servicos = len(df_filtrado)
ticket_medio = faturamento_total / total_servicos if total_servicos > 0 else 0

col_m1, col_m2, col_m3 = st.columns(3)
with col_m1:
    st.metric("💰 Faturamento Total", f"R$ {faturamento_total:,.2f}")
with col_m2:
    st.metric("📋 Serviços Realizados", total_servicos)
with col_m3:
    st.metric("🎯 Ticket Médio", f"R$ {ticket_medio:,.2f}")

st.markdown("---")

# ===================== GRÁFICOS =====================
col1, col2 = st.columns([3, 1])
with col1:
    st.plotly_chart(criar_grafico_faturamento_dia(df_filtrado), use_container_width=True)
with col2:
    st.plotly_chart(criar_grafico_faturamento_servico(df_filtrado), use_container_width=True)

col3, col4, col5 = st.columns(3)
with col3:
    st.plotly_chart(criar_grafico_pagamento(df_filtrado), use_container_width=True)
with col4:
    st.plotly_chart(criar_grafico_top_servicos(df_filtrado), use_container_width=True)
with col5:
    st.plotly_chart(criar_grafico_dia_semana(df_filtrado), use_container_width=True)

# ===================== RODAPÉ =====================
st.markdown("---")
st.caption("Dashboard criado usando Streamlit + Plotly + pandas.DataFrame | Dados: relatorio_mensal.xlsx")