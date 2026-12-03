"""Train a demonstration MLP mastery estimator on synthetic data.
Replace synthetic data with consented, anonymized learner data before making efficacy claims."""
import numpy as np, joblib, json
from sklearn.model_selection import train_test_split
from sklearn.neural_network import MLPRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
rng=np.random.default_rng(42); n=2000
accuracy=rng.uniform(0,1,n); seconds=rng.uniform(5,120,n); hints=rng.integers(0,5,n); confidence=rng.integers(1,6,n)
y=np.clip(100*(.62*accuracy+.18*(1-seconds/120)+.10*(1-hints/4)+.10*(confidence-1)/4)+rng.normal(0,5,n),0,100)
X=np.column_stack([accuracy,seconds,hints,confidence]); Xtr,Xte,ytr,yte=train_test_split(X,y,test_size=.2,random_state=42)
model=make_pipeline(StandardScaler(),MLPRegressor(hidden_layer_sizes=(16,8),max_iter=800,random_state=42,early_stopping=True))
model.fit(Xtr,ytr); pred=np.clip(model.predict(Xte),0,100)
joblib.dump(model,"mlp_mastery.joblib")
print(json.dumps({"dataset_type":"synthetic_demo_data","samples":n,"MAE":mean_absolute_error(yte,pred),"RMSE":mean_squared_error(yte,pred)**.5,"R2":r2_score(yte,pred)},indent=2))
