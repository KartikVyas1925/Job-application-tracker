import pandas as pd
import numpy as np
from sqlalchemy import create_engine, exc as sqlalchemy_exc
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import OneHotEncoder
from sklearn.compose import ColumnTransformer
import warnings

warnings.filterwarnings("ignore", category=UserWarning)

DB_URL = "sqlite:///jobtracker.db"


def get_data_for_training():
    """Connects to the local DB and fetches pre-processed data for training."""
    engine = create_engine(DB_URL)
    query = """
            SELECT d.style, \
                   a.ats_score, \
                   CASE \
                       WHEN a.status = 'Interviewing' OR a.status = 'Offer Received' THEN 1 \
                       ELSE 0 \
                       END as interview_outcome
            FROM document d \
                     JOIN application a ON d.application_id = a.id
            WHERE d.type = 'resume' \
              AND d.style IS NOT NULL \
              AND d.style != ''; \
            """
    try:
        df = pd.read_sql(query, engine)
    # --- MODIFIED: Catching a more specific database error for better debugging ---
    except (sqlalchemy_exc.OperationalError, pd.io.sql.DatabaseError) as e:
        print(f"⚠️  Database query failed. This is normal if the tables don't exist yet. Error: {e}")
        return pd.DataFrame()
    return df


def train_local_model():
    """Loads data from the local database, trains a simple model, and returns its parameters."""
    df = get_data_for_training()

    if df.empty or len(df) < 5:
        print("\nNot enough data to train a local model.")
        return None, 0

    # It's a standard convention in machine learning to use a capital 'X' for the feature matrix
    # and a lowercase 'y' for the target vector.
    X = df[['style', 'ats_score']].fillna(0)
    y = df['interview_outcome']

    if len(set(y)) < 2:
        print("⚠️  Training data contains only one outcome (e.g., all rejections). Cannot train a meaningful model.")
        return None, 0

    # This preprocessor handles different column types correctly.
    preprocessor = ColumnTransformer(
        transformers=[
            ('cat', OneHotEncoder(handle_unknown='ignore'), ['style']),
            ('num', 'passthrough', ['ats_score'])
        ])

    X_processed = preprocessor.fit_transform(X)

    model = LogisticRegression()
    model.fit(X_processed, y)

    params = [model.coef_, model.intercept_]
    print("✅ Local model trained successfully.")

    return params, len(X)

