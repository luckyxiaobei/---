# -*- coding: utf-8 -*-
# Tencent stock quote API polling + A/C/D/E detection
from __future__ import annotations
from typing import List, Dict, Optional, Any, Callable
from datetime import datetime, date, timedelta
from dataclasses import dataclass, field
from collections import defaultdict
import asyncio, logging, re
from app.services.buy_signal import BuySignalEngine, BuySignalResult, TickSnapshot, BuySignalLevel
from app.database import SessionLocal
from app.models.concept import LimitUpPool
from app.models.stock import StockBasic

logger = logging.getLogger(__name__)
TENCENT_API = "https://qt.gtimg.cn/q="
MAX_WATCH = 15
POLL_SECS = 1.2


def to_tencent(c):
    return ("sz" if c[:1] in "03" else "sh") + c[:6]


def from_tencent(c):
    return c[2:8] + (".SZ" if c[:2]=="sz" else ".SH")


def parse_tencent(text):
    result = {}
    for m in re.finditer(r'v_([a-z]{2}\d{6})="([^"]+)"', text):
        code = m.group(1)
        fields = m.group(2).split("~")
        if len(fields) < 40: continue
        result[code] = {
            "code":code,"name":fields[1],
            "price":sf(fields,3),"pre_close":sf(fields,4),"open":sf(fields,5),
            "high":sf(fields,33),"low":sf(fields,34),
            "volume":si(fields,6),"amount":sf(fields,37),
            "bid1":sf(fields,9),"bid1_vol":si(fields,10),
            "ask1":sf(fields,11),"ask1_vol":si(fields,12),
            "buy_vol":si(fields,7),"sell_vol":si(fields,8),
            "change_pct":sf(fields,32),
        }
    return result


def sf(arr,i,d=0.0):
    try: return float(arr[i]) if i<len(arr) and arr[i] else d
    except: return d


def si(arr,i,d=0):
    try: return int(float(arr[i])) if i<len(arr) and arr[i] else d
    except: return d


class StockState:
    __slots__ = ("code","name","board","concept","tags","price","pc",
                 "vol","amt","high","low","bid1","bid1v","ask1","ask1v",
                 "bv","sv","p_price","p_vol","rapid","tier","net_big",
                 "open","_pbv","_psv","_sig")
    def __init__(self,code="",name="",board=1,concept="",tags=None):
        for k in self.__slots__:
            val = 0 if k in ("price","pc","vol","amt","high","low",
                "bid1","bid1v","ask1","ask1v","bv","sv","p_price",
                "p_vol","net_big","open","_pbv","_psv") else (
                False if k in ("rapid",) else
                None if k in ("_sig",) else
                [] if k in ("tags",) else
                "waiting" if k=="tier" else
                k if k in ("code","name","concept") else 0)
            setattr(self, k, val)
        if code: self.code=code
        if name: self.name=name
        self.board=board
        if concept: self.concept=concept
        if tags: self.tags=tags

    def snap(self):
        lu = round(self.pc*1.1,2) if self.pc>0 else 0
        return TickSnapshot(code=self.code,name=self.name,price=self.price,
            pre_close=self.pc,high=self.high,low=self.low,
            open=self.open or self.price,
            volume=self.vol,amount=self.amt,
            bid1=self.bid1,bid1_vol=self.bid1v,
            ask1=self.ask1,ask1_vol=self.ask1v,
            timestamp=datetime.now(),limit_up_price=lu,
            board_count=self.board,concept=self.concept)


