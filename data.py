"""Original synthetic product inventory and human-authored grading rules."""
# Each row: family, alias, relevant accessory, feature A and its synonyms,
# feature B and its synonyms. Families never cross a split.
ROWS = [
("headphones","headset","carry case","wireless cordless bluetooth","studio monitoring wired"),
("backpack","rucksack","rain cover","laptop notebook computer","hiking trail outdoor"),
("lamp","light","replacement bulb","dimmable adjustable variable","portable cordless battery"),
("bottle","flask","cleaning brush","insulated thermal hot","collapsible foldable compact"),
("keyboard","keypad","wrist rest","mechanical switches tactile","wireless cordless bluetooth"),
("shoes","sneakers","replacement laces","running jogging marathon","waterproof rain wet"),
("chair","seat","floor mat","ergonomic lumbar posture","folding collapsible portable"),
("camera","cam","lens cover","waterproof underwater aquatic","instant print polaroid"),
("monitor","display","wall bracket","gaming high-refresh esports","portable travel compact"),
("speaker","boombox","charging cable","waterproof splash outdoor","wireless bluetooth cordless"),
("jacket","coat","repair patch","rain waterproof wet","insulated thermal winter"),
("gloves","mitts","storage pouch","touchscreen phone capacitive","cycling bike riding"),
("suitcase","luggage","luggage tag","carry-on cabin overhead","expandable extension extra-room"),
("tent","shelter","replacement stakes","backpacking lightweight ultralight","family multi-person large"),
("pan","skillet","silicone handle","induction magnetic cooktop","nonstick easy-release coated"),
("watch","timepiece","replacement strap","running jogging fitness","diving underwater waterproof"),
("microphone","mic","desk mount","podcast voice recording","wireless bluetooth cordless"),
("mouse","pointer","mouse pad","gaming esports high-dpi","silent quiet noiseless"),
("helmet","headgear","visor replacement","cycling bike road","skateboarding skate park"),
("printer","print machine","ink refill","laser toner office","photo picture glossy"),
("umbrella","parasol","travel sleeve","windproof storm gust","compact folding portable"),
("cooler","icebox","ice pack","electric powered plug-in","portable travel compact"),
("blender","mixer","blade replacement","portable cordless battery","high-power heavy-duty crushing"),
("tripod","camera stand","mount adapter","travel portable lightweight","desktop tabletop mini"),
("shaver","razor","replacement blade","waterproof wet shower","travel portable compact"),
("pillow","cushion","pillowcase","neck cervical support","cooling breathable cool"),
("grill","barbecue","cleaning scraper","portable travel folding","electric powered plug-in"),
("projector","beamer","mount bracket","portable travel compact","short-throw close-range near-wall"),
("kettle","boiler","filter replacement","temperature-control adjustable variable","travel portable compact"),
("drill","driver","replacement bit","cordless battery wireless","hammer impact masonry"),
("wallet","cardholder","wallet chain"," RFID blocking shielded","slim compact minimalist"),
("desk","workstation","cable tray","standing sit-stand adjustable","folding collapsible portable"),
]
SPLIT = {
    "train": tuple(range(0,20)),
    "validation": tuple(range(20,25)),
    "test": tuple(range(25,32)),
}
def create():
    docs, queries = [], []
    for i,(family,alias,accessory,fa,fb) in enumerate(ROWS):
        a,b=fa.lower().split(),fb.lower().split()
        def product(slug,title,body,kind,features=(),price=80):
            docs.append({"id":f"{family}:{slug}","family":family,"title":title,"body":body,
                         "kind":kind,"features":list(features),"price":price})
        product("a",f"{a[0].title()} {family.title()}",f"{alias} with {a[1]} and {a[2]} support.","Product",a,89)
        product("b",f"{b[0].title()} {family.title()}",f"{alias} with {b[1]} and {b[2]} support.","Product",b,119)
        product("pro",f"Pro {family.title()}",f"Premium {alias}: {a[0]}, {b[0]} and extended warranty.","Product",a+b,229)
        product("basic",f"Classic {family.title()}",f"Basic {alias} for everyday use.","Product",(),49)
        product("acc",f"{family.title()} {accessory.title()}",f"{accessory} fits the {a[0]} {family} and {b[0]} {family}.","Accessory",(),24)
        product("guide",f"Best {a[0]} {family}: buying guide",f"Compare {a[0]}, {a[1]}, {a[2]} {family} and {b[0]} {family}.","Guide",(),0)
        product("stock",f"{family.title()} sale | {family.title()} offers",f"Compare prices for {alias}; includes {a[0]} and {b[0]} keywords.","Guide",(),0)
        split=next(k for k,ids in SPLIT.items() if i in ids)
        cases=[
           (f"{b[0]} {family}", {"b":3,"pro":2,"basic":1,"guide":0}),
           (f"{a[1]} {alias}", {"a":3,"pro":2,"basic":1,"guide":0}),
           (f"{family} {accessory}", {"acc":3}),
           (f"{family} buying guide", {"guide":3,"stock":1}),
           (f"budget {family}", {"basic":3,"a":2,"b":1}),
        ]
        # Hand-written challenge queries for test families only: unlike the
        # controlled templates above, these include paraphrases and typos.
        holdout = {
            "pillow": [
                ("something cool to sleep on", {"b":3,"pro":2}),
                ("pillow for stiff neck not too pricey", {"a":3,"pro":1}),
            ],
            "grill": [
                ("gril for a camping trip", {"a":3,"pro":2}),
                ("barbecue with no charcoal for my balcony", {"b":3,"pro":2}),
            ],
            "projector": [
                ("beamer for a tiny room", {"b":3,"pro":2}),
                ("portable projector mount", {"acc":3}),
            ],
            "kettle": [
                ("boiler that does not have to reach boiling", {"a":3,"pro":2}),
                ("cheap travel kettle", {"b":3,"basic":1,"pro":1}),
            ],
            "drill": [
                ("driver for drilling into brick", {"b":3,"pro":2}),
                ("drill bit to replace the one I lost", {"acc":3}),
            ],
            "wallet": [
                ("cardholder for contactless card protection", {"a":3,"pro":2}),
                ("thin wallet for a small pocket", {"b":3,"pro":2}),
            ],
            "desk": [
                ("workstation that raises up", {"a":3,"pro":2}),
                ("compcat collapsible desk and cable tray", {"b":3,"acc":2,"pro":1}),
            ],
        }
        cases.extend(holdout.get(family, []))
        for j,(q,relevant) in enumerate(cases):
            queries.append({"id":f"{family}-{j}","family":family,"q":q,"split":split,
                            "rel":{f"{family}:{k}":v for k,v in relevant.items()}})
    return docs, queries
