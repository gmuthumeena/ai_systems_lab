"""The Streamlit app: the trip planner, and the journey of building it.

uv run streamlit run ui/streamlit_app.py
"""

import sys
from pathlib import Path

import streamlit as st

# Streamlit puts ui/ on the import path, but core/ is one level up.
ROOT = str(Path(__file__).resolve().parent.parent)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from ui.roadmap import MONTHS, Week  # noqa: E402

UI = Path(__file__).resolve().parent
LOGO = UI / "static" / "logo.png"

# No page_title here: it would replace every page's own name in the browser tab.
st.set_page_config(page_icon=str(LOGO))
st.html(UI / "brand.css")
st.logo(LOGO, size="large")


def week_page(week: Week):
    title = f"{week.number:02d} {week.title}"
    url = f"week{week.number:02d}"
    if week.shipped:
        return st.Page(week.page, title=title, url_path=url, icon=":material/check_circle:")

    def planned() -> None:
        st.title(f"Week {week.number} · :blue[{week.title}]")
        st.info(f"**Planned:** {week.build}.")

    return st.Page(planned, title=title, url_path=url, icon=":material/schedule:")


planner = st.Page("planner.py", title="Trip Planner", icon=":material/map:", default=True)
pages = {"App": [planner]} | {
    month: [week_page(week) for week in weeks] for month, weeks in MONTHS.items()
}
page = st.navigation(pages, expanded=True)

all_weeks = [week for weeks in MONTHS.values() for week in weeks]
shipped = sum(week.shipped for week in all_weeks)
st.sidebar.markdown("**LEARN :blue[•] BUILD :blue[•] EXPLAIN**")
st.sidebar.progress(shipped / len(all_weeks), f"{shipped} of {len(all_weeks)} builds shipped")

page.run()
