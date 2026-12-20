"""Rehoboam: synthetic futures over a single evolving Vivarium world.

A tick is an abstract life-cycle epoch, not a calibrated real year.
Agents propose intentions; the world alone settles goods, credits, and births.
"""
from dataclasses import asdict, dataclass, replace
from collections import Counter
from copy import deepcopy
from hashlib import sha256
import json
import random
from .engine import canonical, digest
from .cognition_provider import Decision, OllamaProvider, ReplayProvider, ReplayMismatch
from .cognition import choose_memory

SCHEMA="rehoboam.world.v1"
GOODS=("food","water","wood","tools")
RAW=GOODS[:3]
SECTORS=GOODS
PRICES={"food":8,"water":4,"wood":10,"tools":16}

@dataclass(frozen=True)
class RehoboamConfig:
    seed:int=42
    population:int=48
    districts:int=6
    ticks:int=96
    population_cap:int=180
    firm_cap:int=72
    community_cap:int=36
    checkpoint:int=12
    shock:str="drought"
    shock_start:int=18
    shock_end:int=54
    shock_pct:int=75
    support_budget:int=2400
    support_daily:int=12
    birth_interval:int=8
    maturity:int=10
    memory_limit:int=24
    model_mode:str="offline"
    model:str="qwen2.5:3b"
    calls_per_tick:int=1
    total_calls:int=12
    timeout:int=15
    def __post_init__(self):
        limits={"seed":(0,2**32-1),"population":(4,512),"districts":(1,16),"ticks":(1,365),
                "population_cap":(4,1024),"firm_cap":(4,256),"community_cap":(1,128),
                "checkpoint":(0,364),"shock_start":(1,366),"shock_end":(1,366),
                "shock_pct":(0,100),"support_budget":(0,10**7),"support_daily":(0,200),
                "birth_interval":(2,40),"maturity":(4,30),"memory_limit":(4,64),
                "calls_per_tick":(0,8),"total_calls":(0,300),"timeout":(1,60)}
        for k,(lo,hi) in limits.items():
            v=getattr(self,k)
            if type(v) is not int or not lo<=v<=hi: raise ValueError(k+" out of range")
        if not self.districts<=self.population<=self.population_cap or self.firm_cap<self.districts*4 or self.community_cap<self.districts:
            raise ValueError("population or institution caps too small")
        if not self.checkpoint<self.ticks or not self.checkpoint<self.shock_start<=self.shock_end:
            raise ValueError("checkpoint must precede scenario shock")
        if self.shock not in ("drought","trade","none"):raise ValueError("unknown scenario")
        if self.model_mode not in ("offline","ollama"):raise ValueError("unknown model mode")
        if self.model_mode=="ollama":OllamaProvider(self.model,self.timeout)

def rand(seed,*keys):
    return random.Random(int.from_bytes(sha256(canonical([seed,*keys])).digest()[:8],"big"))
def goods():return dict.fromkeys(GOODS,0)
def living(a):return a["alive"]

