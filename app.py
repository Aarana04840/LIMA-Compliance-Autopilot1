import streamlit as st
import pandas as pd
import json
import math
from pathlib import Path


@st.cache_data
def load_material_library():
    """Load the illustrative material library supplied for the LIMA prototype."""
    csv_path = Path(__file__).parent / "data" / "materials_library.csv"
    return pd.read_csv(csv_path).fillna("")


try:
    material_library = load_material_library()
    material_library_error = None
except Exception as exc:
    material_library = pd.DataFrame()
    material_library_error = str(exc)


def get_material_pair(material_id):
    """Return (conventional/current record, sustainable alternative) in either direction."""
    if material_library.empty:
        return None, None
    material_id = str(material_id)
    current_matches = material_library[material_library["material_id"].astype(str) == material_id]
    if current_matches.empty:
        return None, None
    current = current_matches.iloc[0]
    linked_id = str(current.get("swap_to", "")).strip()
    if linked_id:
        linked_matches = material_library[material_library["material_id"].astype(str) == linked_id]
        if not linked_matches.empty:
            return current, linked_matches.iloc[0]
    # A user may already have swapped the project material to its alternative.
    reverse_matches = material_library[
        material_library["swap_to"].astype(str).str.strip() == material_id
    ]
    if not reverse_matches.empty:
        return reverse_matches.iloc[0], current
    return current, None


def load_rule_base():
    """Load the editable, specification-derived screening rules."""
    rules_path = Path(__file__).parent / "data" / "rules.json"
    if not rules_path.exists():
        return {}
    with rules_path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


try:
    RULES = load_rule_base()
    rules_error = None
except Exception as exc:
    RULES = {}
    rules_error = str(exc)

st.set_page_config(
    page_title="LIMA | Compliance Autopilot",
    page_icon="🏗️",
    layout="wide"
)

# ---------------------------------------------------------
# DESIGN — external Architecture Studio stylesheet
# ---------------------------------------------------------
def load_css():
    css_path = Path(__file__).parent / "styles.css"
    if css_path.exists():
        css = css_path.read_text(encoding="utf-8")
        st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)
    else:
        st.warning("styles.css was not found. The app is running with Streamlit's default styling.")


load_css()

# ---------------------------------------------------------
# SHARED ILLUSTRATIVE PROJECT DATA
# All sections use the same project and records.
# ---------------------------------------------------------
PROJECT = {
    "name": "Munich Residential Building",
    "framework": "DGNB",
    "stage": "Design"
}

requirements = pd.DataFrame([
    ["Energy Efficiency", "Met", "Energy Performance Report",
     "Energy performance evidence is available."],
    ["Sustainable Materials", "Needs Review",
     "Environmental Product Declarations (EPDs)",
     "Environmental information for selected materials requires review."],
    ["Whole-Life Carbon", "Needs Review", "Whole-Life Carbon Assessment",
     "Whole-life carbon evidence requires further review."],
    ["Water Management", "Met", "Water Management Plan",
     "Supporting water management information is available."],
    ["Indoor Environmental Quality", "Missing Evidence",
     "Indoor Air Quality Report",
     "Supporting evidence has not yet been provided."],
    ["Resource Efficiency", "Met", "Resource Management Plan",
     "Resource management information is available."],
    ["Construction Waste", "Met", "Waste Management Plan",
     "Waste management documentation is available."],
    ["Building Adaptability", "Met", "Design Documentation",
     "Relevant design documentation is available."],
    ["Site Sustainability", "Met", "Site Assessment",
     "Site assessment information is available."],
    ["Circular Economy", "Needs Review", "Material Reuse Strategy",
     "Evidence of material reuse requires further review."],
    ["Energy Monitoring", "Met", "Energy Monitoring Concept",
     "The monitoring concept is available."],
    ["Environmental Impact", "Met", "Environmental Assessment",
     "Environmental assessment information is available."]
], columns=["Requirement", "Status", "Supporting Evidence", "Assessment Notes"])

documents = pd.DataFrame([
    ["Energy Performance Report", "Energy", "Available", "Energy Efficiency"],
    ["Water Management Plan", "Water", "Available", "Water Management"],
    ["Resource Management Plan", "Resources", "Available", "Resource Efficiency"],
    ["Waste Management Plan", "Waste", "Available", "Construction Waste"],
    ["Design Documentation", "Design", "Available", "Building Adaptability"],
    ["Site Assessment", "Site", "Available", "Site Sustainability"],
    ["Energy Monitoring Concept", "Energy", "Available", "Energy Monitoring"],
    ["Environmental Assessment", "Environment", "Available", "Environmental Impact"],
    ["Environmental Product Declarations (EPDs)", "Materials", "Missing", "Sustainable Materials"],
    ["Whole-Life Carbon Assessment", "Carbon", "Missing", "Whole-Life Carbon"],
    ["Indoor Air Quality Report", "Indoor Environment", "Missing", "Indoor Environmental Quality"],
    ["Material Reuse Strategy", "Circularity", "Missing", "Circular Economy"]
], columns=["Document", "Category", "Status", "Related Requirement"])

projects = pd.DataFrame([
    ["Munich Residential Building", "DGNB", "Design", "In Review"],
    ["Berlin Office Development", "QNG", "Planning", "In Progress"],
    ["Hamburg Green Housing", "DGNB", "Construction", "Needs Attention"],
    ["Frankfurt Commercial Building", "EPBD", "Design", "In Review"]
], columns=["Project", "Framework", "Stage", "Status"])

# Illustrative relationships between materials, requirements and evidence.
material_catalog = {
    "Conventional Concrete (CEM I)": {
        "category": "Concrete",
        "requirement": "Sustainable Materials",
        "document": "Environmental Product Declarations (EPDs)",
        "alternative": "Low-carbon Concrete",
        "reason": "A lower-carbon alternative could be explored, subject to verified EPD and technical data."
    },
    "Mineral Wool Insulation": {
        "category": "Insulation",
        "requirement": "Sustainable Materials",
        "document": "Environmental Product Declarations (EPDs)",
        "alternative": "Wood Fibre Insulation",
        "reason": "A renewable-material alternative could be explored, subject to thermal, fire and moisture-performance checks."
    },
    "Standard Double-Glazed Windows": {
        "category": "Windows",
        "requirement": "Energy Efficiency",
        "document": "Energy Performance Report",
        "alternative": "High-performance Triple-Glazed Windows",
        "reason": "A higher-performance option could be explored, subject to project-specific energy, cost and technical checks."
    },
    "Conventional Flooring": {
        "category": "Flooring",
        "requirement": "Circular Economy",
        "document": "Material Reuse Strategy",
        "alternative": "Recycled-content Flooring",
        "reason": "A recycled-content option could be explored, subject to product composition and technical verification."
    }
}

# Fictional supplier data for testing the willingness-to-pay assumption.
# All prices, CO2 values, suppliers and delivery estimates are illustrative.
supplier_data = pd.DataFrame([
    ["Low-carbon Concrete", "GreenBuild Materials", "€142 / m³", "180 kg CO₂ / m³", "2–3 weeks", "EPD available", "To be reviewed"],
    ["Low-carbon Concrete", "EcoConcrete GmbH", "€158 / m³", "145 kg CO₂ / m³", "3–4 weeks", "EPD available", "To be reviewed"],
    ["Low-carbon Concrete", "EcoMaterials", "€151 / m³", "160 kg CO₂ / m³", "2 weeks", "EPD available", "To be reviewed"],
    ["Wood Fibre Insulation", "NaturDämm", "€34 / m²", "Low (illustrative)", "1–2 weeks", "EPD available", "To be reviewed"],
    ["Wood Fibre Insulation", "BioBuild Supply", "€39 / m²", "Very low (illustrative)", "2–3 weeks", "EPD available", "To be reviewed"],
    ["Wood Fibre Insulation", "EcoPanel GmbH", "€36 / m²", "Low (illustrative)", "2 weeks", "EPD available", "To be reviewed"],
    ["Triple-Glazed Windows", "Alpine Window Co.", "€420 / unit", "Low (illustrative)", "5–6 weeks", "Technical data available", "To be reviewed"],
    ["Triple-Glazed Windows", "NordFenster", "€465 / unit", "Very low (illustrative)", "4–5 weeks", "Technical data available", "To be reviewed"],
    ["Triple-Glazed Windows", "EcoWindow GmbH", "€445 / unit", "Low (illustrative)", "4 weeks", "Technical data available", "To be reviewed"],
], columns=[
    "Material", "Illustrative Supplier", "Illustrative Price",
    "CO₂ Profile", "Estimated Delivery", "Documentation", "Technical Check"
])

# ---------------------------------------------------------
# COUNTS USED ACROSS THE APP
# ---------------------------------------------------------
met_count = int((requirements.Status == "Met").sum())
review_count = int((requirements.Status == "Needs Review").sum())
missing_count = int((requirements.Status == "Missing Evidence").sum())
available_count = int((documents.Status == "Available").sum())
missing_documents_count = int((documents.Status == "Missing").sum())
document_coverage = available_count / len(documents)

# Session state for user-entered materials and assessment results.
if "custom_materials" not in st.session_state:
    st.session_state.custom_materials = []

if "assessment_results" not in st.session_state:
    st.session_state.assessment_results = None

if "supplier_material" not in st.session_state:
    st.session_state.supplier_material = "Low-carbon Concrete"

# ---------------------------------------------------------
# SIDEBAR NAVIGATION
# ---------------------------------------------------------
with st.sidebar:
    st.markdown("## 🏗️ LIMA")
    st.markdown("**COMPLIANCE AUTOPILOT**")
    st.caption("Sustainable Construction")
    st.divider()
    page = st.radio(
        "WORKSPACE",
        [
            "Dashboard",
            "Projects",
            "Compliance Checker",
            "Documentation",
            "Material Assessment",
            "Supplier Comparison",
            "Decision Reports",
            "Reports"
        ]
    )
    st.divider()
    st.caption("LIMA · STARTUP LAUNCHPAD")
    st.caption("MODULE 04 · INTEGRATED PROTOTYPE")

