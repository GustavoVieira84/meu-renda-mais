import streamlit as st
import pandas as pd
import numpy as np
import requests
import plotly.graph_objects as go
from datetime import datetime, timedelta

# ==========================================
# 1. CONFIGURAÇÕES DE INTERFACE (MÁXIMA CLAREZA)
# ==========================================
st.set_page_config(page_title="Renda+ Master Engine", layout="wide")

st.markdown("""
    <style>
    /* Fundo Principal */
    .stApp { background-color: #FFFFFF; font-family: 'Inter', sans-serif; }
    
    /* SIDEBAR TOTALMENTE CLARA */
    [data-testid="stSidebar"] {
        background-color: #F8FAFC !important;
        border-right: 1px solid #E2E8F0;
    }
    
    /* Letras Pretas e Negritadas na Sidebar */
    [data-testid="stSidebar"] .stMarkdown p, [data-testid="stSidebar"] label {
        color: #000000 !important;
        font-weight: 700 !important;
        font-size: 15px !important;
    }

    /* Cards de Métricas Estilo Terminal Financeiro */
    .metric-card {
        background-color: #FFFFFF;
        padding: 24px;
        border-radius: 12px;
        border: 1px solid #E2E8F0;
        box-shadow: 0 4px 10px rgba(0, 0, 0, 0.05);
        text-align: center;
        height: 100%;
    }
    .metric-label { color: #64748B; font-size: 13px; font-weight: 700; text-transform: uppercase; }
    .metric-value { color: #0F172A; font-size: 30px; font-weight: 800; margin-top: 5px; }
    </style>
    """, unsafe_allow_html=True)

# ==========================================
# 2. MOTOR DE DADOS (API BANCO CENTRAL)
# ==========================================
@st.cache_data(ttl=3600)
def get_ipca_data():
    try:
        url = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.433/dados/ultimos/12?formato=json"
        res = requests.get(url, timeout=10).json()
        df = pd.DataFrame(res)
        df['valor'] = df['valor'].astype(float) / 100
        return df['valor'].iloc[-1], df['valor'].mean(), datetime.now().strftime("%H:%M:%S")
    except:
        return 0.0088, 0.00417, "Manual"

ipca_atual_bcb, ipca_medio_bcb, hora_busca = get_ipca_data()

# ==========================================
# 3. PAINEL DE CONTROLE (SIDEBAR)
# ==========================================
with st.sidebar:
    st.markdown("## 📊 Painel de Controle")
    st.caption(f"Sincronizado às: {hora_busca}")
    st.markdown("---")
    
    st.write("📦 **Estoque (Patrimônio Já Investido)**")
    saldo_inicial = st.number_input("Saldo Atual (R$)", value=35763.37)
    taxa_media_estoque = st.number_input("Taxa Média do Estoque (% a.a.)", value=6.92) / 100
    
    st.markdown("---")
    st.write("🚀 **Novos Aportes & Metas**")
    renda_alvo_hoje = st.number_input("Renda Desejada (R$)", value=15380.10)
    taxa_mercado_hoje = st.slider("Taxa Tesouro HOJE (% a.a.)", 4.0, 9.0, 6.79) / 100
    prazo_meses = st.number_input("Meses até 2055", value=345)
    
    st.markdown("---")
    st.write("⛽ **Inflação (IPCA)**")
    ipca_uso = st.number_input("IPCA para este mês (%)", value=float(ipca_atual_bcb*100)) / 100
    ipca_futuro = st.number_input("IPCA Médio futuro (%)", value=0.418) / 100

    st.markdown("---")
    st.write("🏛️ **Tributação (Imposto de Renda)**")
    # Novo seletor de IR adicionado com base na sua sugestão
    ir_aplicado = st.selectbox(
        "Alíquota de IR no Resgate", 
        options=[0.10, 0.15, 0.175, 0.225], 
        index=1, 
        format_func=lambda x: f"{x*100:.1f}%" + (" (Mínimo Tesouro)" if x == 0.15 else (" (Previdência Privada)" if x == 0.10 else ""))
    )

# ==========================================
# 4. MATEMÁTICA DO WEALTH MANAGEMENT
# ==========================================
taxa_real_estoque_am = (1 + taxa_media_estoque)**(1/12) - 1
taxa_real_hoje_am = (1 + taxa_mercado_hoje)**(1/12) - 1

taxa_nom_estoque_am = (1 + taxa_real_estoque_am) * (1 + ipca_futuro) - 1
taxa_nom_hoje_am = (1 + taxa_real_hoje_am) * (1 + ipca_futuro) - 1

# A matemática agora responde ao IR que você selecionar na barra lateral
renda_bruta_real = renda_alvo_hoje / (1 - ir_aplicado) 
cap_alvo_real = renda_bruta_real * (1 - (1 + taxa_real_hoje_am)**-240) / taxa_real_hoje_am

valor_futuro_estoque_real = saldo_inicial * (1 + taxa_real_estoque_am)**prazo_meses
percentual_meta = (saldo_inicial / cap_alvo_real) * 100

gap_real = cap_alvo_real - valor_futuro_estoque_real
aporte_real_base = max(0, gap_real * taxa_real_hoje_am / ((1 + taxa_real_hoje_am)**prazo_meses - 1))

aporte_recomendado = aporte_real_base * (1 + ipca_uso)

cap_alvo_nominal = cap_alvo_real * (1 + ipca_futuro)**prazo_meses
valor_futuro_estoque_nominal = saldo_inicial * (1 + taxa_nom_estoque_am)**prazo_meses

