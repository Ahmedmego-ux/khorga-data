import json, math, re, unicodedata, hashlib, os, datetime, argparse
import duckdb
from collections import Counter, defaultdict

S3 = "s3://overturemaps-us-west-2/release/2026-12-16.0/theme=places/type/place/*.parquet"
OV_CATS = ("restaurant casual_eatery fast_food_restaurant food_court cafe coffee_shop dessert_shop bakery "
 "ice_cream_shop juice_bar bar pub night_club park garden playground museum art_gallery historical_place "
 "monument landmark library cultural_center community_center theater performing_arts_theater opera_house "
 "concert_hall movie_theater shopping_mall market amusement_park water_park zoo aquarium bowling_alley arcade "
 "karaoke beach viewpoint promenade gym fitness_center yoga_studio sports_club").split()

def pull():
    """Rows from Overture: name, category, confidence, lat, lon, address, web, social, phone, status."""
    con = duckdb.connect()
    con.execute("INSTALL httpfs; LOAD httpfs;")
    con.execute("SET s3_region='us-west-2'; SET threads=8;")
    cats = ",".join(f"'{c}'" for c in OV_CATS)
    q = f"""SELECT names.primary AS pname, basic_category AS cat, confidence,
      (bbox.ymin+bbox.ymax)/2 AS lat, (bbox.xmin+bbox.xmax)/2 AS lon,
      addresses[1].freeform AS addr, websites[1] AS web, socials[1] AS soc,
      phones[1] AS phone, operating_status AS st
      FROM read_parquet('{S3}')
      WHERE bbox.xmin < 31.70 AND bbox.xmax > 29.70 AND bbox.ymin < 31.45 AND bbox.ymax > 29.75
        AND names.primary IS NOT NULL AND confidence >= 0.6 AND basic_category IN ({cats})"""
    for attempt in range(3):
        try:
            return con.execute(q).fetchall()
        except Exception as e:
            print("pull attempt", attempt + 1, "failed:", str(e)[:80])
            con = duckdb.connect(); con.execute("INSTALL httpfs; LOAD httpfs;")
            con.execute("SET s3_region='us-west-2'; SET threads=8;")
    raise SystemExit("could not read Overture")

rows=pull()
D={"zamalek":(30.0610,31.2190,2.0,"cairo",0.65),"downtown":(30.0444,31.2357,3.0,"cairo",0.65),
   "heliopolis":(30.0910,31.3220,5.0,"cairo",0.7),"maadi":(29.9600,31.2560,6.0,"cairo",0.6),
   "october6":(29.9285,30.9188,14.0,"giza",0.6),"sheikh_zayed":(30.0136,30.9737,7.0,"giza",0.6),
   "haram":(29.9760,31.1350,6.0,"giza",0.6),"faisal":(29.9950,31.1650,4.0,"giza",0.6),
   "dokki":(30.0380,31.2080,2.2,"giza",0.65),"mohandessin":(30.0560,31.1980,2.2,"giza",0.65),
   "mansheya":(31.1990,29.9000,3.0,"alexandria",0.6),"sidi_gaber":(31.2190,29.9440,3.0,"alexandria",0.6),
   "smouha":(31.2130,29.9560,3.0,"alexandria",0.6),"stanley":(31.2400,29.9650,2.2,"alexandria",0.6),
   "cleopatra":(31.2380,29.9550,2.2,"alexandria",0.6),"mandara":(31.2750,29.9650,5.0,"alexandria",0.6),
   "montazah":(31.2890,29.9950,5.0,"alexandria",0.6),"agami":(31.0900,29.7700,7.0,"alexandria",0.6)}
AR={"zamalek":"الزمالك","downtown":"وسط البلد","heliopolis":"مصر الجديدة","maadi":"المعادي","october6":"6 أكتوبر",
 "sheikh_zayed":"الشيخ زايد","haram":"الهرم","faisal":"فيصل","dokki":"الدقي","mohandessin":"المهندسين",
 "mansheya":"المنشية ووسط البلد","sidi_gaber":"سيدي جابر","smouha":"سموحة","stanley":"ستانلي","cleopatra":"كليوباترا",
 "mandara":"المندرة","montazah":"المنتزه","agami":"العجمي"}
CITY_AR={"cairo":"القاهرة","giza":"الجيزة","alexandria":"الإسكندرية"}
TARGET={"zamalek":220,"downtown":230,"heliopolis":240,"maadi":230,"october6":240,"sheikh_zayed":240,
 "haram":240,"faisal":240,"dokki":220,"mohandessin":220,"mansheya":240,"sidi_gaber":240,"smouha":180,
 "stanley":240,"cleopatra":230,"mandara":121,"montazah":240,"agami":240}
