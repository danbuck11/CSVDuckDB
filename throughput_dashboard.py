import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from matplotlib.patches import Patch
import numpy as np
import os

# --- CONFIGURATION ---
INPUT_FILE = 'analytical_master.csv'
OUTPUT_DIR = 'analysis_reports'
DAILY_DIR = f'{OUTPUT_DIR}/daily_analyser_activity'


# --- UTILITIES ---
def shorten_name(name):
    if pd.isna(name): return 'Unknown'
    name_lower = str(name).lower()
    if 'buzz' in name_lower: return 'Buzz'
    if 'woody' in name_lower: return 'Woody'
    return 'Unknown'


# --- LOCKED ANALYSIS FUNCTIONS ---

def generate_delivery_status(df):
    """CSV 01: Delivery Cohorts vs Status"""
    try:
        table = pd.crosstab(df['Delivery'], df['Overall_Status'], margins=True, margins_name='Total')
        status_order = [s for s in ['Complete', 'Partial', 'Untested'] if s in table.columns]
        if 'Total' in table.columns: status_order.append('Total')
        table[status_order].to_csv(f'{OUTPUT_DIR}/01_delivery_status_summary.csv')
        print("✅ Saved: 01_delivery_status_summary.csv")
    except Exception as e:
        print(f"❌ Error in Delivery Status: {e}")


def generate_status_chart(df):
    """Plot 01: Overall Status Bar Chart"""
    try:
        plt.figure(figsize=(8, 5))
        ax = sns.countplot(data=df, x='Overall_Status', order=df['Overall_Status'].value_counts().index,
                           palette='viridis')
        plt.title('Total Samples Processed by Status')
        for container in ax.containers:
            ax.bar_label(container, padding=3, fontweight='bold')
        plt.tight_layout()
        plt.savefig(f'{OUTPUT_DIR}/01_status_summary_chart.png')
        plt.close()
        print("✅ Saved: 01_status_summary_chart.png")
    except Exception as e:
        print(f"❌ Error in Status Chart: {e}")


def generate_outstanding_summary(df):
    """CSV 05: Outstanding Test Counts"""
    try:
        result_cols = [c for c in df.columns if c.endswith('_Result')]
        df['tests_done_count'] = df[result_cols].notnull().sum(axis=1)
        df['outstanding_count'] = 13 - df['tests_done_count']

        started = df[df['Overall_Status'].isin(['Partial', 'Complete'])]
        summary = started['outstanding_count'].value_counts().sort_index().reset_index()
        summary.columns = ['Outstanding Tests', 'Number of Samples']

        untested = pd.DataFrame(
            [{'Outstanding Tests': 'Untested (13)', 'Number of Samples': (df['Overall_Status'] == 'Untested').sum()}])
        pd.concat([summary, untested], ignore_index=True).to_csv(f'{OUTPUT_DIR}/05_outstanding_tests_summary.csv',
                                                                 index=False)
        print("✅ Saved: 05_outstanding_tests_summary.csv")
    except Exception as e:
        print(f"❌ Error in Outstanding Summary: {e}")


def generate_first_pass_calendar(df):
    """CSV 06: Lab Entry vs Completion Date"""
    try:
        fp = df['first_pass_dt'].dt.date.value_counts().rename('First Pass (Lab Throughput)')
        cp = df['completed_dt'].dt.date.value_counts().rename('Samples Completed')
        pd.concat([fp, cp], axis=1).fillna(0).astype(int).sort_index().to_csv(
            f'{OUTPUT_DIR}/06_first_pass_vs_completion.csv')
        print("✅ Saved: 06_first_pass_vs_completion.csv")
    except Exception as e:
        print(f"❌ Error in First Pass Calendar: {e}")


