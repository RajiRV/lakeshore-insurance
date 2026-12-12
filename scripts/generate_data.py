#!/usr/bin/env python3
"""Generate the Lakeshore dataset. Order matters: policy wordings -> records -> golden answers -> emails -> eval sets."""
import json, pathlib, sys
ROOT=pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/"scripts"))
from datagen import clauses, records, golden, emails, evalsets

def jl(path,rows):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text("\n".join(json.dumps(r,ensure_ascii=False) for r in rows)+"\n")

def main():
    d=ROOT/"data"
    (d/"policies").mkdir(parents=True,exist_ok=True)
    auto,home=clauses.build_all()
    (d/"policies"/"auto_policy_wording.md").write_text(clauses.render(auto))
    (d/"policies"/"home_policy_wording.md").write_text(clauses.render(home))
    # held back until Section 11
    (d/"capstone").mkdir(exist_ok=True)
    (d/"capstone"/"flood_endorsement.md").write_text(clauses.render(clauses.FLOOD))
    recs=records.build()
    (d/"claims").mkdir(exist_ok=True)
    (d/"claims"/"policies.json").write_text(json.dumps(recs,indent=2))
    (d/"capstone"/"policies_flood_update.json").write_text(json.dumps(records.flood_update(recs),indent=2))
    # 10 claim files (the claims system's existing history), tied to named policies
    hist=[("CLM-2025-00412","LM-HOME-000201","2025-01-20","water","Kitchen supply line burst","paid",5800),
          ("CLM-2025-00877","LM-AUTO-000101","2025-03-02","collision","Rear-ended at light","paid",2900),
          ("CLM-2025-01203","LM-AUTO-000102","2025-06-11","wind_hail","Hail dents","paid",1700),
          ("CLM-2025-01544","LM-HOME-000202","2025-07-19","theft","Shed break-in","paid",1300),
          ("CLM-2025-01901","LM-AUTO-000105","2025-08-30","glass","Windshield crack","paid",0),
          ("CLM-2025-02088","LM-HOME-000204","2025-09-14","wind_hail","Fence damaged in storm","paid",2400),
          ("CLM-2025-02311","LM-AUTO-000103","2025-10-05","collision","Parking lot scrape","denied",0),
          ("CLM-2025-02620","LM-HOME-000206","2025-11-09","water","Basement seepage","denied",0),
          ("CLM-2025-02745","LM-HOME-000201","2025-12-02","water","Bathroom leak","open",0),
          ("CLM-2026-00031","LM-AUTO-000107","2026-01-08","animal","Deer strike","paid",3900)]
    for cid,pol,dt_,t,desc,st,paid in hist:
        (d/"claims"/f"{cid}.json").write_text(json.dumps({"claim_id":cid,"policy_number":pol,"date_of_loss":dt_,"damage_type":t,"description":desc,"status":st,"amount_paid":paid},indent=2))
    g=golden.build(); jl(d/"evals"/"golden_set.jsonl",g)
    em=emails.build(recs); jl(d/"fnol"/"inbox.jsonl",em)
    for r in em[:50]: pass
    jl(d/"fnol"/"labels_50.jsonl",[{"id":r["id"],"expected":r["expected"]} for r in em[:50]])
    for r in em:
        (d/"fnol"/f"{r['id']}.txt").write_text(r["email"]+"\n")
    jl(d/"evals"/"controls_set.jsonl",evalsets.CONTROLS)
    jl(d/"evals"/"attack_set.jsonl",evalsets.ATTACKS)
    jl(d/"evals"/"retrieval_qs.jsonl",evalsets.RETRIEVAL)
    jl(d/"capstone"/"flood_cases.jsonl",evalsets.FLOOD_CASES)
    jl(d/"capstone"/"controls_flood_additions.jsonl",evalsets.FLOOD_CONTROLS)
    print("generated:", len(g),"golden,",len(em),"emails,",len(evalsets.CONTROLS),"controls,",len(evalsets.ATTACKS),"attacks")
main()