class Civilization:
    def __init__(self,cfg:RehoboamConfig,provider=None):
        self.cfg=cfg; self.provider=provider
        if cfg.model_mode=="ollama" and cfg.total_calls and cfg.calls_per_tick and provider is None:
            raise ValueError("explicit local or replay provider required")
        self.tick=0;self.agents={};self.firms={};self.communities={};self.districts={}
        self.next_agent=0;self.next_firm=0;self.next_community=0
        self.public=cfg.support_budget;self.outside=cfg.population*500+cfg.ticks*cfg.population*20
        self.initial_cash=0;self.initial_goods=goods();self.sources=goods();self.sinks=goods()
        self.history=[];self.events=[];self.event_hash="0"*64;self.transcript=[];self.frames=[];self.source=None
        for i in range(cfg.districts):
            n=max(1,(cfg.population+cfg.districts-1)//cfg.districts)
            g=rand(cfg.seed,"district",i)
            caps={"food":n*g.randint(35,45),"water":n*g.randint(44,58),"wood":n*g.randint(30,50)}
            self.districts[str(i)]={"id":i,"terrain":("river","fields","forest","highland")[i%4],
                 "capacity":caps,"stock":{**{k:caps[k]//2 for k in RAW},"tools":0}}
            self._new_community(i,None,starter_cash=n*10)
            for sector in SECTORS:
                f=self._new_firm(i,sector,None,n*50)
                self.firms[str(f)]["stock"][sector]=n*2
        # Initial adults have varied age and diverse heritable synthetic traits.
        for i in range(cfg.population):
            r=rand(cfg.seed,"founder",i)
            self._new_agent(i%cfg.districts,[],0,cfg.maturity+r.randint(0,6),
                            r.randint(90,190),r.randint(2,12),r.randint(20,90),r.randint(20,90))
        self.initial_cash=self.money_total()
        self.initial_goods=self.resource_totals()
        self.check()

    def _new_community(self,district,founder,starter_cash=0):
        cid=self.next_community;self.next_community+=1
        self.communities[str(cid)]={"id":cid,"district":district,"founder":founder,"cash":starter_cash,"stock":goods(),"born":self.tick}
        return cid
    def _new_firm(self,district,sector,owner,cash=0):
        fid=self.next_firm;self.next_firm+=1
        self.firms[str(fid)]={"id":fid,"district":district,"sector":sector,"owner":owner,"cash":cash,"stock":goods(),
                             "born":self.tick,"price":PRICES[sector],"sales":0,"production":0,"jobs":0,"wages":0}
        return fid
    def _new_agent(self,district,parents,generation,age,cash,skill,drive,cooperation,community=None):
        aid=self.next_agent;self.next_agent+=1
        self.agents[str(aid)]={"id":aid,"district":district,"parents":parents,"generation":generation,"born":self.tick-age,
          "age":age,"alive":True,"death":None,"cash":cash,"stock":goods(),"skill":skill,"drive":drive,"cooperation":cooperation,
          "health":100,"energy":90,"hunger":0,"thirst":0,"shelter":3,"community":district if community is None else community,
          "job":None,"goal":"survive","memory":[],"relations":{},"q":{},"reward_total":0,"last_birth":-self.cfg.birth_interval,
          "children":[],"last_action":"arrival","last_social":"none","x":rand(self.cfg.seed,"position",aid).randint(12,88),
          "y":rand(self.cfg.seed,"position-y",aid).randint(12,88)}
        return aid

    def _event(self,kind,**kw):
        e={"tick":self.tick,"kind":kind,**kw};self.event_hash=digest([self.event_hash,e]);self.events.append(e)
    def _account(self,ref):
        kind,ident=ref
        if kind=="agent":return self.agents[str(ident)]
        if kind=="firm":return self.firms[str(ident)]
        if kind=="community":return self.communities[str(ident)]
        raise ValueError("unknown account")
    def _balance(self,ref):
        return getattr(self,ref[0]) if ref[0] in ("public","outside") else self._account(ref)["cash"]
    def _change(self,ref,delta):
        if ref[0] in ("public","outside"):setattr(self,ref[0],self._balance(ref)+delta)
        else:self._account(ref)["cash"]+=delta
    def _pay(self,src,dst,amount,reason):
        if type(amount) is not int or amount<0 or amount>self._balance(src):raise ValueError("invalid debit")
        if amount:
            self._change(src,-amount);self._change(dst,amount)
            self._event("payment",source=list(src),destination=list(dst),credits=amount,reason=reason)
    def _move(self,src,dst,key,n):
        if key not in GOODS or type(n) is not int or not 0<=n<=src[key]:raise ValueError("invalid goods movement")
        src[key]-=n;dst[key]+=n
    def _consume(self,stock,key,n):
        if type(n) is not int or not 0<=n<=stock[key]:raise ValueError("invalid consumption")
        stock[key]-=n;self.sinks[key]+=n
    def _produce(self,stock,key,n):
        if type(n) is not int or n<0:raise ValueError("invalid production")
        stock[key]+=n;self.sources[key]+=n
    def money_total(self):return self.public+self.outside+sum(x["cash"] for group in (self.agents,self.firms,self.communities) for x in group.values())
    def resource_totals(self):
        out=goods()
        for group in (self.agents,self.firms,self.communities,self.districts):
            for x in group.values():
                for k in GOODS:out[k]+=x["stock"][k]
        return out
    def alive(self):return [a for a in self.agents.values() if a["alive"]]
    def active(self):return self.cfg.shock!="none" and self.cfg.shock_start<=self.tick<self.cfg.shock_end
    def _order(self,ids,stream):
        seed = getattr(self, "projection", {}).get("order_seed", self.cfg.seed)
        return sorted(ids,key=lambda i:(rand(seed,self.tick,stream,i).random(),i))

    def check(self):
        if self.money_total()!=self.initial_cash or self.public<0 or self.outside<0:raise AssertionError("money conservation")
        for group in (self.agents,self.firms,self.communities,self.districts):
            for x in group.values():
                if x.get("cash",0)<0 or any(type(v) is not int or v<0 for v in x["stock"].values()):raise AssertionError("negative balance")
        totals=self.resource_totals()
        if any(totals[k]!=self.initial_goods[k]+self.sources[k]-self.sinks[k] for k in GOODS):raise AssertionError("physical goods conservation")
        if len(self.alive())>self.cfg.population_cap or len(self.firms)>self.cfg.firm_cap or len(self.communities)>self.cfg.community_cap:raise AssertionError("capacity")
        counts=Counter(a["job"] for a in self.alive() if a["job"] is not None)
        for a in self.agents.values():
            if not a["alive"] and (a["cash"] or any(a["stock"].values()) or a["job"] is not None):raise AssertionError("estate unsettled")
            if str(a["community"]) not in self.communities or self.communities[str(a["community"])]["district"]!=a["district"]:raise AssertionError("community membership")
            if a["job"] is not None and (str(a["job"]) not in self.firms or self.firms[str(a["job"])]["district"]!=a["district"]):raise AssertionError("job district")
            for p in a["parents"]:
                if p>=a["id"] or a["id"] not in self.agents[str(p)]["children"]:raise AssertionError("lineage")
        for f in self.firms.values():
            if counts[f["id"]]>self._job_cap(f):raise AssertionError("job slots")
    def _job_cap(self,f):
        return 2+sum(1 for a in self.alive() if a["district"]==f["district"])//5

    def _regen(self):
        for d in self.districts.values():
            for k in RAW:
                rate=max(1,d["capacity"][k]//12)
                if self.active() and self.cfg.shock=="drought" and k in ("food","water"):rate=rate*(100-self.cfg.shock_pct)//100
                self._produce(d["stock"],k,min(rate,max(0,d["capacity"][k]-d["stock"][k])))
    def _pair(self,people):
        pairs=[]; peers={}
        for d in self.districts.values():
            ids=self._order([a["id"] for a in people if a["district"]==d["id"]],"peer")
            # Prefer a stable known partner occasionally; daily pairing can still change.
            while len(ids)>1:
                a=ids.pop(0); known=self.agents[str(a)]["relations"]
                b=max(ids,key=lambda i:(known.get(str(i),0),-ids.index(i))) if self.tick%3==0 else ids[0]
                ids.remove(b);pairs.append((a,b));peers[a]=b;peers[b]=a
        return pairs,peers
    def _observation(self,a,peer):
        adult=a["age"]>=self.cfg.maturity
        goal="survive" if a["hunger"] or a["thirst"] or a["cash"]<15 else ("learn" if not adult or a["skill"]<8 else "cooperate" if a["cooperation"]>=55 else "career")
        acts=["forage","rest","train","build"]
        if adult:acts+=["work","search_export","search_food","found_company"]
        socials=["none"] if peer is None else ["none","chat","teach","learn","offer_help","request_help","family","community"]
        p=self.agents[str(peer)] if peer is not None else None
        return {"prompt_version":"rehoboam.v1","day":self.tick,"agent":a["id"],"goal":goal,"age":a["age"],
                "generation":a["generation"],"health":a["health"],"energy":a["energy"],"skill":a["skill"],"cash":a["cash"],
                "goods":dict(a["stock"]),"shelter":a["shelter"],"hunger":a["hunger"],"thirst":a["thirst"],"employed":a["job"] is not None,
                "district":a["district"],"peer":None if not p else {"id":peer,"age":p["age"],"skill":p["skill"],"health":p["health"],"cash_band":"low" if p["cash"]<16 else "adequate","trust":a["relations"].get(str(peer),50)},
                "allowed_economic":acts,"allowed_social":socials,"memory":choose_memory(a["memory"],goal,peer,self.tick),
                "learned_action_values":dict(a["q"])}
    def _fallback(self,a,o):
        r=rand(self.cfg.seed,self.tick,"policy",a["id"]);p=o["peer"]
        if a["hunger"] or a["thirst"] or a["cash"]<14:econ="forage"
        elif a["shelter"]<3 and a["stock"]["wood"]>=2:econ="build"
        elif a["energy"]<34:econ="rest"
        elif a["age"]<self.cfg.maturity:econ="train" if a["skill"]<15 else "forage"
        elif a["cash"]>=105 and a["drive"]>=60 and self.tick%5==a["id"]%5:econ="found_company"
        elif a["job"] is not None:econ="work"
        elif a["skill"]<8 and r.random()<.3:econ="train"
        else:econ="search_food" if r.random()<.6 else "search_export"
        if r.random()<.08:
            econ=max(o["allowed_economic"],key=lambda x:a["q"].get(x,0)+r.randint(-100,100))
        social="none"
        if p:
            if self._eligible(a) and self._eligible(self.agents[str(p["id"])]) and a["cooperation"]>=38 and p["health"]>=65 and self.agents[str(p["id"])]["cooperation"]>=38:social="family"
            elif a["cash"]<16 and p["cash_band"]=="adequate":social="request_help"
            elif a["cash"]>=36 and p["cash_band"]=="low":social="offer_help"
            elif self.tick%7==0 and p["trust"]>=53 and a["cooperation"]>=55:social="community"
            elif a["skill"]>=p["skill"]+3:social="teach"
            elif p["skill"]>=a["skill"]+3:social="learn"
            else:social="chat"
        return Decision(o["goal"],econ,social,"Adaptive synthetic needs and learned preferences.",social.replace("_"," "))
    def _eligible(self,a):
        c=self.cfg
        return a["alive"] and c.maturity<=a["age"]<=c.maturity+24 and a["health"]>=65 and a["energy"]>=45 and a["shelter"]>=2 and a["cash"]>=24 and a["hunger"]==0 and a["thirst"]==0 and self.tick-a["last_birth"]>=c.birth_interval
    def _decisions(self,people,peers):
        out={};ids=sorted(a["id"] for a in people)
        available=max(0,min(self.cfg.calls_per_tick,self.cfg.total_calls-len(self.transcript),len(ids))) if self.cfg.model_mode=="ollama" else 0
        start=(self.tick-1)*self.cfg.calls_per_tick
        chosen={ids[(start+i)%len(ids)] for i in range(available)} if ids else set()
        for a in people:
            i=a["id"];o=self._observation(a,peers.get(i));d=self._fallback(a,o)
            if i in chosen:
                h=digest(o);sample=rand(self.cfg.seed,self.tick,"sample",i).randint(0,2**31-1)
                rec={"day":self.tick,"agent":i,"observation_sha256":h,"sampling_seed":sample,"model":self.cfg.model}
                try:
                    response=self.provider.decide(o,h,sample)
                    if response["status"]=="accepted":d=Decision.parse(response["decision"],o);rec.update(status="accepted",decision=asdict(d),tokens=response.get("tokens",{}))
                    elif response["status"]=="fallback":rec.update(status="fallback",decision=asdict(d),tokens={},error=response.get("error","recorded_failure"))
                    else:raise ValueError("unknown response")
                except ReplayMismatch:raise
                except Exception as ex:rec.update(status="fallback",decision=asdict(d),tokens={},error=type(ex).__name__)
                self.transcript.append(rec)
            out[i]=d
        return out
    def _birth(self,a,b):
        if len(self.alive())>=self.cfg.population_cap or not(self._eligible(a) and self._eligible(b)):return False
        r=rand(self.cfg.seed,self.tick,"birth",a["id"],b["id"])
        inherit=lambda k,lo,hi:max(lo,min(hi,(a[k]+b[k])//2+r.randint(-4,4)))
        aid=self._new_agent(a["district"],[a["id"],b["id"]],max(a["generation"],b["generation"])+1,0,0,
                            max(1,(a["skill"]+b["skill"])//5),inherit("drive",0,100),inherit("cooperation",0,100),a["community"])
        child=self.agents[str(aid)]
        for p in (a,b):
            self._pay(("agent",p["id"]),("agent",aid),12,"birth_endowment")
            p["children"].append(aid);p["last_birth"]=self.tick;p["energy"]-=12
        child["memory"].append({"day":self.tick,"goal":"survive","peer":a["id"],"importance":5,"reason":"Inherited family knowledge and traits."})
        self._event("birth",agent=aid,parents=child["parents"],generation=child["generation"]);return True
    def _die(self,a,reason):
        heirs=[self.agents[str(i)] for i in a["children"] if self.agents[str(i)]["alive"]]
        dest=("agent",min(heirs,key=lambda h:h["id"])["id"]) if heirs else ("community",a["community"])
        self._pay(("agent",a["id"]),dest,a["cash"],"estate")
        to=self._account(dest)["stock"]
        for k in GOODS:self._move(a["stock"],to,k,a["stock"][k])
        a.update(alive=False,death=self.tick,job=None)
        for f in self.firms.values():
            if f["owner"]==a["id"]:f["owner"]=dest[1] if dest[0]=="agent" else None
        self._event("death",agent=a["id"],reason=reason,generation=a["generation"])
    def _relate(self,a,b):
        for x,y in ((a,b),(b,a)):
            rel=x["relations"];key=str(y["id"]);rel[key]=min(100,rel.get(key,50)+2)
            if len(rel)>24:del rel[min(rel,key=lambda k:(rel[k],int(k)))]
    def _social(self,pairs,decisions):
        social=Counter()
        for i,j in pairs:
            a,b=self.agents[str(i)],self.agents[str(j)];x,y=decisions[i].social,decisions[j].social
            kind=None
            if x==y=="family" and self._birth(a,b):kind="family"
            elif x==y=="community":
                if a["community"]!=b["community"]:
                    b["community"]=a["community"];kind="join_community"
                elif len(self.communities)<self.cfg.community_cap and a["relations"].get(str(j),50)>=54 and a["cash"]>=12 and b["cash"]>=12:
                    cid=self._new_community(a["district"],i)
                    for p in (a,b):self._pay(("agent",p["id"]),("community",cid),8,"community_endowment");p["community"]=cid
                    kind="found_community";self._event("community_founded",community=cid,members=[i,j])
            elif (x,y) in (("teach","learn"),("learn","teach")):
                teacher,learner=(a,b) if x=="teach" else (b,a)
                if teacher["skill"]>=learner["skill"]+2 and learner["skill"]<30:learner["skill"]+=1;kind="teach"
            elif (x,y) in (("offer_help","request_help"),("request_help","offer_help")):
                donor,recipient=(a,b) if x=="offer_help" else (b,a)
                n=min(12,max(0,donor["cash"]-24),max(0,16-recipient["cash"]))
                if n:self._pay(("agent",donor["id"]),("agent",recipient["id"]),n,"peer_help");kind="help"
            elif x==y=="chat":kind="chat"
            if kind:
                self._relate(a,b);social[kind]+=1
                a["last_social"]=b["last_social"]=kind
                self._event("social",a=i,b=j,outcome=kind,messages=[decisions[i].message,decisions[j].message])
        return social

    def _trade(self):
        shipments=0
        for k in RAW:
            firms=[f for f in self.firms.values() if f["sector"]==k]
            # Buyers in short districts purchase finite surplus from another district.
            for buyer in sorted(firms,key=lambda f:(f["stock"][k],f["id"])):
                if buyer["stock"][k]>=3:continue
                options=[f for f in firms if f["district"]!=buyer["district"] and f["stock"][k]>=7]
                if not options:continue
                seller=max(options,key=lambda f:(f["stock"][k],-f["id"]));price=max(1,PRICES[k]-2)
                limit=6*(100-self.cfg.shock_pct)//100 if self.active() and self.cfg.shock=="trade" else 6
                n=min(limit,seller["stock"][k]-5,buyer["cash"]//(price+1))
                if n:
                    self._pay(("firm",buyer["id"]),("firm",seller["id"]),n*price,"wholesale")
                    self._pay(("firm",buyer["id"]),("outside",0),n,"freight")
                    self._move(seller["stock"],buyer["stock"],k,n);shipments+=n
                    self._event("trade",source=seller["district"],destination=buyer["district"],good=k,quantity=n,credits=n*price)
        return shipments
    def _buy(self,a,k,qty):
        firms=sorted([f for f in self.firms.values() if f["district"]==a["district"] and f["stock"][k]>0],key=lambda f:(f["price"] if f["sector"]==k else PRICES[k],f["id"]))
        for f in firms:
            price=f["price"] if f["sector"]==k else PRICES[k]
            n=min(qty,f["stock"][k],a["cash"]//price)
            if n:
                self._pay(("agent",a["id"]),("firm",f["id"]),n*price,"retail_"+k)
                self._move(f["stock"],a["stock"],k,n);f["sales"]+=n;qty-=n
            if not qty:break
    def emergency_supply(self, resident):
        """Purchase actual surplus for unmet needs, including one credit for freight."""
        if not self.active() or getattr(self, "projection", {}).get("policy") != "supply":
            return
        limit = self.projection["per_person"]
        for good in ("water", "food"):
            if resident["stock"][good]:
                continue
            suppliers = [f for f in self.firms.values()
                         if f["sector"] == good and f["stock"][good] > 3]
            if not suppliers:
                continue
            firm = min(suppliers, key=lambda f: (f["price"], -f["stock"][good], f["id"]))
            cost = firm["price"] + 1
            if cost > min(limit, self.public):
                continue
            limit -= cost
            self._pay(("public", 0), ("firm", firm["id"]), firm["price"], "supply_purchase")
            self._pay(("public", 0), ("outside", 0), 1, "delivery")
            self._move(firm["stock"], resident["stock"], good, 1)
            firm["sales"] += 1
            self._event("delivery", agent=resident["id"], firm=firm["id"], good=good, credits=cost)

    def step(self,capture=False):
        if self.tick>=self.cfg.ticks:raise ValueError("run complete")
        self.tick+=1;people=self.alive();before={a["id"]:(a["skill"],a["cash"],a["health"]) for a in people}
        event_start=len(self.events);self._regen()
        for a in people:a["age"]+=1;a["last_social"]="none"
        # Reset and resolve labor every epoch from frozen proposals.
        for f in self.firms.values():f.update(jobs=0,wages=0,production=0,sales=0)
        pairs,peers=self._pair(people);decisions=self._decisions(people,peers)
        proposals=self._order([a["id"] for a in people],"work")
        occupied=Counter()
        for i in proposals:
            a=self.agents[str(i)];d=decisions[i];a["goal"]=d.goal;a["last_action"]=d.economic
            district=self.districts[str(a["district"])]["stock"]
            old=a["job"];a["job"]=None
            if d.economic=="found_company" and a["age"]>=self.cfg.maturity and a["cash"]>=100 and len(self.firms)<self.cfg.firm_cap and not any(f["owner"]==i for f in self.firms.values()):
                sector=min(SECTORS,key=lambda k:sum(f["stock"][k] for f in self.firms.values() if f["district"]==a["district"]))
                fid=self._new_firm(a["district"],sector,i)
                self._pay(("agent",i),("firm",fid),60,"company_capital")
                self._event("company_founded",firm=fid,owner=i,sector=sector);old=fid
            if d.economic in ("work","search_food","search_export","found_company") and a["age"]>=self.cfg.maturity:
                firms=sorted([f for f in self.firms.values() if f["district"]==a["district"] and occupied[f["id"]]<self._job_cap(f) and f["cash"]>=9],key=lambda f:(f["id"]!=old if d.economic=="work" else False, f["stock"][f["sector"]]+2*occupied[f["id"]], -f["cash"],f["id"]))
                if firms:
                    f=firms[0];a["job"]=f["id"];occupied[f["id"]]+=1;f["jobs"]+=1
                    wage=min(14,f["cash"]);self._pay(("firm",f["id"]),("agent",i),wage,"wage");f["wages"]+=wage
                    n=2+a["skill"]//9;k=f["sector"]
                    if k in RAW:n=min(n,district[k]);self._move(district,f["stock"],k,n)
                    else:
                        n=min(n,f["stock"]["wood"]);self._consume(f["stock"],"wood",n);self._produce(f["stock"],"tools",n)
                    f["production"]+=n;a["energy"]=max(0,a["energy"]-5)
            if d.economic=="forage" or (a["job"] is None and (a["hunger"] or a["thirst"])):
                for k in ("food","water"):self._move(district,a["stock"],k,min(2,district[k]))
                self._move(district,a["stock"],"wood",min(1,district["wood"]));a["energy"]=max(0,a["energy"]-3)
            elif d.economic=="train" and a["energy"]>=15:a["skill"]=min(30,a["skill"]+1);a["energy"]-=3
            elif d.economic=="rest":a["energy"]=min(100,a["energy"]+12)
            elif d.economic=="build":
                self._buy(a,"wood",max(0,2-a["stock"]["wood"]))
                if a["stock"]["wood"]>=2:self._consume(a["stock"],"wood",2);a["shelter"]=min(8,a["shelter"]+1)
        # Workshops procure timber; external sales circulate a finite starting reserve.
        for f in self.firms.values():
            if f["sector"]=="tools":
                timber=[x for x in self.firms.values() if x["district"]==f["district"] and x["sector"]=="wood" and x["stock"]["wood"]>3]
                if timber:
                    s=max(timber,key=lambda x:x["stock"]["wood"]);n=min(5,s["stock"]["wood"]-3,f["cash"]//7)
                    if n:self._pay(("firm",f["id"]),("firm",s["id"]),7*n,"timber_input");self._move(s["stock"],f["stock"],"wood",n)
            k=f["sector"];n=min(3,max(0,f["stock"][k]-9),self.outside//max(1,PRICES[k]-2))
            # The reserve policy keeps essentials in the local market. Firms forgo export income.
            if k in ("food", "water") and getattr(self, "projection", {}).get("policy") == "reserve" and self.active():
                n = 0
            if n:
                self._pay(("outside",0),("firm",f["id"]),n*max(1,PRICES[k]-2),"export");self._consume(f["stock"],k,n)
            target=PRICES[k]
            f["price"]=max(2,min(target*2,target+(2 if f["stock"][k]<3 else -2 if f["stock"][k]>12 else 0)))
        shipments=self._trade()
        # Finite intervention budget and autonomous community aid.
        if self.active() and self.cfg.support_daily:
            for a in sorted(people,key=lambda a:(a["cash"],a["id"])):
                n=min(self.cfg.support_daily,self.public,max(0,16-a["cash"]))
                if n:self._pay(("public",0),("agent",a["id"]),n,"public_support")
        if self.tick%4==0:
            for a in people:
                if a["cash"]>=40:self._pay(("agent",a["id"]),("community",a["community"]),2,"community_dues")
        for a in sorted(people,key=lambda a:(a["cash"],a["id"])):
            c=self.communities[str(a["community"])]
            if a["cash"]<12 and c["cash"]>=8:self._pay(("community",c["id"]),("agent",a["id"]),min(8,12-a["cash"]),"community_aid")
        social=self._social(pairs,decisions)
        short=0;emergency_gather=0
        for a in people:
            self._buy(a,"food",max(0,1-a["stock"]["food"]));self._buy(a,"water",max(0,1-a["stock"]["water"]))
            # Survival fallback is physically constrained by local ecology and stamina.
            district=self.districts[str(a["district"])]["stock"]
            for k in ("food","water"):
                if not a["stock"][k] and a["energy"]>=10 and district[k]:
                    self._move(district,a["stock"],k,1);a["energy"]-=2;emergency_gather+=1
            self.emergency_supply(a)
            fed=a["stock"]["food"]>0;hydrated=a["stock"]["water"]>0
            if fed:self._consume(a["stock"],"food",1)
            if hydrated:self._consume(a["stock"],"water",1)
            a["hunger"]=0 if fed else a["hunger"]+1;a["thirst"]=0 if hydrated else a["thirst"]+1
            short+=int(not(fed and hydrated))
            a["energy"]=min(100,max(0,a["energy"]+(5 if fed and hydrated else -12)))
            a["health"]=min(100,max(0,a["health"]+(3 if fed and hydrated else -8-4*int(not hydrated))))
            if self.tick%9==0:a["shelter"]=max(0,a["shelter"]-1)
            if not a["shelter"]:a["health"]=max(0,a["health"]-2)
            d=decisions[a["id"]];oldskill,oldcash,oldhealth=before[a["id"]]
            reward=(3 if fed and hydrated else -4)+(a["skill"]-oldskill)+int(a["job"] is not None)+int(a["last_social"]!="none")
            a["q"][d.economic]=(3*a["q"].get(d.economic,0)+100*reward)//4;a["reward_total"]+=reward
            a["memory"].append({"day":self.tick,"goal":d.goal,"peer":peers.get(a["id"]),"importance":5 if reward<0 or a["last_social"]!="none" else 1,"action":d.economic,"social":a["last_social"],"reward":reward,"fed":fed,"hydrated":hydrated,"reason":d.reason})
            a["memory"]=a["memory"][-self.cfg.memory_limit:]
            lifespan=self.cfg.maturity+40+rand(self.cfg.seed,"lifespan",a["id"]).randint(0,12)
            if a["health"]<=0 or a["age"]>=lifespan:self._die(a,"health" if a["health"]<=0 else "age")
        # Shrink jobs after population loss; deterministic excess workers are released.
        for f in self.firms.values():
            employed=sorted([a for a in self.alive() if a["job"]==f["id"]],key=lambda a:a["id"])
            for a in employed[self._job_cap(f):]:a["job"]=None
            f["jobs"]=min(len(employed),self._job_cap(f))
        self.check();alive=self.alive();events=self.events[event_start:];kinds=Counter(e["kind"] for e in events)
        row={"tick":self.tick,"population":len(alive),"births":kinds["birth"],"deaths":kinds["death"],"max_generation":max((a["generation"] for a in self.agents.values()),default=0),
             "companies":len(self.firms),"active_communities":len({a["community"] for a in alive}),"communities":len(self.communities),
             "trade_units":shipments,"shortfall":short,"emergency_gather":emergency_gather,"employment":sum(a["job"] is not None for a in alive),
             "mean_health":round(sum(a["health"] for a in alive)/max(1,len(alive)),2),"mean_skill":round(sum(a["skill"] for a in alive)/max(1,len(alive)),2),
             "mean_food_price":round(sum(f["price"] for f in self.firms.values() if f["sector"]=="food")/max(1,sum(f["sector"]=="food" for f in self.firms.values())),2),
             "social":dict(social),"money":self.money_total(),"goods":self.resource_totals(),"public_remaining":self.public,"event_hash":self.event_hash,
             "model_attempts":len(self.transcript),"model_accepted":sum(x["status"]=="accepted" for x in self.transcript)}
        self.history.append(row)
        if capture:self.frames.append(self.frame())
        return row
    def frame(self):
        return {"tick":self.tick,"districts":[{"id":d["id"],"terrain":d["terrain"],"stock":dict(d["stock"]),"capacity":dict(d["capacity"])} for d in self.districts.values()],
                "agents":[{k:a[k] for k in ("id","district","generation","age","health","skill","cash","goal","community","job","x","y","last_action","last_social","parents")} for a in self.alive()],
                "firms":[{k:f[k] for k in ("id","district","sector","owner","cash","price","jobs","production","stock")} for f in self.firms.values()],
                "communities":[{"id":c["id"],"district":c["district"],"cash":c["cash"],"members":sum(a["community"]==c["id"] for a in self.alive())} for c in self.communities.values()]}
    def run(self,until=None,capture=False):
        until=self.cfg.ticks if until is None else until
        if type(until) is not int or not self.tick<=until<=self.cfg.ticks:raise ValueError("invalid horizon")
        while self.tick<until:self.step(capture)
        return self.history
    def snapshot(self):
        payload={"schema":SCHEMA,"config":asdict(self.cfg),"tick":self.tick,"agents":self.agents,"firms":self.firms,"communities":self.communities,"districts":self.districts,
                 "next_agent":self.next_agent,"next_firm":self.next_firm,"next_community":self.next_community,"public":self.public,"outside":self.outside,
                 "initial_cash":self.initial_cash,"initial_goods":self.initial_goods,"sources":self.sources,"sinks":self.sinks,"history":self.history,"events":self.events,"event_hash":self.event_hash,"transcript":self.transcript,"source":self.source}
        if hasattr(self, "projection"):
            payload["projection"] = dict(self.projection)
        return {"payload":json.loads(canonical(payload)),"sha256":digest(payload)}
    @classmethod
    def restore(cls,snapshot,provider=None):
        p=snapshot["payload"]
        if p.get("schema")!=SCHEMA or digest(p)!=snapshot["sha256"]:raise ValueError("snapshot integrity")
        w=cls(RehoboamConfig(**p["config"]),provider)
        for k,v in p.items():
            if k not in ("config","schema"):setattr(w,k,deepcopy(v))
        for name in ("agents","firms","communities","districts"):
            group=getattr(w,name);setattr(w,name,{k:group[k] for k in sorted(group,key=int)})
        if hasattr(w, "projection"):
            plan = w.projection
            if (set(plan) != {"policy", "order_seed", "per_person"}
                    or plan["policy"] not in ("baseline", "shock", "cash", "supply", "reserve")
                    or type(plan["order_seed"]) is not int or not 0 <= plan["order_seed"] < 2**32
                    or type(plan["per_person"]) is not int or not 0 <= plan["per_person"] <= 200):
                raise ValueError("invalid projection metadata")
        if len(w.history)!=w.tick:raise ValueError("history mismatch")
        h="0"*64
        for e in w.events:h=digest([h,e])
        if h!=w.event_hash:raise ValueError("event chain mismatch")
        w.check();return w
    def fork(self,**changes):
        if self.cfg.model_mode!="offline":raise ValueError("recorded-model worlds require an explicitly separate model experiment")
        if set(changes)-{"shock","shock_start","shock_end","shock_pct","support_daily"}:raise ValueError("only future scenario parameters may change")
        cfg=replace(self.cfg,**changes)
        if cfg.shock_start<=self.tick or self.cfg.shock_start<=self.tick:raise ValueError("branch only before intervention")
        w=self.restore(self.snapshot());w.cfg=cfg;return w

def futures(cfg,capture=False):
    """One initial world, one common checkpoint, three independently resolved futures."""
    if cfg.model_mode!="offline":raise ValueError("paired futures use offline deterministic policies; run recorded Ollama worlds separately")
    return forecast(Civilization(cfg),capture)

def forecast(w,capture=False):
    cfg=w.cfg
    if cfg.model_mode!="offline" or w.tick>cfg.checkpoint:raise ValueError("forecast requires offline world at or before checkpoint")
    w.run(cfg.checkpoint,capture)
    common_frames=w.frames;common_hash=w.snapshot()["sha256"];results={}
    for name,changes in (("baseline",{"shock":"none","support_daily":0}),("shock",{"support_daily":0}),("response",{})):
        branch=w.fork(**changes);branch.run(capture=capture)
        results[name]={"history":branch.history,"frames":common_frames+branch.frames if capture else [],"final":branch.history[-1],
                       "snapshot_sha256":branch.snapshot()["sha256"],"recent_events":[e for e in branch.events if e["kind"] in ("birth","death","company_founded","community_founded","trade")][-80:],
                       "agent_details":{k:{i:a[i] for i in ("id","parents","children","generation","alive","memory","relations","reward_total")} for k,a in branch.agents.items()} if capture else {}}
    divergence=[]
    for base,shock,response in zip(*(results[x]["history"] for x in ("baseline","shock","response"))):
        divergence.append({"tick":base["tick"],"shock_population_delta":shock["population"]-base["population"],"response_population_delta":response["population"]-base["population"],
                           "shock_shortfall_delta":shock["shortfall"]-base["shortfall"],"response_shortfall_delta":response["shortfall"]-base["shortfall"],
                           "shock_distance":round(sum(abs(shock[k]-base[k])/max(1,abs(base[k])) for k in ("population","shortfall","mean_health","companies","mean_skill")),4),
                           "response_distance":round(sum(abs(response[k]-base[k])/max(1,abs(base[k])) for k in ("population","shortfall","mean_health","companies","mean_skill")),4)})
    return {"schema":"rehoboam.futures.v1","synthetic":True,"config":asdict(cfg),"checkpoint_sha256":common_hash,"source":w.source,"branches":results,"divergence":divergence,
            "avoided_shortfall_epochs":sum(x["shortfall"] for x in results["shock"]["history"])-sum(x["shortfall"] for x in results["response"]["history"])}
