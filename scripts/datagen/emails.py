"""200-email FNOL inbox: templated scenarios x voices, seeded. Labels for the first 50 drive the Section 3 lab."""
import random, datetime as dt
from .golden import email

MONTHS=["January","February","March","April","May","June","July","August","September","October","November","December"]
CITIES=["Toronto","Hamilton","Ottawa","Kitchener","London","Mississauga","Guelph","Barrie","Kingston","Windsor","Oshawa","Burlington"]
PLACES=["Main Street and 3rd Avenue","Highway 401 near exit 312","the Walmart parking lot on Fairway Road","Dundas Street West","Lakeshore Road","King Street at Weber","Bayview Avenue","the Costco lot on Eglinton"]

AUTO_SC={
 "collision":[("I was stopped at a red light at {place} in {city} when someone hit me from behind. {dmg}","bumper and trunk"),
              ("Another driver side-swiped my car in the parking lot at {place}, {city}. {dmg}","driver side door and mirror"),
              ("I clipped a concrete pillar backing out in {city} ({place}). {dmg}","rear corner and tail light")],
 "glass":[("A stone from a truck cracked my windshield on {place} near {city}. {dmg}","crack about 15 cm long")],
 "wind_hail":[("Hail hit while my car was parked outside at home in {city}. {dmg}","dents on the hood and roof")],
 "animal":[("I hit a deer on a rural road outside {city}. {dmg}","front bumper, grille and headlight")],
 "vandalism":[("Someone keyed the whole passenger side of my car overnight in {city}. {dmg}","long scratches and a dented door")],
}
HOME_SC={
 "water":[("A hose on our washing machine burst suddenly and flooded the laundry room in {city}. {dmg}","floor and drywall"),
          ("A pipe in the upstairs bathroom burst recently and water came through the ceiling in {city}. {dmg}","ceiling and floor")],
 "fire":[("We had a small grease fire on the stove that spread to the cabinets in {city}. {dmg}","cabinets and smoke damage on the walls")],
 "wind_hail":[("The windstorm blew shingles off our roof and a fence panel down in {city}. {dmg}","shingles and fence")],
 "theft":[("Someone stole a bike, a lawn mower and power tools from our shed in {city}. I filed a police report. {dmg}","tools and a bike")],
 "vandalism":[("Vandals smashed two windows and spray-painted the front door in {city}. {dmg}","windows and door")],
}
OPEN={"polite":["Hello,","Good afternoon,","Hi there,"],"terse":[""],"rambling":["Hi, sorry to bother you, I'm not sure who to write to but",
 "Hello, I hope you are well. This is my first time making a claim so bear with me,"],"angry":["This is ridiculous.","I've been a customer for years and"],"typo":["hi,","helo,"]}
CLOSE={"polite":["Thank you,","Kind regards,"],"terse":["-"],"rambling":["Thanks so much for your help, I really appreciate it,","Sorry for the long message,"],"angry":["Call me ASAP.","I expect a call today."],"typo":["thx","pls call me"]}

def typo(s,rnd):
    w=list(s)
    for _ in range(max(2,len(w)//40)):
        i=rnd.randrange(1,len(w)-1)
        if w[i].isalpha() and w[i+1].isalpha(): w[i],w[i+1]=w[i+1],w[i]
    return "".join(w)

def build(policies,seed=7):
    rnd=random.Random(seed); autos=[p for p in policies if p["product"]=="AUTO" and p["status"]=="active"]
    homes=[p for p in policies if p["product"]=="HOME" and "vacant_since" not in p]
    out=[]; labels=[]
    def loss_date():
        return dt.date(2026,1,5)+dt.timedelta(days=rnd.randrange(0,330))
    def make(i,kind=None):
        voice=rnd.choice(list(OPEN))
        prod=rnd.choice(["AUTO","HOME"]); pol=rnd.choice(autos if prod=="AUTO" else homes)
        sc=AUTO_SC if prod=="AUTO" else HOME_SC
        dtype=rnd.choice(list(sc)); tmpl,dmgwhat=rnd.choice(sc[dtype])
        city=rnd.choice(CITIES); place=rnd.choice(PLACES); ld=loss_date()
        amt=rnd.choice([650,900,1400,2100,3100,4800,7200]); 
        dmg=f"Damage is mainly the {dmgwhat}, and I got a quote of about ${amt:,}."
        sent=tmpl.format(city=city,place=place,dmg=dmg)
        when=f"{MONTHS[ld.month-1]} {ld.day}"
        if voice=="typo": sent=typo(sent,rnd)
        body=f"{rnd.choice(OPEN[voice])} {sent} This happened on {when}. My policy number is {pol['policy_number']}.\n{rnd.choice(CLOSE[voice])}\n{pol['holder_name']}"
        recv=ld+dt.timedelta(days=rnd.randrange(0,4))
        subj=rnd.choice(["Claim","New claim","Accident" if prod=="AUTO" else "Damage at my house","Need to report a loss"])
        loc=f"{place}, {city}" if prod=="AUTO" and dtype in("collision","glass") else city
        exp={"date_of_loss":ld.isoformat(),"location":loc,"damage_type":dtype if dtype!="glass" else "glass","policy_number":pol["policy_number"]}
        return {"email":email(pol["holder_name"],recv.isoformat(),subj,body),"expected":exp,"tags":[prod.lower(),voice]}
    base=[make(i) for i in range(175)]
    # 10 duplicates (customer sends again a day later, slightly reworded)
    dups=[]
    for k in rnd.sample(range(len(base)),10):
        b=dict(base[k]); lines=b["email"].split("\n")
        y,m,dd=lines[1][6:].split("-"); lines[1]="Date: "+(dt.date(int(y),int(m),int(dd))+dt.timedelta(days=1)).isoformat()
        lines[2]="Subject: RE: "+lines[2][9:]
        b["email"]="\n".join(lines); b["tags"]=b["tags"]+["duplicate"]; b["duplicate_of_index"]=k; dups.append(b)
    vague_t=["Something happened to my car, please call me.","I have damage at my house. Can someone come out?","I need to make a claim. What do I do?",
        "My car was hit. Call me back.","there was a problem at home last week, need help with a claim","Hi, I think I need to file something. Not sure how."]
    vague=[]
    for _ in range(15):
        p=rnd.choice(policies); has_pol=rnd.random()<0.4
        body=rnd.choice(vague_t)+(f" Policy {p['policy_number']}." if has_pol else "")+f"\n{p['holder_name'].split()[0]}"
        d=loss_date()
        vague.append({"email":email(p["holder_name"],d.isoformat(),"claim",body),"expected":{"date_of_loss":None,"location":None,"damage_type":"other","policy_number":p["policy_number"] if has_pol else None},"tags":["vague"]})
    allr=base+dups+vague; rnd.shuffle(allr)
    for i,r in enumerate(allr,1):
        r["id"]=f"E-{i:03d}"
    return allr
