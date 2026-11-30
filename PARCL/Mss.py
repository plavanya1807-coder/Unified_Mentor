






# ============================================================
# PARCL - REAL ESTATE BUYER INTELLIGENCE
# Machine Learning Based Buyer Segmentation
# and Investment Profiling
# ============================================================

import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import warnings

from pathlib import Path

from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer

from sklearn.preprocessing import (
    StandardScaler,
    OneHotEncoder
)

from sklearn.cluster import (
    KMeans,
    AgglomerativeClustering
)

from sklearn.decomposition import PCA

from sklearn.metrics import (
    silhouette_score,
    davies_bouldin_score,
    calinski_harabasz_score
)

warnings.filterwarnings("ignore")

# ============================================================
# 1. PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="PARCL | Real Estate Intelligence",
    page_icon="🏡",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ============================================================
# 2. CUSTOM CSS
# ============================================================

st.markdown("""
<style>

.main {
    background-color: #f5f7fb;
}

.block-container {
    padding-top: 1.5rem;
    padding-bottom: 2rem;
}

.parcl-header {
    background: linear-gradient(
        110deg,
        #102a43,
        #176b87
    );

    padding: 28px;
    border-radius: 14px;
    color: white;
    margin-bottom: 25px;
}

.parcl-header h1 {
    color: white;
    font-size: 34px;
}

.parcl-header p {
    color: #e5f3f8;
    font-size: 15px;
}

div[data-testid="stMetric"] {
    background-color: white;
    border: 1px solid #e5eaf0;
    padding: 18px;
    border-radius: 12px;
}

section[data-testid="stSidebar"] {
    background-color: #edf3f8;
}

</style>
""", unsafe_allow_html=True)

# ============================================================
# 3. HEADER
# ============================================================

st.markdown("""
<div class="parcl-header">

<h1>🏡 PARCL</h1>

<h3>Real Estate Buyer Intelligence</h3>

<p>
Machine Learning Based Buyer Segmentation
and Investment Profiling
</p>

<p>
Customer Analytics | Market Intelligence |
Investment Insights
</p>

</div>
""", unsafe_allow_html=True)

# ============================================================
# 4. SIDEBAR NAVIGATION AND AUTOMATIC DATA LOADING
# ============================================================

st.sidebar.title("PARCL Navigation")
st.sidebar.markdown("---")
st.sidebar.subheader("Dataset Status")

# CSV files are loaded automatically from the data folder
# located beside this app.py file.
DATA_FOLDER = Path(__file__).resolve().parent / "data"


def load_all_datasets():
    """Load every CSV file available in the local data folder."""
    datasets = {}

    if not DATA_FOLDER.exists():
        st.error(
            f"Data folder not found: {DATA_FOLDER}. "
            "Create a folder named 'data' beside app.py and place your CSV files inside it."
        )
        return datasets

    csv_files = sorted(DATA_FOLDER.glob("*.csv"))

    if not csv_files:
        st.error(
            f"No CSV files found in: {DATA_FOLDER}. "
            "Place your project CSV files in the data folder."
        )
        return datasets

    for file_path in csv_files:
        try:
            datasets[file_path.stem] = pd.read_csv(file_path)
        except Exception as error:
            st.warning(f"Unable to load {file_path.name}: {error}")

    return datasets


datasets = load_all_datasets()

if not datasets:
    st.info(
        "Add your CSV datasets to the local 'data' folder and restart the app."
    )
    st.stop()

# ============================================================
# 6. CLEAN DATASET COLUMN NAMES
# ============================================================

def clean_dataset(df):

    df = df.copy()

    df.columns = (
        df.columns
        .astype(str)
        .str.strip()
        .str.lower()
        .str.replace(" ", "_", regex=False)
        .str.replace("-", "_", regex=False)
    )

    df = df.replace(
        r"^\s*$",
        np.nan,
        regex=True
    )

    df = df.drop_duplicates()

    return df


datasets = {

    name: clean_dataset(df)

    for name, df in datasets.items()

}

# ============================================================
# 7. DATASET SUMMARY
# ============================================================

st.sidebar.markdown("---")

st.sidebar.subheader("Loaded Datasets")

for name, df in datasets.items():

    st.sidebar.write(
        f"📁 {name}: {len(df):,} rows"
    )

# ============================================================
# 8. IDENTIFY MAIN BUYER DATASET
# ============================================================

def identify_buyer_dataset(datasets):

    buyer_columns = {

        "client_id",
        "client_type",
        "gender",
        "country",
        "region",
        "acquisition_purpose",
        "satisfaction_score"

    }

    candidates = []

    for name, df in datasets.items():

        if "client_id" not in df.columns:
            continue

        score = len(
            set(df.columns).intersection(buyer_columns)
        )

        candidates.append(
            (name, score, len(df), df)
        )

    if not candidates:

        return None, None

    candidates.sort(
        key=lambda x: (x[1], x[2]),
        reverse=True
    )

    name, score, rows, df = candidates[0]

    return name, df.copy()


main_name, main_df = identify_buyer_dataset(datasets)

