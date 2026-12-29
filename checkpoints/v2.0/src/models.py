"""Separate public predictive-maintenance benchmarks; never infer real or fictional factory state."""
from __future__ import annotations
import argparse, hashlib, json, io, warnings, zipfile
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.metrics import (precision_score,recall_score,f1_score,average_precision_score,
                             roc_auc_score,brier_score_loss,confusion_matrix,mean_absolute_error,mean_squared_error)
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder,StandardScaler
from sklearn.model_selection import GroupShuffleSplit

ROOT=Path(__file__).resolve().parents[1]
AI4I=ROOT/"data/bronze/reference/ai4i2020.csv"
REPORT=ROOT/"data/gold/maintenance_benchmark.json"
FEATURES=["Type","Air temperature [K]","Process temperature [K]","Rotational speed [rpm]","Torque [Nm]","Tool wear [min]"]
TARGET="Machine failure";SEED=42
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def classifier_metrics(y,p):
    pred=np.asarray(p)>=.5
    tn,fp,fn,tp=confusion_matrix(y,pred,labels=[0,1]).ravel()
    return {"precision":float(precision_score(y,pred,zero_division=0)),"recall":float(recall_score(y,pred,zero_division=0)),
            "f1":float(f1_score(y,pred,zero_division=0)),"average_precision":float(average_precision_score(y,p)),
            "roc_auc":float(roc_auc_score(y,p)),"brier":float(brier_score_loss(y,p)),
            "tn":int(tn),"fp":int(fp),"fn":int(fn),"tp":int(tp),"n":int(len(y))}
def preprocessor():
    return ColumnTransformer([("type",OneHotEncoder(handle_unknown="ignore",sparse_output=False),["Type"]),
                              ("sensors",StandardScaler(),FEATURES[1:])])
def run_ai4i(path=AI4I):
    df=pd.read_csv(path).sort_values("UDI").reset_index(drop=True)
    assert len(df)==10000 and df["UDI"].is_unique and df[FEATURES+[TARGET]].notna().all().all()
    assert df[TARGET].isin([0,1]).all()
    # Consecutive blocks with 200-row purge gaps: no random splitting of correlated random-walk temperatures.
    groups={"train":df[df.UDI.between(1,5800)],"development":df[df.UDI.between(6001,7800)],"holdout":df[df.UDI.between(8001,10000)]}
    train=groups["train"];dev=groups["development"];test=groups["holdout"]
    models={"majority_baseline":make_pipeline(preprocessor(),DummyClassifier(strategy="most_frequent")),
            "logistic_balanced":make_pipeline(preprocessor(),LogisticRegression(class_weight="balanced",max_iter=1000,random_state=SEED)),
            "random_forest":make_pipeline(preprocessor(),RandomForestClassifier(n_estimators=160,max_depth=12,min_samples_leaf=3,class_weight="balanced_subsample",random_state=SEED,n_jobs=2))}
    results={}
    for name,model in models.items():
        model.fit(train[FEATURES],train[TARGET])
        p=model.predict_proba(dev[FEATURES])[:,1]
        results[name]={"development":classifier_metrics(dev[TARGET],p)}
    selected=max(models,key=lambda k:results[k]["development"]["f1"])
    for name,model in models.items():
        p=model.predict_proba(test[FEATURES])[:,1]
        results[name]["holdout"]=classifier_metrics(test[TARGET],p)
    yhat=models[selected].predict_proba(test[FEATURES])[:,1]
    # Public benchmark predictions are exportable under the source CC BY 4.0; no plant machine IDs included.
    out=pd.DataFrame({"UDI":test.UDI.to_numpy(),"actual_failure":test[TARGET].to_numpy(),"experimental_score":yhat,"predicted_failure":(yhat>=.5).astype(int)})
    silver=ROOT/"data/silver/reference";gold=ROOT/"data/gold/reference"
    silver.mkdir(parents=True,exist_ok=True);gold.mkdir(parents=True,exist_ok=True)
    df[["UDI"]+FEATURES+[TARGET]].to_csv(silver/"ai4i_features.csv",index=False)
    out.to_csv(gold/"ai4i_holdout_predictions.csv",index=False,float_format="%.10f")
    return {"source":"UCI AI4I 2020 Predictive Maintenance Dataset","source_type":"benchmark público sintético","citation":"AI4I 2020 Predictive Maintenance Dataset (2020). UCI Machine Learning Repository. DOI 10.24432/C5HS5C. S. Matzka.",
            "url":"https://archive.ics.uci.edu/dataset/601/ai4i+2020+predictive+maintenance+dataset",
            "license":"CC BY 4.0","license_url":"https://creativecommons.org/licenses/by/4.0/","retrieved_at":"2026-12-29","sha256":sha(path),
            "data_rows":len(df),"class_positive_total":int(df[TARGET].sum()),"features":FEATURES,"target":TARGET,
            "excluded":["UDI","Product ID","TWF","HDF","PWF","OSF","RNF"],"threshold":.5,"selected_model":selected,
            "selection_metric":"F1 desenvolvimento","splits":{k:{"from":int(v.UDI.min()),"to":int(v.UDI.max()),"n":len(v),"positive":int(v[TARGET].sum())} for k,v in groups.items()},
            "purged_rows":400,"models":results,"limitations":"Sequência artificial por UDI, sem IDs de máquina nem datas; blocos consecutivos com lacunas são uma avaliação conservadora por ordem, não validação longitudinal por ativo. Classificação simultânea em dataset sintético, sem horizonte temporal nem calibração dedicada; score não é probabilidade operacional nem previsão de falha futura."}

