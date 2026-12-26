import copy, math
import networkx as nx
from scipy.optimize import linprog
R = ["food", "water", "medical", "shelter"]

def scenario():
    n = {"D1":(80,300),"D2":(720,100),"A":(200,140),"B":(330,270),"C":(230,420),"D":(440,120),"E":(500,330),"F":(650,250),"G":(690,420)}
    reg = {k: dict(zip(["name","pop","medical","ttd","vuln","wait"], v), demand=dict(zip(R, d))) for k, v, d in [
        ("A",["Hillside",12000,6,30,.2,5],[300,400,60,120]),("B",["Old Town",30000,9,10,.35,8],[700,900,200,300]),
        ("C",["Riverside",18000,5,40,.25,3],[400,600,80,200]),("D",["North Gate",9000,4,60,.15,2],[200,250,40,80]),
        ("E",["Market",25000,7,18,.2,6],[600,700,120,220]),("F",["East Port",15000,8,14,.4,10],[350,450,150,160]),
        ("G",["Valley",7000,6,24,.5,12],[180,220,50,100])]}
    edges = "D1-A D1-B D1-C A-B A-D B-C B-E B-D D-F D-D2 D2-F E-F E-G F-G C-E".split()
    units = [{"id":i,"type":t,"cap":c,"range":g,"battery":g,"home":h,"at":h,"target":None,"load":{},"status":"idle"} for i,t,c,g,h in [
        ("DR-1","drone",40,900,"D1"),("DR-2","drone",40,900,"D2"),("UG-1","ugv",200,1500,"D1"),("TR-1","truck",800,3000,"D1"),("TR-2","truck",800,3000,"D2")]]
    return {"nodes":n,"regions":reg,"edges":[{"id":e,"blocked":False} for e in edges],
        "depots":{"D1":{"stock":dict(zip(R,[1500,1800,300,500])),"cap":3000,"online":True},"D2":{"stock":dict(zip(R,[900,1100,220,350])),"cap":2000,"online":True}},
        "threats":[{"x":420,"y":260,"r":60},{"x":600,"y":360,"r":55}],"units":units,"severity":1.0,"fairness":.5,"overrides":{},"boost":{},"step":0}

dist = lambda a, b: math.dist(a, b)

def graph(s):
    g = nx.Graph(); g.add_nodes_from(s["nodes"])
    for e in s["edges"]:
        if e["blocked"]: continue
        a, b = e["id"].split("-"); p, q = s["nodes"][a], s["nodes"][b]
        risk = any(dist(((p[0]+q[0])/2,(p[1]+q[1])/2),(t["x"],t["y"])) < t["r"] for t in s["threats"])
        g.add_edge(a, b, km=dist(p,q)/5, cost=dist(p,q)/5*(3 if risk else 1))
    return g

def route(g, a, b):
    try: return nx.shortest_path(g, a, b, weight="cost")
    except nx.NetworkXNoPath: return None

def priorities(s):
    g, out = graph(s), {}
    for k, r in s["regions"].items():
        near = min(max(0, dist(s["nodes"][k],(t["x"],t["y"]))-t["r"]) for t in s["threats"])
        parts = {"population":15*min(r["pop"]/30000,1),"medical":20*min(r["medical"]*s["severity"]/10,1),
            "deadline":25*max(0,1-r["ttd"]/72),"threat":15*max(0,1-near/250),
            "access":10*(1-g.degree(k)/5 if g.degree(k) else 1),"vulnerable":10*min(r["vuln"]*2,1),"waiting":5*min(r["wait"]/12,1)}
        parts = {a: round(max(0,b),1) for a,b in parts.items()}
        out[k] = {"score":round(min(100,sum(parts.values())+s["boost"].get(k,0)),1),"parts":parts}
    return out

