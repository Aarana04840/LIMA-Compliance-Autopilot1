LIMA | Integrated Website Prototype

START ON MAC
1. Unzip LIMA_Integrated_Website.zip.
2. Open the unzipped LIMA_Integrated_Website folder.
3. If you already have your project virtual environment, copy/merge this folder into your project or place your .venv folder inside this folder.
4. Double-click start_mac.command. If macOS blocks it, right-click > Open.
5. The terminal will install requirements and launch Streamlit. Open the local URL it prints (normally http://localhost:8501).

START MANUALLY IN VS CODE
1. Open this folder in VS Code.
2. Activate your virtual environment.
3. Run: pip install -r requirements.txt
4. Run: streamlit run app.py

CONNECTED PRODUCT WORKFLOW
Material Assessment -> Supplier Comparison -> Decision Reports.
The project material list created in Material Assessment is shared with Supplier Comparison. Saved supplier selections then flow into Decision Reports.

PRESERVED AREAS
Dashboard, Projects, Compliance Checker, Documentation, Material Assessment, Supplier Comparison, Decision Reports and Reports.

RESEARCH METHOD
Research questionnaires, participant IDs, confidence ratings, willingness-to-pay questions and interview logging have been removed from the website. Conduct those interviews separately with your partner while observing how participants use the product.

DATA AND LIMITATIONS
Material information comes from the supplied materials_library.csv. Empty GWP, EPD, QNG and pollutant fields remain unknown; no missing values have been invented. Supplier names, prices and delivery estimates are illustrative only. No official compliance, funding or certification outcome is generated. KFN, QNG, DGNB and EPBD eligibility must be verified by qualified professionals against the complete project.