# ---------------------------------------------------------
# SHARED WORKFLOW GUIDE
# ---------------------------------------------------------
if page in ["Material Assessment", "Supplier Comparison", "Decision Reports"]:
    workflow_steps = ["Material Assessment", "Supplier Comparison", "Decision Reports"]
    active_step = workflow_steps.index(page) + 1
    st.markdown(
        "<div class='lima-workflow'>"
        "<div class='lima-workflow-label'>PROJECT WORKFLOW</div>"
        + "".join(
            f"<div class='lima-workflow-step {('active' if i + 1 == active_step else 'done' if i + 1 < active_step else '')}'>"
            f"<span>{i + 1}</span>{label}</div>"
            for i, label in enumerate(workflow_steps)
        )
        + "</div>",
        unsafe_allow_html=True,
    )
    st.caption("The same project material list is carried through all three stages. Save changes before moving to the next section.")

# ---------------------------------------------------------
# DASHBOARD
# ---------------------------------------------------------
if page == "Dashboard":
    st.title("Project Compliance Overview")
    st.markdown(
        '<p class="subtitle">Monitor sustainability requirements, '
        'evaluate material choices and identify missing evidence.</p>',
        unsafe_allow_html=True
    )

    st.markdown("### Project Information")
    a, b, c = st.columns(3)
    a.write(f"**Project Name**\n\n{PROJECT['name']}")
    b.write(f"**Assessment Framework**\n\n{PROJECT['framework']}")
    c.write(f"**Project Stage**\n\n{PROJECT['stage']}")

    st.divider()
    st.markdown("### Sustainability Assessment")
    a, b, c, d = st.columns(4)
    a.metric("Requirements Assessed", len(requirements))
    b.metric("Requirements Met", met_count)
    c.metric("Needs Review", review_count)
    d.metric("Missing Evidence", missing_count)

    left, right = st.columns([1.5, 1])
    with left:
        st.markdown("### Requirement Overview")
        st.dataframe(
            requirements[["Requirement", "Status"]],
            use_container_width=True,
            hide_index=True
        )
    with right:
        st.markdown("### Documentation Status")
        st.metric("Documents Available", f"{available_count} / {len(documents)}")
        st.progress(document_coverage)
        st.caption(f"{document_coverage:.0%} documentation availability")
        st.warning(f"{missing_documents_count} supporting documents are missing.")

    st.divider()
    left, right = st.columns(2)
    with left:
        st.markdown("### Requirements Requiring Attention")
        for _, r in requirements[requirements.Status != "Met"].iterrows():
            if r.Status == "Needs Review":
                st.warning(r.Requirement)
            else:
                st.error(r.Requirement)
    with right:
        st.markdown("### Missing Documentation")
        for name in documents[documents.Status == "Missing"].Document:
            st.error(name)

# ---------------------------------------------------------
# PROJECTS
# ---------------------------------------------------------
elif page == "Projects":
    st.title("Construction Projects")
    st.markdown(
        '<p class="subtitle">Overview of construction projects under sustainability assessment.</p>',
        unsafe_allow_html=True
    )
    st.dataframe(projects, use_container_width=True, hide_index=True)
    st.info("Illustrative project portfolio. Project information is provided for demonstration purposes.")

# ---------------------------------------------------------
# COMPLIANCE CHECKER
# ---------------------------------------------------------
elif page == "Compliance Checker":
    st.title("Sustainability Compliance Checker")
    st.markdown(
        '<p class="subtitle">Review sustainability requirements and their supporting evidence.</p>',
        unsafe_allow_html=True
    )
    a, b, c = st.columns(3)
    a.info(f"**Project**\n\n{PROJECT['name']}")
    b.info(f"**Framework**\n\n{PROJECT['framework']}")
    c.info(f"**Stage**\n\n{PROJECT['stage']}")
    st.divider()

    for _, r in requirements.iterrows():
        with st.container(border=True):
            left, right = st.columns([3, 1])
            with left:
                st.markdown(f"**{r.Requirement}**")
                st.caption(f"Supporting evidence: {r['Supporting Evidence']}")
                st.caption(r["Assessment Notes"])
            with right:
                if r.Status == "Met":
                    st.success("Met")
                elif r.Status == "Needs Review":
                    st.warning("Needs Review")
                else:
                    st.error("Missing Evidence")
    st.caption("Illustrative assessment only. This is not an official DGNB assessment or certification.")

# ---------------------------------------------------------
# DOCUMENTATION
# ---------------------------------------------------------
elif page == "Documentation":
    st.title("Documentation Centre")
    st.markdown(
        '<p class="subtitle">Track supporting documentation and identify evidence that may still be required.</p>',
        unsafe_allow_html=True
    )
    a, b, c = st.columns(3)
    a.metric("Total Documents", len(documents))
    b.metric("Available", available_count)
    c.metric("Missing", missing_documents_count)
    st.progress(document_coverage)
    st.caption(f"{document_coverage:.0%} of illustrative supporting documentation is available.")

    st.divider()
    a, b = st.columns(2)
    status_filter = a.selectbox("Document Status", ["All Documents", "Available", "Missing"])
    category_filter = b.selectbox(
        "Document Category",
        ["All Categories"] + sorted(documents.Category.unique())
    )
    filtered = documents.copy()
    if status_filter != "All Documents":
        filtered = filtered[filtered.Status == status_filter]
    if category_filter != "All Categories":
        filtered = filtered[filtered.Category == category_filter]
    st.dataframe(filtered, use_container_width=True, hide_index=True)

    st.divider()
    st.markdown("### Outstanding Documentation")
    for _, r in documents[documents.Status == "Missing"].iterrows():
        with st.container(border=True):
            st.markdown(f"**{r.Document}**")
            st.caption(f"Related requirement: {r['Related Requirement']}")
            st.error("Missing")