def optimize(s):
    g, pr = graph(s), priorities(s)
    V, km = [], []
    for d, dp in s["depots"].items():
        for k in s["regions"]:
            if dp["online"] and nx.has_path(g,d,k):
                L = nx.shortest_path_length(g,d,k,weight="cost")
                for x in R: V.append((d,k,x)); km.append(L)
    keys = [(k,x) for k in s["regions"] for x in R]
    n, m, f = len(V), len(keys), s["fairness"]
    dem = lambda k,x: s["regions"][k]["demand"][x]
    N = n+m+1  # flows, shortfalls, worst satisfaction t
    c = [0.0]*N
    for i,(d,k,x) in enumerate(V):
        med = 1+s["regions"][k]["medical"]/10 if x=="medical" else 1
        c[i] = -(1-.8*f)*(pr[k]["score"]/100)*med/(1+km[i]/300)
    for j in range(m): c[n+j] = 2
    c[-1] = -f*4000
    A, b, E, e = [], [], [], []
    def row(idx, extra={}):
        a=[0]*N
        for i in idx: a[i]=1
        for i,v in extra.items(): a[i]=v
        return a
    for d,dp in s["depots"].items():
        for x in R: A.append(row([i for i,v in enumerate(V) if v[0]==d and v[2]==x])); b.append(dp["stock"][x])
        A.append(row([i for i,v in enumerate(V) if v[0]==d])); b.append(dp["cap"])
    for j,(k,x) in enumerate(keys):
        idx=[i for i,v in enumerate(V) if v[1]==k and v[2]==x]
        A.append(row(idx)); b.append(dem(k,x))
        A.append([-v for v in row(idx,{n+j:1})]); b.append(-.3*dem(k,x))
        if idx and dem(k,x): A.append(row([],{**{i:-1 for i in idx},N-1:dem(k,x)})); b.append(0)
        o=s["overrides"].get(f"{k}:{x}")
        if o is not None: E.append(row(idx)); e.append(o)
    res = linprog(c,A_ub=A,b_ub=b,A_eq=E or None,b_eq=e or None,bounds=[(0,None)]*(n+m)+[(0,1)],method="highs")
    if not res.success: raise ValueError("Override is not feasible with current stock, capacity or roads")
    al={k:{x:0.0 for x in R} for k in s["regions"]}; flows=[]
    for i,(d,k,x) in enumerate(V):
        q=float(res.x[i])
        if q>.01: al[k][x]+=q; flows.append({"depot":d,"region":k,"resource":x,"qty":round(q,1),"path":route(g,d,k)})
    total=sum(dem(k,x) for k,x in keys)
    sat={k:sum(al[k].values())/max(1,sum(s["regions"][k]["demand"].values())) for k in al}
    v=list(sat.values()); stock={x:sum(p["stock"][x] for p in s["depots"].values() if p["online"]) for x in R}
    initial={k:{x:round(min(dem(k,x),stock[x]/len(al)),1) for x in R} for k in al}
    worst=min(sat,key=sat.get)
    return {"allocation":{k:{x:round(q,1) for x,q in a.items()} for k,a in al.items()},"initial":initial,"flows":flows,
        "unmet":{x:round(sum(dem(k,x)-al[k][x] for k in al),1) for x in R},"satisfaction":{k:round(100*q,1) for k,q in sat.items()},
        "efficiency":round(100*sum(sum(a.values()) for a in al.values())/max(1,total),1),
        "fairness":round(100*sum(v)**2/(len(v)*sum(q*q for q in v) or 1),1),"worst":worst}

def apply(s, a):
    t, k, val = a["type"], a.get("target"), a.get("value")
    if t=="quake": s["severity"]+=.2
    elif t=="block":
        e=next(e for e in s["edges"] if e["id"]==k); e["blocked"]=not e["blocked"]
    elif t=="depot_down": s["depots"][k]["online"]=not s["depots"][k]["online"]
    elif t=="isolate":
        for e in s["edges"]:
            if k in e["id"].split("-"): e["blocked"]=True
    elif t=="medical": s["regions"][k].update(medical=10,ttd=6)
    elif t=="threat":
        for z in s["threats"]: z["r"]+=25
    elif t=="surge":
        for r in s["regions"].values(): r["demand"]={x:round(q*1.4) for x,q in r["demand"].items()}
    elif t=="add_vehicle":
        s["units"].append({"id":f"TR-{len(s['units'])+1}","type":"truck","cap":800,"range":3000,"battery":3000,"home":"D1","at":"D1","target":None,"load":{},"status":"idle"})
        s["depots"]["D1"]["cap"]+=800
    elif t=="fairness": s["fairness"]=min(1,max(0,float(val)))
    elif t=="override":
        key=f"{k}:{a['resource']}"
        if val is None: s["overrides"].pop(key,None)
        else: s["overrides"][key]=max(0,float(val))
    elif t=="boost": s["boost"][k]=float(val or 0)
    elif t=="dispatch": dispatch(s,k)
    elif t=="tick": tick(s)
    else: raise ValueError("Unknown action")

def path_for(s,u,a,b):
    if u["type"]=="drone": return [a,b] if a!=b else [a]
    return route(graph(s),a,b)

