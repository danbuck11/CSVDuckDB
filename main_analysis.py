import os
import time
import pandas as pd
from modules import data_loader, throughput_reports, analyser_charts, sample_summaries


def run_full_analysis():
    start_time = time.time()

    # 1. Load and Pre-process Data (The source of truth)
    df, long_df = data_loader.prepare_data('analytical_master.csv')
    if df is None: return

    # 2. Run CSV Reports
    sample_summaries.generate_csv_reports(df, long_df)

    # 3. Run Charts
    throughput_reports.generate_throughput_charts(df, long_df)
    analyser_charts.generate_machine_activity(long_df)

    print(f"\nALL ANALYSIS COMPLETE (Took {round(time.time() - start_time, 2)}s)")


if __name__ == "__main__":
    run_full_analysis()