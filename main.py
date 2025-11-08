# streamlit_candidate_dashboard/app.py
import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from io import BytesIO

st.set_page_config(
    page_title="Funil de Recrutamento & Desempenho dos Candidatos", layout="wide"
)

CATEGORIES = [
    "Frontend (React/Next)",
    "Supabase",
    "Proatividade",
    "Aprendizado/Foco",
    "Dinâmica",
]
HOURS_FIELD = "Horas/semana"


def ensure_state():
    if "funnel" not in st.session_state:
        st.session_state.funnel = {
            "Candidatos iniciais": 27,
            "Triagem do currículo": 9,
            "Entrevista 1": 4,
        }
    if "candidates" not in st.session_state:
        st.session_state.candidates = []


def add_candidate(name, scores, hours_per_week):
    row = {"Nome": name, HOURS_FIELD: int(hours_per_week)}
    row.update(scores)
    row["Média"] = np.mean(list(scores.values()))
    st.session_state.candidates.append(row)


def candidates_df():
    cols = ["Nome", HOURS_FIELD] + CATEGORIES + ["Média"]
    if not st.session_state.candidates:
        return pd.DataFrame(columns=cols)
    df = pd.DataFrame(st.session_state.candidates)
    for c in cols:
        if c not in df.columns:
            df[c] = np.nan
    return df[cols]


def category_means(df):
    if df.empty:
        return pd.Series({c: 0 for c in CATEGORIES})
    return df[CATEGORIES].mean()


def plot_funnel(funnel_dict, return_fig=False):
    etapas = list(funnel_dict.keys())
    valores = list(funnel_dict.values())
    fig, ax = plt.subplots(figsize=(6, 3.8))
    y_pos = np.arange(len(etapas))
    ax.barh(y_pos, valores)
    ax.set_yticks(y_pos, etapas)
    ax.invert_yaxis()
    ax.set_xlabel("Candidatos")
    ax.set_title("Funil de Recrutamento")
    for i, v in enumerate(valores):
        ax.text(
            v + (max(valores) * 0.01 if max(valores) else 0.2), i, str(v), va="center"
        )
    if return_fig:
        return fig
    st.pyplot(fig, use_container_width=True)


def plot_category_bars(means_series, return_fig=False):
    fig, ax = plt.subplots(figsize=(6, 3.8))
    ax.bar(means_series.index, means_series.values)
    ax.set_ylim(0, 10)
    ax.set_ylabel("Média (1–10)")
    ax.set_title("Médias por categoria")
    plt.xticks(rotation=20, ha="right")
    if return_fig:
        return fig
    st.pyplot(fig, use_container_width=True)


def plot_radar_for_candidate(row, return_fig=False):
    labels = CATEGORIES
    values = [row[c] for c in labels]
    values += values[:1]
    angles = np.linspace(0, 2 * np.pi, len(labels), endpoint=False).tolist()
    angles += angles[:1]
    fig, ax = plt.subplots(subplot_kw=dict(polar=True), figsize=(5, 5))
    ax.plot(angles, values)
    ax.fill(angles, values, alpha=0.1)
    ax.set_xticks(angles[:-1])
    ax.set_xticklabels(labels)
    ax.set_yticks([2, 4, 6, 8, 10])
    ax.set_ylim(0, 10)
    ax.set_title(f"Radar: {row['Nome']} (média {row['Média']:.1f})")
    ax.text(
        0.5,
        -0.1,
        f"{int(row[HOURS_FIELD])} h/sem",
        transform=ax.transAxes,
        ha="center",
        va="center",
    )
    if return_fig:
        return fig
    st.pyplot(fig, use_container_width=True)


def compute_kpis(f):
    conv1 = (
        (f["Triagem do currículo"] / f["Candidatos iniciais"] * 100)
        if f["Candidatos iniciais"]
        else 0.0
    )
    conv2 = (
        (f["Entrevista 1"] / f["Triagem do currículo"] * 100)
        if f["Triagem do currículo"]
        else 0.0
    )
    conv_total = (
        (f["Entrevista 1"] / f["Candidatos iniciais"] * 100)
        if f["Candidatos iniciais"]
        else 0.0
    )
    return conv1, conv2, conv_total


