from pathlib import Path
import joblib
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

FEATURES = ["Insulation", "Temperature", "Num_Occupants", "Avg_Age", "Home_Size"]
TARGET = "Heating_Oil"

df = pd.read_excel("contoh.xls", sheet_name="Sheet1")
X = df[FEATURES]
y = df[TARGET]

preprocessor = ColumnTransformer(
    transformers=[("num", StandardScaler(), FEATURES)]
)

model = Pipeline(
    steps=[
        ("prep", preprocessor),
        ("regressor", RandomForestRegressor(n_estimators=50, random_state=42)),
    ]
)
model.fit(X, y)

out_path = Path("artifacts/model_linier_oil.pkcls")
out_path.parent.mkdir(parents=True, exist_ok=True)
joblib.dump(model, out_path)
print(f"Saved model to {out_path}")