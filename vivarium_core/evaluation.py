"""Explicitly synthetic held-out forecast check, not observational calibration."""
import argparse
import json
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import brier_score_loss
from .engine import Config,World,rng

FEATURES=("day14_shortfall_share","mean_shortfall_share_days8_14","employment_share_day14","cash_per_household_day14","shock_intensity")
THRESHOLD=0.25

def example(seed, shifted=False):
    random=rng(seed,0,10)
    c=Config(population=360,districts=6,days=30,seed=seed,shock_day=8,recovery_day=31,
             shock="transport" if shifted else "wage",shock_pct=int(random.integers(10,101)),
             transport_cost=int(random.integers(15,45)), support_budget=0,support_daily=0,
             policy="memory")
    w=World(c); w.run(14)
    early=w.history[-1]
    x=[early["shortfall"]/c.population,
       sum(r["shortfall"] for r in w.history[7:14])/(7*c.population),
       early["employed"]/c.population,early["household_cash"]/c.population,c.shock_pct/100]
    w.run()
    share=sum(r["shortfall"] for r in w.history[20:30])/(10*c.population)
    return x,int(share>=THRESHOLD)

def evaluate(train=80,test=40):
    if not 10<=train<=1000 or not 10<=test<=1000: raise ValueError("sample count bounds")
    def batch(start,n,shifted=False):
        pairs=[example(i,shifted) for i in range(start,start+n)]
        return np.asarray([p[0] for p in pairs]),np.asarray([p[1] for p in pairs])
    x,y=batch(1000,train)
    if len(set(y))<2: raise ValueError("training target has one class; report failure, do not silently change threshold")
    model=make_pipeline(StandardScaler(),LogisticRegression(random_state=0,max_iter=500)).fit(x,y)
    p=float(y.mean())
    def score(start,shifted):
        xx,yy=batch(start,test,shifted)
        pred=model.predict_proba(xx)[:,1]
        bins=[]
        for i in range(5):
            mask=(pred>=i/5)&(pred<((i+1)/5) if i<4 else pred<=1)
            if mask.any():bins.append({"bin":i,"count":int(mask.sum()),"mean_probability":float(pred[mask].mean()),"observed_rate":float(yy[mask].mean())})
        return {"seed_start":start,"n":test,"event_rate":float(yy.mean()),"model_brier":float(brier_score_loss(yy,pred)),
                "base_rate_brier":float(brier_score_loss(yy,np.full(test,p))),
                "persistence_brier":float(brier_score_loss(yy,xx[:,0]>=THRESHOLD)),"reliability_bins":bins}
    return {"synthetic":True,"target":"Mean shortfall share on days 21–30 >= 0.25",
            "feature_cutoff_day":14,"features":FEATURES,"training_seed_start":1000,"training_n":train,"training_base_rate":p,
            "ordinary":score(3000,False),"shifted_transport":score(5000,True),
            "weights":{"coef":model[-1].coef_[0].tolist(),"intercept":model[-1].intercept_.tolist(),
                       "mean":model[0].mean_.tolist(),"scale":model[0].scale_.tolist()}}

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--train",type=int,default=80);p.add_argument("--test",type=int,default=40);a=p.parse_args()
    print(json.dumps(evaluate(a.train,a.test),indent=2,allow_nan=False))