def build_pdf_bytes(funnel, kpis, df, cat_means, funnel_fig, cat_fig, radar_figs):
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.units import cm
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.platypus import (
            SimpleDocTemplate,
            Paragraph,
            Spacer,
            Table,
            TableStyle,
            Image,
            PageBreak,
        )
        from reportlab.lib import colors
    except Exception:
        st.error(
            "Para exportar PDF, instale: `pip install reportlab` e recarregue a página."
        )
        return None

    def fig_to_buf(fig):
        buf = BytesIO()
        fig.savefig(buf, format="png", bbox_inches="tight")
        buf.seek(0)
        return buf

    funnel_buf = fig_to_buf(funnel_fig) if funnel_fig is not None else None
    cat_buf = fig_to_buf(cat_fig) if cat_fig is not None else None
    radar_bufs = [(name, fig_to_buf(fig)) for name, fig in radar_figs]

    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=2 * cm,
        rightMargin=2 * cm,
        topMargin=1.5 * cm,
        bottomMargin=1.5 * cm,
    )
    styles = getSampleStyleSheet()
    elems = []

    elems.append(
        Paragraph(
            "<b>Funil de Recrutamento & Desempenho dos Candidatos</b>", styles["Title"]
        )
    )
    elems.append(Spacer(1, 0.3 * cm))

    conv1, conv2, conv_total = kpis
    kpi_text = f"""
    <b>Resumo do Funil</b><br/>
    Candidatos iniciais: {funnel["Candidatos iniciais"]} &nbsp;&nbsp;|&nbsp;&nbsp;
    Triagem do currículo: {funnel["Triagem do currículo"]} &nbsp;&nbsp;|&nbsp;&nbsp;
    Entrevista 1: {funnel["Entrevista 1"]}<br/>
    <b>KPIs</b> — Inicial → Triagem: {conv1:.1f}% &nbsp;&nbsp;|&nbsp;&nbsp; Triagem → Entrevista 1: {conv2:.1f}% &nbsp;&nbsp;|&nbsp;&nbsp; Inicial → Entrevista 1: {conv_total:.1f}%
    """
    elems.append(Paragraph(kpi_text, styles["Normal"]))
    elems.append(Spacer(1, 0.3 * cm))

    if funnel_buf is not None:
        elems.append(Paragraph("<b>Gráfico do Funil</b>", styles["Heading3"]))
        elems.append(Spacer(1, 0.15 * cm))
        elems.append(Image(funnel_buf, width=15 * cm, height=9 * cm))
        elems.append(Spacer(1, 0.3 * cm))

    if cat_buf is not None:
        elems.append(Paragraph("<b>Médias por Categoria</b>", styles["Heading3"]))
        elems.append(Spacer(1, 0.15 * cm))
        elems.append(Image(cat_buf, width=15 * cm, height=9 * cm))
        elems.append(Spacer(1, 0.3 * cm))

    elems.append(Paragraph("<b>Tabela de Candidatos</b>", styles["Heading3"]))
    elems.append(Spacer(1, 0.15 * cm))
    if df.empty:
        elems.append(Paragraph("Nenhum candidato adicionado.", styles["Normal"]))
    else:
        data = [df.columns.tolist()] + df.values.tolist()
        table = Table(data, hAlign="LEFT", repeatRows=1)
        table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
                    ("GRID", (0, 0), (-1, -1), 0.25, colors.grey),
                    ("ALIGN", (1, 1), (-1, -1), "CENTER"),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ]
            )
        )
        elems.append(table)

    if radar_bufs:
        elems.append(PageBreak())
        elems.append(
            Paragraph("<b>Gráficos Radar por Candidato</b>", styles["Heading2"])
        )
        elems.append(Spacer(1, 0.25 * cm))
        for name, buf in radar_bufs:
            elems.append(Paragraph(f"<b>{name}</b>", styles["Heading4"]))
            elems.append(Image(buf, width=12 * cm, height=12 * cm))
            elems.append(Spacer(1, 0.2 * cm))

    doc.build(elems)
    buffer.seek(0)
    return buffer.read()


# ---------------------------
# Corpo do app
# ---------------------------
ensure_state()

st.title("📊 Funil de Recrutamento & Desempenho dos Candidatos")

