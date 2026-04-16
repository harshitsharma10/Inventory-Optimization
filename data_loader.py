import pandas as pd

def load_inventory(filepath: str) -> pd.DataFrame:
    """
    Loads and validates mock inventory data from a CSV file.
    
    Args:
        filepath (str): The path to the CSV file.
        
    Returns:
        pd.DataFrame: Cleaned and validated dataframe.
    
    Raises:
        ValueError: If required columns run missing.
    """
    required_cols = [
        'product_id', 'product_name', 'category', 'current_stock',
        'avg_daily_sales', 'lead_time_days', 'safety_stock', 
        'reorder_level', 'seasonality_flag'
    ]
    
    try:
        df = pd.read_csv(filepath)
    except Exception as e:
        raise ValueError(f"Failed to read CSV at {filepath}: {e}")

    missing_cols = [col for col in required_cols if col not in df.columns]
    if missing_cols:
        raise ValueError(f"Missing required columns in CSV: {missing_cols}")

    # Coerce numeric columns and fill NaNs
    df['avg_daily_sales'] = pd.to_numeric(df['avg_daily_sales'], errors='coerce').fillna(1.0)
    df['safety_stock'] = pd.to_numeric(df['safety_stock'], errors='coerce').fillna(0).astype(int)
    df['current_stock'] = pd.to_numeric(df['current_stock'], errors='coerce').fillna(0).astype(int)
    df['lead_time_days'] = pd.to_numeric(df['lead_time_days'], errors='coerce').fillna(7).astype(int)
    df['reorder_level'] = pd.to_numeric(df['reorder_level'], errors='coerce').fillna(0).astype(int)

    # Clean string columns
    str_cols = ['product_id', 'product_name', 'category', 'seasonality_flag']
    for col in str_cols:
        df[col] = df[col].astype(str).str.strip()

    return df
