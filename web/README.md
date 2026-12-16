# ADDT — Streamlit cloud preview
Deploy branch `streamlit-web-preview`, main file `web/streamlit_app.py`, Python 3.12. No secrets.
Local setup: `pip install -r web/requirements.txt`; `streamlit run web/streamlit_app.py`.
Tests: `python -m unittest discover -s web -p test_web.py`.
The original core and transforms are unchanged. Includes both bundled datasets (select Normal for precision change, Uniform for Normal-to-Uniform), TXT upload, manually adjustable distribution parameters, minimum side size, sequence and interactive score plots, CSV and PNG export. Up to 2,000 observations or 250 KB per upload. Exponential mode rejects negative inputs. Research preview only; scores are not p-values and complete workbook validation remains pending. Use non-sensitive data.