# ---------------------------------------------------------
# ASSUMPTION 1 — DESIRABILITY: MATERIAL ASSESSMENT
# ---------------------------------------------------------
elif page == "Material Assessment":
    st.title("Material Assessment")
    st.markdown(
        '<p class="subtitle">Explore materials from the LIMA library, compare conventional '
        'options with potential sustainable alternatives and identify information that still needs verification.</p>',
        unsafe_allow_html=True
    )
    st.info(
        "Prototype for Assumption 1 — Desirability. Material information is retrieved from "
        "the supplied CSV library. Cost and carbon levels are relative categories, not verified calculations."
    )
    st.markdown("**Connected workflow:** 1. Material Assessment → 2. Supplier Comparison → 3. Decision Reports. Your project material list is shared across all three areas.")

    # Project setup is kept on the same Material Assessment page.
    if "a1_project_setup" not in st.session_state:
        st.session_state["a1_project_setup"] = {
            "project_name": PROJECT["name"],
            "building_type": "Residential",
            "project_type": "New build",
            "location": "Munich",
            "nrf_area": 2000.0,
            "plot_owner": "Private",
            "energy_standard": "Not assessed",
            "hoai_phase": "LPH 3 — Design",
            "frameworks": ["KFN 297/298", "QNG", "DGNB"],
        }

    current_setup = st.session_state["a1_project_setup"]

    st.markdown("### 1. Project setup")
    st.caption(
        "Define the project context first. These details help frame the material review; "
        "they do not generate an official compliance result."
    )

    with st.form("a1_project_setup_form"):
        setup_col1, setup_col2, setup_col3 = st.columns(3)
        with setup_col1:
            project_name_input = st.text_input(
                "Project name",
                value=current_setup["project_name"],
            )
            building_type_input = st.selectbox(
                "Building type",
                ["Residential", "Non-residential"],
                index=["Residential", "Non-residential"].index(current_setup["building_type"]),
            )
        with setup_col2:
            project_type_input = st.selectbox(
                "Project type",
                ["New build", "Retrofit"],
                index=["New build", "Retrofit"].index(current_setup["project_type"]),
            )
            location_input = st.text_input(
                "Project location",
                value=current_setup["location"],
            )
        with setup_col3:
            nrf_area_input = st.number_input(
                "NRF floor area (m²)",
                min_value=1.0,
                value=float(current_setup["nrf_area"]),
                step=50.0,
            )
            plot_owner_input = st.selectbox(
                "Plot owner",
                ["Private", "City"],
                index=["Private", "City"].index(current_setup["plot_owner"]),
            )
            energy_standard_options = ["Not assessed", "EH40", "EH55 (temporary transition through 31 Dec 2026)", "Other / project-specific"]
            energy_standard_input = st.selectbox(
                "Energy standard (KFN context)",
                energy_standard_options,
                index=energy_standard_options.index(current_setup.get("energy_standard", "Not assessed")),
            )

        setup_col4, setup_col5 = st.columns(2)
        with setup_col4:
            hoai_options = [
                "LPH 2 — Concept",
                "LPH 3 — Design",
                "LPH 5 — Detail",
                "LPH 6 — Tender",
            ]
            hoai_phase_input = st.selectbox(
                "HOAI work stage",
                hoai_options,
                index=hoai_options.index(current_setup["hoai_phase"]),
            )
        with setup_col5:
            framework_options = ["KFN 297/298", "QNG", "DGNB", "EPBD disclosure"]
            frameworks_input = st.multiselect(
                "Target frameworks to review",
                framework_options,
                default=current_setup["frameworks"],
                placeholder="Select target frameworks",
            )

        setup_submitted = st.form_submit_button(
            "Save project setup",
            type="primary",
            use_container_width=True,
        )

        if setup_submitted:
            if not project_name_input.strip():
                st.error("Please enter a project name.")
            elif not location_input.strip():
                st.error("Please enter a project location.")
            elif not frameworks_input:
                st.error("Please select at least one target framework.")
            else:
                st.session_state["a1_project_setup"] = {
                    "project_name": project_name_input.strip(),
                    "building_type": building_type_input,
                    "project_type": project_type_input,
                    "location": location_input.strip(),
                    "nrf_area": float(nrf_area_input),
                    "plot_owner": plot_owner_input,
                    "energy_standard": energy_standard_input,
                    "hoai_phase": hoai_phase_input,
                    "frameworks": frameworks_input,
                }
                st.success("Project setup saved for this session.")
                current_setup = st.session_state["a1_project_setup"]

    current_setup = st.session_state["a1_project_setup"]
    setup_a, setup_b, setup_c = st.columns(3)
    setup_a.info(f"**Project**\n\n{current_setup['project_name']}")
    setup_b.info(
        f"**Building context**\n\n{current_setup['building_type']} · "
        f"{current_setup['project_type']} · {current_setup['nrf_area']:,.0f} m² NRF"
    )
    setup_c.info(
        f"**Design & targets**\n\n{current_setup['hoai_phase']} · "
        f"{current_setup['plot_owner']} plot · {current_setup.get('energy_standard', 'Not assessed')}"
    )
    st.caption(
        f"Location: {current_setup['location']} · Target frameworks: "
        f"{', '.join(current_setup['frameworks'])}"
    )
    st.divider()

    if rules_error:
        st.warning(f"The editable rule base could not be loaded; documented default screening values are used. Details: {rules_error}")

    if material_library_error or material_library.empty:
        st.error("The material library could not be loaded.")
        st.code("Expected file: data/materials_library.csv")
        if material_library_error:
            st.caption(material_library_error)
    else:
        st.markdown("### 2. Explore the material library")
        st.caption(f"{len(material_library)} illustrative material records loaded from the CSV library.")

        elements = sorted(material_library["element"].astype(str).unique().tolist())
        selected_element = st.selectbox(
            "Select a building element",
            elements,
            key="library_building_element"
        )
        element_materials = material_library[
            material_library["element"].astype(str) == selected_element
        ].copy()
        element_materials = element_materials.sort_values(["type", "name"])

        material_options = element_materials["material_id"].astype(str).tolist()
        # Keep the material selector empty when a building element changes.
        # Users explicitly choose one or more materials from the dropdown.
        selected_ids = st.multiselect(
            "Select material(s) to assess",
            options=material_options,
            placeholder="Choose options",
            format_func=lambda mid: str(material_library.loc[material_library.material_id == mid, "name"].iloc[0]),
            # A separate key per building element starts each category with
            # an empty selection rather than preselecting the first material.
            key=f"library_selected_material_ids_{selected_element}"
        )

        with st.expander("＋ Add a material not listed in the library"):
            with st.form("add_material_form", clear_on_submit=True):
                new_name = st.text_input("Material name", placeholder="e.g. Recycled steel")
                new_category = st.selectbox(
                    "Material category",
                    ["Concrete", "Insulation", "Windows", "Flooring", "Steel", "Timber", "Other"]
                )
                epd_status = st.selectbox(
                    "Do you have an Environmental Product Declaration (EPD)?",
                    ["Yes", "No", "Not sure"]
                )
                submitted = st.form_submit_button("Add material")
                if submitted:
                    if new_name.strip():
                        st.session_state.custom_materials.append({
                            "name": new_name.strip(),
                            "category": new_category,
                            "epd": epd_status
                        })
                        st.success(f"{new_name.strip()} added to your project.")
                    else:
                        st.warning("Please enter a material name.")

        if st.session_state.custom_materials:
            st.markdown("#### Materials added manually")
            custom_df = pd.DataFrame(st.session_state.custom_materials)
            custom_df.columns = ["Material", "Category", "EPD Availability"]
            st.dataframe(custom_df, use_container_width=True, hide_index=True)

        st.divider()
        st.markdown("### 3. Material information and alternatives")
        if not selected_ids:
            st.warning("Select at least one material to view its information.")
        else:
            for material_id in selected_ids:
                selected_row = material_library[
                    material_library["material_id"].astype(str) == material_id
                ].iloc[0]
                pair_base, pair_alternative = get_material_pair(material_id)
                alternative_row = pair_alternative

                with st.container(border=True):
                    st.markdown(f"#### {selected_row['name']}")
                    st.caption(
                        f"Material ID: {material_id} · DIN 276 group: {selected_row['din276_group']} · "
                        f"Type: {selected_row['type']}"
                    )
                    metric_cols = st.columns(3)
                    metric_cols[0].metric("Relative cost level", str(selected_row["cost_level"]) or "Not provided")
                    metric_cols[1].metric("Relative carbon level", str(selected_row["carbon_level"]) or "Not provided")
                    metric_cols[2].metric("Service life", f"{selected_row['service_life_years']} years" if str(selected_row["service_life_years"]).strip() else "Not provided")

                    details_left, details_right = st.columns(2)
                    with details_left:
                        st.markdown("**Potential watch-outs**")
                        st.write(str(selected_row["watch_outs"]) or "No watch-outs listed in the library.")
                        st.markdown("**Technical note**")
                        st.write(str(selected_row["technical_note"]) or "No technical note provided in the library.")
                        with st.expander("Technical information to request before specification"):
                            st.write("Ask the manufacturer or supplier for the information relevant to this product and building element:")
                            st.markdown("- Fire classification / reaction to fire")
                            st.markdown("- Thermal performance (e.g. U-value or lambda value, where relevant)")
                            st.markdown("- Acoustic performance and build-up thickness, where relevant")
                            st.markdown("- Structural / load-bearing data and installation requirements, where relevant")
                            st.markdown("- Moisture resistance, durability and maintenance requirements")
                            st.markdown("- Product-specific EPD, declaration of performance and applicable test certificates")
                    with details_right:
                        st.markdown("**Environmental and documentation data**")
                        st.write(f"Data source: {selected_row['data_source'] or 'Not specified'}")
                        st.write(f"EPD ID: {selected_row['epd_id'] or 'Not provided'}")
                        st.write(f"GWP A1–A3: {selected_row['gwp_a1a3_per_unit'] or 'Not available'} {selected_row['unit']}")
                        st.write(f"Pollutant status: {selected_row['pollutant_status'] or 'Not provided'}")

                    st.divider()
                    st.markdown("**Potential alternative from the library**")
                    if alternative_row is not None:
                        alt_left, alt_right = st.columns(2)
                        with alt_left:
                            st.markdown(f"**{alternative_row['name']}**")
                            st.caption(f"Material ID: {alternative_row['material_id']}")
                            st.write(f"Relative cost: {alternative_row['cost_level'] or 'Not provided'}")
                            st.write(f"Relative carbon: {alternative_row['carbon_level'] or 'Not provided'}")
                        with alt_right:
                            st.markdown("**Technical considerations**")
                            st.write(str(alternative_row["technical_note"]) or "No technical note provided in the library.")
                            st.markdown("**Data source**")
                            st.write(str(alternative_row["data_source"]) or "Not specified")
                        st.info("This is a suggested alternative recorded in the supplied library, not an automatic technical approval.")
                    else:
                        st.warning("No linked alternative is recorded for this material in the CSV library.")

        st.divider()
        st.markdown("### 4. Project material list")
        st.write(
            "Build the project's material schedule by adding materials from the library, "
            "entering quantities and units, or uploading a project-items CSV. Quantities "
            "are required before project-level carbon screening can be calculated."
        )

        if "a1_project_items" not in st.session_state:
            st.session_state["a1_project_items"] = pd.DataFrame(columns=[
                "material_id", "din276_group", "building_element", "quantity", "unit", "hoai_phase",
                "gwp_a1a3_per_unit", "gwp_data_source", "epd_id", "pollutant_status", "labels"
            ])

        project_items = st.session_state["a1_project_items"].copy()
        if selected_ids and st.button("＋ Add selected library materials to project", key="a1_add_selected_materials", type="primary"):
            existing_ids = set(project_items["material_id"].astype(str).tolist()) if not project_items.empty else set()
            new_rows = []
            for selected_id in selected_ids:
                if str(selected_id) in existing_ids:
                    continue
                selected_record = material_library[material_library.material_id.astype(str) == str(selected_id)].iloc[0]
                new_rows.append({
                    "material_id": str(selected_id),
                    "din276_group": str(selected_record.get("din276_group", "")),
                    "building_element": str(selected_record.get("element", "")),
                    "quantity": 1.0,
                    "unit": str(selected_record.get("unit", "")),
                    "hoai_phase": current_setup["hoai_phase"],
                    "gwp_a1a3_per_unit": pd.to_numeric(selected_record.get("gwp_a1a3_per_unit", ""), errors="coerce"),
                    "gwp_data_source": str(selected_record.get("data_source", "")),
                    "epd_id": str(selected_record.get("epd_id", "")),
                    "pollutant_status": str(selected_record.get("pollutant_status", "")),
                    "labels": str(selected_record.get("labels", "")),
                })
            if new_rows:
                st.session_state["a1_project_items"] = pd.concat([project_items, pd.DataFrame(new_rows)], ignore_index=True)
                st.session_state.pop("a1_project_items_editor", None)
                st.success(f"Added {len(new_rows)} material(s). Review and edit the quantities in the project list below.")
                st.rerun()
            else:
                st.info("The selected materials are already in the project list.")
        add_col1, add_col2, add_col3 = st.columns([2, 1, 1])
        with add_col1:
            add_material_id = st.selectbox(
                "Material to add", material_library["material_id"].astype(str).tolist(),
                format_func=lambda mid: str(material_library.loc[material_library.material_id.astype(str) == mid, "name"].iloc[0]),
                key="a1_add_material_id"
            )
        with add_col2:
            add_quantity = st.number_input("Quantity", min_value=0.0, value=1.0, step=1.0, key="a1_add_quantity")
        with add_col3:
            add_unit = str(material_library.loc[material_library.material_id.astype(str) == add_material_id, "unit"].iloc[0])
            st.text_input("Library unit", value=add_unit or "unit", disabled=True, key="a1_add_unit_display")
        if st.button("＋ Add material to project", key="a1_add_project_material", type="primary"):
            add_row = material_library[material_library.material_id.astype(str) == add_material_id].iloc[0]
            new_item = {
                "material_id": add_material_id,
                "din276_group": str(add_row.get("din276_group", "")),
                "building_element": str(add_row.get("element", "")),
                "quantity": float(add_quantity),
                "unit": str(add_row.get("unit", "")),
                "hoai_phase": current_setup["hoai_phase"],
                "gwp_a1a3_per_unit": pd.to_numeric(add_row.get("gwp_a1a3_per_unit", ""), errors="coerce"),
                "gwp_data_source": str(add_row.get("data_source", "")),
                "epd_id": str(add_row.get("epd_id", "")),
                "pollutant_status": str(add_row.get("pollutant_status", "")),
                "labels": str(add_row.get("labels", "")),
            }
            # Avoid accidental duplicate lines when the same material is added
            # through both the multi-select and single-material controls.
            same_line = (
                project_items["material_id"].astype(str).eq(str(add_material_id))
                & project_items["building_element"].astype(str).eq(str(new_item["building_element"]))
                & project_items["unit"].astype(str).eq(str(new_item["unit"]))
            ) if not project_items.empty else pd.Series(dtype=bool)
            if not project_items.empty and same_line.any():
                first_index = project_items.index[same_line][0]
                project_items.loc[first_index, "quantity"] = (
                    pd.to_numeric(project_items.loc[first_index, "quantity"], errors="coerce")
                    + float(add_quantity)
                )
                st.session_state["a1_project_items"] = project_items
                st.success("This material was already in the project list. Its quantity has been updated instead of creating a duplicate row.")
            else:
                st.session_state["a1_project_items"] = pd.concat(
                    [project_items, pd.DataFrame([new_item])], ignore_index=True
                )
                st.success("Material added to the project list.")
            st.session_state.pop("a1_project_items_editor", None)
            st.rerun()

        upload_items = st.file_uploader(
            "Or upload project_items.csv", type=["csv"], key="a1_project_items_upload",
            help="Required: material_id, quantity. Optional: din276_group, building_element, unit, hoai_phase, gwp_a1a3_per_unit, gwp_data_source, epd_id, pollutant_status, labels."
        )
        if upload_items is not None:
            try:
                uploaded_df = pd.read_csv(upload_items).fillna("")
                if not {"material_id", "quantity"}.issubset(uploaded_df.columns):
                    st.error("CSV must contain material_id and quantity columns.")
                else:
                    uploaded_df["material_id"] = uploaded_df["material_id"].astype(str)
                    valid_ids = set(material_library["material_id"].astype(str))
                    unknown_ids = sorted(set(uploaded_df["material_id"]) - valid_ids)
                    if unknown_ids:
                        st.error("Unknown material_id values: " + ", ".join(unknown_ids))
                    else:
                        optional_defaults = {
                            "din276_group": "", "building_element": "", "unit": "", "hoai_phase": current_setup["hoai_phase"],
                            "gwp_a1a3_per_unit": "", "gwp_data_source": "", "epd_id": "",
                            "pollutant_status": "", "labels": ""
                        }
                        for col, default in optional_defaults.items():
                            if col not in uploaded_df.columns:
                                uploaded_df[col] = default
                        for idx, item in uploaded_df.iterrows():
                            librow = material_library[material_library.material_id.astype(str) == str(item["material_id"])].iloc[0]
                            if not str(item["din276_group"]).strip():
                                uploaded_df.at[idx, "din276_group"] = librow["din276_group"]
                            if not str(item["building_element"]).strip():
                                uploaded_df.at[idx, "building_element"] = librow["element"]
                            if not str(item["unit"]).strip():
                                uploaded_df.at[idx, "unit"] = librow["unit"]
                            # Fill blank project-level evidence fields from the library, without inventing data.
                            for project_col, library_col in [("gwp_a1a3_per_unit", "gwp_a1a3_per_unit"), ("gwp_data_source", "data_source"), ("epd_id", "epd_id"), ("pollutant_status", "pollutant_status"), ("labels", "labels")]:
                                if not str(uploaded_df.at[idx, project_col]).strip():
                                    uploaded_df.at[idx, project_col] = librow.get(library_col, "")
                        st.session_state["a1_project_items"] = uploaded_df[["material_id", "din276_group", "building_element", "quantity", "unit", "hoai_phase", "gwp_a1a3_per_unit", "gwp_data_source", "epd_id", "pollutant_status", "labels"]].copy()
                        st.session_state.pop("a1_project_items_editor", None)
                        st.success(f"Loaded {len(uploaded_df)} project material rows.")
                        st.rerun()
            except Exception as exc:
                st.error(f"Could not read the project-items CSV: {exc}")

        project_items = st.session_state["a1_project_items"].copy()
        # Backward-compatible defaults for project rows created by earlier app versions.
        for col, default in [("din276_group", ""), ("gwp_a1a3_per_unit", ""), ("gwp_data_source", ""), ("epd_id", ""), ("pollutant_status", ""), ("labels", "")]:
            if col not in project_items.columns:
                project_items[col] = default
        if not project_items.empty:
            project_items["material_id"] = project_items["material_id"].astype(str)
            project_items["quantity"] = pd.to_numeric(project_items["quantity"], errors="coerce").fillna(0.0)
            project_items["Material"] = project_items["material_id"].map(
                material_library.set_index(material_library.material_id.astype(str))["name"].to_dict()
            )
            display_items = project_items[["material_id", "Material", "din276_group", "building_element", "quantity", "unit", "hoai_phase", "gwp_a1a3_per_unit", "gwp_data_source", "epd_id", "pollutant_status", "labels"]].copy()
            original_item_ids = project_items["material_id"].astype(str).tolist()
            edited_items = st.data_editor(
                display_items,
                use_container_width=True,
                hide_index=True,
                num_rows="dynamic",
                disabled=["Material"],
                column_config={
                    "material_id": st.column_config.SelectboxColumn("Material ID", options=material_library["material_id"].astype(str).tolist(), required=True),
                    "Material": st.column_config.TextColumn("Material name"),
                    "din276_group": st.column_config.TextColumn("DIN 276 group"),
                    "building_element": st.column_config.TextColumn("Building element"),
                    "quantity": st.column_config.NumberColumn("Quantity", min_value=0.0, step=1.0, required=True),
                    "unit": st.column_config.TextColumn("Unit"),
                    "hoai_phase": st.column_config.TextColumn("HOAI phase"),
                    "gwp_a1a3_per_unit": st.column_config.NumberColumn("GWP A1–A3 / unit", min_value=0.0, format="%.4f", help="Enter only a value supported by an EPD or traceable ÖKOBAUDAT dataset."),
                    "gwp_data_source": st.column_config.TextColumn("GWP source", help="For example, ÖKOBAUDAT dataset name/version or EPD reference. Do not enter an unverified estimate."),
                    "epd_id": st.column_config.TextColumn("EPD ID"),
                    "pollutant_status": st.column_config.SelectboxColumn("Pollutant status", options=["", "green", "amber", "red", "unknown"]),
                    "labels": st.column_config.TextColumn("Labels / test evidence"),
                },
                key="a1_project_items_editor"
            )
            # Keep the linked library fields synchronized if a material ID is edited or a new row is added.
            for edited_index, edited_row in edited_items.iterrows():
                new_material_id = str(edited_row.get("material_id", ""))
                old_material_id = original_item_ids[edited_index] if edited_index < len(original_item_ids) else ""
                if new_material_id and new_material_id != old_material_id:
                    linked_material = material_library[material_library.material_id.astype(str) == new_material_id]
                    if not linked_material.empty:
                        linked_material = linked_material.iloc[0]
                        for target_col, library_col in [("din276_group", "din276_group"), ("building_element", "element"), ("unit", "unit"), ("gwp_a1a3_per_unit", "gwp_a1a3_per_unit"), ("gwp_data_source", "data_source"), ("epd_id", "epd_id"), ("pollutant_status", "pollutant_status"), ("labels", "labels")]:
                            edited_items.at[edited_index, target_col] = linked_material.get(library_col, "")
            edited_items["Material"] = edited_items["material_id"].astype(str).map(
                material_library.set_index(material_library.material_id.astype(str))["name"].to_dict()
            )
            st.session_state["a1_project_items"] = edited_items[["material_id", "din276_group", "building_element", "quantity", "unit", "hoai_phase", "gwp_a1a3_per_unit", "gwp_data_source", "epd_id", "pollutant_status", "labels"]].copy()
            project_items = st.session_state["a1_project_items"].copy()
            if st.button("Clear project material list", key="a1_clear_project_items"):
                st.session_state["a1_project_items"] = pd.DataFrame(columns=["material_id", "din276_group", "building_element", "quantity", "unit", "hoai_phase", "gwp_a1a3_per_unit", "gwp_data_source", "epd_id", "pollutant_status", "labels"])
                st.session_state.pop("a1_project_items_editor", None)
                st.rerun()
        else:
            st.info("Your project material list is empty. Add a material above or upload a project-items CSV.")

        st.divider()
        st.markdown("### 5. Embodied carbon assessment")
        st.caption("A1–A3 screening estimate over a 50-year reference period. Results are only calculated for rows with numeric GWP values and traceable data sources.")
        reference_years = 50
        carbon_rows = []
        missing_carbon_rows = []
        if not project_items.empty:
            for _, item in project_items.iterrows():
                mid = str(item.get("material_id", ""))
                lib_match = material_library[material_library.material_id.astype(str) == mid]
                if lib_match.empty:
                    continue
                material = lib_match.iloc[0]
                qty = pd.to_numeric(item.get("quantity", 0), errors="coerce")
                item_gwp = item.get("gwp_a1a3_per_unit", "")
                gwp = pd.to_numeric(item_gwp, errors="coerce")
                if pd.isna(gwp):
                    gwp = pd.to_numeric(material.get("gwp_a1a3_per_unit", ""), errors="coerce")
                item_source = str(item.get("gwp_data_source", "")).strip()
                source_text = item_source if item_source and "to fill" not in item_source.lower() else str(material.get("data_source", "")).strip()
                source_ok = bool(source_text) and "to fill" not in source_text.lower() and "placeholder" not in source_text.lower()
                life = pd.to_numeric(material.get("service_life_years", ""), errors="coerce")
                if pd.isna(qty) or qty <= 0:
                    missing_carbon_rows.append({"Material": material["name"], "Reason": "Enter a quantity greater than zero."})
                    continue
                if pd.isna(gwp) or float(gwp) < 0 or not source_ok:
                    missing_carbon_rows.append({"Material": material["name"], "Reason": "Numeric GWP A1–A3 and a traceable data source are required."})
                    continue
                replacements = max(0, math.ceil(reference_years / float(life)) - 1) if pd.notna(life) and life > 0 else 0
                total_gwp = float(qty) * float(gwp) * (1 + replacements)
                carbon_rows.append({
                    "Material ID": mid,
                    "Material": material["name"],
                    "Building element": item.get("building_element", material["element"]),
                    "Quantity": float(qty),
                    "Unit": item.get("unit", material["unit"]),
                    "GWP A1–A3 per unit": float(gwp),
                    "Service life (years)": float(life) if pd.notna(life) else None,
                    "Replacements in 50 years": replacements,
                    "Estimated total GWP (kg CO₂e)": total_gwp,
                })

        if carbon_rows:
            carbon_df = pd.DataFrame(carbon_rows)
            total_project_gwp = float(carbon_df["Estimated total GWP (kg CO₂e)"].sum())
            embodied_per_m2_year = total_project_gwp / float(current_setup["nrf_area"]) / reference_years
            ca, cb, cc = st.columns(3)
            ca.metric("Estimated A1–A3 total", f"{total_project_gwp:,.1f} kg CO₂e")
            cb.metric("Embodied estimate", f"{embodied_per_m2_year:.2f} kg CO₂e/m²/year")
            gwp_limit = float(RULES.get("KFN_QNG", {}).get("gwp_limit_kg_co2e_m2_year", 24))
            cc.metric("Reference value", f"{gwp_limit:g} kg CO₂e/m²/year")
            st.dataframe(carbon_df, use_container_width=True, hide_index=True)
            if embodied_per_m2_year <= gwp_limit:
                st.success("The A1–A3 screening estimate is below the 24 kg reference. This does not establish KFN/QNG compliance.")
            else:
                st.warning("The A1–A3 screening estimate is above the 24 kg reference. This does not establish non-compliance because the official assessment has a wider life-cycle scope.")
            st.caption("Method: sum(quantity × GWP A1–A3 × (1 + replacements)) ÷ NRF ÷ 50 years. Replacement count uses the 50-year reference period and service life. GWP values can be entered in the project material table only when supported by a traceable ÖKOBAUDAT dataset or product EPD. Official KFN/QNG GWP includes additional life-cycle modules and operational energy; this is an early warning only.")
        else:
            st.warning("No project-level carbon result can be calculated yet. Add quantities and verified numeric GWP A1–A3 values with traceable sources to the library.")
        if missing_carbon_rows:
            st.markdown("**Carbon data gaps**")
            st.dataframe(pd.DataFrame(missing_carbon_rows), use_container_width=True, hide_index=True)

        if not project_items.empty:
            st.markdown("**Project assessment coverage**")
            total_rows = len(project_items)
            valid_gwp_rows = len(carbon_rows)
            carbon_coverage = valid_gwp_rows / total_rows if total_rows else 0
            coverage_a, coverage_b, coverage_c = st.columns(3)
            coverage_a.metric("Project material rows", total_rows)
            coverage_b.metric("Rows with traceable GWP", f"{valid_gwp_rows}/{total_rows}")
            coverage_c.metric("Carbon data coverage", f"{carbon_coverage:.0%}")
            st.caption("This is data coverage, not a sustainability score or compliance rating.")

        st.divider()
        st.markdown("### 6. Top 5 carbon hotspots")
        if carbon_rows:
            hotspots = carbon_df.sort_values("Estimated total GWP (kg CO₂e)", ascending=False).head(5)
            st.bar_chart(hotspots.set_index("Material")["Estimated total GWP (kg CO₂e)"])
            st.dataframe(hotspots[["Material", "Building element", "Estimated total GWP (kg CO₂e)" ]], use_container_width=True, hide_index=True)
        else:
            st.info("Carbon hotspots will appear when the project has quantities and verified GWP data.")

        st.divider()
        st.markdown("### 7. Regulatory traffic lights")
        regulatory_rows = []
        selected_frameworks = current_setup["frameworks"]
        if "KFN 297/298" in selected_frameworks:
            kfn_energy = current_setup.get("energy_standard", "Not assessed")
            kfn_status = "Unknown — carbon data missing" if not carbon_rows else "Screening only — not a KFN result"
            regulatory_rows.append({"Framework": "KFN 297/298", "Status": kfn_status, "Reason": f"Energy standard entered: {kfn_energy}. The A1–A3 estimate is not the full official life-cycle GWP or an energy assessment. Verify current KfW programme requirements."})
        if "QNG" in selected_frameworks:
            def a1_pollutant_screen(row):
                recorded = str(row.get("pollutant_status", "")).strip().lower()
                labels_text = str(row.get("labels", "")).strip().lower()
                watchouts_text = str(row.get("watch_outs", "")).strip().lower()
                name_text = str(row.get("name", "")).strip().lower()
                if recorded in {"green", "amber", "red"}:
                    return recorded.capitalize()
                if any(term in watchouts_text for term in ["exclusion list", "svhc", "prohibited", "banned"]):
                    return "Red"
                if any(term in labels_text for term in ["emicode ec1", "blauer engel", "natureplus"]):
                    return "Green"
                if any(term in watchouts_text for term in ["qng 3.1.3", "voc", "biocide", "biocides", "isocyanate", "svhc"]) or "solvent-based" in name_text:
                    return "Amber"
                return "Unknown"
            qng_states = []
            if not project_items.empty:
                for _, project_item in project_items.iterrows():
                    match = material_library[material_library.material_id.astype(str) == str(project_item.get("material_id", ""))]
                    if match.empty:
                        continue
                    pollutant_row = match.iloc[0].copy()
                    for project_col in ["pollutant_status", "labels"]:
                        if str(project_item.get(project_col, "")).strip():
                            pollutant_row[project_col] = project_item.get(project_col)
                    qng_states.append(a1_pollutant_screen(pollutant_row))
            if "Red" in qng_states:
                qng_status = "Red screening flag — review required"
            elif "Amber" in qng_states:
                qng_status = "Amber — evidence required"
            elif qng_states and all(s == "Green" for s in qng_states):
                qng_status = "Green screening flag — verify evidence"
            else:
                qng_status = "Unknown — pollutant evidence incomplete"
            regulatory_rows.append({"Framework": "QNG Annex 3.1.3", "Status": qng_status, "Reason": "Product-group pollutant screening only; labels and tests require independent verification."})
        if "DGNB" in selected_frameworks:
            regulatory_rows.append({"Framework": "DGNB ENV1.1 / ENV1.2", "Status": "Review required" if project_items is not None and not project_items.empty else "Unknown — no project materials", "Reason": "Whole-life assessment and local-environment pollutant evidence are not fully represented by this prototype."})
        if "EPBD disclosure" in selected_frameworks:
            epbd_threshold = float(RULES.get("EPBD_2028", {}).get("area_threshold_m2", 1000))
            epbd_start_year = int(RULES.get("EPBD_2028", {}).get("start_year", 2028))
            epbd_applies = current_setup["project_type"] == "New build" and float(current_setup["nrf_area"]) > epbd_threshold
            if epbd_applies:
                epbd_status = f"Future disclosure preparation ({epbd_start_year})"
                epbd_reason = f"The supplied specification identifies disclosure from {epbd_start_year} for new buildings over {epbd_threshold:,.0f} m². This is not a current compliance check."
            elif current_setup["project_type"] == "New build":
                epbd_status = "Future timeline — 2030 scope to review"
                epbd_reason = "The supplied specification says all new buildings are covered from 2030; check the national implementation and applicable thresholds."
            else:
                epbd_status = "Check applicability / future timeline"
                epbd_reason = "The supplied specification focuses on new buildings. Confirm how the rules apply to this project type."
            regulatory_rows.append({"Framework": "EPBD GWP disclosure", "Status": epbd_status, "Reason": epbd_reason})
        if current_setup["plot_owner"] == "City":
            regulatory_rows.append({"Framework": "Munich Ökologischer Kriterienkatalog", "Status": "Applicable — project reminder", "Reason": "City-owned plot: confirm ecological criteria and timber-construction requirements with the land/contract documents."})
        else:
            regulatory_rows.append({"Framework": "Munich Ökologischer Kriterienkatalog", "Status": "Not automatically triggered by plot ownership", "Reason": "Private plot selected. Check other planning or contractual requirements separately."})
        st.dataframe(pd.DataFrame(regulatory_rows), use_container_width=True, hide_index=True)
        if current_setup["plot_owner"] == "City":
            timber_share = st.number_input("Proposed timber construction share (%)", min_value=0.0, max_value=100.0, value=0.0, step=5.0, key="a1_timber_share")
            st.caption(f"Timber share entered for project discussion: {timber_share:.0f}%. Confirm the applicable target with Munich project/plot documentation; no threshold is assumed here.")
        st.info("Munich FKG funding is shown as paused in the supplied December 2026 specification. Check again in 2027; it is not treated as currently available.")

        st.divider()
        st.markdown("### 8. One-click material swap")
        if project_items.empty:
            st.info("Add materials to the project list to compare and swap them.")
        else:
            for row_index, item in project_items.reset_index(drop=True).iterrows():
                mid = str(item["material_id"])
                base, alternative = get_material_pair(mid)
                if base is None or alternative is None:
                    st.caption(f"{mid}: no linked alternative is recorded in the library.")
                    continue
                current_is_base = str(base.get("material_id")) == mid
                target = alternative if current_is_base else base
                current_record = base if current_is_base else alternative
                swap_col1, swap_col2, swap_col3 = st.columns([3, 3, 1])
                swap_col1.write(f"**{current_record['name']}**")
                swap_col2.write(f"Potential alternative: **{target['name']}**")
                if swap_col3.button("Swap", key=f"a1_swap_{row_index}_{mid}"):
                    updated = st.session_state["a1_project_items"].copy()
                    updated.at[row_index, "material_id"] = str(target["material_id"])
                    updated.at[row_index, "din276_group"] = target["din276_group"]
                    updated.at[row_index, "building_element"] = target["element"]
                    updated.at[row_index, "unit"] = target["unit"]
                    updated.at[row_index, "gwp_a1a3_per_unit"] = pd.to_numeric(target.get("gwp_a1a3_per_unit", ""), errors="coerce")
                    updated.at[row_index, "gwp_data_source"] = str(target.get("data_source", ""))
                    updated.at[row_index, "epd_id"] = str(target.get("epd_id", ""))
                    updated.at[row_index, "pollutant_status"] = str(target.get("pollutant_status", ""))
                    updated.at[row_index, "labels"] = str(target.get("labels", ""))
                    st.session_state["a1_project_items"] = updated
                    st.session_state.pop("a1_project_items_editor", None)
                    st.success(f"Swapped to {target['name']}. Project-level evidence fields now reflect the selected library record.")
                    st.rerun()
                st.caption(f"Relative cost: {current_record['cost_level'] or '—'} → {target['cost_level'] or '—'} · Relative carbon: {current_record['carbon_level'] or '—'} → {target['carbon_level'] or '—'} · Technical note: {target['technical_note'] or 'Verify technical suitability.'}")
                st.caption("Carbon savings are quantified only when both materials have verified numeric GWP values, traceable sources and comparable units.")

        st.divider()
        st.markdown("### 9. Material checks")
        st.write(
            "Review the environmental information, potential pollutant concerns and evidence "
            "recorded for each selected material. Missing information is shown as unknown or "
            "needs verification; it is not treated as proof of non-compliance."
        )

        material_check_rows = []
        evidence_rows = []
        missing_evidence_rows = []

        def has_value(value):
            return str(value).strip().lower() not in {"", "nan", "none", "not provided", "not available"}

        def source_is_filled(value):
            source_text = str(value).strip().lower()
            return has_value(value) and "to fill" not in source_text and "placeholder" not in source_text

        def classify_pollutant(row):
            recorded = str(row.get("pollutant_status", "")).strip().lower()
            labels_text = str(row.get("labels", "")).strip().lower()
            watchouts_text = str(row.get("watch_outs", "")).strip().lower()
            name_text = str(row.get("name", "")).strip().lower()

            if recorded in {"green", "amber", "red"}:
                return recorded.capitalize(), "Status explicitly recorded in the supplied CSV."
            if recorded in {"unknown", "not provided", "n/a"}:
                recorded = ""
            if any(term in watchouts_text for term in ["exclusion list", "svhc", "prohibited", "banned"]):
                return "Red", "The library flags a known exclusion/prohibited-substance concern; verify the specific evidence and applicable rule."
            if any(term in labels_text for term in ["emicode ec1", "blauer engel", "natureplus"]):
                return "Green", "A potentially relevant label is recorded in the library; verify its scope and validity for this product."
            regulated_terms = ["qng 3.1.3", "voc", "biocide", "biocides", "isocyanate", "svhc"]
            if any(term in watchouts_text for term in regulated_terms):
                return "Amber", "Potentially regulated pollutant topic is mentioned, but supporting product evidence is not recorded."
            if "solvent-based" in name_text:
                return "Amber", "Solvent-based product; the specification identifies this as a pollutant topic requiring evidence review."
            return "Unknown", "The CSV does not contain enough pollutant evidence to assign a traffic-light result."

        # Project schedule is the primary assessment input. If no project rows exist yet,
        # selected library materials remain available as an exploratory preview.
        check_records = []
        if not project_items.empty:
            for _, project_item in project_items.iterrows():
                match = material_library[material_library["material_id"].astype(str) == str(project_item.get("material_id", ""))]
                if match.empty:
                    continue
                check_row = match.iloc[0].copy()
                for project_col, library_col in [("gwp_a1a3_per_unit", "gwp_a1a3_per_unit"), ("epd_id", "epd_id"), ("pollutant_status", "pollutant_status"), ("labels", "labels")]:
                    project_value = project_item.get(project_col, "")
                    if has_value(project_value):
                        check_row[library_col] = project_value
                project_source = str(project_item.get("gwp_data_source", "")).strip()
                if source_is_filled(project_source):
                    check_row["data_source"] = project_source
                check_records.append((str(project_item.get("material_id", "")), check_row))
        else:
            check_records = [(str(mid), material_library[material_library["material_id"].astype(str) == str(mid)].iloc[0]) for mid in selected_ids]

        for material_id, row in check_records:
            name = str(row.get("name", ""))
            epd_present = has_value(row.get("epd_id", ""))
            gwp_value = str(row.get("gwp_a1a3_per_unit", "")).strip()
            try:
                gwp_numeric = float(gwp_value) if gwp_value else None
            except (TypeError, ValueError):
                gwp_numeric = None
            gwp_source_present = source_is_filled(row.get("data_source", ""))
            gwp_present = gwp_numeric is not None and gwp_numeric >= 0 and gwp_source_present
            pollutant_status, pollutant_reason = classify_pollutant(row)
            labels_present = has_value(row.get("labels", ""))

            carbon_status = "Available" if gwp_present else "Missing data"
            evidence_status = "Recorded in library" if epd_present else "Not provided"
            material_check_rows.append({
                "Material": name,
                "Embodied carbon data": carbon_status,
                "Pollutant risk": pollutant_status,
                "EPD evidence": evidence_status,
                "Labels recorded": "Yes" if labels_present else "No",
            })

            required_evidence = [
                {"item": "Product-specific EPD ID", "present": epd_present, "tracked": True,
                 "status": "Recorded in library" if epd_present else "Missing from library",
                 "note": "An EPD reference is recorded." if epd_present else "No product-specific EPD ID is recorded. Request the supplier's EPD, if available."},
                {"item": "GWP A1–A3 value and traceable source", "present": gwp_present, "tracked": True,
                 "status": "Recorded in library" if gwp_present else "Missing from library",
                 "note": "A numeric GWP value and filled data source are recorded." if gwp_present else "No numeric GWP value with a traceable source is recorded. Obtain product-specific data or a suitable ÖKOBAUDAT dataset; do not estimate it here."},
                {"item": "Pollutant status / supporting assessment", "present": has_value(row.get("pollutant_status", "")), "tracked": True,
                 "status": "Recorded in library" if has_value(row.get("pollutant_status", "")) else "Missing from library",
                 "note": "A pollutant status is recorded; its evidence still needs checking." if has_value(row.get("pollutant_status", "")) else "No pollutant status is recorded. Request the relevant product-group assessment or test evidence."},
                {"item": "Product labels / test evidence", "present": labels_present, "tracked": True,
                 "status": "Recorded in library" if labels_present else "Missing from library",
                 "note": "A label or evidence name is recorded; verify its scope and validity." if labels_present else "No product label or test evidence is recorded. Ask the supplier whether relevant evidence is available."},
            ]
            watchouts = str(row.get("watch_outs", "")).lower()
            material_name_lower = name.lower()
            if any(term in watchouts for term in ["voc", "biocide", "biocides", "isocyanate", "qng 3.1.3"]):
                required_evidence.append({"item": "Safety Data Sheet / pollutant test report", "present": False, "tracked": False,
                    "status": "Not tracked in CSV", "note": "The supplied CSV has no field for this document. Request the Safety Data Sheet and check whether a pollutant test report is applicable."})
            if any(term in material_name_lower for term in ["timber", "wood", "clt", "parquet", "fsc", "spruce", "larch"]):
                fsc_present = any(term in str(row.get("labels", "")).lower() for term in ["fsc", "pefc"])
                required_evidence.append({"item": "FSC / PEFC evidence (where relevant)", "present": fsc_present, "tracked": False,
                    "status": "Recorded in library" if fsc_present else "Missing from library", "note": "FSC/PEFC is mentioned in the labels field." if fsc_present else "No FSC/PEFC evidence is recorded in labels. Check whether certification is relevant and request evidence if needed."})
            required_evidence.append({"item": "Declaration of Performance (DoP)", "present": False, "tracked": False,
                "status": "Check applicability", "note": "The supplied CSV does not track DoP documents. Check whether a DoP applies to this product and request it where required."})
            tracked_required = [item for item in required_evidence if item["tracked"]]
            completeness = sum(1 for item in tracked_required if item["present"]) / len(tracked_required) if tracked_required else 0
            for item in required_evidence:
                evidence_name, present, note = item["item"], item["present"], item["note"]
                evidence_rows.append({"Material": name, "Evidence item": evidence_name, "Status": item["status"], "Note": note})
                if not present:
                    missing_evidence_rows.append({"Project": current_setup["project_name"], "Material": name,
                        "Material ID": str(material_id), "Evidence to obtain or verify": evidence_name, "Reason": note,
                        "HOAI phase": current_setup["hoai_phase"], "Frameworks": ", ".join(current_setup["frameworks"])})
            material_check_rows[-1]["Tracked evidence completeness"] = f"{completeness:.0%}"

        if check_records:
            checks_df = pd.DataFrame(material_check_rows)
            st.dataframe(checks_df, use_container_width=True, hide_index=True)
            st.caption(
                ("Checks are based on the project material list. " if not project_items.empty else "Checks are based on the exploratory library selection. ") +
                "Pollutant traffic lights follow the supplied build-spec logic where the CSV provides clues. "
                "Unknown means there is not enough evidence to classify the material. These are screening flags, not certification results."
            )

            carbon_missing = sum(1 for item in material_check_rows if item["Embodied carbon data"] != "Available")
            pollutant_red = sum(1 for item in material_check_rows if item["Pollutant risk"] == "Red")
            pollutant_amber = sum(1 for item in material_check_rows if item["Pollutant risk"] == "Amber")
            pollutant_unknown = sum(1 for item in material_check_rows if item["Pollutant risk"] == "Unknown")
            k1, k2, k3, k4 = st.columns(4)
            k1.metric("Materials checked", len(material_check_rows))
            k2.metric("Carbon data missing", carbon_missing)
            k3.metric("Pollutant amber / red", f"{pollutant_amber} / {pollutant_red}")
            k4.metric("Pollutant unknown", pollutant_unknown)
        else:
            st.info("Add materials to the project list, or select materials in the library for an exploratory check.")

        st.divider()
        st.markdown("### 10. Evidence checklist")
        if check_records:
            evidence_df = pd.DataFrame(evidence_rows)
            st.dataframe(evidence_df, use_container_width=True, hide_index=True)
            tracked_completeness = [float(item["Tracked evidence completeness"].replace("%", "")) / 100 for item in material_check_rows]
            overall_completeness = sum(tracked_completeness) / len(tracked_completeness) if tracked_completeness else 0
            st.metric("Tracked evidence completeness", f"{overall_completeness:.0%}")
            st.markdown(
                f'<div class="lima-progress-track" role="progressbar" aria-valuenow="{overall_completeness * 100:.0f}" aria-valuemin="0" aria-valuemax="100"><div class="lima-progress-fill" style="width:{overall_completeness * 100:.1f}%"></div></div>',
                unsafe_allow_html=True,
            )
            st.caption(
                "Completeness is calculated only from four fields tracked in the supplied CSV: EPD ID, "
                "GWP value plus source, pollutant status, and product labels. DoP and safety-data evidence "
                "are displayed as checks but cannot be confirmed from this CSV. A recorded field is not independent verification."
            )
            st.info("Practical improvement from user feedback: assign an owner to each missing document (architect, contractor, supplier or specialist) and agree when it is needed. The current prototype identifies evidence gaps; shared responsibility assignment is a future integration.")
            missing_df = pd.DataFrame(missing_evidence_rows)
            if not missing_df.empty:
                st.markdown("**Missing evidence / follow-up list**")
                st.dataframe(missing_df, use_container_width=True, hide_index=True)
                st.download_button(
                    "Download missing-evidence checklist (CSV)",
                    data=missing_df.to_csv(index=False).encode("utf-8-sig"),
                    file_name="lima_missing_evidence_checklist.csv",
                    mime="text/csv",
                    key="a1_download_missing_evidence",
                    type="primary",
                )
            else:
                st.success("All tracked evidence fields are populated. Their accuracy and validity still need independent verification.")
        else:
            st.info("The evidence checklist will appear after you add or select materials.")

        st.divider()
        st.markdown("### 11. Preliminary project review")
        st.write(
            "Use the checks above to identify what should be verified before specifying a material. "
            "The prototype does not calculate official compliance or certify material suitability."
        )
        review_cols = st.columns(2)
        with review_cols[0]:
            st.checkbox("Environmental data / EPD should be verified", value=True, key="a1_verify_epd")
            st.checkbox("Technical suitability should be checked", value=True, key="a1_verify_technical")
        with review_cols[1]:
            st.checkbox("Cost and whole-life implications should be reviewed", value=True, key="a1_verify_cost")
            st.checkbox("Project-specific requirements should be checked", value=True, key="a1_verify_project")

        st.divider()
        st.markdown("### 12. Preliminary material assessment summary")
        if not selected_ids:
            st.info("Select one or more materials above to generate a project review summary.")
        else:
            summary_rows = []
            for material_id in selected_ids:
                row = material_library[material_library["material_id"].astype(str) == str(material_id)].iloc[0]
                linked_id = str(row.get("swap_to", "")).strip()
                linked = material_library[material_library["material_id"].astype(str) == linked_id] if linked_id else material_library.iloc[0:0]
                alternative_name = linked.iloc[0]["name"] if not linked.empty else "No linked alternative"
                summary_rows.append({
                    "Selected material": row["name"],
                    "Building element": row["element"],
                    "Material type": row["type"],
                    "Relative cost": row["cost_level"] or "Not provided",
                    "Relative carbon": row["carbon_level"] or "Not provided",
                    "Potential alternative": alternative_name,
                })
            summary_df = pd.DataFrame(summary_rows)
            st.dataframe(summary_df, use_container_width=True, hide_index=True)
            st.metric("Materials included in this review", len(summary_rows))
            st.caption(
                "This summary is generated from the selected records and supplied CSV. It is a preliminary review aid, "
                "not a compliance calculation, technical approval or certification."
            )

        st.caption(
            "Data limitations: the CSV contains relative cost and carbon categories. Some GWP, EPD, QNG product-group, "
            "pollutant-status and label fields are blank or marked to be filled. Missing fields are shown as follow-up items. "
            "No verified emissions, certification, compliance or engineering conclusions are generated."
        )

    st.divider()
    st.markdown("### Evaluation criteria")
    a, b = st.columns(2)
    with a:
        st.markdown("**Environmental considerations**")
        st.checkbox("Embodied carbon information", value=True, disabled=True)
        st.checkbox("Recycled or renewable content", value=True, disabled=True)
        st.checkbox("Environmental Product Declarations", value=True, disabled=True)
    with b:
        st.markdown("**Project considerations**")
        st.checkbox("Technical performance", value=True, disabled=True)
        st.checkbox("Construction requirements", value=True, disabled=True)
        st.checkbox("Material costs", value=True, disabled=True)