class IntradayMonitor:
    def __init__(self):
        self.engine=BuySignalEngine()
        self._s:Dict[str,StockState]={}
        self._cmap:Dict[str,list]=defaultdict(list)
        self._cbs:list=[]
        self._alerts:list=[]
        self._maxalerts=100
        self._polling=False
        self._task=None
        self._session=None
        self.stats={"polls":0,"detections":0,"alerts":0}

    def register_callback(self,cb):
        self._cbs.append(cb)

    def _emit(self,e,d):
        for cb in self._cbs:
            try: cb(e,d)
            except Exception as ex: logger.error(str(ex))

    def load_yesterday_limit_up_pool(self,td=None):
        if td is None: td=date.today()
        yd=td-timedelta(days=1)
        while yd.weekday()>=5: yd-=timedelta(days=1)
        db=SessionLocal()
        try:
            rs=db.query(LimitUpPool).filter(
                LimitUpPool.date==yd, LimitUpPool.is_limit_up==1,
            ).order_by(LimitUpPool.board_count.desc(),LimitUpPool.seal_amount.desc()).all()
            self._s.clear(); self._cmap.clear()
            codes=[r.code for r in rs]
            sm={}
            if codes:
                stks=db.query(StockBasic).filter(StockBasic.code.in_(codes)).all()
                sm={s.code:s for s in stks}
            for r in rs[:MAX_WATCH]:
                s=sm.get(r.code)
                c=(s.concept or "") if s else ""
                tags=[t.strip() for t in c.split(",") if t.strip()] if c else []
                ss=StockState(code=r.code,
                    name=r.name or (s.name if s else ""),
                    board=r.board_count or 1,concept=c,tags=tags)
                self._s[r.code]=ss
                for tag in tags: self._cmap[tag].append(r.code)
            logger.info("pool loaded: %d stocks" % len(self._s))
            return len(self._s)
        finally: db.close()

    async def start_polling(self):
        import aiohttp
        if self._polling: return
        self._polling=True
        self._session=aiohttp.ClientSession()
        logger.info("polling started")
        try:
            while self._polling:
                try:
                    await self._poll_once()
                    self.stats["polls"]+=1
                except Exception as e:
                    logger.error("poll error: %s" % e)
                await asyncio.sleep(POLL_SECS)
        finally:
            await self._session.close()
            self._session=None
            logger.info("polling stopped")

    async def stop_polling(self):
        self._polling=False
        if self._task: self._task.cancel(); self._task=None

    async def _poll_once(self):
        import aiohttp
        if not self._s: return
        codes=[to_tencent(c) for c in self._s.keys()]
        url=TENCENT_API+",".join(codes)
        async with self._session.get(url,timeout=aiohttp.ClientTimeout(total=3)) as resp:
            text=await resp.text()
        data=parse_tencent(text)
        now=datetime.now()
        for tc,fd in data.items():
            ts=from_tencent(tc)
            ms=self._s.get(ts)
            if not ms: continue
            pp=ms.price; pv=ms.vol
            ms.name=fd.get("name",ms.name)
            ms.price=fd.get("price",0); ms.pc=fd.get("pre_close",0)
            ms.high=fd.get("high",0); ms.low=fd.get("low",0)
            ms.vol=fd.get("volume",0); ms.amt=fd.get("amount",0)
            ms.bid1=fd.get("bid1",0); ms.bid1v=fd.get("bid1_vol",0)
            ms.ask1=fd.get("ask1",0); ms.ask1v=fd.get("ask1_vol",0)
            bv=fd.get("buy_vol",0); sv=fd.get("sell_vol",0)
            ms.p_price=pp; ms.p_vol=pv; ms.open=fd.get("open",0)
            chg=0
            if ms.pc>0: chg=(ms.price-ms.pc)/ms.pc*100
            vd=ms.vol-pv
            vr=1.0+(vd/max(pv,1))*200 if pv>0 else 1.0
            lu=round(ms.pc*1.1,2) if ms.pc>0 else 0
            is_limit=lu>0 and abs(ms.price-lu)<0.01
            rapid=False; big=0; det=[]

            # A: rapid rise detection
            if not ms.rapid and chg>=3.0 and vd>0 and vr>=2.0:
                ms.rapid=True; rapid=True; det.append("rapid_rise")
                self._add_alert("rapid_rise",ms.name,
                    "%s rapid rise %.1f%% vr %.1f" % (ms.name,chg,vr),"warning")

            # E: large order
            if vd>500 or (ms.amt-pp*pv*100)>1000000:
                bd=bv-sv
                pbd=getattr(ms,"_pbv",0)-getattr(ms,"_psv",0)
                if vd>0 and bd>pbd: big=int(vd*0.6)
                if big>500:
                    det.append("large_order")
                    self._add_alert("large_order",ms.name,
                        "%s big buy %d lots" % (ms.name,big),"info")
            ms._pbv=bv; ms._psv=sv

            # C: tier status
            ot=ms.tier
            if is_limit and ot!="sealed":
                ms.tier="sealed"; det.append("board_monitor")
                self._add_alert("tier_change",ms.name,
                    "%s sealed" % ms.name,"warning")
            elif ot=="sealed" and not is_limit and chg>=5.0:
                ms.tier="opened"; det.append("board_monitor")
                self._add_alert("tier_change",ms.name,
                    "%s opened" % ms.name,"danger")
            elif ot=="opened" and is_limit:
                ms.tier="re_sealed"; det.append("board_monitor")
                self._add_alert("tier_change",ms.name,
                    "%s re-sealed" % ms.name,"warning")

            # D: sector link
            if rapid and ms.tags:
                for tag in ms.tags:
                    same=self._cmap.get(tag,[])
                    ris=[self._s[c].name for c in same
                         if c!=ts and self._s[c].price>self._s[c].pc*1.03]
                    if len(ris)>=2:
                        det.append("sector_link")
                        msg="[%s] %s leads, %s follows" % (tag,ms.name,
                            ",".join(ris[:3]))
                        self._add_alert("sector_link",ms.name,msg,"info")

            # Buy signal
            if det:
                self.stats["detections"]+=1
                sig=self.engine.calculate(tick=ms.snap(),volume_ratio=vr,
                    large_buy_vol=big,large_sell_vol=0,total_buy_vol=vd,
                    intraday_shape="rapid_rise" if rapid else "normal",
                    detected_by=det)
                if sig:
                    if sig.is_strong_recommend:
                        self.stats["alerts"]+=1
                        self._add_alert("buy_signal",ms.name,
                            "buy signal: %s score %.0f" % (ms.name,
                            sig.total_score),"danger",sig.to_dict())
                    ms._sig=sig.to_dict()
                else: ms._sig=None
            d={"code":ts,"name":ms.name,"price":ms.price,
               "change_pct":round(chg,2),"board_count":ms.board,
               "tier_status":ms.tier,"rapid_rise_triggered":ms.rapid,
               "cumulative_big_net":ms.net_big,
               "distance_to_limit":round(lu-ms.price,2) if lu>0 else 999}
            if ms._sig: d["buy_signal"]=ms._sig
            self._emit("stock_update",d)

    def get_monitored_stocks(self):
        r={}
        for c,ms in self._s.items():
            lu=round(ms.pc*1.1,2) if ms.pc>0 else 0
            chg=round((ms.price-ms.pc)/ms.pc*100,2) if ms.pc>0 else 0
            d={"code":c,"name":ms.name,"board_count":ms.board,
               "tier_status":ms.tier,"rapid_rise_triggered":ms.rapid,
               "cumulative_big_net":ms.net_big,"price":ms.price,
               "change_pct":chg,
               "distance_to_limit":round(lu-ms.price,2) if lu>0 else 999}
            if ms._sig: d["buy_signal"]=ms._sig
            r[c]=d
        return r

    def get_strong_buy_signals(self):
        return [ms._sig for ms in self._s.values()
                if ms._sig and ms._sig.get("is_strong_recommend")]

    def get_recent_alerts(self,limit=50):
        return list(self._alerts[-limit:])

    def debug_report(self):
        return {"total_monitored":len(self._s),
                "detected_count":self.stats["detections"],
                "strong_buy_count":len(self.get_strong_buy_signals()),
                "alert_history_count":len(self._alerts),
                "stats":self.stats}

    def _add_alert(self,tp,name,msg,lvl="info",dtl=None):
        a={"code":name,"name":name,"alert_type":tp,"message":msg,
           "level":lvl,"timestamp":datetime.now().strftime("%H:%M:%S"),
           "detail":dtl or {}}
        self._alerts.append(a)
        if len(self._alerts)>self._maxalerts: self._alerts.pop(0)
        self._emit("alert",a)
from dataclasses import dataclass, field

@dataclass
class IntradayAlert:
    code:str=""; name:str=""; alert_type:str=""; message:str=""
    level:str="info"; timestamp:str=""
    detail:Dict[str,Any]=field(default_factory=dict)
    def to_dict(self):
        return {"code":self.code,"name":self.name,"alert_type":self.alert_type,
                "message":self.message,"level":self.level,"timestamp":self.timestamp}

@dataclass
class MonitoredStock:
    code:str=""; name:str=""; board_count:int=1; concept:str=""
    concept_tags:list=field(default_factory=list)
    current_tick:Optional[TickSnapshot]=None
    tick_history:list=field(default_factory=list)
    buy_signal:Optional[BuySignalResult]=None