def generate_weekly_throughput(long_df):
    """Plot 03: Weekly Paged Charts"""
    try:
        long_df['Week_Start'] = long_df['Date'] - pd.to_timedelta(long_df['Completion_Time'].dt.weekday, unit='D')
        for week_start in sorted(long_df['Week_Start'].dropna().unique()):
            week_data = long_df[long_df['Week_Start'] == week_start]
            expected = [week_start + pd.Timedelta(days=i) for i in range(7)]
            counts = week_data['Date'].value_counts().reindex(expected, fill_value=0)

            fig, ax = plt.subplots(figsize=(10, 5))
            ax.bar([d.strftime('%a\n%m-%d') for d in expected], counts.values, color='skyblue', edgecolor='black')
            ax.bar_label(ax.containers[0], padding=3, fontweight='bold')
            plt.title(f'Throughput: Week of {week_start.strftime("%b %d, %Y")}')
            plt.ylim(0, 35000)
            plt.grid(axis='y', linestyle='--', alpha=0.7)
            plt.tight_layout()
            plt.savefig(f'{OUTPUT_DIR}/03_throughput_week_of_{week_start.strftime("%Y-%m-%d")}.png')
            plt.close()
        print("✅ Saved: Weekly Throughput Charts")
    except Exception as e:
        print(f"❌ Error in Weekly Throughput: {e}")


def generate_analyser_plots(long_df):
    """Plot 04 & 05: Hourly and Buzz vs Woody"""
    try:
        # 04 Hourly
        tests_per_hour = long_df['Hour'].value_counts().reindex(range(24), fill_value=0)
        colors = ['#aec6cf' if (0 <= h < 6 or 22 <= h <= 23) else '#bdfcc9' if 6 <= h < 14 else '#ffb3ba' for h in
                  range(24)]
        plt.figure(figsize=(12, 5))
        plt.bar(tests_per_hour.index, tests_per_hour.values, color=colors, edgecolor='black')
        plt.title('Analyser Utilization by Hour')
        plt.legend(handles=[Patch(facecolor='#aec6cf', label='Night'), Patch(facecolor='#bdfcc9', label='Morning'),
                            Patch(facecolor='#ffb3ba', label='Late')], loc='upper right')
        plt.savefig(f'{OUTPUT_DIR}/04_hourly_throughput.png')
        plt.close()

        # 05 Daily Buzz vs Woody
        for d in sorted(long_df['Date'].dropna().unique()):
            pivot = long_df[long_df['Date'] == d].groupby(['Hour', 'Analyser']).size().unstack(fill_value=0).reindex(
                range(24), fill_value=0)
            for col in ['Buzz', 'Woody']:
                if col not in pivot.columns: pivot[col] = 0
            fig, ax = plt.subplots(figsize=(12, 5))
            ax.bar(np.arange(24) - 0.2, pivot['Buzz'], 0.4, label='Buzz', color='royalblue')
            ax.bar(np.arange(24) + 0.2, pivot['Woody'], 0.4, label='Woody', color='darkorange')
            ax.set_title(f"Activity: Buzz vs Woody ({d})");
            ax.legend();
            plt.tight_layout()
            plt.savefig(f'{DAILY_DIR}/{d}_analyser_activity.png');
            plt.close()
        print("✅ Saved: Hourly and Machine Activity Charts")
    except Exception as e:
        print(f"❌ Error in Analyser Plots: {e}")


