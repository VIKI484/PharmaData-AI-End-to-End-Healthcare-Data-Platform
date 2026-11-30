from pathlib import Path

import streamlit as st

from Ingestion.search import search_drug_interventions


st.set_page_config(
    page_title="Clinical Trial Explorer",
    layout="wide",
)

data_dir = Path(__file__).resolve().parent / "data" / "processed"
data_files = sorted(data_dir.glob("clinical_trials_processed_*.jsonl"))

st.title("Clinical Trial Explorer")
st.write("Search for drugs being investigated in clinical studies.")

if not data_files:
    st.error(f"No processed study data found in {data_dir}.")
    st.stop()

data_file = data_files[-1]

phase_options = {
    "All phases": None,
    "Phase 1": "PHASE1",
    "Phase 2": "PHASE2",
    "Phase 3": "PHASE3",
    "Phase 4": "PHASE4",
}

with st.form("search_form"):
    condition = st.text_input(
        "Disease or condition",
        placeholder="For example, breast cancer",
    )
    phase_label = st.selectbox("Study phase", list(phase_options))
    submitted = st.form_submit_button("Search studies")

if submitted:
    if not condition.strip():
        st.warning("Enter a disease or condition to search.")
    else:
        results = search_drug_interventions(
            data_file,
            condition=condition,
            phase=phase_options[phase_label],
            limit=50,
        )

        if not results:
            st.info("No matching drug interventions were found.")
        else:
            st.success(f"Found {len(results)} matching interventions.")

            for result in results:
                st.subheader(
                    f"{result['nct_id']} - {result['brief_title']}"
                )
                st.write(f"**Intervention:** {result['intervention']}")

                if result["description"]:
                    with st.expander("Intervention description"):
                        st.write(result["description"])

                st.markdown(f"[Open source study]({result['source_url']})")
