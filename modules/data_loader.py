import pandas as pd
import numpy as np


def prepare_data(file_path):
    try:
        df = pd.read_csv(file_path)
        dt_cols = [c for c in df.columns if c.endswith('_DateTime')]
        for col in dt_cols:
            df[col] = pd.to_datetime(df[col], errors='coerce')

        # Shared Calculations
        df['first_pass_dt'] = df[dt_cols].min(axis=1)
        df['completed_dt'] = np.where(df['Overall_Status'] == 'Complete', df[dt_cols].max(axis=1), pd.NaT)

        # Logic to create long_df (the "melted" data)
        # ... [Reuse your existing wide_to_long logic here] ...

        return df, long_df
    except Exception as e:
        print(f"Error loading data: {e}")
        return None, None