def generate_sorting_registry(df):
    """
    CSV 09: Sorting Registry
    - Sorted by LabID
    - Includes Overall Status, First Pass Time, and Completed Time
    """
    try:
        print("Generating Sorting Registry (CSV 09)...")

        analytes = [
            'Albumin', 'APO-A', 'APO-B', 'Lipase', 'Lipoprotein A',
            'Cholesterol', 'Triglycerides', 'HDL Cholesterol', 'Cystatin C',
            'Creatinine Enymatic', 'GGT', 'AST2', 'CRP-HS'
        ]

        # 1. Start with IDs, Status, and the calculated Times
        # first_pass_dt and completed_dt are calculated in run_analysis()
        registry = df[['Barcode', 'Order ID', 'Overall_Status', 'first_pass_dt', 'completed_dt']].copy()

        # Rename for professional reporting
        registry.rename(columns={
            'Barcode': 'ExternalID',
            'Order ID': 'LabID',
            'first_pass_dt': 'First_Pass_Time',
            'completed_dt': 'Completed_Time'
        }, inplace=True)

        # 2. Add binary status for each individual Analyte
        for analyte in analytes:
            result_col = f"{analyte}_Result"
            if result_col in df.columns:
                registry[analyte] = np.where(df[result_col].notnull(), 'Complete', '')
            else:
                registry[analyte] = ''

        # 3. Calculate outstanding count
        registry['Outstanding_Analytes'] = (registry[analytes] != 'Complete').sum(axis=1)

        # 4. Reorder columns: Identifiers -> Status -> Times -> Volume -> Individual Tests
        cols = [
                   'ExternalID', 'LabID', 'Overall_Status',
                   'First_Pass_Time', 'Completed_Time',
                   'Outstanding_Analytes'
               ] + analytes

        registry = registry[cols]

        # 5. SORT BY LAB ID (Numerical sort)
        registry['LabID_numeric'] = pd.to_numeric(registry['LabID'], errors='coerce')
        registry = registry.sort_values(by='LabID_numeric', ascending=True).drop(columns=['LabID_numeric'])

        # 6. Save the report
        registry_path = f'{OUTPUT_DIR}/09_sorting_registry.csv'
        registry.to_csv(registry_path, index=False)
        print(f"✅ Saved: 09_sorting_registry.csv (with Times)")

    except Exception as e:
        print(f"❌ Error in Sorting Registry: {e}")


def generate_sorting_grid(df):
    """
    CSV 10: LabID Sorting Grid (100-wide map)
    - Rows: Sequential Prefix (e.g., 80625)
    - Empty Cell: No LabID exists for that Prefix/Suffix combination.
    - 0: LabID exists and all 13 tests are complete.
    - 1-13: LabID exists and shows the number of outstanding tests.
    """
    try:
        print("Generating LabID Sorting Grid (Empty-Aware Map)...")

        # 1. Calculate outstanding count
        result_cols = [c for c in df.columns if c.endswith('_Result')]
        df['outstanding_count'] = 13 - df[result_cols].notnull().sum(axis=1)

        # 2. Filter for valid LabIDs only
        temp_df = df[['Order ID', 'outstanding_count']].copy()
        temp_df['LabID_num'] = pd.to_numeric(temp_df['Order ID'], errors='coerce')

        # Ignore junk/noise IDs to set the correct starting prefix
        temp_df = temp_df.dropna(subset=['LabID_num'])
        temp_df = temp_df[temp_df['LabID_num'] > 100]

        if temp_df.empty:
            print("⚠️ No valid LabIDs found to generate Sorting Grid.")
            return

        # 3. Split into Prefix and Suffix
        temp_df['Prefix'] = temp_df['LabID_num'].astype(int) // 100
        temp_df['Suffix'] = temp_df['LabID_num'].astype(int) % 100

        # 4. Pivot the data
        # 'first' ensures we pick one if a LabID appears twice
        pivot = temp_df.pivot_table(
            index='Prefix',
            columns='Suffix',
            values='outstanding_count',
            aggfunc='first'
        )

        # 5. FORCE CONTINUOUS PREFIX & 100 COLUMNS
        min_prefix = int(pivot.index.min())
        max_prefix = int(pivot.index.max())
        all_prefixes = range(min_prefix, max_prefix + 1)

        # Reindexing WITHOUT fill_value=0 keeps missing samples as NaN (Empty)
        pivot = pivot.reindex(index=all_prefixes, columns=range(100))

        # 6. Convert to Nullable Integer (keeps NaN as empty but shows 0 for complete)
        pivot = pivot.astype('Int64')

        # Format column headers as 00, 01, 02...
        pivot.columns = [f"{c:02d}" for c in pivot.columns]

        # 7. Save
        grid_path = f'{OUTPUT_DIR}/10_labid_sorting_grid.csv'
        # index=True is required to show the Prefix on the left
        pivot.to_csv(grid_path, index_label='Prefix')

        print(f"✅ Saved: 10_labid_sorting_grid.csv (Starting at {min_prefix})")

    except Exception as e:
        print(f"❌ Error in LabID Sorting Grid: {e}")


