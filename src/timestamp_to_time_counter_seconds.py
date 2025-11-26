#!/usr/bin/env python
# coding: utf-8

import pandas as pd
import numpy as np
from datetime import datetime

def timestamp_to_time_counter_seconds(df, timestamp_col):
    try:
        df = df.copy()
        df['total_seconds'] = np.nan
        if df[timestamp_col].dropna().empty:
            print(f"Timestamp column {timestamp_col} is empty or all NaN")
            return None
        first_valid_timestamp = df[timestamp_col].dropna().iloc[0]
        try:
            if isinstance(first_valid_timestamp, (int, float)) or pd.to_numeric(first_valid_timestamp, errors='coerce') == first_valid_timestamp:
                df['total_seconds'] = pd.to_numeric(df[timestamp_col], errors='coerce')
                #print(f"Detected numeric timestamp format (seconds) in {timestamp_col}")
        except (ValueError, TypeError):
            pass
        if df['total_seconds'].isna().all():
            try:
                df['total_seconds'] = pd.to_datetime(df[timestamp_col], format='%H:%M:%S.%f', errors='coerce')
                df['total_seconds'] = df['total_seconds'].apply(
                    lambda x: x.hour * 3600 + x.minute * 60 + x.second + x.microsecond / 1e6
                    if pd.notnull(x) else np.nan
                )
                #print(f"Detected HH:MM:SS.mmm timestamp format in {timestamp_col}")
            except (ValueError, TypeError):
                pass
        if df['total_seconds'].isna().all():
            try:
                def parse_underscore_time(timestamp):
                    if isinstance(timestamp, str) and '_' in timestamp:
                        parts = timestamp.split('_')
                        if len(parts) == 4:
                            hours, minutes, seconds, milliseconds = map(float, parts)
                            return hours * 3600 + minutes * 60 + seconds + milliseconds / 1000
                        return np.nan
                df['total_seconds'] = df[timestamp_col].apply(parse_underscore_time)
                #print(f"Detected HH_MM_SS_mmm timestamp format in {timestamp_col}")
            except (ValueError, TypeError):
                pass
        if df['total_seconds'].isna().all():
            print(f"Could not parse timestamps in {timestamp_col}. Unknown format.")
            return None
        if df['total_seconds'].dropna().nunique() <= 1:
            print(f"Timestamps in {timestamp_col} are identical or have only one unique value. Setting time_counter to indices.")
            df['time_counter'] = range(len(df))
            df['delta_time'] = df['time_counter'].diff().fillna(1)
            df['delta_time'] = df['delta_time'].clip(lower=1e-2) # Enforce min delta_time to avoid div/0
            df.drop(columns=['total_seconds'], inplace=True)
            return df
        first_valid_time = df['total_seconds'].dropna().iloc[0]
        df['time_counter'] = df['total_seconds'] - first_valid_time
        df['delta_time'] = df['time_counter'].diff().fillna(np.nan)
        df.drop(columns=['total_seconds'], inplace=True)
        return df
    except Exception as e:
        print(f"Error in timestamp_to_time_counter_seconds: {str(e)}")
        return None