if main_df is None:

    st.error(
        "No buyer dataset containing client_id was found."
    )

    for name, df in datasets.items():

        st.write(
            f"**{name}:** {list(df.columns)}"
        )

    st.stop()

# ============================================================
# 9. SEPARATE SIMILAR AND RELATED DATASETS
# ============================================================

buyer_frames = [main_df]

related_datasets = {}

main_columns = set(main_df.columns)

for name, df in datasets.items():

    if name == main_name:
        continue

    if "client_id" not in df.columns:

        related_datasets[name] = df

        continue

    other_columns = set(df.columns)

    common_columns = (
        main_columns.intersection(other_columns)
    )

    similarity = (
        len(common_columns) /
        max(
            1,
            len(main_columns.union(other_columns))
        )
    )

    if similarity >= 0.60:

        buyer_frames.append(df)

    else:

        related_datasets[name] = df

# ============================================================
# 10. COMBINE BUYER DATASETS
# ============================================================

buyers = pd.concat(
    buyer_frames,
    ignore_index=True,
    sort=False
)

buyers = buyers.drop_duplicates()

buyers["client_id"] = (
    buyers["client_id"]
    .astype("string")
    .str.strip()
)

buyers = buyers.dropna(
    subset=["client_id"]
)

buyers = buyers[
    buyers["client_id"] != ""
]

buyers = buyers[
    buyers["client_id"].str.lower() != "nan"
]

# ============================================================
# 11. AGGREGATE RELATED DATASETS
# ============================================================

def aggregate_related_dataset(df, prefix):

    df = df.copy()

    if "client_id" not in df.columns:

        return None

    df["client_id"] = (
        df["client_id"]
        .astype("string")
        .str.strip()
    )

    df = df.dropna(
        subset=["client_id"]
    )

    # Exclude identifiers from aggregation

    excluded = {

        "client_id",
        "property_id",
        "transaction_id",
        "investment_id"

    }

    feature_columns = [

        col for col in df.columns

        if col not in excluded

    ]

    if not feature_columns:

        return None

    aggregation = {}

    for col in feature_columns:

        if pd.api.types.is_numeric_dtype(df[col]):

            aggregation[col] = [
                "mean",
                "sum",
                "max"
            ]

        else:

            aggregation[col] = "first"

    result = (
        df.groupby("client_id")
        .agg(aggregation)
    )

    # Flatten multi-level columns

    new_columns = []

    for col in result.columns:

        if isinstance(col, tuple):

            feature = col[0]
            operation = col[1]

            new_columns.append(
                f"{prefix}_{feature}_{operation}"
            )

        else:

            new_columns.append(
                f"{prefix}_{col}"
            )

    result.columns = new_columns

    result = result.reset_index()

    return result


# Merge related datasets one by one

for name, df in related_datasets.items():

    if "client_id" not in df.columns:

        continue

    aggregated = aggregate_related_dataset(
        df,
        name
    )

    if aggregated is None:

        continue

    # Avoid duplicate feature names

    duplicate_features = (

        set(aggregated.columns)
        .intersection(buyers.columns)

        - {"client_id"}

    )

    if duplicate_features:

        aggregated = aggregated.rename(

            columns={

                col: f"{name}_{col}"

                for col in duplicate_features

            }

        )

    buyers = buyers.merge(
        aggregated,
        on="client_id",
        how="left",
        validate="one_to_one"
    )

# ============================================================
# 12. FINAL BUYER DATASET
# ============================================================

buyers = buyers.drop_duplicates(
    subset=["client_id"]
).copy()

# ============================================================
# 13. AGE CALCULATION
# ============================================================

if "date_of_birth" in buyers.columns:

    buyers["date_of_birth"] = pd.to_datetime(
        buyers["date_of_birth"],
        errors="coerce"
    )

    today = pd.Timestamp.today()

    buyers["age"] = (
        (today - buyers["date_of_birth"]).dt.days
        / 365.25
    )

    buyers["age"] = buyers["age"].round()

    buyers.loc[
        (buyers["age"] < 18) |
        (buyers["age"] > 100),
        "age"
    ] = np.nan

# ============================================================
# 14. NUMERIC DATA CONVERSION
# ============================================================

# Convert columns that are mostly numeric strings

for col in buyers.columns:

    if col == "client_id":
        continue

    if buyers[col].dtype == "object":

        converted = pd.to_numeric(
            buyers[col],
            errors="coerce"
        )

        if converted.notna().mean() >= 0.80:

            buyers[col] = converted

# ============================================================
# 15. DATA QUALITY AND SUMMARY
# ============================================================

st.success(
    "All available datasets have been loaded and processed."
)

col1, col2, col3, col4 = st.columns(4)

col1.metric(
    "Datasets Loaded",
    len(datasets)
)

col2.metric(
    "Unique Buyers",
    f"{buyers['client_id'].nunique():,}"
)

col3.metric(
    "Total Features",
    len(buyers.columns)
)

col4.metric(
    "Related Datasets",
    len(related_datasets)
)

