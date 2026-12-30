"""Per-account shop selections, catalogues and acknowledged daily transactions."""
import json
import time
from datetime import timedelta
from pathlib import Path
from contextlib import closing
from threading import RLock
from engine import PendingTask, NeedUser, save_json
from market_potions import now_beijing

LABELS = {1:"月印商店", 0:"日印商店", 3:"签到商店", 2:"神秘商店", 4:"获取积分", 5:"兑换物品", 6:"黑市商人", 7:"行脚商人"}
CURRENCY = ("日之印","月之印","奇怪的石头","签到令","押注积分","押注积分")
LOCK = RLock()

def path(profile, name):
    return Path(profile)/"automation"/(name+".json")

def read(file):
    try:
        return json.loads(file.read_text("utf-8-sig"))
    except FileNotFoundError:
        return {}

def game_day():
    return (now_beijing()-timedelta(hours=5)).date().isoformat()

def put(profile, name, key, value):
    with LOCK:
        file=path(profile,name)
        data=read(file)
        data[str(key)]=value
        save_json(file,data)

def rules(profile,k):
    return read(path(profile,"shop-orders")).get(str(k),{})

def catalog(profile,k):
    return read(path(profile,"shop-catalog")).get(str(k),{})

def remember(profile,k,rows):
    with LOCK:
        old=catalog(profile,k) if k>=6 else {}
        old.update({str(row["id"]):row for row in rows})
        put(profile,"shop-catalog",k,old)

def send(bridge,check,*args):
    return bridge.request("daily_shop",check,payload=":".join(map(str,args)))

def pages(bridge,check,wait,k):
    deadline=time.monotonic()+12
    rows=[]
    while True:
        reply=send(bridge,check,1,k,len(rows))
        if reply.get("code")=="ok":
            chunk=reply["rows"]
            rows.extend(chunk)
            if len(rows)==reply["total"]:
                return rows
            if not chunk or len(rows)>reply["total"]:
                raise ValueError("读取时货架发生变化")
        elif reply.get("code")!="waiting":
            raise ValueError(str(reply.get("message") or reply.get("code")))
        if time.monotonic()>=deadline:
            raise ValueError("商店货架未就绪")
        wait(.25)

def open_shop(bridge,check,k):
    reply=send(bridge,check,0,k)
    if reply.get("code")!="ok":
        raise ValueError("打开"+LABELS[k]+"失败："+str(reply.get("message") or reply.get("code")))

def merchant_rules(bridge,r,k,profile):
    settings=rules(profile,k)
    actions=[(4,k,int(k==6 and settings.get("copper",True)))]
    actions.extend((5,k,int(item),int(rule["enabled"])) for item,rule in settings.get("items",{}).items())
    for args in actions:
        reply=send(bridge,r.check,*args)
        if reply.get("code")!="ok":
            raise NeedUser("商人购买规则未生效","shop_config",reply)

def selected(k,row,settings):
    key=str(row["id"])
    entry=settings.get("items",{}).get(key,{})
    default=k==6 and settings.get("copper",True) and row.get("copper",False)
    if "item" in entry and entry["item"]!=row["item"]:
        return bool(row.get("locked"))
    return row.get("locked",False) or entry.get("enabled",default)

def process_shop(r,bridge,k,profile,journal,persist):
    settings=rules(profile,k)
    if k!=5 and not any(x.get("enabled") for x in settings.get("items",{}).values()):
        return
    open_shop(bridge,r.check,k)
    try:
        rows=pages(bridge,r.check,r.wait,k)
        remember(profile,k,rows)
        if k==5 and not any(row.get("locked") for row in rows):
            raise ValueError("货架未确认体力药水（小）")
        missing=[key for key,entry in journal.items() if key.startswith(str(k)+"/") and entry.get("pending") and key.split("/")[1] not in {str(row["id"]) for row in rows}]
        if missing:
            raise ValueError("上次提交的货位已变化，交易仍待确认")
        if k==5:
            rows.sort(key=lambda row:not row.get("locked",False))
        for row in rows:
            item=str(row["id"])
            if not selected(k,row,settings):
                continue
            key=f"{k}/{item}"
            old=journal.get(key)
            if old and old.get("pending"):
                if old["item"]!=row["item"] or old["left"]-row["left"]!=old["quantity"]:
                    raise ValueError(row["name"]+"上次交易结果未确认")
                journal[key]={"done":True}
                persist()
            if key in journal or row["left"]<=0:
                continue
            if k==5 and row.get("locked") and row["price"]!=5000:
                raise ValueError("体力药水价格已变化，待核对")
            requested=settings.get("items",{}).get(item,{}).get("quantity",0)
            qty=min(requested or row["left"],row["left"])
            r.report_step(LABELS[k]+" · "+row["name"])
            # Persist before dispatch so interruption cannot duplicate a transaction.
            journal[key]={"pending":True,"item":row["item"],"left":row["left"],"quantity":qty}
            persist()
            deadline=time.monotonic()+8
            while True:
                reply=send(bridge,r.check,2,k,row["id"],qty,row["item"],row["price"],row["left"])
                code=reply.get("code")
                if code!="waiting" or time.monotonic()>=deadline:
                    break
                r.wait(.25)
            if code=="insufficient":
                del journal[key]
                persist()
                r.log(LABELS[k]+" · "+row["name"]+"余额不足，跳过")
                continue
            if code!="submitted":
                if code in ("waiting","changed","quantity_changed","password_required","ambiguous_item","already_running"):
                    del journal[key]
                    persist()
                raise ValueError(row["name"]+" · "+str(code))
            qty=int(reply["quantity"])
            journal[key]["quantity"]=qty
            persist()
            for attempt in range(20):
                r.wait(.35)
                latest=pages(bridge,r.check,r.wait,k)
                updated=next((v for v in latest if v["id"]==row["id"]),None)
                if updated and row["left"]-updated["left"]==qty:
                    remember(profile,k,latest)
                    journal[key]={"done":True}
                    persist()
                    r.log(f"{LABELS[k]} · {row['name']} ×{qty}，已确认剩余 {updated['left']}")
                    break
            else:
                raise ValueError(row["name"]+"交易已提交，库存变动未确认")
    finally:
        send(bridge,r.check,3,k)

def daily_shops(r):
    from native_bridge import NativeBridge
    profile=r.backend.shared.read().path
    file=path(profile,"daily-shop-receipts")
    today=game_day()
    state=read(file)
    if state.get("day")!=today:
        state={"day":today,"shops":{},"items":{}}
    if state.get("done"):
        return "今日商店已处理"
    factory=getattr(r.backend,"bridge_factory",NativeBridge)
    errors=[]
    with closing(factory(r.backend)) as bridge:
        for k in (1,0,3,2,4,5):
            if state["shops"].get(str(k)):
                continue
            try:
                process_shop(r,bridge,k,profile,state["items"],lambda:save_json(file,state))
            except ValueError as error:
                errors.append(LABELS[k]+" · "+str(error))
                continue
            state["shops"][str(k)]=True
            save_json(file,state)
    if errors:
        return PendingTask("商店待确认："+"；".join(errors))
    state["done"]=True
    save_json(file,state)
    return "今日商店已处理"

