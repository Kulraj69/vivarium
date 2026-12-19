"""Cognitive extension of the authoritative Vivarium economic world.

The old fast path remains separate. Models propose typed intentions; the world
executes matching, ledger and competence constraints. No model self-modification.
"""
from dataclasses import asdict, dataclass
from hashlib import sha256
import json
import numpy as np
from .engine import Config, World, digest, canonical, rng
from .cognition_provider import Decision, GOALS, ECONOMIC, SOCIAL, PROMPT_VERSION, ReplayMismatch

SCHEMA="vivarium.cognition.snapshot.v1"
@dataclass(frozen=True)
class CognitionConfig:
    mode:str="offline"
    model:str="qwen2.5:3b"
    calls_per_day:int=2
    total_calls:int=24
    memory_limit:int=40
    relation_limit:int=20
    exploration_pct:int=15
    timeout:int=20
    def __post_init__(self):
        if self.mode not in ("offline","ollama"): raise ValueError("unknown cognition mode")
        import re
        if not isinstance(self.model,str) or not re.fullmatch(r"[A-Za-z0-9_.:/-]{1,96}",self.model) or "cloud" in self.model.lower():
            raise ValueError("local model name required")
        for k,lo,hi in (("calls_per_day",0,16),("total_calls",0,1000),("memory_limit",4,128),
                        ("relation_limit",1,64),("exploration_pct",0,100),("timeout",1,60)):
            v=getattr(self,k)
            if type(v) is not int or not lo<=v<=hi: raise ValueError(k+" out of range")

def choose_memory(memories, goal, peer, day, limit=5):
    # Retrieval combines importance, goal and peer relevance, and recency.
    ranked=sorted(enumerate(memories),key=lambda p:(
        4*p[1]["importance"]+3*(p[1]["goal"]==goal)+4*(peer is not None and p[1]["peer"]==peer)
        +max(0,8-(day-p[1]["day"])),p[0]),reverse=True)
    return [m for _,m in ranked[:limit]]

