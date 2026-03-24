import duckdb
import os
import time

# --- CONFIGURATION ---
DB_NAME = 'OFH_pipeline.db'
INPUT_FOLDER = 'input_csvs'
MASTER_LIST = '300k.csv'
ANALYTES = [
    'Albumin', 'APO-A', 'APO-B', 'Lipase', 'Lipoprotein A',
    'Cholesterol', 'Triglycerides', 'HDL Cholesterol', 'Cystatin C',
    'Creatinine Enymatic', 'GGT', 'AST2', 'CRP-HS'
]


def setup_pipeline():
    start_time = time.time()
    con = duckdb.connect(DB_NAME)

    # 1. Initialize Master Registry
    if os.path.exists(MASTER_LIST):
        print(f"Loading master list with metadata from {MASTER_LIST}...")
        con.execute(f"""
            CREATE OR REPLACE TABLE master_samples AS 
            SELECT DISTINCT 
                Barcode, 
                "incoming rack", 
                "incoming rack location", 
                "Delivery", 
                "received date" 
            FROM read_csv_auto('{MASTER_LIST}')
        """)
    else:
        print(f"CRITICAL ERROR: {MASTER_LIST} not found.")
        return

    # 2. Ingest Raw Data
    con.execute(f"""
        CREATE OR REPLACE VIEW raw_ingestion AS 
        SELECT * FROM read_csv_auto('{INPUT_FOLDER}/*.csv', sep=';', ignore_errors=True)
    """)

    # 3. Silver Layer (Now including 'Instrument')
    con.execute("""
        CREATE OR REPLACE VIEW silver_results AS
        SELECT 
            "First name" AS Barcode, 
            "Order ID",
            "Test name",
            "Test result",
            "Instrument",   
            "Status",
            "Entry date",
            CAST("Result date" AS VARCHAR) || ' ' || CAST("Result time" AS VARCHAR) as completion_dt
        FROM raw_ingestion
        WHERE Status IN ('With result', 'Printed') 
        QUALIFY ROW_NUMBER() OVER (
            PARTITION BY "First name", "Test name" 
            ORDER BY "Result date" DESC, "Result time" DESC
        ) = 1
    """)

    # 4. Define Base Logic for Joins
    analyte_list_sql = ", ".join([f"'{a}'" for a in ANALYTES])

    base_query = """
        SELECT 
            m.Barcode, 
            m."incoming rack", 
            m."incoming rack location", 
            m."Delivery", 
            m."received date",
            r."Entry date" AS lab_entry_date,
            r."Order ID",
            r."Test name", 
            r."Test result",
            r."Instrument",
            r.completion_dt
        FROM master_samples m
        LEFT JOIN silver_results r ON m.Barcode = r.Barcode
    """

    # 5. Create Status Logic
    status_expression = " + ".join([f'(CASE WHEN "{a}" IS NOT NULL THEN 1 ELSE 0 END)' for a in ANALYTES])

    # 6. Build the 3 Tables (Results, Completions, and the Analytical "Super Wide")
    print("Processing Data...")

    # Table 1: Standard Results
    con.execute(f"""
        CREATE OR REPLACE TABLE final_results_table AS
        PIVOT ({base_query}) ON "Test name" IN ({analyte_list_sql}) USING FIRST("Test result") 
        GROUP BY Barcode, "incoming rack", "incoming rack location", "Delivery", "received date", lab_entry_date, "Order ID"
    """)

    # Table 2: Standard Completion Times
    con.execute(f"""
        CREATE OR REPLACE TABLE final_completion_table AS
        PIVOT ({base_query}) ON "Test name" IN ({analyte_list_sql}) USING FIRST(completion_dt) 
        GROUP BY Barcode, "incoming rack", "incoming rack location", "Delivery", "received date", lab_entry_date, "Order ID"
    """)

    # Table 3: Analytical Super Wide
    con.execute(f"""
        CREATE OR REPLACE TABLE final_analytical_table AS
        PIVOT ({base_query}) 
        ON "Test name" IN ({analyte_list_sql}) 
        USING 
            FIRST("Test result") AS Result, 
            FIRST("Instrument") AS Analyser, 
            FIRST(completion_dt) AS DateTime
        GROUP BY Barcode, "incoming rack", "incoming rack location", "Delivery", "received date", lab_entry_date, "Order ID"
    """)

    # Overlay Status Logic via Views
    con.execute(
        f"CREATE OR REPLACE VIEW gold_results AS SELECT *, CASE WHEN ({status_expression}) = 13 THEN 'Complete' WHEN ({status_expression}) > 0 THEN 'Partial' ELSE 'Untested' END AS Overall_Status FROM final_results_table")
    con.execute(
        f"CREATE OR REPLACE VIEW gold_completion AS SELECT *, CASE WHEN ({status_expression}) = 13 THEN 'Complete' WHEN ({status_expression}) > 0 THEN 'Partial' ELSE 'Untested' END AS Overall_Status FROM final_completion_table")

    analytical_status_expr = " + ".join([f'(CASE WHEN "{a}_Result" IS NOT NULL THEN 1 ELSE 0 END)' for a in ANALYTES])
    con.execute(
        f"CREATE OR REPLACE VIEW gold_analytical AS SELECT *, CASE WHEN ({analytical_status_expr}) = 13 THEN 'Complete' WHEN ({analytical_status_expr}) > 0 THEN 'Partial' ELSE 'Untested' END AS Overall_Status FROM final_analytical_table")

    # 7. Export Reports
    print("Exporting files...")

    # 3 CSVs exported with identical formatting
    con.execute(
        'COPY (SELECT * FROM gold_results ORDER BY "Order ID" NULLS LAST) TO \'current_test_results.csv\' (HEADER, DELIMITER \',\')')
    con.execute(
        'COPY (SELECT * FROM gold_completion ORDER BY "Order ID" NULLS LAST) TO \'current_completion_times.csv\' (HEADER, DELIMITER \',\')')
    con.execute(
        'COPY (SELECT * FROM gold_analytical ORDER BY "Order ID" NULLS LAST) TO \'analytical_master.csv\' (HEADER, DELIMITER \',\')')

    # 8. Final Stats and Timing
    end_time = time.time()
    duration = round(end_time - start_time, 2)
    stats = con.execute("SELECT Overall_Status, COUNT(*) as count FROM gold_results GROUP BY Overall_Status").df()

    print("\n" + "=" * 40)
    print(f"PIPELINE SUCCESSFUL (Took {duration} seconds)")
    print("=" * 40)
    print("SAMPLE STATUS SUMMARY:")
    print(stats.to_string(index=False))
    print("-" * 40)
    print("Reports updated:")
    print(" 📄 current_test_results.csv")
    print(" 📄 current_completion_times.csv")
    print(" 📄 analytical_master.csv")


if __name__ == "__main__":
    if not os.path.exists(INPUT_FOLDER):
        os.makedirs(INPUT_FOLDER)
    setup_pipeline()