CAP={"restaurant":90,"cafe":55,"nightlife":10,"park":10,"culture":20,"mall":10,"cinema":6,"fun":5,"fitness":14,"outdoor":4}
CAT={"restaurant":"restaurant","casual_eatery":"restaurant","fast_food_restaurant":"restaurant","food_court":"restaurant","cafe":"cafe","coffee_shop":"cafe","dessert_shop":"cafe","bakery":"cafe","ice_cream_shop":"cafe","juice_bar":"cafe","bar":"nightlife","pub":"nightlife","night_club":"nightlife","park":"park","garden":"park","playground":"park","museum":"culture","art_gallery":"culture","historical_place":"culture","monument":"culture","landmark":"culture","library":"culture","cultural_center":"culture","community_center":"culture","theater":"culture","performing_arts_theater":"culture","opera_house":"culture","concert_hall":"culture","movie_theater":"cinema","shopping_mall":"mall","market":"mall","amusement_park":"fun","water_park":"fun","zoo":"fun","aquarium":"fun","bowling_alley":"fun","arcade":"fun","karaoke":"fun","beach":"outdoor","viewpoint":"outdoor","promenade":"outdoor","gym":"fitness","fitness_center":"fitness","yoga_studio":"fitness","sports_club":"fitness"}
DEF={"cafe":(2,(150,300),60,["afternoon","evening"],["coffee","chill"]),"restaurant":(2,(250,450),90,["afternoon","evening","night"],["food"]),
 "nightlife":(3,(400,800),120,["night"],["nightlife","friends"]),"park":(1,(25,100),90,["morning","afternoon"],["outdoor","family"]),
 "culture":(1,(100,350),75,["morning","afternoon"],["culture"]),"cinema":(2,(150,300),120,["evening","night"],["movie"]),
 "mall":(1,(0,100),90,["afternoon","evening"],["shopping"]),"fun":(2,(100,300),120,["afternoon","evening"],["fun","family"]),
 "fitness":(2,(150,300),75,["morning","evening"],["fitness"]),"outdoor":(1,(0,50),60,["morning","evening"],["outdoor","walk"])}
URL=re.compile(r"https?://\S+")
BLOCK=re.compile(r"production|distribution|\bcompany\b|advertis|marketing agency|head ?office|\bholding\b|للانتاج|للتوزيع|شركة|مصنع|factory|wholesale|\bimport|\bexport|stationery|office supplies|supermarket|hypermarket|للتوريدات|marassi|north coast|الساحل|الجونة|gouna|sharm|sokhna|السخنة|hurghada|الغردقة|dahab|دهب|marsa alam|مرسى علم|العلمين|alamein|رأس سدر",re.I)
def hav(a,b,c,d):
    r=6371.0;p1,p2=math.radians(a),math.radians(c);dp,dl=math.radians(c-a),math.radians(d-b)
    h=math.sin(dp/2)**2+math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2
    return 2*r*math.asin(math.sqrt(h))
def slug(t):
    t=unicodedata.normalize("NFKD",t or "").encode("ascii","ignore").decode()
    t=re.sub(r"[^a-z0-9\s-]","",t.lower()).strip()
    s=re.sub(r"-+","-",re.sub(r"[\s_]+","-",t))[:55].strip("-")
    return s or "place-"+hashlib.md5((t or "x").encode()).hexdigest()[:6]
def clean(s):
    if not s: return None
    s=re.sub(r"\s+"," ",URL.sub(" ",s)).strip(" ,،.-"); return s or None
cand=[]
for name,cat,conf,lat,lon,addr,web,soc,phone,st in rows:
    if cat not in CAT or st in ("permanently_closed","temporarily_closed"): continue
    if not name or "http" in name.lower() or len(name.strip())<2 or name.strip().isdigit(): continue
    if BLOCK.search(name): continue
    d=min(D, key=lambda k: hav(lat,lon,D[k][0],D[k][1]))
    if hav(lat,lon,D[d][0],D[d][1])>D[d][2] or conf<D[d][4]: continue
    cand.append(dict(name=name.strip(),cat=CAT[cat],dist=d,conf=conf,lat=lat,lon=lon,
      addr=clean(addr),web=web if (web or "").startswith("http") else None,
      soc=soc if (soc or "").startswith("http") else None,
      phone=phone if phone and re.match(r"^\+?\d",str(phone)) else None))
cand.sort(key=lambda p:-p["conf"])
kept=[]
for p in cand:
    dup=False
    for q in kept:
        if q["dist"]!=p["dist"]: continue
        dd=hav(q["lat"],q["lon"],p["lat"],p["lon"])
        if (slug(q["name"])==slug(p["name"]) and dd<0.15) or (q["cat"]==p["cat"] and dd<0.04): dup=True;break
    if not dup: kept.append(p)