# ---------------------------------------------------------
# ASSUMPTION 2 — WILLINGNESS TO PAY: MATERIAL + SUPPLIER COMPARISON
# ---------------------------------------------------------
elif page == "Supplier Comparison":
    st.title("Supplier Comparison")
    st.markdown(
        '<p class="subtitle">Compare supplier options for the sustainable alternatives selected in Material Assessment.</p>',
        unsafe_allow_html=True
    )
    st.info(
        "This workspace uses the materials already added to your project. Supplier options, prices, "
        "delivery times and supplier-specific carbon profiles are illustrative prototype data, not quotations."
    )

    if "a1_project_items" not in st.session_state:
        st.session_state["a1_project_items"] = pd.DataFrame(columns=["material_id", "quantity", "unit"])
    if "lima_supplier_choices" not in st.session_state:
        st.session_state["lima_supplier_choices"] = {}
    items = st.session_state["a1_project_items"].copy()

    if items.empty:
        st.warning("Your project does not have any materials yet. Go to **Material Assessment**, add materials to the project list, and return here.")
    else:
        st.markdown(f"### Project: {st.session_state.get('a1_project_setup', {}).get('project_name', PROJECT['name'])}")
        st.caption(f"{len(items)} material line(s) in the shared project list.")
        comparisons = []
        for _, item in items.iterrows():
            mid = str(item.get("material_id", ""))
            base_rows = material_library[material_library.material_id.astype(str) == mid]
            if base_rows.empty:
                continue
            base_row, alt = get_material_pair(mid)
            if base_row is None or alt is None:
                continue
            comparisons.append((item, base_row, alt))

        if not comparisons:
            st.warning("The materials in this project do not have a linked alternative in the supplied CSV library yet.")
        else:
            st.markdown("### What to compare before choosing a supplier")
            st.markdown(
                "Use the indicative comparison below as a starting point. For a real procurement decision, "
                "confirm the price for the required quantity, stock availability, delivery date to site, "
                "payment terms, tender compliance and product approval documents."
            )
            st.caption("The current supplier examples are fictional. They demonstrate the comparison workflow and must not be used as market quotations.")
            for idx, (item, baseline, alternative) in enumerate(comparisons):
                alt_id = str(alternative.material_id)
                with st.container(border=True):
                    st.markdown(f"#### {alternative['name']}")
                    st.caption(f"Project element: {baseline['element']} · DIN 276: {baseline['din276_group']} · Quantity: {item.get('quantity', '—')} {item.get('unit', '')}")
                    left, right = st.columns(2)
                    with left:
                        st.markdown("**Current specification**")
                        st.write(str(baseline['name']))
                        st.write(f"Relative cost: {baseline.get('cost_level') or 'Not provided'}")
                        st.write(f"Relative carbon: {baseline.get('carbon_level') or 'Not provided'}")
                    with right:
                        st.markdown("**Potential alternative**")
                        st.write(str(alternative['name']))
                        st.write(f"Relative cost: {alternative.get('cost_level') or 'Not provided'}")
                        st.write(f"Relative carbon: {alternative.get('carbon_level') or 'Not provided'}")
                    st.caption("The comparison is based on qualitative fields in the supplied library. No verified GWP value is available unless explicitly shown in the library.")

                    # Supplier examples are illustrative and tied to the selected material type.
                    if "Concrete" in str(alternative['element']) or "Concrete" in str(alternative['name']):
                        offers = [
                            {"Supplier": "GreenBuild Materials", "Indicative price": "€142 / m³", "Delivery": "2–3 weeks", "Availability": "To verify", "Minimum order": "To verify", "Payment terms": "To verify", "Documents": "EPD status to verify"},
                            {"Supplier": "EcoConcrete GmbH", "Indicative price": "€158 / m³", "Delivery": "3–4 weeks", "Availability": "To verify", "Minimum order": "To verify", "Payment terms": "To verify", "Documents": "EPD status to verify"},
                            {"Supplier": "EcoMaterials", "Indicative price": "€151 / m³", "Delivery": "Approx. 2 weeks", "Availability": "To verify", "Minimum order": "To verify", "Payment terms": "To verify", "Documents": "EPD status to verify"},
                        ]
                    elif "Insulation" in str(alternative['element']) or "fibre" in str(alternative['name']).lower():
                        offers = [
                            {"Supplier": "NaturDämm", "Indicative price": "€34 / m²", "Delivery": "1–2 weeks", "Availability": "To verify", "Minimum order": "To verify", "Payment terms": "To verify", "Documents": "EPD status to verify"},
                            {"Supplier": "BioBuild Supply", "Indicative price": "€39 / m²", "Delivery": "2–3 weeks", "Availability": "To verify", "Minimum order": "To verify", "Payment terms": "To verify", "Documents": "EPD status to verify"},
                            {"Supplier": "EcoPanel GmbH", "Indicative price": "€36 / m²", "Delivery": "Approx. 2 weeks", "Availability": "To verify", "Minimum order": "To verify", "Payment terms": "To verify", "Documents": "EPD status to verify"},
                        ]
                    elif "Window" in str(alternative['element']):
                        offers = [
                            {"Supplier": "Alpine Window Co.", "Indicative price": "€420 / unit", "Delivery": "5–6 weeks", "Availability": "To verify", "Minimum order": "To verify", "Payment terms": "To verify", "Documents": "Technical data to verify"},
                            {"Supplier": "NordFenster", "Indicative price": "€465 / unit", "Delivery": "4–5 weeks", "Availability": "To verify", "Minimum order": "To verify", "Payment terms": "To verify", "Documents": "Technical data to verify"},
                        ]
                    else:
                        offers = [
                            {"Supplier": "GreenBuild Materials", "Indicative price": "Request quote", "Delivery": "To confirm", "Availability": "To verify", "Minimum order": "To verify", "Payment terms": "To verify", "Documents": "To verify"},
                            {"Supplier": "EcoMaterials", "Indicative price": "Request quote", "Delivery": "To confirm", "Availability": "To verify", "Minimum order": "To verify", "Payment terms": "To verify", "Documents": "To verify"},
                        ]
                    offer_df = pd.DataFrame(offers)
                    st.dataframe(offer_df, use_container_width=True, hide_index=True)
                    st.caption("Supplier price, availability, lead time and document status are illustrative placeholders. No live supplier feed or binding quotation is connected.")
                    with st.expander("Information not yet available in this prototype"):
                        st.markdown("- Live supplier catalogue and verified product identity")
                        st.markdown("- Price calculated for the project's actual quantity, including transport and installation")
                        st.markdown("- Confirmed stock, delivery slot and payment terms")
                        st.markdown("- Downloadable EPD, declaration of performance, fire classification and technical datasheets")
                        st.markdown("- Quote request / tender integration and supplier response tracking")
                    st.info("Future integration: connect verified supplier catalogues and quote-request workflows so that indicative examples can be replaced by current, project-specific offers.")
                    saved = st.session_state["lima_supplier_choices"].get(alt_id, {})
                    supplier_names = [o["Supplier"] for o in offers]
                    chosen = st.selectbox(
                        "Supplier to carry into the decision report",
                        supplier_names,
                        index=supplier_names.index(saved.get("supplier")) if saved.get("supplier") in supplier_names else 0,
                        key=f"lima_supplier_select_{alt_id}_{idx}"
                    )
                    technical_status = st.selectbox(
                        "Technical review status",
                        ["Pending technical review", "Suitable for further consideration", "Not suitable for this project"],
                        index=["Pending technical review", "Suitable for further consideration", "Not suitable for this project"].index(saved.get("technical_status", "Pending technical review")),
                        key=f"lima_supplier_technical_{alt_id}_{idx}"
                    )
                    if st.button("Save supplier selection", key=f"lima_save_supplier_{alt_id}_{idx}", type="primary"):
                        chosen_offer = next(o for o in offers if o["Supplier"] == chosen)
                        st.session_state["lima_supplier_choices"][alt_id] = {
                            "supplier": chosen,
                            "indicative_price": chosen_offer["Indicative price"],
                            "delivery": chosen_offer["Delivery"],
                            "documents": chosen_offer["Documents"],
                            "technical_status": technical_status,
                            "material_name": str(alternative['name']),
                        }
                        st.success("Supplier selection saved to this project. It will appear in Decision Reports.")
            st.divider()
            st.caption("All supplier names and commercial details above are illustrative. No supplier is contacted and no purchase order or binding offer is created.")