def generate_hourly_progress(df):
    """
    CSV 11: Hourly Progress
    - The 'Source of Truth' for all time-based analysis.
    - Uses strict calendar hours.
    """
    try:
        print("Generating Hourly Progress (CSV 11)...")

        # Create hourly buckets for First Pass and Completions
        # Note: lowercase 'h' is required for newer Pandas versions
        fp = df.set_index('first_pass_dt').resample('h').size().rename('First_Pass')
        cp = df.set_index('completed_dt').resample('h').size().rename('Completed')

        # Combine into one table
        hourly_df = pd.concat([fp, cp], axis=1).fillna(0).astype(int)

        # Force the timeline to show every hour from start to finish
        full_range = pd.date_range(start=hourly_df.index.min(), end=hourly_df.index.max(), freq='h')
        hourly_df = hourly_df.reindex(full_range, fill_value=0)

        hourly_df.to_csv(f'{OUTPUT_DIR}/11_hourly_progress.csv', index_label='DateTime')
        print("✅ Saved: 11_hourly_progress.csv")
        return hourly_df

    except Exception as e:
        print(f"❌ Error in Hourly Progress: {e}")
        return None


def generate_shift_reports(hourly_df):
    """
    CSV 07 & 08: Shift Reports
    - Queries 11_hourly_progress to sum volume within specific windows.
    - Weekdays: 8h windows starting at 06:00, 14:00, and 22:00.
    - Weekends: 12h windows starting at 08:00 and 20:00.
    """
    if hourly_df is None: return
    try:
        print("Generating Shift Performance Reports (CSV 07 & 08)...")

        dates = sorted(hourly_df.index.normalize().unique())
        shift_data = []

        for d in dates:
            is_weekend = d.weekday() >= 5  # 5=Sat, 6=Sun

            # Set rules for the day
            if not is_weekend:
                starts, names, window = [6, 14, 22], ["Morning", "Late", "Night"], 8
            else:
                starts, names, window = [8, 20], ["Weekend Day", "Weekend Night"], 12

            day_summary = {"Date": d}
            for start_hour, name in zip(starts, names):
                # Calculate the exact window (e.g., 10pm + 8 hours)
                start_dt = pd.Timestamp(d) + pd.Timedelta(hours=start_hour)
                end_dt = start_dt + pd.Timedelta(hours=window - 1, minutes=59)

                # Sum from the hourly source-of-truth
                block = hourly_df.loc[start_dt:end_dt]
                day_summary[f"FP_{name}"] = block['First_Pass'].sum()
                day_summary[f"CP_{name}"] = block['Completed'].sum()

            shift_data.append(day_summary)

        # Build and split the tables
        results = pd.DataFrame(shift_data).set_index('Date').fillna(0).astype(int)

        # Save First Pass (07)
        fp_cols = [c for c in results.columns if c.startswith('FP_')]
        results[fp_cols].rename(columns=lambda x: x.replace('FP_', '')).to_csv(f'{OUTPUT_DIR}/07_shift_first_pass.csv')

        # Save Completions (08)
        cp_cols = [c for c in results.columns if c.startswith('CP_')]
        results[cp_cols].rename(columns=lambda x: x.replace('CP_', '')).to_csv(f'{OUTPUT_DIR}/08_shift_completion.csv')

        print("✅ Saved: Shift Performance Reports (Night Shift correctly attributed)")

    except Exception as e:
        print(f"❌ Error in Shift Reports: {e}")