def dispatch(s,uid):
    u=next(u for u in s["units"] if u["id"]==uid)
    if u["status"]!="idle": raise ValueError("Unit is busy")
    plan, pr, d = optimize(s), priorities(s), u["home"]
    busy={x["target"] for x in s["units"]}
    for k in sorted(s["regions"],key=lambda k:(k in busy,-pr[k]["score"])):
        p=path_for(s,u,d,k)
        if not p or not s["depots"][d]["online"]: continue
        need=sum(dist(s["nodes"][a],s["nodes"][b])/5 for a,b in zip(p,p[1:]))*2
        room,load=u["cap"],{}
        for x in ["medical","water","food","shelter"]:
            q=int(min(room,plan["allocation"][k][x],s["depots"][d]["stock"][x]))
            if q: load[x]=q; room-=q
        if load and need<=u["battery"]:
            for x,q in load.items(): s["depots"][d]["stock"][x]-=q
            u.update(target=k,load=load,status="outbound"); return
    raise ValueError("No reachable region has cargo within this unit's range")

def tick(s):
    s["step"]+=1
    for r in s["regions"].values(): r["wait"]+=1
    for u in s["units"]:
        if u["status"]=="idle": continue
        goal=u["target"] if u["status"]=="outbound" else u["home"]
        p=path_for(s,u,u["at"],goal)
        if not p: continue  # stranded until a road reopens
        if len(p)>1:
            km=dist(s["nodes"][p[0]],s["nodes"][p[1]])/5
            if km>u["battery"]: u["status"]="stranded"; continue
            u["battery"]=round(u["battery"]-km,1); u["at"]=p[1]
        if u["at"]==goal:
            if u["status"]=="outbound":
                r=s["regions"][goal]; r["wait"]=0
                for x,q in u["load"].items():
                    r["demand"][x]=max(0,r["demand"][x]-q)
                    key=f"{goal}:{x}"
                    if key in s["overrides"]: s["overrides"][key]=max(0,s["overrides"][key]-q)
                u.update(load={},status="returning")
            else: u.update(status="idle",target=None,battery=u["range"])

class Sim:
    def __init__(self): self.reset()
    def reset(self): self.state,self.history=scenario(),[]
    def view(self):
        s=self.state; pr=priorities(s); g=graph(s)
        routes={u["id"]:path_for(s,u,u["at"],u["target"] if u["status"]=="outbound" else u["home"]) for u in s["units"] if u["status"]!="idle"}
        return {**s,"priorities":pr,"plan":optimize(s),"routes":routes,"history":[{x:h[x] for x in ("id","text","auto")} for h in self.history]}
    def act(self,a):
        if a["type"]=="reset": self.reset()
        elif a["type"]=="rollback":
            i=next(i for i,h in enumerate(self.history) if h["id"]==int(a["value"]))
            self.state=self.history[i]["before"]; self.history=self.history[:i]
        else:
            new=copy.deepcopy(self.state); apply(new,a); plan=optimize(new)
            text=" ".join(str(a[x]) for x in ("type","target","resource","value") if a.get(x) is not None)
            self.history.append({"id":len(self.history)+1,"before":self.state,"auto":a["type"] not in ("override","boost"),
                "text":f"{text}: coverage {plan['efficiency']}%, fairness {plan['fairness']}"})
            self.state=new
        return self.view()
    def whatif(self,actions):
        new=copy.deepcopy(self.state)
        for a in actions: apply(new,a)
        return {"current":optimize(self.state),"simulated":optimize(new)}
    def sitrep(self):
        v=self.view(); p=v["plan"]; name=lambda k:v["regions"][k]["name"]
        top=sorted(v["priorities"],key=lambda k:-v["priorities"][k]["score"])[:3]
        return "\n".join([f"CRISISIQ SITREP, step {v['step']}",f"Severity x{v['severity']:.1f}; coverage {p['efficiency']}%; fairness {p['fairness']}",
            "Critical: "+", ".join(f"{name(k)} ({v['priorities'][k]['score']})" for k in top),
            "Stock: "+"; ".join(f"{d} {'online' if x['online'] else 'OFFLINE'} {x['stock']}" for d,x in v["depots"].items()),
            f"Unmet demand: {p['unmet']}","Fleet: "+", ".join(f"{u['id']} {u['status']}" for u in v["units"]),
            "Blocked: "+(", ".join(e["id"] for e in v["edges"] if e["blocked"]) or "none"),
            f"Actions: dispatch to {name(top[0])}; reinforce {name(p['worst'])} (worst served)."])
