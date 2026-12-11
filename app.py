
import streamlit as st
import pandas as pd
import re
from pathlib import Path

# ---------------- PAGE SETTINGS ----------------

st.set_page_config(
    page_title="E. coli AMR-Insight",
    page_icon="🧬",
    layout="wide"
)

# ---------------- FILE PATHS ----------------

BASE_DIR = Path(__file__).resolve().parent.parent

EXCEL_FILE = BASE_DIR / "AMR_Data.xlsx"
GRAPH_DIR = BASE_DIR / "AMR_Graphs"

GRAPH_FILES = {
    "Top 10 AMR Genes": "Graph1_Top_Genes.png",
    "Gene Prevalence": "Graph2_Gene_Prevalence.png",
    "Mutation Distribution": "Graph3_Mutation_Distribution.png",
    "Antibiotic Class Resistance": "Graph4_Antibiotic_Class_Resistance.png",
    "Clinical vs Environmental AST": "Graph5_Clinical_Environmental.png"
}

# ---------------- LOAD EXCEL DATA ----------------

@st.cache_data
def load_data():
    return pd.read_excel(
        EXCEL_FILE,
        sheet_name="E. coli Isolates"
    )

try:
    df = load_data()
except Exception as e:
    st.error(f"Excel file could not be loaded: {e}")
    st.stop()

# ---------------- KNOWN MUTATIONS ----------------

known_mutations = [
    "cyaA_S352T",
    "uhpT_E350Q",
    "gyrA_D87N",
    "gyrA_S83L",
    "parC_S80R",
    "parE_L416F",
    "parE_S458T",
    "cirA_N270TfsTer22"
]

# ---------------- GENE EXTRACTION ----------------

def get_section(text, label):

    pattern = (
        rf"{label}\s*\(\d+\)\s*:\s*"
        rf"(.*?)(?=\.\s*(?:Complete|Partial|Point mutations?)"
        rf"\s*(?:\(\d+\))?\s*:|$)"
    )

    match = re.search(
        pattern,
        str(text),
        re.IGNORECASE
    )

    if match:
        return [
            x.strip().rstrip(".")
            for x in match.group(1).split(",")
            if x.strip()
        ]

    return []


def get_genes(text):

    text = str(text)

    complete = get_section(text, "Complete")
    partial = get_section(text, "Partial")

    if not complete and not partial:

        complete = [
            x.strip().rstrip(".")
            for x in text.split(",")
            if x.strip()
        ]

    complete = [
        gene for gene in complete
        if gene not in known_mutations
    ]

    return complete, partial


def get_mutations(text):

    text = str(text)

    return [
        mutation
        for mutation in known_mutations
        if mutation in text
    ]


# ---------------- AST EXTRACTION ----------------

def get_ast(text):

    results = {}

    statuses = [
        "Resistant",
        "Intermediate",
        "Susceptible",
        "Other"
    ]

    for status in statuses:

        pattern = (
            rf"{status}\s*\(\d+\)\s*:\s*"
            rf"(.*?)(?=\.\s*(?:Resistant|Intermediate|"
            rf"Susceptible|Other)\s*\(\d+\)\s*:|$)"
        )

        match = re.search(
            pattern,
            str(text),
            re.IGNORECASE
        )

        if match:

            results[status] = [
                x.strip().rstrip(".")
                for x in match.group(1).split(";")
                if x.strip()
            ]

        else:
            results[status] = []

    return results


# ---------------- PROCESS DATA ----------------

gene_records = []
mutation_records = []
ast_records = []

for _, row in df.iterrows():

    isolate = row["Serial No."]
    isolate_type = row["Isolation Type"]

    complete, partial = get_genes(
        row["AMR Genotype Core"]
    )

    mutations = get_mutations(
        row["AMR Genotype Core"]
    )

    for gene in complete:

        gene_records.append({
            "Gene": gene,
            "Isolate": isolate,
            "Type": isolate_type,
            "Status": "Complete"
        })

    for gene in partial:

        gene_records.append({
            "Gene": gene,
            "Isolate": isolate,
            "Type": isolate_type,
            "Status": "Partial"
        })

    for mutation in mutations:

        mutation_records.append({
            "Mutation": mutation,
            "Isolate": isolate,
            "Type": isolate_type
        })

    ast = get_ast(row["AST Phenotypes"])

    for status, antibiotics in ast.items():

        for antibiotic in antibiotics:

            ast_records.append({
                "Isolate": isolate,
                "Type": isolate_type,
                "Antibiotic": antibiotic,
                "Result": status
            })


genes_df = pd.DataFrame(gene_records)
mutations_df = pd.DataFrame(mutation_records)
ast_df = pd.DataFrame(ast_records)


# ---------------- DASHBOARD HEADER ----------------

st.title("🧬 E. coli AMR-Insight Dashboard")

st.subheader("Antimicrobial Resistance Analysis")

st.write(
    "An educational analysis of 10 E. coli strains: "
    "5 Clinical and 5 Environmental."
)

st.divider()

total = len(df)

clinical = (
    df["Isolation Type"] == "Clinical"
).sum()

environmental = (
    df["Isolation Type"] == "Environmental"
).sum()

col1, col2, col3 = st.columns(3)

col1.metric("Total Strains", total)
col2.metric("Clinical Strains", clinical)
col3.metric("Environmental Strains", environmental)

