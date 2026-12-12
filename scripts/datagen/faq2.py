from .auto_ext2 import G
AUTO_FAQ2=[
 ("What is the difference between collision and comprehensive?","Collision is damage from hitting something or rolling over (AUTO-2.1). Comprehensive is everything else that is not excluded, such as theft, fire, hail, vandalism, falling objects, flood and animals (AUTO-2.2). Each has its own deductible."),
 ("Do I have to use a repair shop you recommend?","No. You may choose any shop (AUTO-5.4). Shops in our network give a repair guarantee (AUTO-5.16)."),
 ("Can I get a rental while my car is being repaired?","Yes, up to $50 a day for 30 days after a covered loss (AUTO-2.4). Rental is not paid for repairs that are not covered."),
 ("What if the other driver does not have insurance?","If the other driver cannot be identified or has no insurance, we pay under AUTO-3.2 less the collision deductible."),
 ("What happens to my deductible if the other driver is at fault?","We try to recover it from the other driver's insurer (AUTO-5.9, AUTO-9.4). If we recover in full, you get it back."),
 ("Does the policy cover damage from a car wash?","Possibly. The business may be responsible (AUTO-4.16). Collision cover applies if you want us to pay first, and we may recover from the business."),
 ("Does my policy cover a trailer?","For liability, yes while attached. For damage to the trailer, only if listed, except small utility trailers (AUTO-1.4)."),
 ("What if I move to another province?","Tell us before you move. Your policy is governed by the law of the province where it was issued (AUTO-6.8), and we may need to change it."),
 ("Is there any cover for a vehicle I drive for work?","Only with a business use endorsement, and not for rideshare or delivery (AUTO-4.2, AUTO-7.1)."),
 ("Can I cancel my policy at any time?","Yes (AUTO-6.2, AUTO-13.9). We refund the unearned premium, less a short-rate charge."),
 ("What if I am a new driver?","Tell us. Listed drivers are covered. An unlisted regular driver is not (AUTO-4.3)."),
 ("What does 'ACV' mean?","Actual cash value: the cost to replace the vehicle with one of like kind, age and condition just before the loss (AUTO-0.1)."),
 ("Will you pay for diminished value?","No (AUTO-4.13)."),
 ("Can someone else make a claim for me?","Yes, with your written consent (AUTO-10.3), but we will need to speak with you for some information."),
 ("What do I do if I get a lawyer's letter?","Send it to us at once and do not respond (AUTO-16.11, AUTO-2.6)."),
]
HOME_FAQ2=[
 ("How much personal property cover do I have?","50% of the dwelling limit, subject to sub-limits (HOME-1.3, HOME-2.1)."),
 ("Are my belongings covered when I travel?","Yes, anywhere in the world, under Coverage C (HOME-1.15), subject to sub-limits."),
 ("Does the policy cover a swimming pool or hot tub?","Pools and hot tubs are other structures if they are fixed to the property (HOME-1.2). Water damage from a leak is subject to HOME-3.2."),
 ("What if a tree falls without hitting anything?","We pay up to $1,000 to remove it if it blocks a driveway or entrance (HOME-1.7)."),
 ("Is damage from a power outage covered?","Spoiled food is covered up to $1,000 if the outage lasts more than 24 hours (HOME-1.10). Other damage depends on the cause."),
 ("What does 'sudden and accidental' mean?","An event that begins and ends abruptly and was not expected (HOME-0.1)."),
 ("How long can I claim additional living expenses?","Up to 12 months and 20% of the dwelling limit (HOME-1.4)."),
 ("Is it OK to work from home?","Yes. Business property is covered up to $2,500 (HOME-2.3), and the home business endorsement can increase this (HOME-7.4)."),
 ("What if I have a loan on the house?","The mortgagee is named on your declarations page and is included in the payment for the dwelling (HOME-5.11)."),
 ("Do I need to tell you about renovations?","Yes, if they cost more than $25,000 (HOME-6.2, HOME-4.13)."),
 ("Is my home covered when I rent it for a weekend?","Short-term rentals are not covered unless the declarations page says so (HOME-4.14)."),
 ("What if my claim is denied?","Ask your adjuster to explain the decision in writing. You may ask for an appraisal of the amount (HOME-5.10) or make a complaint (HOME-10.2)."),
 ("What does a deductible do?","It is subtracted from every covered loss, once per event (HOME-5.3)."),
 ("Are my neighbour's belongings covered if they are at my house?","Guests' belongings are covered up to $5,000 (HOME-1.14)."),
 ("Is the insurance valid if I am away for the winter?","Yes, if the home is furnished and heated, or the water is shut off and drained. Vacancy rules apply after 60 days (HOME-3.6, HOME-6.10)."),
]
def sections(): 
    return [("19","More frequently asked questions",G([x for x in AUTO_FAQ2],"AUTO","19")),]
def home_sections():
    return [("19","More frequently asked questions",G([x for x in HOME_FAQ2],"HOME","19"))]