NASA_URL="https://data.nasa.gov/dataset/cmapss-jet-engine-simulated-data"
NASA_DOWNLOAD="https://data.nasa.gov/docs/legacy/CMAPSSData.zip"
def read_fd001(path):
    with zipfile.ZipFile(path) as z:
        def read(name):return pd.read_csv(io.BytesIO(z.read(name)),sep=r"\s+",header=None)
        train=read("train_FD001.txt");test=read("test_FD001.txt");truth=read("RUL_FD001.txt")
    columns=["unit","cycle",*[f"setting{i}" for i in range(1,4)],*[f"sensor{i}" for i in range(1,22)]]
    assert train.shape[1]==test.shape[1]==len(columns)
    train.columns=columns;test.columns=columns
    assert train.unit.nunique()==test.unit.nunique()==len(truth)==100
    assert not train.isna().any().any() and not test.isna().any().any()
    assert not train.duplicated(["unit","cycle"]).any() and not test.duplicated(["unit","cycle"]).any()
    return train,test,truth.iloc[:,0].to_numpy()
def nasa_features(df):
    df=df.sort_values(["unit","cycle"]).copy()
    sensor_cols=[c for c in df if c.startswith("setting") or c.startswith("sensor")]
    # Strictly trailing windows grouped by unit; independent per train/development/test frame.
    rolling=df.groupby("unit",sort=False)[sensor_cols].rolling(5,min_periods=1).mean().reset_index(level=0,drop=True)
    rolling.columns=[c+"_trailing5" for c in rolling.columns]
    return pd.concat([df[["unit","cycle"]+sensor_cols],rolling],axis=1)
def rul_metrics(y,p):
    p=np.maximum(0,np.asarray(p));return {"mae":float(mean_absolute_error(y,p)),"rmse":float(np.sqrt(mean_squared_error(y,p))),"n_engines":int(len(y))}