class CognitiveWorld(World):
    def __init__(self,config,cognition=None,provider=None):
        if config.population>512 or config.days>120:
            raise ValueError("cognitive world limit: 512 households and 120 days")
        super().__init__(config)
        self.cognition=cognition or CognitionConfig()
        self.provider=provider
        if self.cognition.mode=="ollama" and self.cognition.total_calls and self.cognition.calls_per_day and provider is None:
            raise ValueError("Ollama mode requires an explicit live or replay provider")
        self.traits=rng(config.seed,0,31).integers(0,101,self.n).tolist()
        self.states=[{"goal":"survive","goal_since":0,"goal_changes":0,"memory":[],
                      "relations":{},"q":{},"social_q":{},"reward_total":0} for _ in range(self.n)]
        self.transcript=[];self.social_events=[];self.cognitive_history=[];self.source=None
        self._decisions=[];self._obs=[];self._pairs=[];self._social_outcome={}

    def _peers(self,day):
        peers=[None]*self.n; pairs=[]
        order=rng(self.config.seed,day,32).permutation(self.n)
        for d in range(self.config.districts):
            ids=order[self.district[order]==d]
            for a,b in zip(ids[::2],ids[1::2]):
                a,b=int(a),int(b); peers[a]=b;peers[b]=a;pairs.append((a,b))
        self._pairs=pairs
        return peers

    def _context(self,i,obs,peers,day,price):
        j=peers[i]
        current=self.states[i]
        cash=int(self.cash[i]); skill=int(obs["skill"][i]); employed=bool(obs["job"][i]>=0)
        if cash<price*2 and not employed: goal="survive"
        elif not employed and skill<10 and obs["memory"][i]>=2: goal="learn"
        elif not employed or cash<price*5: goal="career"
        elif self.traits[i]>=55: goal="cooperate"
        elif skill<12: goal="learn"
        else: goal="career"
        context="employed" if employed else ("low_cash" if cash<price*2 else "unemployed")
        peer=None
        if j is not None:
            peer={"id":j,"skill":int(obs["skill"][j]),"cash_band":"low" if self.cash[j]<price else "adequate",
                  "trust":int(current["relations"].get(str(j),{}).get("trust",50))}
        allowed_economic=["work"] if employed else ["search_export","search_food","train","rest"]
        allowed_social=["none"] if peer is None else ["none","chat","teach","learn","offer_help","request_help"]
        # Model sees only its own exact cash and bounded peer summaries.
        return {"prompt_version":PROMPT_VERSION,"day":day,"agent":i,"district":int(obs["district"][i]),
                "cash":cash,"food_cost":price,"skill":skill,"employed":employed,
                "current_goal":current["goal"],"goal_since":current["goal_since"],"cooperation_trait":self.traits[i],"suggested_goal":goal,"context":context,
                "job_rejections":int(obs["memory"][i]),"expected_wage":int(obs["expected_wage"][i]),"peer":peer,
                "allowed_economic":allowed_economic,"allowed_social":allowed_social,
                "memory":choose_memory(current["memory"],goal,j,day),
                "learned_action_values":current["q"].get(context,{}).copy(),
                "learned_social_values":current["social_q"].get(context,{}).copy()}

    def _fallback(self,observation,random):
        o=observation;i=o["agent"];context=o["context"];state=self.states[i]
        options=o["allowed_economic"]; goal=o["suggested_goal"]
        # Prior preferences plus learned state/action estimates; exploration is seeded.
        if o["employed"]: econ="work"
        else:
            priors={"search_export":60 if o["skill"]>=5 else 15,"search_food":55 if o["skill"]<5 else 25,
                    "train":75 if goal=="learn" else 10,"rest":-100}
            if random.integers(100)<self.cognition.exploration_pct:
                econ=options[int(random.integers(len(options)))]
            else: econ=max(options,key=lambda a:priors[a]+state["q"].get(context,{}).get(a,0)//4)
        p=o["peer"]; price=o["food_cost"]
        if p is None: social="none"
        elif o["cash"]<price and p["cash_band"]=="adequate": social="request_help"
        elif o["cash"]>=price*2+20 and p["cash_band"]=="low": social="offer_help"
        elif o["skill"]>=p["skill"]+2: social="teach"
        elif p["skill"]>=o["skill"]+2: social="learn"
        else: social="chat"
        # Learned social values can break off an unproductive interaction; no forced help.
        sq=state["social_q"].get(context,{})
        if sq.get(social,0)<-100 and sq.get("chat",0)>sq.get(social,0): social="chat"
        messages={"none":"","chat":"How are things going?","teach":"I can share a useful skill.",
                  "learn":"I would like to learn from you.","offer_help":"I can spare some credits.",
                  "request_help":"Could you help me cover food today?"}
        return Decision(goal,econ,social,"Seeded adaptive policy using needs and learned outcomes.",messages[social])

    def propose(self,obs,day):
        peers=self._peers(day); c=self.config
        price=50+(c.transport_cost*(100+(c.shock_pct if self.active(day) and c.shock=="transport" else 0))+99)//100
        self._obs=[self._context(i,obs,peers,day,price) for i in range(self.n)]
        # Round-robin selected agents; budgets count even invalid/failed attempts.
        available=min(self.cognition.calls_per_day,self.cognition.total_calls-len(self.transcript),self.n)
        start=(day-1)*self.cognition.calls_per_day
        selected={(start+j)%self.n for j in range(max(0,available))} if self.cognition.mode=="ollama" else set()
        self._decisions=[];self._social_outcome={};self._sources=[]
        random=rng(c.seed,day,33)
        for i,o in enumerate(self._obs):
            fallback=self._fallback(o,random); d=fallback;source="rule"
            if i in selected:
                h=digest(o); sample=int(rng(c.seed,day,1000+i).integers(0,2**31))
                rec={"day":day,"agent":i,"observation_sha256":h,"prompt_version":PROMPT_VERSION,
                     "model":self.cognition.model,"sampling_seed":sample}
                try:
                    output=self.provider.decide(o,h,sample)
                    if output["status"]=="accepted":
                        d=Decision.parse(output["decision"],o)
                        rec.update(status="accepted",decision=asdict(d),tokens=output.get("tokens",{}))
                        source="model"
                    elif output["status"]=="fallback":
                        rec.update(status="fallback",decision=asdict(fallback),tokens={},error=output.get("error","recorded_failure"))
                        source="fallback"
                    else: raise ValueError("unknown provider status")
                except ReplayMismatch: raise
                except Exception as err:
                    # No raw response/error stored. Never allow untrusted text to change state.
                    rec.update(status="fallback",decision=asdict(fallback),tokens={},error=type(err).__name__)
                    source="fallback"
                self.transcript.append(rec)
            self._decisions.append(d);self._sources.append(source)
        actions=np.array([{"work":0,"search_export":1,"search_food":1,"train":2,"rest":3}[d.economic] for d in self._decisions],dtype=np.int64)
        targets=np.array([2*o["district"]+int(d.economic=="search_food") for o,d in zip(self._obs,self._decisions)],dtype=np.int64)
        return actions,targets

    def _relation(self,a,b,delta):
        state=self.states[a]["relations"]; key=str(b)
        old=state.get(key,{"trust":50,"interactions":0})
        state[key]={"trust":max(0,min(100,old["trust"]+delta)),"interactions":old["interactions"]+1,"last_day":self.day}
        if len(state)>self.cognition.relation_limit:
            oldest=min(state,key=lambda k:(state[k]["last_day"],state[k]["interactions"],int(k)))
            del state[oldest]

    def before_market(self,price):
        # Pairing is fixed before decisions. Both sides must issue compatible intentions.
        self._social_counts={"chat":0,"teach":0,"help":0,"unmatched":0,"help_credits":0}
        for a,b in self._pairs:
            da,db=self._decisions[a],self._decisions[b]; pair=(da.social,db.social)
            kind="unmatched"; amount=0; teacher=None; learner=None; donor=None; recipient=None
            if pair==("chat","chat"): kind="chat"
            elif pair in (("teach","learn"),("learn","teach")):
                teacher,learner=(a,b) if pair[0]=="teach" else (b,a)
                if self.skill[teacher]>=self.skill[learner]+2 and self.skill[learner]<20:
                    self.skill[learner]+=1;kind="teach"
            elif pair in (("offer_help","request_help"),("request_help","offer_help")):
                donor,recipient=(a,b) if pair[0]=="offer_help" else (b,a)
                amount=int(min(20,max(0,self.cash[donor]-2*price),max(0,price-self.cash[recipient])))
                if amount:
                    self._transfer(donor,recipient,amount,"peer_help");kind="help"
                    self._social_counts["help_credits"]+=amount
            self._social_counts[kind]+=1
            for x,y,other in ((a,b,db),(b,a,da)):
                self._social_outcome[x]={"kind":kind,"peer":y,"message":other.message if kind!="unmatched" else "",
                                          "received_help":amount if kind=="help" and x==recipient else 0,
                                          "gave_help":amount if kind=="help" and x==donor else 0,
                                          "learned":kind=="teach" and x==learner}
                if kind!="unmatched": self._relation(x,y,3 if kind in ("help","teach") else 1)
            if kind!="unmatched":
                self.social_events.append({"day":self.day,"a":a,"b":b,"kind":kind,"credits":amount,
                                           "teacher":teacher if kind=="teach" else None,"learner":learner if kind=="teach" else None,
                                           "donor":donor if kind=="help" else None,"recipient":recipient if kind=="help" else None,
                                           "messages":[da.message,db.message]})

    def step(self):
        before_short=self.short_days.copy()
        before_skill=self.skill.copy()
        before_calls=len(self.transcript)
        result=super().step()
        goals={g:0 for g in GOALS}; reward_sum=0; learned=0; changed=0
        for i,(d,o,source) in enumerate(zip(self._decisions,self._obs,self._sources)):
            state=self.states[i]; social=self._social_outcome.get(i,{"kind":"none","peer":None,"message":"","received_help":0,"gave_help":0,"learned":False})
            fed=bool(self.short_days[i]==before_short[i]); got_job=bool(not o["employed"] and self.job[i]>=0)
            skill_gain=int(self.skill[i]-before_skill[i]); reward=(2 if fed else -3)+(3 if got_job else 0)+skill_gain
            if d.economic.startswith("search") and not got_job: reward-=1
            sr=2 if social["kind"] in ("teach","help") else (1 if social["kind"]=="chat" else (-1 if d.social!="none" else 0))
            reward+=sr;reward_sum+=reward; learned+=int(skill_gain>0)
            for key,action,r in (("q",d.economic,reward),("social_q",d.social,sr)):
                table=state[key].setdefault(o["context"],{})
                old=table.get(action,0);table[action]=(3*old+100*r)//4
            state["reward_total"]+=reward
            if state["goal"]!=d.goal:
                state["goal"]=d.goal;state["goal_since"]=self.day;state["goal_changes"]+=1;changed+=1
            goals[d.goal]+=1
            event={"day":self.day,"goal":d.goal,"economic":d.economic,"social":d.social,"outcome":social["kind"],
                   "peer":social["peer"],"peer_message":social["message"],"source":source,"reason":d.reason,
                   "fed":fed,"got_job":got_job,"skill_gain":skill_gain,"cash_after":int(self.cash[i]),
                   "received_help":social["received_help"],"gave_help":social["gave_help"],"reward":reward,
                   "importance":5 if not fed or got_job or skill_gain or social["kind"]=="help" else 1}
            state["memory"].append(event)
            if len(state["memory"])>self.cognition.memory_limit: state["memory"].pop(0)
        today=self.transcript[before_calls:]
        cognitive={"day":self.day,"goals":goals,"goal_changes":changed,"agents_gaining_skill":learned,"reward_total":reward_sum,
                   "social":dict(self._social_counts),"model_attempts":len(today),
                   "model_accepted":sum(x["status"]=="accepted" for x in today),"model_fallbacks":sum(x["status"]=="fallback" for x in today)}
        self.cognitive_history.append(cognitive)
        return {**result,"cognition":cognitive}

    def inspect(self,i):
        if type(i) is not int or not 0<=i<self.n: raise ValueError("invalid agent ID")
        return {"id":i,"district":int(self.district[i]),"skill":int(self.skill[i]),"job":int(self.job[i]),
                "cash":int(self.cash[i]),"shortfall_days":int(self.short_days[i]),"cooperation_trait":self.traits[i],
                **json.loads(canonical(self.states[i]))}

    def report(self):
        return {"schema":"vivarium.cognition.report.v1","synthetic":True,"config":asdict(self.config),
                "cognition_config":asdict(self.cognition),"history":self.history,"cognitive_history":self.cognitive_history,
                "agents":[self.inspect(i) for i in range(self.n)],"social_events":self.social_events,
                "transcript":self.transcript,"source":self.source,"snapshot_sha256":self.snapshot()["sha256"]}

    def snapshot(self):
        payload={"schema":SCHEMA,"economy":super().snapshot(),"cognition":asdict(self.cognition),
                 "states":self.states,"traits":self.traits,"transcript":self.transcript,
                 "social_events":self.social_events,"cognitive_history":self.cognitive_history,"source":self.source}
        return {"payload":json.loads(canonical(payload)),"sha256":digest(payload)}

    @classmethod
    def restore(cls,snapshot,provider=None):
        payload=snapshot["payload"]
        if payload["schema"]!=SCHEMA or snapshot["sha256"]!=digest(payload): raise ValueError("cognitive snapshot checksum/schema")
        economy=World.restore(payload["economy"])
        w=cls(economy.config,CognitionConfig(**payload["cognition"]),provider)
        w.__dict__.update(economy.__dict__)
        for name in ("states","traits","transcript","social_events","cognitive_history","source"):
            setattr(w,name,json.loads(canonical(payload[name])))
        if len(w.states)!=w.n or len(w.traits)!=w.n or len(w.cognitive_history)!=w.day or len(w.transcript)>w.cognition.total_calls:
            raise ValueError("invalid cognitive state")
        if any(len(s["memory"])>w.cognition.memory_limit or len(s["relations"])>w.cognition.relation_limit or s["goal"] not in GOALS for s in w.states):
            raise ValueError("invalid agent state")
        return w