def generate_daily_analyte_summary(long_df):
    """
    CSV 02: Daily Analyte Summary
    - Forces sequential dates (shows gaps with 0 volume).
    - Uses strict analyte ordering based on lab requirements.
    - Includes daily and analyte totals.
    """
    try:
        print("Generating Daily Analyte Summary (CSV 02 - Sequential)...")

        # 1. Define the strict order from the image
        analyte_order = [
            'Albumin', 'APO-A', 'APO-B', 'Lipase', 'Lipoprotein A',
            'Cholesterol', 'Triglycerides', 'HDL Cholesterol', 'Cystatin C',
            'Creatinine Enymatic', 'GGT', 'AST2', 'CRP-HS'
        ]

        # 2. Create the initial crosstab
        summary_table = pd.crosstab(
            index=long_df['Date'],
            columns=long_df['Test_Name']
        )

        # 3. Force Sequential Dates (Fill gaps between min/max date)
        all_dates = pd.date_range(start=summary_table.index.min(), end=summary_table.index.max(), freq='d').date
        summary_table = summary_table.reindex(all_dates, fill_value=0)

        # 4. Ensure all analytes exist in the table and are in the correct order
        # This adds columns for analytes that might have 0 hits in the dataset
        for analyte in analyte_order:
            if analyte not in summary_table.columns:
                summary_table[analyte] = 0

        summary_table = summary_table[analyte_order]

        # 5. Add Totals (Margins) manually after reindexing to ensure accuracy
        summary_table['Total'] = summary_table.sum(axis=1)

        # Add the bottom 'Total' row
        total_row = summary_table.sum().to_frame().T
        total_row.index = ['Total']
        summary_table = pd.concat([summary_table, total_row])

        # 6. Save to CSV
        summary_path = f'{OUTPUT_DIR}/02_daily_analyte_summary.csv'
        summary_table.to_csv(summary_path, index_label='Date')
        print(f"✅ Saved: 02_daily_analyte_summary.csv (Sequential & Ordered)")

    except Exception as e:
        print(f"❌ Error in Daily Analyte Summary: {e}")


def generate_shift_reports(hourly_df):
    """
    CSV 07 & 08: Shift Performance
    - Queries 11_hourly_progress to sum volume within specific shift windows.
    - Weekdays: 8-hour windows starting at 06:00, 14:00, and 22:00.
    - Weekends: 12-hour windows starting at 08:00 and 20:00.
    - Night shifts attribute all work back to the date the shift started.
    """
    if hourly_df is None: return
    try:
        print("Generating Shift Performance Reports (CSV 07 & 08)...")

        # Get every date represented in the hourly timeline
        dates = sorted(hourly_df.index.normalize().unique())
        shift_data = []

        for d in dates:
            is_weekend = d.weekday() >= 5  # Sat=5, Sun=6

            # Define operational parameters for this specific day
            if not is_weekend:
                starts = [6, 14, 22]
                names = ["Morning", "Late", "Night"]
                window = 8
            else:
                starts = [8, 20]
                names = ["Weekend Day", "Weekend Night"]
                window = 12

            # Aggregate volume for each shift window
            day_summary = {"Date": d}
            for start_hour, name in zip(starts, names):
                # Calculate the exact timestamp window for this shift
                start_dt = pd.Timestamp(d) + pd.Timedelta(hours=start_hour)
                end_dt = start_dt + pd.Timedelta(hours=window - 1, minutes=59)

                # Slice the hourly source-of-truth table for this window
                block = hourly_df.loc[start_dt:end_dt]

                # Store results with unique keys
                day_summary[f"FP_{name}"] = block['First_Pass'].sum()
                day_summary[f"CP_{name}"] = block['Completed'].sum()

            shift_data.append(day_summary)

        # Build the final dataframe and split into First Pass and Completion files
        results = pd.DataFrame(shift_data).set_index('Date').fillna(0).astype(int)

        # Save First Pass Report
        fp_cols = [c for c in results.columns if c.startswith('FP_')]
        results[fp_cols].rename(columns=lambda x: x.replace('FP_', '')).to_csv(f'{OUTPUT_DIR}/07_shift_first_pass.csv')

        # Save Completion Report
        cp_cols = [c for c in results.columns if c.startswith('CP_')]
        results[cp_cols].rename(columns=lambda x: x.replace('CP_', '')).to_csv(f'{OUTPUT_DIR}/08_shift_completion.csv')

        print("✅ Saved: Shift Performance Reports")

    except Exception as e:
        print(f"❌ Error in Shift Reports: {e}")


