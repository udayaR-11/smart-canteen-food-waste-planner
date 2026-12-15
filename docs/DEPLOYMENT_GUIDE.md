# Deployment Guide — Smart Canteen Food Waste Planner (ML-05)

## 1. Local Execution (Recommended for Live Classroom Presentation)
1. Navigate to `smart-canteen-food-waste-planner/`.
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
   *(On Windows systems with Smart App Control enabled, run via Anaconda Python: `"C:\Users\Udaya Kumari R\anaconda3\python.exe" -m streamlit run app.py`)*
3. Launch Streamlit:
   ```bash
   python -m streamlit run app.py
   ```
4. Open `http://localhost:8501` in your browser. SQLite persistence (`canteen_planner.db`) and saved Joblib models (`models_saved/`) remain local and persistent across restarts.

## 2. Streamlit Community Cloud Deployment
1. Push the `smart-canteen-food-waste-planner` folder as a GitHub repository (`smart-canteen-food-waste-planner`).
2. Visit [https://share.streamlit.io](https://share.streamlit.io) and sign in with GitHub.
3. Click **New app** and configure:
   - **Repository:** `<your-github-username>/smart-canteen-food-waste-planner`
   - **Branch:** `main`
   - **Main file path:** `app.py`
4. Click **Deploy!**

### Persistence Limitation on Ephemeral Cloud Hosts
Streamlit Community Cloud runs containers with ephemeral local filesystems. While local datasets (`datasets/`) and pre-trained artifacts (`models_saved/`) committed to Git load immediately on startup, runtime writes to local `canteen_planner.db` reset when a cloud container restarts. For multi-day cloud persistence, set `CANTEEN_DB_URL` in Streamlit Secrets to an external PostgreSQL/Turso/Supabase SQLAlchemy connection string.