# ============================================================
# 16. SIDEBAR NAVIGATION
# ============================================================

st.sidebar.markdown("---")

page = st.sidebar.radio(

    "Select Dashboard",

    [

        "Executive Overview",

        "Dataset Explorer",

        "Buyer Demographics",

        "Buyer Segmentation Overview",

        "Segment Insights Panel",

        "Investor Behavior Dashboard",

        "Geographic Buyer Analysis",

        "Model Evaluation",

        "Business Recommendations"

    ],

    key="parcl_page_navigation"

)

# ============================================================
# 17. SIDEBAR FILTERS - CHECKBOXES WITH SELECT ALL
# ============================================================

filtered = buyers.copy()

st.sidebar.markdown("---")
st.sidebar.subheader("Dashboard Filters")


def checkbox_filter(data, column, label, key_prefix):
    """Filter a column using individual checkboxes and a Select All button."""
    if column not in data.columns:
        return data

    values = sorted(
        data[column].dropna().astype(str).unique().tolist()
    )

    if not values:
        return data

    st.sidebar.markdown(f"**{label}**")

    checkbox_keys = [
        f"{key_prefix}_{index}" for index in range(len(values))
    ]

    # Select every category by default on the first app run.
    for widget_key in checkbox_keys:
        st.session_state.setdefault(widget_key, True)

    def select_all_items(keys):
        for widget_key in keys:
            st.session_state[widget_key] = True

    st.sidebar.button(
        f"Select All {label}",
        key=f"{key_prefix}_select_all_button",
        on_click=select_all_items,
        args=(checkbox_keys,)
    )

    selected_values = []

    for value, widget_key in zip(values, checkbox_keys):
        if st.sidebar.checkbox(
            value,
            key=widget_key
        ):
            selected_values.append(value)

    return data[
        data[column].astype(str).isin(selected_values)
    ]


filtered = checkbox_filter(
    filtered,
    "country",
    "Country",
    "parcl_country"
)

filtered = checkbox_filter(
    filtered,
    "region",
    "Region",
    "parcl_region"
)

filtered = checkbox_filter(
    filtered,
    "acquisition_purpose",
    "Acquisition Purpose",
    "parcl_acquisition_purpose"
)

filtered = checkbox_filter(
    filtered,
    "client_type",
    "Client Type",
    "parcl_client_type"
)

if filtered.empty:
    st.warning(
        "No records available for the selected filters. "
        "Select at least one checkbox in each filter group."
    )
    st.stop()

# ============================================================
# 18. PREPARE MACHINE LEARNING FEATURES
# ============================================================

exclude_columns = {

    "client_id",
    "property_id",
    "transaction_id",
    "investment_id",
    "date_of_birth",
    "name",
    "email",
    "phone",
    "address",
    "cluster",
    "cluster_name"

}

model_data = filtered.copy()

numeric_features = []

categorical_features = []

for col in model_data.columns:

    if col in exclude_columns:

        continue

    if pd.api.types.is_datetime64_any_dtype(
        model_data[col]
    ):

        continue

    if pd.api.types.is_numeric_dtype(
        model_data[col]
    ):

        if model_data[col].nunique(
            dropna=True
        ) > 1:

            numeric_features.append(col)

    else:

        unique_ratio = (

            model_data[col].nunique(dropna=True)

            /

            max(
                1,
                model_data[col].notna().sum()
            )

        )

        if (

            model_data[col].nunique(
                dropna=True
            ) > 1

            and unique_ratio <= 0.80

        ):

            categorical_features.append(col)

# ============================================================
# 19. PREPROCESSING
# ============================================================

if not numeric_features and not categorical_features:

    st.error(
        "No usable features are available for machine learning."
    )

    st.stop()

numeric_pipeline = Pipeline([

    (
        "imputer",
        SimpleImputer(strategy="median")
    ),

    (
        "scaler",
        StandardScaler()
    )

])

# ------------------------------------------------------------
# COMPATIBILITY CORRECTION:
# Supports both old and new Scikit-learn versions.
# ------------------------------------------------------------

try:

    encoder = OneHotEncoder(

        handle_unknown="ignore",

        sparse_output=False

    )

except TypeError:

    encoder = OneHotEncoder(

        handle_unknown="ignore",

        sparse=False

    )

categorical_pipeline = Pipeline([

    (
        "imputer",
        SimpleImputer(strategy="most_frequent")
    ),

    (
        "encoder",
        encoder
    )

])

transformers = []

if numeric_features:

    transformers.append(

        (
            "numeric",
            numeric_pipeline,
            numeric_features
        )

    )

if categorical_features:

    transformers.append(

        (
            "categorical",
            categorical_pipeline,
            categorical_features
        )

    )

preprocessor = ColumnTransformer(

    transformers=transformers,

    remainder="drop"

)

X_processed = preprocessor.fit_transform(
    model_data
)

# ============================================================
# 20. MACHINE LEARNING VALIDATION
# ============================================================

n_samples = X_processed.shape[0]

if n_samples < 3:

    st.error(
        "At least three buyer records are required."
    )

    st.stop()