# --- MAIN EXECUTION ---
def run_analysis():
    print(f"🚀 Starting Analysis Pipeline on {INPUT_FILE}...")
    try:
        # Load the raw data
        df = pd.read_csv(INPUT_FILE)
    except FileNotFoundError:
        print(f"CRITICAL ERROR: {INPUT_FILE} not found. Please run the data pipeline first.")
        return

    # Prepare output directories
    for folder in [OUTPUT_DIR, DAILY_DIR]:
        if not os.path.exists(folder):
            os.makedirs(folder)

    # --- 1. SHARED PRE-PROCESSING (Dates & Melting) ---
    # Convert all analyte DateTime columns to actual datetime objects
    dt_cols = [c for c in df.columns if c.endswith('_DateTime')]
    for col in dt_cols:
        df[col] = pd.to_datetime(df[col], errors='coerce')

    # Calculate Global First Pass (minimum touch) and Completion (max touch for 'Complete' status)
    df['first_pass_dt'] = df[dt_cols].min(axis=1)
    df['completed_dt'] = np.where(df['Overall_Status'] == 'Complete', df[dt_cols].max(axis=1), pd.NaT)
    df['completed_dt'] = pd.to_datetime(df['completed_dt'])

    # Create the 'Long Format' data (Melted) for Analyte and Machine analysis
    analytes = [c.replace('_DateTime', '') for c in dt_cols]
    rename_dict = {f"{a}_DateTime": f"DateTime_{a}" for a in analytes}
    rename_dict.update({f"{a}_Analyser": f"Analyser_{a}" for a in analytes})
    rename_dict.update({f"{a}_Result": f"Result_{a}" for a in analytes})

    # Identify metadata columns (Barcode, Rack, Delivery, etc.)
    id_vars = [c for c in df.columns if not any(c.endswith(s) for s in ['_Result', '_Analyser', '_DateTime'])]

    # Perform the melt
    long_df = pd.wide_to_long(df.rename(columns=rename_dict), stubnames=['DateTime', 'Analyser', 'Result'],
                              i=id_vars, j='Test_Name', sep='_', suffix='.*').reset_index()

    # Clean and define Calendar logic for long_df
    long_df = long_df.dropna(subset=['DateTime']).copy()
    long_df['Completion_Time'] = pd.to_datetime(long_df['DateTime'])

    # IMPORTANT: 'Date' is strictly Midnight-to-Midnight calendar logic
    long_df['Date'] = long_df['Completion_Time'].dt.date
    long_df['Hour'] = long_df['Completion_Time'].dt.hour
    long_df['Analyser'] = long_df['Analyser'].apply(shorten_name)

    # --- 2. RUN CALENDAR-BASED PROTECTED MODULES ---
    # These use strict calendar dates (00:00 - 23:59)
    generate_delivery_status(df)
    generate_daily_analyte_summary(long_df)
    generate_status_chart(df)
    generate_outstanding_summary(df)
    generate_first_pass_calendar(df)

    # Sorting Aids
    generate_sorting_registry(df)
    generate_sorting_grid(df)

    # --- 3. RUN OPERATIONAL PROTECTED MODULES ---
    # These apply the Night Shift overlap (credits work to start of shift)
    # Note: lowercase 'h' is used in generate_hourly_progress for compatibility
    hourly_df = generate_hourly_progress(df)
    generate_shift_reports(hourly_df)

    # --- 4. RUN VISUAL CHART MODULES ---
    generate_weekly_throughput(long_df)
    generate_analyser_plots(long_df)

    print("\n" + "=" * 45 + "\n🏁 FULL ANALYSIS COMPLETE\n" + "=" * 45)


if __name__ == "__main__":
    run_analysis()