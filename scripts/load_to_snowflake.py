import os
from pathlib import Path

import pandas as pd
import snowflake.connector
from dotenv import load_dotenv
from snowflake.connector.pandas_tools import write_pandas


load_dotenv()

print("Upload successful:", success)
print("Chunks loaded:", chunks)
print("Rows loaded:", rows)

CSV_PATH = Path("data/dlf_property.csv")
TABLE_NAME = "DLF_PROPERTY"


def main():
    if not CSV_PATH.exists():
        raise FileNotFoundError(f"CSV file not found: {CSV_PATH}")

    df = pd.read_csv(CSV_PATH)

    df.columns = [col.upper() for col in df.columns]

    if "REPORTING_MONTH" in df.columns:
        df["REPORTING_MONTH"] = pd.to_datetime(df["REPORTING_MONTH"]).dt.date

    conn = snowflake.connector.connect(
        account=os.getenv("SNOWFLAKE_ACCOUNT"),
        user=os.getenv("SNOWFLAKE_USER"),
        password=os.getenv("SNOWFLAKE_PASSWORD"),
        role=os.getenv("SNOWFLAKE_ROLE"),
        warehouse=os.getenv("SNOWFLAKE_WAREHOUSE"),
        database=os.getenv("SNOWFLAKE_DATABASE"),
        schema=os.getenv("SNOWFLAKE_SCHEMA"),
    )

    try:
        cursor = conn.cursor()

        cursor.execute(f"TRUNCATE TABLE {TABLE_NAME}")

        success, chunks, rows, output = write_pandas(
            conn=conn,
            df=df,
            table_name=TABLE_NAME,
            auto_create_table=False,
            overwrite=False,
        )

        print("Upload successful:", success)
        print("Chunks loaded:", chunks)
        print("Rows loaded:", rows)

    finally:
        conn.close()


if __name__ == "__main__":
    main()