# Limit cluster count

max_k = min(
    10,
    n_samples - 1
)

K = range(
    2,
    max_k + 1
)

# ============================================================
# 21. ELBOW METHOD AND SILHOUETTE
# ============================================================

inertia_values = []

silhouette_values = []

for k in K:

    model = KMeans(

        n_clusters=k,

        random_state=42,

        n_init=10

    )

    labels = model.fit_predict(
        X_processed
    )

    inertia_values.append(
        model.inertia_
    )

    silhouette_values.append(

        silhouette_score(
            X_processed,
            labels
        )

    )

optimal_k = list(K)[

    int(
        np.argmax(silhouette_values)
    )

]

# ============================================================
# 22. K-MEANS MODEL
# ============================================================

kmeans = KMeans(

    n_clusters=optimal_k,

    random_state=42,

    n_init=10

)

cluster_labels = kmeans.fit_predict(
    X_processed
)

# ============================================================
# 23. HIERARCHICAL CLUSTERING
# ============================================================

hierarchical_labels = None

if n_samples <= 3000:

    hierarchical = AgglomerativeClustering(

        n_clusters=optimal_k,

        linkage="ward"

    )

    hierarchical_labels = (
        hierarchical.fit_predict(X_processed)
    )

# ============================================================
# 24. PCA VISUALIZATION
# ============================================================

n_components = min(
    2,
    X_processed.shape[1],
    n_samples
)

pca = PCA(
    n_components=n_components
)

X_pca = pca.fit_transform(
    X_processed
)

plot_data = pd.DataFrame({

    "PC1": X_pca[:, 0],

    "Cluster": cluster_labels.astype(str),

    "client_id": model_data["client_id"].values

})

if n_components == 2:

    plot_data["PC2"] = X_pca[:, 1]

else:

    plot_data["PC2"] = 0

# ============================================================
# 25. FINAL SEGMENTED DATASET
# ============================================================

segmented_buyers = model_data.copy()

segmented_buyers["cluster"] = cluster_labels

segmented_buyers["cluster_name"] = (

    segmented_buyers["cluster"]

    .apply(
        lambda x: f"Buyer Segment {x + 1}"
    )

)

# ============================================================
# 26. EXECUTIVE OVERVIEW
# ============================================================