# stable ids
used=set()
for p in kept:
    base=f'{p["dist"]}-{slug(p["name"])}'; pid=base; n=2
    while pid in used: pid=f"{base}-{n}"; n+=1
    used.add(pid); p["id"]=pid
print("kept:",len(kept),Counter(p["dist"] for p in kept))
def score(p): return (1 if (p["web"] or p["soc"] or p["phone"]) else 0, p["conf"])
sel=[]
for d,t in TARGET.items():
    pool=[p for p in kept if p["dist"]==d]
    byc=defaultdict(list)
    for p in sorted(pool,key=score,reverse=True): byc[p["cat"]].append(p)
    take=[]
    for c,cap in CAP.items(): take+=byc[c][:cap]
    if len(take)<t:
        got=set(id(x) for x in take)
        rest=sorted([p for p in pool if id(p) not in got],key=score,reverse=True)
        take+=[p for p in rest if p["cat"]!="restaurant"][:t-len(take)]
        if len(take)<t: take+=[p for p in rest if p["cat"]=="restaurant"][:t-len(take)]
    sel+=take[:t]
ids={p["id"] for p in sel}
old=json.load(open("outings.json")) if os.path.exists("outings.json") else []
need={s["place_id"] for o in old for s in o["steps"]}-ids
byid={p["id"]:p for p in kept}
for pid in need:
    if pid in byid: sel.append(byid[pid])
print("selected:",len(sel),Counter(p["dist"] for p in sel),"| forced:",len(need))
out=[]
for p in sel:
    band,cost,dur,times,tags=DEF[p["cat"]]
    out.append({"id":p["id"],"name":p["name"],"name_ar":None,"category":p["cat"],"district":p["dist"],
      "city":D[p["dist"]][3],"address":p["addr"],"lat":round(p["lat"],6),"lng":round(p["lon"],6),
      "price_band":band,"avg_cost_egp":{"min":cost[0],"max":cost[1]},"duration_min":dur,
      "indoor":p["cat"] not in ("park","outdoor"),"best_time":times,"tags":tags,"hours":None,"hours_verified":False,
      "booking":{"required":False,"phone":p["phone"],"url":None},"links":{"website":p["web"],"instagram":p["soc"]},"photos":[],
      "geo_source":{"provider":"overture","release":"2026-12-16.0","confidence":round(p["conf"],4)},
      "price_source":"category_default","price_checked_at":None,"needs_curation":True,"status":"published"})
out.sort(key=lambda x:(list(D).index(x["district"]),x["category"],x["name"]))

# write the three places files + refresh the manifest, keeping outings untouched
CITY_AR={"cairo":"القاهرة","giza":"الجيزة","alexandria":"الإسكندرية"}
CITY_D={c:[d for d,v in D.items() if v[3]==c] for c in CITY_AR}
ATTR=("Places data (c) Overture Maps Foundation, overturemaps.org, CDLA-Permissive-2.0 "
      "(seed release 2026-12-16.0). Outings curated by the Khorga team.")
os.makedirs("data/places",exist_ok=True)
files=[]; total=0
for city,dists in CITY_D.items():
    pl=[p for p in out if p["city"]==city]
    doc={"city":city,"city_ar":CITY_AR[city],"attribution":ATTR,
         "districts":[{"id":d,"name_ar":AR[d]} for d in dists],"places":pl}
    blob=json.dumps(doc,ensure_ascii=False,separators=(",",":"))
    path=f"data/places/{city}.json"
    open(path,"w",encoding="utf-8").write(blob)
    files.append({"path":path,"sha256":hashlib.sha256(blob.encode()).hexdigest(),"bytes":len(blob.encode()),
                  "places_count":len(pl),
                  "districts":[{"id":d,"name_ar":AR[d],"places":sum(1 for p in pl if p["district"]==d)} for d in dists]})
    total+=len(blob.encode())
old_man={}
if os.path.exists("data/manifest.json"):
    old_man=json.load(open("data/manifest.json",encoding="utf-8"))
outings_path="data/outings.json"
if os.path.exists(outings_path):
    ob=open(outings_path,"rb").read()
    files.append({"path":outings_path,"sha256":hashlib.sha256(ob).hexdigest(),"bytes":len(ob),
                  "outings_count":json.loads(ob)["count"]})
    total+=len(ob)
man={"version":int(old_man.get("version",0))+1,
     "generated_at":datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
     "currency":"EGP","attribution":ATTR,
     "cities":[{"id":c,"name_ar":CITY_AR[c],"path":f"data/places/{c}.json"} for c in CITY_AR],
     "files":files,
     "totals":{"places":len(out),"outings":next((f["outings_count"] for f in files if "outings_count" in f),0),
               "bytes":total}}
json.dump(man,open("data/manifest.json","w"),ensure_ascii=False,indent=1)
print(f"places={len(out)} files={len(files)} bytes={total}")