with st.sidebar:
    st.header("⚙️ Controles")

    st.subheader("Funil")
    init_applicants = st.number_input(
        "Candidatos iniciais",
        min_value=0,
        value=int(st.session_state.funnel["Candidatos iniciais"]),
        step=1,
    )
    first_filter = st.number_input(
        "Triagem do currículo",
        min_value=0,
        value=int(st.session_state.funnel["Triagem do currículo"]),
        step=1,
    )
    interview1 = st.number_input(
        "Entrevista 1",
        min_value=0,
        value=int(st.session_state.funnel["Entrevista 1"]),
        step=1,
    )

    if st.button("Atualizar funil"):
        st.session_state.funnel["Candidatos iniciais"] = int(init_applicants)
        st.session_state.funnel["Triagem do currículo"] = int(first_filter)
        st.session_state.funnel["Entrevista 1"] = int(interview1)
        st.success("Funil atualizado.")

    st.divider()

    st.subheader("➕ Adicionar candidato")
    with st.form("add_candidate_form", clear_on_submit=True):
        name = st.text_input("Nome do candidato", placeholder="ex.: Ana Silva")
        hours = st.slider(HOURS_FIELD, min_value=8, max_value=45, value=20)
        scores = {}
        for cat in CATEGORIES:
            scores[cat] = st.slider(cat, min_value=1, max_value=10, value=7)
        submitted = st.form_submit_button("Adicionar")
        if submitted:
            if not name.strip():
                st.warning("Informe um nome para o candidato.")
            else:
                add_candidate(name.strip(), scores, hours_per_week=hours)
                st.success(f"{name} adicionado(a).")

    if st.button("🗑️ Limpar candidatos"):
        st.session_state.candidates = []
        st.info("Todos os candidatos foram removidos.")

col1, col2 = st.columns([1, 1])
with col1:
    st.subheader("Visão geral do funil")
    funnel_fig = plot_funnel(st.session_state.funnel, return_fig=True)
    st.pyplot(funnel_fig, use_container_width=True)

with col2:
    st.subheader("KPIs")
    f = st.session_state.funnel
    conv1, conv2, conv_total = compute_kpis(f)
    kpi_cols = st.columns(3)
    kpi_cols[0].metric("Inicial → Triagem", f"{conv1:.1f}%")
    kpi_cols[1].metric("Triagem → Entrevista 1", f"{conv2:.1f}%")
    kpi_cols[2].metric("Inicial → Entrevista 1", f"{conv_total:.1f}%")

st.divider()
st.subheader("🏅 Candidatos")
df = candidates_df()
if not df.empty:
    df = df.sort_values(by="Média", ascending=False).reset_index(drop=True)
st.dataframe(df, use_container_width=True)

cat_means = category_means(df)
st.subheader("📈 Médias por categoria (todos os candidatos)")
cat_fig = plot_category_bars(cat_means, return_fig=True)
st.pyplot(cat_fig, use_container_width=True)

radar_fig = None
radar_gallery = []
if not df.empty:
    st.subheader("🧭 Comparar candidatos (Radar)")
    candidate_names = df["Nome"].tolist()
    pick = st.selectbox("Escolha um candidato", candidate_names)
    picked_row = df[df["Nome"] == pick].iloc[0]
    radar_fig = plot_radar_for_candidate(picked_row, return_fig=True)
    st.pyplot(radar_fig, use_container_width=True)

    for _, row in df.iterrows():
        fig_each = plot_radar_for_candidate(row, return_fig=True)
        radar_gallery.append((row["Nome"], fig_each))

st.divider()
st.subheader("📄 Exportar")
st.caption(
    "PDF inclui: funil, KPIs, médias, TABELA com Horas/semana, e TODOS os radares."
)
export_btn = st.button("Gerar PDF")
if export_btn:
    try:
        pdf_bytes = build_pdf_bytes(
            st.session_state.funnel,
            (conv1, conv2, conv_total),
            df
            if not df.empty
            else pd.DataFrame(columns=["Nome", HOURS_FIELD] + CATEGORIES + ["Média"]),
            cat_means,
            funnel_fig=funnel_fig,
            cat_fig=cat_fig,
            radar_figs=radar_gallery,
        )
        if pdf_bytes is not None:
            st.download_button(
                label="⬇️ Baixar PDF",
                data=pdf_bytes,
                file_name="funil_recrutamento.pdf",
                mime="application/pdf",
            )
    except Exception as e:
        st.error(f"Falha ao gerar PDF: {e}")

st.caption(
    "Dica: Use a barra lateral para adicionar candidatos e ajustar o funil. Notas (1–10) e 'Horas/semana' (8–45)."
)
