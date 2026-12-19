"""Integer-credit, seeded synthetic society. Agents propose; the world commits."""
from dataclasses import asdict, dataclass, replace
from hashlib import sha256
import json
import numpy as np

SCHEMA = "vivarium.core.snapshot.v1"
SECTORS = ("export", "food")
ACTIONS = ("work", "search", "train", "rest")
ARRAYS = ("district", "skill", "job", "memory", "expected_wage", "short_days", "cash",
          "stock", "produced", "sold", "initial_stock")

def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()

def digest(obj):
    return sha256(canonical(obj)).hexdigest()

@dataclass(frozen=True)
class Config:
    population: int = 2400
    firms_per_district: int = 2 # exactly one export and one food firm
    districts: int = 8
    days: int = 90
    seed: int = 42
    shock_day: int = 15
    shock: str = "wage"
    shock_pct: int = 60
    recovery_day: int = 60
    support_budget: int = 120000
    support_daily: int = 30
    transport_cost: int = 5
    policy: str = "memory"

    def __post_init__(self):
        for name in ("population","firms_per_district","districts","days","seed","shock_day",
                     "shock_pct","recovery_day","support_budget","support_daily","transport_cost"):
            if type(getattr(self, name)) is not int:
                raise ValueError(name + " must be an integer")
        if not 1 <= self.population <= 100_000 or not 1 <= self.districts <= min(64,self.population):
            raise ValueError("population/district bounds")
        if self.firms_per_district != 2 or not 1 <= self.days <= 365 or not 0 <= self.seed < 2**32:
            raise ValueError("firm/day/seed bounds")
        if not 1 <= self.shock_day <= 366 or not self.shock_day <= self.recovery_day <= 366:
            raise ValueError("shock/recovery bounds")
        if not 0 <= self.shock_pct <= 100 or not 0 <= self.support_budget <= 10**9:
            raise ValueError("shock/budget bounds")
        if not 0 <= self.support_daily <= 10_000 or not 0 <= self.transport_cost <= 1_000:
            raise ValueError("cost bounds")
        if self.shock not in ("wage", "transport", "none") or self.policy not in ("memory", "rule"):
            raise ValueError("unknown scenario/policy")

def rng(seed, day, stream):
    # Named independent streams are not advanced by policy branching.
    return np.random.Generator(np.random.PCG64(np.random.SeedSequence([seed, day, stream])))