def rul_fit(path):
    train,test,truth=read_fd001(path)
    train["rul"]=train.groupby("unit").cycle.transform("max")-train.cycle
    f=nasa_features(train);columns=[c for c in f if c!="unit"]
    train_idxs,dev_idxs=next(GroupShuffleSplit(n_splits=1,test_size=.2,random_state=SEED).split(f,groups=f.unit))
    train_ids=sorted(f.iloc[train_idxs].unit.unique()); dev_ids=sorted(f.iloc[dev_idxs].unit.unique())
    assert set(train_ids).isdisjoint(dev_ids)
    rng=np.random.default_rng(SEED)
    dev_frame=f[f.unit.isin(dev_ids)];dev_ends=[]
    for _,group in dev_frame.groupby("unit"):
        cut=max(1,int(len(group)*rng.uniform(.45,.9)))
        dev_ends.append(group.iloc[cut-1].name)
    ytrain=train["rul"].loc[f.iloc[train_idxs].index].to_numpy()
    ydev=train["rul"].loc[dev_ends].to_numpy()
    Xtrain=f.iloc[train_idxs][columns];Xdev=f.loc[dev_ends,columns]
    median_train=float(train[train.unit.isin(train_ids)].groupby("unit").cycle.max().median())
    models={"median_lifetime_baseline":None,
            "ridge":make_pipeline(StandardScaler(),Ridge(alpha=20)),
            "random_forest":RandomForestRegressor(n_estimators=80,max_depth=12,min_samples_leaf=5,random_state=SEED,n_jobs=2)}
    results={}
    for name,mod in models.items():
        if mod is None:p=np.maximum(0,median_train-Xdev.cycle.to_numpy())
        else:mod.fit(Xtrain,ytrain);p=mod.predict(Xdev)
        results[name]={"development":rul_metrics(ydev,p)}
    selected=min(models,key=lambda k:results[k]["development"]["rmse"])
    # Keep development partition out of final fitting; evaluate every candidate independently as declared.
    t=nasa_features(test).groupby("unit",sort=True).tail(1)
    assert t.unit.tolist()==list(range(1,101))
    for name,mod in models.items():
        p=np.maximum(0,median_train-t.cycle.to_numpy()) if mod is None else mod.predict(t[columns])
        results[name]["holdout"]=rul_metrics(truth,p)
    return {"source":"NASA C-MAPSS FD001","source_type":"benchmark público simulado de motores de aeronaves",
            "url":NASA_URL,"download":NASA_DOWNLOAD,"retrieved_at":"2026-12-29","license":"Não especificada no catálogo; dados e modelos não redistribuídos",
            "citation":"Saxena, A.; Goebel, K.; Simon, D.; Eklund, N. Damage Propagation Modeling for Aircraft Engine Run-to-Failure Simulation. PHM08, 2008.",
            "sha256":sha(path),"train_rows":len(train),"test_rows":len(test),"train_engines":len(train_ids),"development_engines":len(dev_ids),
            "official_holdout_engines":len(truth),"train_unit_ids":[int(i) for i in train_ids],"development_unit_ids":[int(i) for i in dev_ids],
            "features":columns,"selected_model":selected,"selection_metric":"RMSE desenvolvimento em 20 trajetórias truncadas de motores separados",
            "models":results,"units":"ciclos de operação do benchmark; não horas de máquinas industriais",
            "limitations":"Treino usa trajetórias até falha (rótulo calculado por máximo de ciclo); desenvolvimento seleciona um prefixo por ativo, holdout usa última observação oficial de outros 100 motores. Sensores e modelos de propulsão simulados não são transferíveis às máquinas desta fábrica."}
def main():
    p=argparse.ArgumentParser();p.add_argument("--nasa-zip",type=Path,help="Arquivo NASA obtido separadamente; não será copiado ao projeto.")
    args=p.parse_args()
    old=json.loads(REPORT.read_text()) if REPORT.exists() else {}
    if args.nasa_zip:
        nasa=rul_fit(args.nasa_zip)
    else:
        nasa=old.get("nasa",{"source":"NASA C-MAPSS FD001","url":NASA_URL,"download":NASA_DOWNLOAD,"license":"Não especificada","status":"Não executado nesta instalação: forneça --nasa-zip obtido separadamente."})
    report={"purpose":"Benchmarks públicos separados dos registros sintéticos da fábrica. Nenhuma pontuação atribuída às máquinas fictícias.","ai4i":run_ai4i(),"nasa":nasa}
    REPORT.parent.mkdir(parents=True,exist_ok=True);REPORT.write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False)+"\n")
    print("UCI:",report["ai4i"]["selected_model"],report["ai4i"]["models"][report["ai4i"]["selected_model"]]["holdout"])
    print("NASA:",nasa.get("selected_model",nasa.get("status")),nasa.get("models",{}).get(nasa.get("selected_model"),{}).get("holdout"))
if __name__=="__main__":main()
