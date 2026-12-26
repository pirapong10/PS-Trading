import importlib, os

class MT5Adapter:
    """Read-only adapter. Does not fabricate data and exposes no order-send method."""
    def __init__(self,enabled=False,require_demo=True,path=None,login=None,password=None,server=None):
        self.enabled,self.require_demo=enabled,require_demo
        self.path,self.login,self.password,self.server=path,login,password,server
        self.mt5=None; self.state="disabled" if not enabled else "disconnected"; self.detail=None; self.account_mode=None
    def status(self):
        return {"enabled":self.enabled,"connected":self.state=="connected","status":self.state,"detail":self.detail,"account_mode":self.account_mode,"read_only":True}
    def connect(self):
        if not self.enabled: return self.status()
        if os.name!="nt": self.state="unsupported_platform"; self.detail="MT5 Python integration requires Windows"; return self.status()
        try: mt5=importlib.import_module("MetaTrader5")
        except ImportError: self.state="dependency_missing"; self.detail="MetaTrader5 package missing"; return self.status()
        kwargs={}
        if self.path: kwargs["path"]=self.path
        if self.login is not None:
            if not self.password or not self.server: self.state="configuration_error"; self.detail="MT5 credentials incomplete"; return self.status()
            kwargs.update(login=self.login,password=self.password,server=self.server)
        if not mt5.initialize(**kwargs): self.state="connection_failed"; self.detail=str(mt5.last_error()); return self.status()
        account=mt5.account_info()
        if account is None: mt5.shutdown(); self.state="account_unavailable"; return self.status()
        demo=getattr(mt5,"ACCOUNT_TRADE_MODE_DEMO",0)
        if self.require_demo and account.trade_mode!=demo:
            mt5.shutdown(); self.state="blocked_non_demo_account"; self.detail="Demo account required"; return self.status()
        self.mt5=mt5; self.state="connected"; self.account_mode="demo" if account.trade_mode==demo else "non_demo"
        return self.status()
    def symbols(self):
        if self.state!="connected" or self.mt5 is None: raise RuntimeError("MT5_NOT_CONNECTED")
        rows=self.mt5.symbols_get()
        if rows is None: raise RuntimeError("MT5_SYMBOL_DISCOVERY_FAILED: "+str(self.mt5.last_error()))
        return [{"name":s.name,"visible":bool(s.visible),"trade_mode":int(s.trade_mode),"digits":int(s.digits),"point":float(s.point)} for s in rows]
    def disconnect(self):
        if self.mt5 is not None: self.mt5.shutdown()
        self.mt5=None; self.account_mode=None; self.state="disabled" if not self.enabled else "disconnected"