# ---------------------------------------------------------
# ASSUMPTION 3 — DECISION INFLUENCE: RANDOMISED A/B TEST
# ---------------------------------------------------------
elif page == "Decision Reports":
    st.title("Decision Reports")
    st.markdown(
        '<p class="subtitle">Generate a project decision brief using the same materials and supplier selections from the previous workspaces.</p>',
        unsafe_allow_html=True
    )
    st.info(
        "Report A focuses on environmental information. Report B combines environmental, financial, "
        "documentation, funding and certification considerations. These are decision-support previews, "
        "not official compliance, funding or certification decisions."
    )
    st.caption("This page contains product decision reports only. Interview questions, participant ratings and research notes are collected separately and are not part of the LIMA application.")

    setup = st.session_state.get("a1_project_setup", {
        "project_name": PROJECT["name"], "building_type": "Residential", "project_type": "New build",
        "location": "Munich", "nrf_area": 2000.0, "plot_owner": "Private",
        "frameworks": ["KFN 297/298", "QNG", "DGNB"], "hoai_phase": "LPH 3 — Design"
    })
    items = st.session_state.get("a1_project_items", pd.DataFrame())
    supplier_choices = st.session_state.get("lima_supplier_choices", {})
    st.markdown("### Project overview")
    p1, p2, p3 = st.columns(3)
    p1.metric("Project", setup.get("project_name", "Project"))
    p2.metric("Location", setup.get("location", "Not provided"))
    p3.metric("NRF area", f"{setup.get('nrf_area', 0):,.0f} m²")
    st.caption(f"{setup.get('building_type', '')} · {setup.get('project_type', '')} · {setup.get('plot_owner', '')} plot · {setup.get('hoai_phase', '')}")
    st.caption("Target frameworks: " + ", ".join(setup.get("frameworks", [])))

    if items is None or items.empty:
        st.warning("No materials have been added to this project yet. Start in Material Assessment, add materials, and then select supplier options in Supplier Comparison.")
    else:
        rows=[]
        for _, item in items.iterrows():
            mid=str(item.get("material_id", ""))
            match=material_library[material_library.material_id.astype(str)==mid]
            if match.empty: continue
            base, alt = get_material_pair(mid)
            if base is None:
                continue
            alt_id = str(alt.get("material_id", "")) if alt is not None else ""
            choice=supplier_choices.get(alt_id,{})
            rows.append({
                "Building element": str(base.get("element", "")),
                "Current material": str(base.get("name", "")),
                "Potential alternative": str(alt.get("name", "No linked alternative")) if alt is not None else "No linked alternative",
                "Relative cost (current → alternative)": f"{base.get('cost_level') or 'Unknown'} → {alt.get('cost_level') or 'Unknown'}" if alt is not None else "Unknown",
                "Relative carbon (current → alternative)": f"{base.get('carbon_level') or 'Unknown'} → {alt.get('carbon_level') or 'Unknown'}" if alt is not None else "Unknown",
                "Selected supplier": choice.get("supplier", "Not selected"),
                "Indicative price": choice.get("indicative_price", "Not available"),
                "Delivery": choice.get("delivery", "To confirm"),
                "Documents": choice.get("documents", "To verify"),
                "Technical review": choice.get("technical_status", "Not started"),
            })
        if rows:
            st.markdown("### Project material and supplier schedule")
            st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

            st.divider()
            report_a, report_b = st.tabs(["Report A · Environmental focus", "Report B · Integrated decision brief"])
            with report_a:
                st.markdown("## Environmental material review")
                st.write(f"**Project:** {setup.get('project_name', 'Project')} · {setup.get('location', 'Location not provided')}")
                st.write("This report highlights the environmental profile and evidence gaps associated with the selected material options.")
                for _, item in items.iterrows():
                    match=material_library[material_library.material_id.astype(str)==str(item.get("material_id", ""))]
                    if match.empty: continue
                    base, alt = get_material_pair(str(item.get("material_id", "")))
                    if base is None:
                        continue
                    st.markdown(f"**{base.get('element','Material')}: {base.get('name','')}**")
                    st.write(f"Current relative carbon: {base.get('carbon_level') or 'Not provided'}")
                    if alt is not None:
                        st.write(f"Potential alternative: {alt.get('name','')} · relative carbon: {alt.get('carbon_level') or 'Not provided'}")
                        st.write(f"Potential watch-outs: {alt.get('watch_outs') or 'Not recorded in the library'}")
                        st.write(f"Technical note: {alt.get('technical_note') or 'Not recorded in the library'}")
                    gwp_value = base.get("gwp_a1a3_per_unit")
                    gwp_numeric = pd.to_numeric(gwp_value, errors="coerce")
                    if pd.notna(gwp_numeric):
                        st.write(f"GWP A1–A3: {float(gwp_numeric):g} kg CO₂e/{base.get('unit', 'unit')}")
                    else:
                        st.write("GWP A1–A3: Not available in supplied data")
                        st.caption(f"Reference unit: {base.get('unit', 'Not specified')}")
                    st.write(f"EPD: {base.get('epd_id') or 'Not provided'} · Data source: {base.get('data_source') or 'Not specified'}")
                st.success("Report A presents environmental and material-evidence information only.")
            with report_b:
                st.markdown("## Integrated material decision brief")
                st.write(f"**Project:** {setup.get('project_name', 'Project')} · {setup.get('location', 'Location not provided')}")
                st.markdown("### Environmental and technical considerations")
                st.write("The material review above is combined with supplier, cost, documentation and project delivery considerations.")
                st.markdown("### Commercial considerations")
                st.write("Supplier prices and delivery estimates are illustrative placeholders. Obtain current supplier quotations before budgeting or procurement.")
                st.write("For project-level comparison, the next development step is to calculate total material cost from verified unit prices, quantities, transport and installation. This calculation is not available in the current prototype.")
                for row in rows:
                    st.markdown(f"**{row['Potential alternative']}**")
                    st.write(f"Supplier: {row['Selected supplier']} · Indicative price: {row['Indicative price']} · Delivery: {row.get('Delivery', 'Not available')} · Documents: {row.get('Documents', 'To verify')} · Technical review: {row['Technical review']}")
                st.markdown("### Funding and certification considerations")
                st.write("KfW KFN 297/298, QNG and DGNB requirements must be checked against the complete project, including energy performance and required evidence. Material selection alone does not establish eligibility or certification.")
                st.write("For Munich city-owned plots, check the current status of the municipal Ökologischer Kriterienkatalog and any funding programme before relying on it. The Munich FKG programme was reported as paused in the supplied project brief; do not treat it as currently available.")
                st.markdown("### Regulatory and project risk")
                st.write("EPBD whole-life GWP disclosure, technical suitability, fire performance, structural design, moisture, acoustics, service life and documentation completeness may affect the final decision. Specialist verification remains necessary.")
                st.markdown("### Future integrations")
                st.markdown("- Verified GWP values linked to ÖKOBAUDAT datasets and product-specific EPDs.")
                st.markdown("- Manufacturer datasheets for fire, thermal, acoustic, structural and moisture performance.")
                st.markdown("- Live supplier prices, stock, delivery dates and binding quotations.")
                st.markdown("- Document ownership, upload and approval workflows for project teams.")
                st.markdown("- Up-to-date funding and certification checks based on official programme data and the complete project.")
                st.success("Report B combines environmental, financial, documentation, funding, certification and delivery considerations.")
            st.caption("Illustrative decision-support prototype. Relative cost/carbon labels come from the supplied CSV. Blank GWP, EPD and pollutant fields remain unknown; no missing values have been invented. Supplier details are fictional. No official KFN, QNG, DGNB or EPBD determination is made.")
        else:
            st.warning("The project material list could not be matched to the supplied material library. Check the material IDs in Material Assessment.")