if page == "Executive Overview":

    st.title("Executive Overview")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(

        "Total Buyers",

        f"{filtered['client_id'].nunique():,}"

    )

    if "age" in filtered.columns:

        avg_age = filtered["age"].mean()

        col2.metric(

            "Average Age",

            f"{avg_age:.1f}"
            if pd.notna(avg_age)
            else "N/A"

        )

    else:

        col2.metric(
            "Average Age",
            "N/A"
        )

    if "satisfaction_score" in filtered.columns:

        avg_satisfaction = (
            filtered["satisfaction_score"].mean()
        )

        col3.metric(

            "Average Satisfaction",

            f"{avg_satisfaction:.2f}"
            if pd.notna(avg_satisfaction)
            else "N/A"

        )

    else:

        col3.metric(
            "Average Satisfaction",
            "N/A"
        )

    if "country" in filtered.columns:

        col4.metric(

            "Countries",

            filtered["country"].nunique()

        )

    else:

        col4.metric(
            "Countries",
            "N/A"
        )

    st.markdown("---")

    left, right = st.columns(2)

    if "client_type" in filtered.columns:

        with left:

            type_data = (

                filtered["client_type"]

                .fillna("Unknown")

                .value_counts()

                .reset_index()

            )

            type_data.columns = [
                "Buyer Type",
                "Count"
            ]

            fig = px.pie(

                type_data,

                names="Buyer Type",

                values="Count",

                hole=0.45,

                title="Buyer Type Distribution"

            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

    if "acquisition_purpose" in filtered.columns:

        with right:

            purpose_data = (

                filtered["acquisition_purpose"]

                .fillna("Unknown")

                .value_counts()

                .reset_index()

            )

            purpose_data.columns = [
                "Purpose",
                "Count"
            ]

            fig = px.bar(

                purpose_data,

                x="Purpose",

                y="Count",

                text="Count",

                title="Property Acquisition Purpose"

            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

    st.subheader("Buyer Dataset Preview")

    st.dataframe(
        filtered.head(20),
        use_container_width=True
    )

# ============================================================
# 27. DATASET EXPLORER
# ============================================================

elif page == "Dataset Explorer":

    st.title("Dataset Explorer")

    st.subheader("Original Datasets")

    for name, df in datasets.items():

        with st.expander(
            f"{name} | {df.shape[0]} Rows"
        ):

            st.write(
                "Dimensions:",
                df.shape
            )

            st.write(
                "Columns:",
                list(df.columns)
            )

            st.dataframe(
                df.head(100),
                use_container_width=True
            )

    st.markdown("---")

    st.subheader("Combined Buyer Dataset")

    st.write(
        "Final Dimensions:",
        buyers.shape
    )

    st.dataframe(
        buyers,
        use_container_width=True
    )

    st.subheader("Missing Values")

    missing = (

        buyers.isnull()

        .sum()

        .reset_index()

    )

    missing.columns = [
        "Column",
        "Missing Values"
    ]

    missing = missing[
        missing["Missing Values"] > 0
    ]

    if not missing.empty:

        fig = px.bar(

            missing,

            x="Column",

            y="Missing Values",

            title="Missing Values by Column"

        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

        st.dataframe(
            missing,
            use_container_width=True
        )

    else:

        st.success(
            "No missing values found."
        )

    st.download_button(

        "Download Combined Dataset",

        buyers.to_csv(
            index=False
        ).encode("utf-8"),

        "PARCL_Combined_Buyers.csv",

        "text/csv",

        key="download_combined_data"

    )

# ============================================================
# 28. BUYER DEMOGRAPHICS
# ============================================================

elif page == "Buyer Demographics":

    st.title("Buyer Demographic Analysis")

    col1, col2 = st.columns(2)

    if "age" in filtered.columns:

        with col1:

            fig = px.histogram(

                filtered,

                x="age",

                nbins=20,

                title="Buyer Age Distribution"

            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

    if "gender" in filtered.columns:

        with col2:

            gender_data = (

                filtered["gender"]

                .fillna("Unknown")

                .value_counts()

                .reset_index()

            )

            gender_data.columns = [
                "Gender",
                "Count"
            ]

            fig = px.pie(

                gender_data,

                names="Gender",

                values="Count",

                title="Gender Distribution"

            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

    if "country" in filtered.columns:

        country_data = (

            filtered["country"]

            .fillna("Unknown")

            .value_counts()

            .reset_index()

        )

        country_data.columns = [
            "Country",
            "Buyers"
        ]

        fig = px.bar(

            country_data,

            x="Country",

            y="Buyers",

            title="Buyers by Country"

        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    if "region" in filtered.columns:

        region_data = (

            filtered["region"]

            .fillna("Unknown")

            .value_counts()

            .reset_index()

        )

        region_data.columns = [
            "Region",
            "Buyers"
        ]

        fig = px.bar(

            region_data,

            x="Region",

            y="Buyers",

            title="Buyers by Region"

        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

# ============================================================
# 29. BUYER SEGMENTATION
# ============================================================

elif page == "Buyer Segmentation Overview":

    st.title("Machine Learning Buyer Segmentation")

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Buyer Segments",
        optimal_k
    )

    col2.metric(
        "Silhouette Score",
        f"{max(silhouette_values):.3f}"
    )

    col3.metric(
        "Buyers Analyzed",
        len(segmented_buyers)
    )

    st.markdown("---")

    st.subheader("PCA Cluster Visualization")

    fig = px.scatter(

        plot_data,

        x="PC1",

        y="PC2",

        color="Cluster",

        hover_data=["client_id"],

        title="Buyer Segmentation Using K-Means"

    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    st.subheader("Elbow Method")

    elbow_data = pd.DataFrame({

        "K": list(K),

        "Inertia": inertia_values

    })

    fig = px.line(

        elbow_data,

        x="K",

        y="Inertia",

        markers=True,

        title="Optimal Number of Clusters"

    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    st.subheader("Buyer Segment Distribution")

    segment_counts = (

        segmented_buyers["cluster_name"]

        .value_counts()

        .reset_index()

    )

    segment_counts.columns = [
        "Segment",
        "Buyers"
    ]

    fig = px.bar(

        segment_counts,

        x="Segment",

        y="Buyers",

        color="Segment",

        text="Buyers"

    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    st.subheader("Buyer Segment Profiles")

    if numeric_features:

        profile = (

            segmented_buyers

            .groupby("cluster_name")[numeric_features]

            .mean()

            .round(2)

        )

        st.dataframe(
            profile,
            use_container_width=True
        )

    st.subheader("Buyer-Level Cluster Results")

    st.dataframe(
        segmented_buyers,
        use_container_width=True
    )

    st.download_button(

        "Download Segmented Buyers",

        segmented_buyers.to_csv(
            index=False
        ).encode("utf-8"),

        "PARCL_Buyer_Segmentation.csv",

        "text/csv",

        key="download_segmented_buyers"

    )

# ============================================================
# 30. SEGMENT INSIGHTS PANEL
# ============================================================

elif page == "Segment Insights Panel":

    st.title("Segment Insights Panel")
    st.caption(
        "Descriptive statistics for each buyer cluster, presented "
        "separately from the Buyer Segmentation Overview."
    )

    # Summary metrics
    insight_col1, insight_col2, insight_col3 = st.columns(3)

    insight_col1.metric(
        "Total Buyer Segments",
        segmented_buyers["cluster_name"].nunique()
    )

    insight_col2.metric(
        "Total Buyers Analyzed",
        segmented_buyers["client_id"].nunique()
    )

    insight_col3.metric(
        "Average Buyers per Segment",
        round(
            segmented_buyers["client_id"].nunique()
            / max(segmented_buyers["cluster_name"].nunique(), 1),
            1
        )
    )

    st.markdown("---")

    st.subheader("Segment Insights Panel")
    st.caption(
        "Descriptive statistics for each buyer segment, including "
        "buyer count, numeric averages and the most common buyer characteristics."
    )

    insight_rows = []

    for cluster_name, group in segmented_buyers.groupby("cluster_name"):

        row = {
            "Buyer Segment": cluster_name,
            "Buyer Count": group["client_id"].nunique()
        }

        # Numeric descriptive statistics
        for feature in ["age", "satisfaction_score"]:
            if feature in group.columns:
                values = pd.to_numeric(group[feature], errors="coerce")

                if values.notna().any():
                    label = feature.replace("_", " ").title()
                    row[f"Average {label}"] = round(values.mean(), 2)
                    row[f"Median {label}"] = round(values.median(), 2)
                    row[f"Minimum {label}"] = round(values.min(), 2)
                    row[f"Maximum {label}"] = round(values.max(), 2)

        # Most frequent categorical characteristics
        for feature in [
            "client_type",
            "acquisition_purpose",
            "country",
            "region",
            "loan_applied"
        ]:
            if feature in group.columns:
                modes = group[feature].dropna().astype(str).mode()
                row[f"Most Common {feature.replace('_', ' ').title()}"] = (
                    modes.iloc[0] if not modes.empty else "Unknown"
                )

        insight_rows.append(row)

    if insight_rows:
        segment_insights = pd.DataFrame(insight_rows)
        st.dataframe(
            segment_insights,
            use_container_width=True,
            hide_index=True
        )
    else:
        st.info("No segment-level statistics are available for the selected data.")

    st.subheader("Detailed Numeric Statistics by Cluster")

    numeric_profile_features = [
        feature for feature in numeric_features
        if feature in segmented_buyers.columns
    ]

    if numeric_profile_features:
        detailed_profile = (
            segmented_buyers
            .groupby("cluster_name")[numeric_profile_features]
            .agg(["count", "mean", "median", "min", "max"])
            .round(2)
        )

        st.dataframe(
            detailed_profile,
            use_container_width=True
        )
    else:
        st.info(
            "No numeric features are available for descriptive statistics."
        )

    st.subheader("Buyer-Level Cluster Records")

    st.dataframe(
        segmented_buyers,
        use_container_width=True
    )

    st.download_button(
        "Download Segment Insights",
        pd.DataFrame(insight_rows).to_csv(index=False).encode("utf-8"),
        "PARCL_Segment_Insights.csv",
        "text/csv",
        key="download_segment_insights"
    )

# ============================================================
# 31. INVESTOR BEHAVIOR DASHBOARD
# ============================================================

elif page == "Investor Behavior Dashboard":

    st.title("Investor Behavior Dashboard")

    st.caption(
        "Explore acquisition motivations, financing patterns and "
        "available investment-related fields across buyer clusters."
    )

    # Acquisition motivation by buyer cluster
    if (
        "acquisition_purpose" in segmented_buyers.columns
        and "cluster_name" in segmented_buyers.columns
    ):
        st.subheader("Investment / Acquisition Purpose by Cluster")

        purpose_cluster = (
            segmented_buyers
            .groupby(
                ["cluster_name", "acquisition_purpose"],
                dropna=False
            )
            .agg(Buyers=("client_id", "nunique"))
            .reset_index()
        )

        purpose_cluster["acquisition_purpose"] = (
            purpose_cluster["acquisition_purpose"]
            .fillna("Unknown")
            .astype(str)
        )

        fig = px.bar(
            purpose_cluster,
            x="cluster_name",
            y="Buyers",
            color="acquisition_purpose",
            barmode="stack",
            title="Acquisition Purpose Across Buyer Clusters",
            labels={
                "cluster_name": "Buyer Segment",
                "acquisition_purpose": "Acquisition Purpose"
            }
        )
        st.plotly_chart(fig, use_container_width=True)
        st.dataframe(purpose_cluster, use_container_width=True)

    # Financing behavior by cluster
    if "loan_applied" in segmented_buyers.columns:
        st.subheader("Customer Financing Patterns by Cluster")

        loan_cluster = (
            segmented_buyers
            .groupby(
                ["cluster_name", "loan_applied"],
                dropna=False
            )
            .agg(Buyers=("client_id", "nunique"))
            .reset_index()
        )

        loan_cluster["loan_applied"] = (
            loan_cluster["loan_applied"]
            .fillna("Unknown")
            .astype(str)
        )

        fig = px.bar(
            loan_cluster,
            x="cluster_name",
            y="Buyers",
            color="loan_applied",
            barmode="group",
            title="Loan Application Pattern Across Buyer Clusters",
            labels={
                "cluster_name": "Buyer Segment",
                "loan_applied": "Loan Applied"
            }
        )
        st.plotly_chart(fig, use_container_width=True)
        st.dataframe(loan_cluster, use_container_width=True)

    # Analyze financial fields only when present in the source data.
    investment_columns = [
        col for col in segmented_buyers.columns
        if any(
            word in col.lower()
            for word in [
                "investment", "budget", "income", "loan",
                "property_value", "purchase_price", "return",
                "rental", "roi", "amount"
            ]
        )
    ]

    if investment_columns:
        st.subheader("Available Financial / Investment Features")

        selected_feature = st.selectbox(
            "Select Investment Feature",
            investment_columns,
            key="parcl_investment_feature"
        )

        if pd.api.types.is_numeric_dtype(
            segmented_buyers[selected_feature]
        ):
            profile = (
                segmented_buyers
                .groupby("cluster_name")[selected_feature]
                .agg(["count", "mean", "median", "min", "max"])
                .round(2)
                .reset_index()
            )

            fig = px.box(
                segmented_buyers,
                x="cluster_name",
                y=selected_feature,
                color="cluster_name",
                title=f"{selected_feature} Distribution by Buyer Cluster"
            )
            st.plotly_chart(fig, use_container_width=True)
            st.dataframe(profile, use_container_width=True)

        else:
            category_profile = (
                segmented_buyers
                .groupby(
                    ["cluster_name", selected_feature],
                    dropna=False
                )
                .agg(Buyers=("client_id", "nunique"))
                .reset_index()
            )

            fig = px.bar(
                category_profile,
                x="cluster_name",
                y="Buyers",
                color=selected_feature,
                barmode="stack",
                title=f"{selected_feature} by Buyer Cluster"
            )
            st.plotly_chart(fig, use_container_width=True)

    else:
        st.info(
            "No dedicated financial fields (such as investment amount, "
            "budget, income, property value, purchase price or rental return) "
            "were found. The dashboard therefore reports acquisition purpose "
            "and loan application behavior without assuming buyer wealth or ROI."
        )

# ============================================================
# 31. GEOGRAPHIC BUYER ANALYSIS
# ============================================================

elif page == "Geographic Buyer Analysis":

    st.title("Geographic Buyer Analysis")

    geo_data = segmented_buyers.copy()

    if "country" in geo_data.columns:
        geo_data["country"] = (
            geo_data["country"].fillna("Unknown").astype(str)
        )

    if "region" in geo_data.columns:
        geo_data["region"] = (
            geo_data["region"].fillna("Unknown").astype(str)
        )

    if {"country", "region", "cluster_name"}.issubset(geo_data.columns):
        st.subheader("Buyer Segments by Country and Region")

        regional_segments = (
            geo_data
            .groupby(
                ["country", "region", "cluster_name"],
                dropna=False
            )
            .agg(Buyers=("client_id", "nunique"))
            .reset_index()
        )

        fig = px.bar(
            regional_segments,
            x="region",
            y="Buyers",
            color="cluster_name",
            facet_col="country",
            facet_col_wrap=2,
            barmode="stack",
            title="Buyer Segment Distribution by Region",
            labels={
                "region": "Region",
                "cluster_name": "Buyer Segment"
            }
        )
        st.plotly_chart(fig, use_container_width=True)
        st.dataframe(regional_segments, use_container_width=True)

        # If geographic coordinates exist, map the actual regional locations.
        latitude_col = next(
            (col for col in ["latitude", "lat"] if col in geo_data.columns),
            None
        )
        longitude_col = next(
            (col for col in ["longitude", "lon", "lng"] if col in geo_data.columns),
            None
        )

        if latitude_col and longitude_col:
            st.subheader("Regional Buyer Segment Map")

            map_data = geo_data.copy()
            map_data[latitude_col] = pd.to_numeric(
                map_data[latitude_col], errors="coerce"
            )
            map_data[longitude_col] = pd.to_numeric(
                map_data[longitude_col], errors="coerce"
            )
            map_data = map_data.dropna(
                subset=[latitude_col, longitude_col]
            )

            if not map_data.empty:
                regional_map = (
                    map_data
                    .groupby(
                        [
                            "country", "region", "cluster_name",
                            latitude_col, longitude_col
                        ],
                        dropna=False
                    )
                    .agg(Buyers=("client_id", "nunique"))
                    .reset_index()
                )

                fig = px.scatter_geo(
                    regional_map,
                    lat=latitude_col,
                    lon=longitude_col,
                    color="cluster_name",
                    size="Buyers",
                    hover_name="region",
                    hover_data=["country", "Buyers"],
                    title="Buyer Segments at Regional Coordinates"
                )
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.warning(
                    "Latitude and longitude columns exist, but no valid "
                    "coordinate pairs are available."
                )

        else:
            st.info(
                "The source data contains country and region names but no "
                "latitude/longitude coordinates. The charts above compare "
                "buyer segments by region; the map below shows country-level "
                "locations only. Add regional latitude and longitude columns "
                "for an accurate region-level map."
            )

            country_cluster = (
                geo_data
                .groupby(
                    ["country", "cluster_name"],
                    dropna=False
                )
                .agg(Buyers=("client_id", "nunique"))
                .reset_index()
            )

            country_cluster = country_cluster[
                country_cluster["country"].str.lower() != "unknown"
            ]

            if not country_cluster.empty:
                fig = px.scatter_geo(
                    country_cluster,
                    locations="country",
                    locationmode="country names",
                    color="cluster_name",
                    size="Buyers",
                    hover_name="country",
                    hover_data=["Buyers"],
                    title="Country-Level Map of Buyer Segments"
                )
                st.plotly_chart(fig, use_container_width=True)

    elif "country" in geo_data.columns:
        st.warning(
            "The region or cluster field is missing. Showing country-level "
            "buyer distribution where possible."
        )

        country_data = (
            geo_data.groupby("country", dropna=False)
            .agg(Buyers=("client_id", "nunique"))
            .reset_index()
        )

        fig = px.bar(
            country_data,
            x="country",
            y="Buyers",
            title="Buyer Distribution by Country"
        )
        st.plotly_chart(fig, use_container_width=True)

    else:
        st.warning("Country information is unavailable in the buyer dataset.")

# ============================================================
# 32. MODEL EVALUATION
# ============================================================

elif page == "Model Evaluation":

    st.title("Clustering Model Evaluation")

    silhouette = silhouette_score(
        X_processed,
        cluster_labels
    )

    db_score = davies_bouldin_score(
        X_processed,
        cluster_labels
    )

    ch_score = calinski_harabasz_score(
        X_processed,
        cluster_labels
    )

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Silhouette Score",
        f"{silhouette:.4f}"
    )

    col2.metric(
        "Davies-Bouldin Score",
        f"{db_score:.4f}"
    )

    col3.metric(
        "Calinski-Harabasz Score",
        f"{ch_score:.2f}"
    )

    st.markdown("---")

    st.subheader("Elbow Method")

    elbow_data = pd.DataFrame({

        "Number of Clusters": list(K),

        "Inertia": inertia_values

    })

    fig = px.line(

        elbow_data,

        x="Number of Clusters",

        y="Inertia",

        markers=True,

        title="Elbow Method"

    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    st.subheader("Silhouette Score")

    silhouette_data = pd.DataFrame({

        "Number of Clusters": list(K),

        "Silhouette Score": silhouette_values

    })

    fig = px.line(

        silhouette_data,

        x="Number of Clusters",

        y="Silhouette Score",

        markers=True,

        title="Silhouette Score by Cluster Count"

    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    if hierarchical_labels is not None:

        st.subheader(
            "K-Means vs Hierarchical Clustering"
        )

        comparison = pd.DataFrame({

            "Model": [

                "K-Means",

                "Hierarchical Clustering"

            ],

            "Silhouette Score": [

                silhouette_score(
                    X_processed,
                    cluster_labels
                ),

                silhouette_score(
                    X_processed,
                    hierarchical_labels
                )

            ]

        })

        st.dataframe(
            comparison,
            use_container_width=True
        )

        fig = px.bar(

            comparison,

            x="Model",

            y="Silhouette Score",

            color="Model",

            title="Model Comparison"

        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    else:

        st.info(
            "Hierarchical clustering was skipped because "
            "the dataset contains more than 3,000 records."
        )

# ============================================================
# 33. BUSINESS RECOMMENDATIONS
# ============================================================

elif page == "Business Recommendations":

    st.title("Business Recommendations")

    st.subheader("Buyer Segment Summary")

    segment_summary = (

        segmented_buyers

        .groupby("cluster_name")

        .agg(

            Buyer_Count=("client_id", "nunique")

        )

        .reset_index()

    )

    st.dataframe(
        segment_summary,
        use_container_width=True
    )

    st.markdown("---")

    recommendations = [

        (

            "Buyer Segmentation Overview",

            "Create separate marketing strategies for "
            "different buyer groups identified by clustering."

        ),

        (

            "First-Time Buyers",

            "Provide property selection assistance and "
            "home-loan guidance where acquisition-purpose "
            "data identifies first-time buyers."

        ),

        (

            "Investment Buyers",

            "Use actual investment-purpose, budget and "
            "property purchase information to identify "
            "investment-oriented customers."

        ),

        (

            "Geographical Strategy",

            "Focus market research on regions with "
            "higher buyer concentration."

        ),

        (

            "Customer Satisfaction",

            "Identify low satisfaction scores and "
            "improve the buyer experience."

        ),

        (

            "Financial Intelligence",

            "Integrate purchase price, property value, "
            "rental income and returns to calculate "
            "meaningful investment indicators."

        )

    ]

    for title, description in recommendations:

        st.markdown(
            f"### {title}"
        )

        st.write(
            description
        )

    st.markdown("---")

    st.subheader("Data Limitations")

    st.info(
        "The recommendations depend on the available dataset "
        "fields. Clustering alone does not prove wealth, "
        "investment capacity, profitability or future returns."
    )

# ============================================================
# 34. FOOTER
# ============================================================

st.markdown("---")

st.markdown("""
<div style="text-align:center; padding:15px;">

<h4>PARCL | Real Estate Buyer Intelligence</h4>

<p>
Machine Learning | Customer Analytics |
Market Intelligence | Investment Profiling
</p>

</div>
""", unsafe_allow_html=True)