class World:
    def __init__(self, config: Config):
        self.config = config
        self.day = 0
        n, d = config.population, config.districts
        self.n, self.f = n, 2*d
        self.gov, self.outside = n+self.f, n+self.f+1
        self.district = rng(config.seed, 0, 1).permutation(np.arange(n, dtype=np.int64)%d)
        self.skill = rng(config.seed, 0, 2).integers(0, 8, n, dtype=np.int64)
        self.job = np.full(n, -1, dtype=np.int64)
        self.memory = np.zeros(n, dtype=np.int64)
        self.expected_wage = np.full(n, 85, dtype=np.int64)
        self.short_days = np.zeros(n, dtype=np.int64)
        self.cash = np.zeros(n+self.f+2, dtype=np.int64)
        self.cash[:n] = rng(config.seed, 0, 3).integers(70, 500, n)
        self.population_by_district = np.bincount(self.district, minlength=d)
        self.cash[n:n+self.f] = np.repeat(self.population_by_district, 2)*1000
        self.cash[self.gov] = config.support_budget
        self.cash[self.outside] = n*config.days*180 + 1_000_000
        self.initial_money = int(self.cash.sum())
        self.initial_stock = np.repeat(self.population_by_district, 2)*2
        self.initial_stock[::2] = 0
        self.stock = self.initial_stock.copy()
        self.produced = np.zeros(self.f, dtype=np.int64)
        self.sold = np.zeros(self.f, dtype=np.int64)
        self.support_paid = 0
        self.history = []
        self.journal = []
        self.journal_hash = "0"*64
        self._day_flows = {}
        self._initialize_jobs()
        self.check()

    def _initialize_jobs(self):
        limits = self.capacity(active=False)
        for district in range(self.config.districts):
            ids = np.flatnonzero(self.district == district)
            ids = ids[np.argsort(-self.skill[ids], kind="stable")]
            a,b = limits[2*district:2*district+2]
            self.job[ids[:a]] = 2*district
            self.job[ids[a:a+b]] = 2*district+1

    def capacity(self, active):
        pop = self.population_by_district
        slots = np.empty(self.f, dtype=np.int64)
        slots[::2] = pop*55//100
        slots[1::2] = pop*30//100
        if active and self.config.shock == "wage":
            slots[::2] = slots[::2]*(100-self.config.shock_pct)//100
        return slots

    def active(self, day):
        return self.config.shock_day <= day < self.config.recovery_day

    def _transfer(self, src, dst, amount, reason):
        """Debit and credit all postings simultaneously; reject overdrafts atomically."""
        src, dst, amount = np.broadcast_arrays(np.asarray(src), np.asarray(dst), np.asarray(amount))
        if not all(np.issubdtype(a.dtype, np.integer) for a in (src,dst,amount)):
            raise ValueError("integer postings only")
        src,dst,amount = (a.astype(np.int64, copy=False).ravel() for a in (src,dst,amount))
        if np.any(amount < 0) or np.any(src < 0) or np.any(dst < 0) or np.any(src >= len(self.cash)) or np.any(dst >= len(self.cash)):
            raise ValueError("invalid posting")
        debits = np.zeros_like(self.cash); credits = np.zeros_like(self.cash)
        np.add.at(debits, src, amount); np.add.at(credits, dst, amount)
        if np.any(debits > self.cash):
            raise ValueError("overdraft: "+reason)
        self.cash += credits-debits
        positive = amount > 0
        # Compact auditable journal: totals and hash of ordered individual postings.
        postings = np.stack((src[positive],dst[positive],amount[positive]), axis=1).astype("<i8")
        count, total = len(postings), int(amount.sum())
        event = {"day": self.day, "reason": reason, "count": count, "credits": total,
                 "postings_sha256": sha256(postings.tobytes()).hexdigest()}
        self.journal_hash = digest([self.journal_hash,event])
        self.journal.append(event)
        self._day_flows[reason] = self._day_flows.get(reason, 0) + total
        return total

    def observe(self):
        """Frozen, read-only observations; no policy can directly mutate world."""
        result = {}
        for name in ("job","skill","memory","expected_wage","district"):
            x = getattr(self,name).copy(); x.flags.writeable=False; result[name]=x
        return result

    def propose(self, obs, day):
        """Enumerated intentions. Memory policies learn from rejected job applications."""
        employed = obs["job"] >= 0
        train = (~employed)&(obs["skill"] < 12)&(obs["memory"] >= 3)&(self.config.policy=="memory")
        # policy uses original district, skill and remembered prospects
        target = 2*obs["district"] + ((obs["expected_wage"] < 85)|(obs["skill"] < 3)).astype(np.int64)
        # Skilled searchers periodically retry export jobs after a rejection/training cycle.
        if self.config.policy == "memory" and day%3==0:
            target=np.where(obs["skill"]>=8,2*obs["district"],target)
        if self.config.policy == "rule":
            target = 2*obs["district"] + rng(self.config.seed,day,5).integers(0,2,self.n)
        action = np.where(employed,0,np.where(train,2,1))
        # Periodic search allows trained agents to return to the labor market.
        action = np.where(train&(day%3==0),1,action)
        return action.astype(np.int64), target.astype(np.int64)

    def resolve_jobs(self, actions, targets, limits, tie):
        """Only the resolver changes employment; competing proposals get at most one slot."""
        if actions.shape != (self.n,) or targets.shape != (self.n,):
            raise ValueError("bad proposal shape")
        if not np.issubdtype(actions.dtype,np.integer) or not np.issubdtype(targets.dtype,np.integer):
            raise ValueError("invalid proposal types")
        if np.any((actions<0)|(actions>=len(ACTIONS))) or np.any((targets<0)|(targets>=self.f)):
            raise ValueError("invalid proposal enum")
        hired = np.zeros(self.n,dtype=bool)
        searching = (actions==1)&(self.job<0)&(targets//2==self.district)
        occupied = np.bincount(self.job[self.job>=0], minlength=self.f)
        for f in range(self.f):
            candidates = np.flatnonzero(searching&(targets==f))
            ordered = candidates[np.lexsort((candidates,tie[candidates],-self.skill[candidates]))]
            selected = ordered[:max(0,int(limits[f]-occupied[f]))]
            self.job[selected]=f; hired[selected]=True
        rejected = searching&~hired
        self.memory[rejected] = np.minimum(30,self.memory[rejected]+1)
        self.memory[hired] = 0
        self.expected_wage[rejected] = np.maximum(55,self.expected_wage[rejected]-3)
        self.expected_wage[hired] = np.where(self.job[hired]%2==0,95,75)
        training = (actions==2)&(self.job<0)
        self.skill[training] = np.minimum(20,self.skill[training]+1)
        self.memory[training] = np.maximum(0,self.memory[training]-1)
        return int(hired.sum()),int(rejected.sum()),int(training.sum())

    def before_market(self, price):
        """Extension hook: called after wages/support and before food purchases."""
        pass

    def step(self):
        if self.day >= self.config.days:
            raise ValueError("run complete")
        self.day += 1; day=self.day; self._day_flows={}
        c=self.config; active=self.active(day); limits=self.capacity(active)
        tie = rng(c.seed,day,4).permutation(self.n)
        laid_off = 0
        # World constraints occur before frozen observations.
        for f in range(self.f):
            ids=np.flatnonzero(self.job==f)
            ordered=ids[np.lexsort((ids,tie[ids],-self.skill[ids]))]
            losers=ordered[int(limits[f]):]
            self.job[losers]=-1; laid_off+=len(losers)
        actions,targets=self.propose(self.observe(),day)
        hired,rejected,trained=self.resolve_jobs(actions,targets,limits,tie)
        occupied=np.bincount(self.job[self.job>=0],minlength=self.f)

        # Outside buyers pay export firms; food firms buy inputs and produce inventory.
        exports=np.arange(0,self.f,2); food=np.arange(1,self.f,2)
        revenue = occupied[exports]*125
        self._transfer(self.outside,self.n+exports,revenue,"external_sales")
        produced=np.minimum(occupied[food]*6 + self.population_by_district//6,
                            self.cash[self.n+food]//4)
        self._transfer(self.n+food,self.outside,produced*4,"production_inputs")
        self.produced[food]+=produced; self.stock[food]+=produced

        # Wages are rationed when reserves are insufficient; unpaid wages are explicit.
        employees=np.flatnonzero(self.job>=0)
        firms=self.job[employees]
        wage=np.where(firms%2==0,95,75)
        count=occupied[firms]
        paid=np.minimum(wage,self.cash[self.n+firms]//count)
        self._transfer(self.n+firms,employees,paid,"wages")
        wage_gap=int((wage-paid).sum())

        # Every resident wants one food unit. Transit cost goes to outside sector.
        transport=(c.transport_cost*(100+(c.shock_pct if active and c.shock=="transport" else 0))+99)//100
        price=50+transport
        # Finite support goes first to lowest balances; capped per household.
        if active and c.shock != "none" and c.support_daily and self.cash[self.gov]:
            need=np.minimum(c.support_daily,np.maximum(0,price-self.cash[:self.n]))
            order=np.lexsort((np.arange(self.n),tie,self.cash[:self.n]))
            requests=need[order]; prefix=np.cumsum(requests)-requests
            amount=np.minimum(requests,np.maximum(0,self.cash[self.gov]-prefix))
            self.support_paid += self._transfer(self.gov,order,amount,"support")

        self.before_market(price)
        hungry=np.ones(self.n,dtype=bool)
        for d in range(c.districts):
            f=2*d+1
            ids=np.flatnonzero((self.district==d)&(self.cash[:self.n]>=price))
            buyers=ids[np.argsort(tie[ids],kind="stable")][:int(self.stock[f])]
            self._transfer(buyers,self.n+f,50,"food_purchases")
            self._transfer(buyers,self.outside,transport,"transport")
            self.stock[f]-=len(buyers); self.sold[f]+=len(buyers); hungry[buyers]=False
        self.short_days += hungry
        self.check()
        result={"day":day,"employed":int((self.job>=0).sum()),"shortfall":int(hungry.sum()),
                "household_days_short":int(self.short_days.sum()),"hired":hired,"rejected":rejected,
                "trained":trained,"laid_off":laid_off,"unpaid_wages":wage_gap,
                "government_remaining":int(self.cash[self.gov]),"support_paid":self.support_paid,
                "food_stock":int(self.stock.sum()),"food_produced":int(self.produced.sum()),
                "food_consumed":int(self.sold.sum()),"household_cash":int(self.cash[:self.n].sum()),
                "firm_cash":int(self.cash[self.n:self.n+self.f].sum()),
                "outside_cash":int(self.cash[self.outside]),"money_total":int(self.cash.sum()),
                "district_shortfalls":np.bincount(self.district[hungry],minlength=c.districts).tolist(),
                "flows":dict(self._day_flows),"journal_hash":self.journal_hash}
        self.history.append(result)
        return result

    def check(self):
        if np.any(self.cash<0) or int(self.cash.sum())!=self.initial_money:
            raise AssertionError("money conservation")
        if np.any(self.stock<0) or not np.array_equal(self.initial_stock+self.produced-self.sold,self.stock):
            raise AssertionError("inventory conservation")
        if not np.all((self.job>=-1)&(self.job<self.f)):
            raise AssertionError("invalid job")
        employed=self.job>=0
        if np.any(self.job[employed]//2!=self.district[employed]):
            raise AssertionError("job district mismatch")
        if np.any(np.bincount(self.job[employed],minlength=self.f)>self.capacity(self.active(self.day))):
            raise AssertionError("oversubscribed vacancies")
        if self.cash[self.gov]+self.support_paid!=self.config.support_budget:
            raise AssertionError("support budget")

    def run(self, until=None):
        until=self.config.days if until is None else until
        if type(until) is not int or not self.day<=until<=self.config.days:
            raise ValueError("invalid run horizon")
        while self.day<until: self.step()
        return self.history

    def snapshot(self):
        obj={"schema":SCHEMA,"config":asdict(self.config),"day":self.day,"initial_money":self.initial_money,
             "support_paid":self.support_paid,"journal_hash":self.journal_hash,"history":self.history,
             "journal":self.journal,"arrays":{name:getattr(self,name).tolist() for name in ARRAYS}}
        return json.loads(canonical(obj))

    @classmethod
    def restore(cls, snapshot):
        if snapshot["schema"]!=SCHEMA: raise ValueError("unknown snapshot schema")
        w=cls(Config(**snapshot["config"])); w.day=snapshot["day"]
        if type(w.day) is not int or not 0<=w.day<=w.config.days: raise ValueError("invalid day")
        for name in ARRAYS:
            value=np.asarray(snapshot["arrays"][name])
            if value.shape!=getattr(w,name).shape or not np.issubdtype(value.dtype,np.integer):
                raise ValueError("invalid snapshot array "+name)
            setattr(w,name,value.astype(np.int64))
        if not np.array_equal(w.population_by_district,np.bincount(w.district,minlength=w.config.districts)):
            raise ValueError("invalid district state")
        w.initial_money=snapshot["initial_money"]; w.support_paid=snapshot["support_paid"]
        w.history=json.loads(canonical(snapshot["history"])); w.journal=json.loads(canonical(snapshot["journal"]))
        w.journal_hash="0"*64
        for e in w.journal: w.journal_hash=digest([w.journal_hash,e])
        if w.journal_hash!=snapshot["journal_hash"] or len(w.history)!=w.day:
            raise ValueError("invalid snapshot history/journal")
        w.check()
        return w

def branch_worlds(config):
    """Matched initial state and random streams, same total initial money."""
    # Identical government budget stays unspent in the first two arms.
    arms={"baseline":replace(config,shock="none"),
          "shock":replace(config,support_daily=0),
          "support":config}
    for name,c in arms.items():
        w=World(c); w.run(); yield name,w

def run_branches(config):
    result={}
    for name,w in branch_worlds(config):
        c=w.config; result[name]={"config":asdict(c),"history":w.history,
            "final":w.history[-1],"snapshot_sha256":digest(w.snapshot()),"journal_sha256":w.journal_hash}
    delta=result["shock"]["final"]["household_days_short"]-result["support"]["final"]["household_days_short"]
    return {"schema":"vivarium.core.branches.v1","synthetic":True,"branches":result,
            "avoided_household_days":delta}