st.divider()


# ---------------- SIDEBAR ----------------

st.sidebar.title("Project Navigation")

page = st.sidebar.radio(
    "Select Section",
    [
        "Home",
        "Strain Data",
        "Gene Analysis",
        "Mutation Analysis",
        "Clinical vs Environmental"
    ]
)


# ---------------- HOME ----------------

if page == "Home":

    st.header("Welcome to E. coli AMR-Insight")

    st.write(
        "This project explores antimicrobial resistance "
        "in clinical and environmental E. coli isolates."
    )

    st.subheader("Project Overview")

    c1, c2 = st.columns(2)

    c1.metric(
        "Unique AMR Genes",
        genes_df["Gene"].nunique()
    )

    c2.metric(
        "Mutation Occurrences",
        len(mutations_df)
    )

    st.subheader("Project Objectives")

    st.markdown("""
    - Explore AMR genes in E. coli isolates.
    - Examine identified genetic mutations.
    - Analyze antibiotic susceptibility results.
    - Compare clinical and environmental isolates.
    """)

    st.info(
        "Use the sidebar to explore the different sections."
    )


# ---------------- STRAIN DATA ----------------

elif page == "Strain Data":

    st.header("E. coli Strain Information")

    st.write(
        "Original records loaded from AMR_Data.xlsx."
    )

    st.dataframe(
        df,
        use_container_width=True,
        hide_index=True
    )

    st.subheader("AMR Genotype Details")

    selected = st.selectbox(
        "Select Isolate",
        df["Serial No."].tolist()
    )

    selected_row = df[
        df["Serial No."] == selected
    ].iloc[0]

    st.write(
        "**Isolation Type:**",
        selected_row["Isolation Type"]
    )

    st.write("**AMR Genotype Core:**")

    st.write(
        selected_row["AMR Genotype Core"]
    )

    st.write("**AST Phenotypes:**")

    st.write(
        selected_row["AST Phenotypes"]
    )


# ---------------- GENE ANALYSIS ----------------

elif page == "Gene Analysis":

    st.header("AMR Gene Analysis")

    complete_df = genes_df[
        genes_df["Status"] == "Complete"
    ]

    partial_df = genes_df[
        genes_df["Status"] == "Partial"
    ]

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Unique AMR Genes",
        genes_df["Gene"].nunique()
    )

    col2.metric(
        "Complete Gene Entries",
        len(complete_df)
    )

    col3.metric(
        "Partial Gene Entries",
        len(partial_df)
    )

    st.subheader("Gene Distribution")

    if not complete_df.empty:

        gene_counts = (
            complete_df.groupby("Gene")["Isolate"]
            .nunique()
            .reset_index(name="Number of Isolates")
            .sort_values(
                "Number of Isolates",
                ascending=False
            )
        )

        st.dataframe(
            gene_counts,
            use_container_width=True,
            hide_index=True
        )

    st.subheader("Gene Analysis Graphs")

    for title in [
        "Top 10 AMR Genes",
        "Gene Prevalence"
    ]:

        path = GRAPH_DIR / GRAPH_FILES[title]

        if path.exists():

            st.subheader(title)

            st.image(
                str(path),
                use_container_width=True
            )

        else:

            st.warning(
                f"Graph not found: {path.name}"
            )


# ---------------- MUTATION ANALYSIS ----------------

elif page == "Mutation Analysis":

    st.header("Mutation Analysis")

    col1, col2 = st.columns(2)

    col1.metric(
        "Total Mutation Occurrences",
        len(mutations_df)
    )

    col2.metric(
        "Unique Mutation Types",
        mutations_df["Mutation"].nunique()
        if not mutations_df.empty else 0
    )

    st.subheader("Identified Mutations")

    st.dataframe(
        mutations_df,
        use_container_width=True,
        hide_index=True
    )

    path = GRAPH_DIR / GRAPH_FILES[
        "Mutation Distribution"
    ]

    if path.exists():

        st.subheader("Mutation Distribution Graph")

        st.image(
            str(path),
            use_container_width=True
        )


# ---------------- CLINICAL VS ENVIRONMENTAL ----------------

elif page == "Clinical vs Environmental":

    st.header("Clinical vs Environmental Comparison")

    st.subheader("Strain Distribution")

    st.write(
        f"Clinical isolates: {clinical} | "
        f"Environmental isolates: {environmental}"
    )

    st.subheader("AST Results")

    if not ast_df.empty:

        ast_summary = (
            ast_df.groupby(["Type", "Result"])
            .size()
            .reset_index(name="Number of Tests")
        )

        st.dataframe(
            ast_summary,
            use_container_width=True,
            hide_index=True
        )

    st.warning(
        "AST counts represent antibiotic test results, "
        "not the number of strains. Counts depend on "
        "the number of drugs tested per strain."
    )

    for title in [
        "Antibiotic Class Resistance",
        "Clinical vs Environmental AST"
    ]:

        path = GRAPH_DIR / GRAPH_FILES[title]

        if path.exists():

            st.subheader(title)

            st.image(
                str(path),
                use_container_width=True
            )

        else:

            st.warning(
                f"Graph not found: {path.name}"
            )


# ---------------- FOOTER ----------------

st.divider()

st.caption(
    "E. coli AMR-Insight | Educational Bioinformatics Project"
)
