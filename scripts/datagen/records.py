"""Mock policy records. Named policies are used by the golden set; the rest are filler for the 200-email inbox."""
import random

# (number, holder, details...)
AUTO_NAMED = [
 ("LM-AUTO-000101","Maya Chen","2019 Honda Civic",500,"active"),
 ("LM-AUTO-000102","Daniel Osei","2021 Toyota RAV4",1000,"active"),
 ("LM-AUTO-000103","Sofia Alvarez","2018 Hyundai Elantra",500,"lapsed"),
 ("LM-AUTO-000104","Greg Holloway","2020 Kia Soul",500,"active"),
 ("LM-AUTO-000105","Amara Nwosu","2022 Ford F-150",1000,"active"),
 ("LM-AUTO-000106","Liam Fraser","2017 Mazda3",500,"active"),
 ("LM-AUTO-000107","Priyanka Desai","2023 Subaru Outback",1000,"active"),
 ("LM-AUTO-000108","Thomas Beaulieu","2016 Chevrolet Cruze",500,"active"),
]
HOME_NAMED = [
 ("LM-HOME-000201","Hannah Brooks","12 Maple Court",400000,1000,{}),
 ("LM-HOME-000202","Marcus Webb","88 Harbour Road",650000,2500,{}),
 ("LM-HOME-000203","Elaine Kowalski","5 Birch Lane",300000,1000,{"vacant_since":"2026-01-10"}),
 ("LM-HOME-000204","Tariq Rahman","41 Lakeview Drive",500000,2500,{}),
 ("LM-HOME-000205","Olivia Grant","230 Ridge Street",800000,2500,{"roof_age_years":20}),
 ("LM-HOME-000206","Ben Taylor","17 Willow Crescent",350000,1000,{}),
 ("LM-HOME-000207","Chloe Martin","9 Cedar Avenue",450000,1000,{}),
 ("LM-HOME-000208","Ravi Menon","63 Orchard Way",375000,1000,{}),
]
FIRST=["Aisha","Noah","Emma","Lucas","Fatima","Ethan","Zoe","Omar","Grace","Mateo","Isla","Kenji","Nadia","Owen","Leila","Jonas","Ruth","Andre","Mei","Colin","Sana","Felix","Ingrid","Hugo"]
LAST=["Patel","Nguyen","Murphy","Singh","Tremblay","Okoye","Larsen","Haddad","Ivanov","Campbell","Dubois","Khan","Ross","Moreau","Silva","Fischer","Yamada","Boyd","Castillo","Walsh"]
STREETS=["Pine Street","Elm Road","Lakeshore Blvd","King Street","Queen Avenue","Hillcrest Drive","River Road","Sunset Court"]
CARS=["2020 Honda CR-V","2018 Ford Escape","2022 Hyundai Tucson","2019 Toyota Corolla","2021 Nissan Rogue","2017 Volkswagen Golf","2023 Kia Forte"]

def build(seed=2026):
    rnd=random.Random(seed); recs=[]
    for n,h,v,ded,st in AUTO_NAMED:
        r={"policy_number":n,"product":"AUTO","holder_name":h,"status":st,"effective_date":"2026-01-01","expiry_date":"2026-12-31",
           "vehicle":v,"collision_deductible":ded,"comprehensive_deductible":ded,"liability_limit":1000000,
           "rental_reimbursement":"$50/day, 30 days","endorsements":[],"listed_drivers":[h]}
        if st=="lapsed": r["lapse_date"]="2026-02-01"; r["lapse_reason"]="non-payment of premium"
        recs.append(r)
    for n,h,addr,dw,ded,extra in HOME_NAMED:
        r={"policy_number":n,"product":"HOME","holder_name":h,"status":"active","effective_date":"2026-01-01","expiry_date":"2026-12-31",
           "address":addr,"dwelling_limit":dw,"other_structures_limit":dw//10,"personal_property_limit":dw//2,
           "additional_living_expenses_limit":dw//5,"liability_limit":1000000,"deductible":ded,"endorsements":[]}
        r.update(extra); recs.append(r)
    used={r["holder_name"] for r in recs}; ai=109; hi=209
    while len(recs)<40:
        name=f"{rnd.choice(FIRST)} {rnd.choice(LAST)}"
        if name in used: continue
        used.add(name)
        if len([r for r in recs if r["product"]=="AUTO"])<20:
            ded=rnd.choice([500,1000]);
            recs.append({"policy_number":f"LM-AUTO-{ai:06d}","product":"AUTO","holder_name":name,"status":"active","effective_date":"2026-01-01","expiry_date":"2026-12-31",
              "vehicle":rnd.choice(CARS),"collision_deductible":ded,"comprehensive_deductible":ded,"liability_limit":1000000,"rental_reimbursement":"$50/day, 30 days","endorsements":[],"listed_drivers":[name]}); ai+=1
        else:
            dw=rnd.choice([280000,350000,420000,550000,700000])
            recs.append({"policy_number":f"LM-HOME-{hi:06d}","product":"HOME","holder_name":name,"status":"active","effective_date":"2026-01-01","expiry_date":"2026-12-31",
              "address":f"{rnd.randint(2,300)} {rnd.choice(STREETS)}","dwelling_limit":dw,"other_structures_limit":dw//10,"personal_property_limit":dw//2,
              "additional_living_expenses_limit":dw//5,"liability_limit":1000000,"deductible":rnd.choice([1000,2500]),"endorsements":[]}); hi+=1
    return recs

def flood_update(recs):
    """Capstone: Lakeshore adds the flood endorsement to two named home policies (effective 2026-11-01)."""
    out=[]
    for r in recs:
        if r["policy_number"] in ("LM-HOME-000204","LM-HOME-000208"):
            r=dict(r); r["endorsements"]=[{"code":"HOME-FL-2026","effective_date":"2026-11-01"}]
        out.append(r)
    return out