# ---------------------------------------------------------
# REPORTS
# ---------------------------------------------------------
elif page == "Reports":
    st.title("Compliance Reports")
    st.markdown(
        '<p class="subtitle">Project sustainability assessment and supporting documentation summary.</p>',
        unsafe_allow_html=True
    )
    st.markdown(f"**Project:** {PROJECT['name']}")
    st.markdown(f"**Framework:** {PROJECT['framework']}")
    st.markdown(f"**Project Stage:** {PROJECT['stage']}")

    st.divider()
    left, right = st.columns(2)
    with left:
        st.markdown("### Requirement Status")
        st.metric("Requirements Met", met_count)
        st.metric("Needs Review", review_count)
        st.metric("Missing Evidence", missing_count)
    with right:
        st.markdown("### Documentation Status")
        st.metric("Documents Available", f"{available_count} / {len(documents)}")
        st.metric("Documents Missing", missing_documents_count)
        st.progress(document_coverage)

    st.divider()
    st.markdown("### Key Findings")
    st.warning(f"{review_count} sustainability requirements require further review.")
    st.error(f"{missing_documents_count} supporting documents are missing from the illustrative project file.")
    st.caption("Conceptual report preview. No official assessment or certification report is generated.")

# ---------------------------------------------------------
# FOOTER
# ---------------------------------------------------------
st.divider()
st.caption("LIMA · COMPLIANCE AUTOPILOT · MODULE 04 · INTEGRATED PROTOTYPE")
st.caption(
    "All project information, supplier details, prices, statuses, documents and material "
    "relationships are illustrative and created for prototype testing."
)
