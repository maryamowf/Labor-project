# Labor Market Intelligence Dashboard (star schema)

    pip install -r requirements.txt
    streamlit run app.py

## Data (10 tables in ./data)
dim_role, dim_skill, dim_cohort, dim_market_source, fact_market_demand, fact_role_skills,
fact_talent_cohort, fact_skill_gap_real, fact_skill_gap_synthetic, data_quality_log.

Facts are joined to dimensions only with many-to-one lookups (row counts and SUM(jobs_count) are
verified in the Data Quality tab). Real and synthetic data are never combined.

## Changing the data
1. **Live:** sidebar -> "Update data" -> drop one or more CSV files. A file is matched by its name
   (e.g. `fact_role_skills (2).csv`) and checked for required columns before use.
2. **Permanent:** overwrite the CSVs in `./data/` using the same names.

## Known limitations (state these in the documentation and the demo)
- **Job data covers 17 roles.** Backend, Frontend, Network Engineer and Software Tester / QA have students but no job postings in the source classification (Software & DevOps has 2 postings, Mobile App 1), so no skill gap can be computed for them.
- **Skill demand exists for 6 roles only** (AI / ML, Data Analyst, Data Engineer, Engineering, Design, Healthcare). Design (3 rows) and Healthcare (1 row) are too thin to chart.
- **Zero is not shown as zero.** Where a skill is missing from `fact_role_skills` the source writes demand 0.0; the dashboard shows it as "Demand unknown".
- **Real survey n = 53**; most roles have fewer than 5 respondents, so the "minimum students per role" slider hides them by default. Synthetic data (n = 1000) is test data and is never mixed with the real cohort.
- **Engineering (804 postings) is a mixed category** (AI plus civil/mechanical).
- `cloud` and `cloud (aws/gcp/azure)` are still two separate skills.
- No salary data is used.