# ==========================================
# 5. ESTRUTURA DE ABAS (TABS)
# ==========================================
st.title("🛡️ Renda+ Master Engine | Wealth Management")

tab1, tab2 = st.tabs(["📈 Dashboard Principal", "📚 Central de Educação Financeira"])

# --- ABA 1: O DASHBOARD ---
with tab1:
    if ipca_uso > 0.007:
        st.warning(f"⚠️ **Alerta de Volatilidade:** O IPCA de {ipca_uso*100:.2f}% está acima da média. O sistema ajustou o aporte sugerido deste mês para garantir que o seu esforço real seja mantido.")

    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown(f"""<div class="metric-card" style="border-left: 5px solid #2563EB;"><div class="metric-label">Aporte Próximo Mês</div><div class="metric-value">R$ {aporte_recomendado:,.2f}</div><div style="font-size: 11px; color: #2563EB; font-weight: bold; margin-top: 5px;">IPCA APLICADO: {ipca_uso*100:.2f}%</div></div>""", unsafe_allow_html=True)
    with c2:
        st.markdown(f"""<div class="metric-card"><div class="metric-label">Patrimônio Atual</div><div class="metric-value">R$ {saldo_inicial:,.2f}</div><div style="font-size: 11px; color: #64748B; margin-top: 5px;">{percentual_meta:.1f}% DA META REAL ALCANÇADA</div></div>""", unsafe_allow_html=True)
    with c3:
        st.markdown(f"""<div class="metric-card"><div class="metric-label">Meta Final (2055)</div><div class="metric-value">R$ {cap_alvo_nominal:,.0f}</div><div style="font-size: 11px; color: #64748B; margin-top: 5px;">VALOR NOMINAL PROJETADO</div></div>""", unsafe_allow_html=True)

    st.markdown("---")
    meses_g = np.arange(prazo_meses + 1)
    s_estoque = saldo_inicial * (1 + taxa_nom_estoque_am)**meses_g
    s_total = s_estoque + (aporte_real_base * (1 + ipca_futuro)) * (((1 + taxa_nom_hoje_am)**meses_g - 1) / taxa_nom_hoje_am)

    fig = go.Figure()
    fig.add_trace(go.Scatter(x=meses_g, y=s_estoque, name="Rendimento do Saldo Atual", fill='tozeroy', fillcolor='rgba(16, 185, 129, 0.1)', line=dict(color='#10B981', width=2)))
    fig.add_trace(go.Scatter(x=meses_g, y=s_total, name="Patrimônio Total Projetado", line=dict(color='#2563EB', width=4)))
    fig.update_layout(template="plotly_white", height=400, hovermode="x unified", legend=dict(orientation="h", y=1.1))
    st.plotly_chart(fig, use_container_width=True)

    st.markdown("---")
    st.subheader("📅 Cronograma de Aportes Estimados (Próximos 12 Meses)")
    datas = [(datetime.now() + timedelta(days=30*i)).strftime('%m/%Y') for i in range(1, 13)]
    aportes_lista = [aporte_real_base * (1 + ipca_uso)**i for i in range(12)]
    
    col_t, col_i = st.columns([2, 1])
    with col_t:
        st.dataframe(pd.DataFrame({'Mês': datas, 'Aporte Estimado': aportes_lista}).style.format({'Aporte Estimado': 'R$ {:,.2f}'}), use_container_width=True)
    with col_i:
        lucro_sozinho = valor_futuro_estoque_nominal - saldo_inicial
        st.info(f"💡 **Informação Estratégica:** O seu saldo atual renderá sozinho até 2055 o equivalente a **R$ {lucro_sozinho:,.0f}** nominais (Juros Compostos da sua Taxa Média). O novo aporte serve apenas para cobrir a diferença restante.")

# --- ABA 2: CENTRAL DE AJUDA / EDUCAÇÃO ---
with tab2:
    st.header("Entenda a Engenharia do seu Plano")
    
    st.markdown(f"""
    ### 1. Por que o valor do meu Aporte muda todo mês?
    O objetivo do seu plano não é juntar um monte de dinheiro em papel, mas sim garantir o seu **Poder de Compra**. Se a gasolina e o supermercado ficam mais caros (inflação/IPCA), o valor que você guarda hoje também precisa aumentar para comprar a mesma coisa no futuro. O programa recalcula o aporte exigindo sempre o mesmo "esforço real" do seu bolso.
    
    ### 2. Qual a diferença entre Valor Nominal e Valor Real?
    * **Valor Real (Ex: 2,2 Milhões):** É o poder de compra traduzido para o dinheiro de HOJE. É o quanto você precisa juntar como se a inflação não existisse.
    * **Valor Nominal (Ex: 9,6 Milhões):** É o número absoluto que vai aparecer na sua conta em 2055. O número é enorme porque o dinheiro perde valor ao longo de 30 anos. 
    
    ### 3. Como o programa calcula o que falta (O GAP)?
    O sistema funciona como uma máquina do tempo inteligente. Ele pega os R$ 35 mil que você já tem, olha para as taxas que você travou quando comprou, e calcula quanto isso vai render sozinho até 2055. Depois, ele pega a sua meta final e subtrai esse rendimento. O "GAP" (a diferença) é o que define o tamanho do seu aporte mensal hoje.
    
    ### 4. Imposto de Renda e Tributação
    O cálculo que estamos a usar considera um Imposto de Renda de **{ir_aplicado*100:.1f}%**. O Tesouro Renda+ é um título de Renda Fixa e segue a tabela regressiva da Receita Federal (que trava no mínimo de 15% após 2 anos). A alíquota de 10% é uma regra exclusiva de Previdência Privada (PGBL/VGBL).
    """)
