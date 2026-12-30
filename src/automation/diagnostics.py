"""Local native-state failure reports; no screenshots, OCR or network."""
from datetime import datetime
from html import escape
import json
from pathlib import Path
import re
import shutil
import uuid

ERROR_NAMES={"cancelled":"已停止","native_unavailable":"游戏接口尚未加载",
 "native_daily_error":"游戏接口返回异常","native_daily_stopped":"任务未完成",
 "native_timeout":"游戏接口超时（未重复操作）","battle_timeout":"战斗结算超时",
 "context_changed":"账号或页面变化","connection_lost":"与 FlashLite 连接中断"}

def error_label(code):
    return ERROR_NAMES.get(code,"运行中断："+str(code))

def latest_report(data):
    reports=sorted((Path(data)/"diagnostics").glob("failure-*/report.html"))
    return reports[-1] if reports else None

def write_report(data, details, frame=None, resources=None, include_images=False):
    root=(Path(data)/"diagnostics").resolve();root.mkdir(parents=True,exist_ok=True)
    folder=root/("failure-"+datetime.now().strftime("%Y%m%d-%H%M%S-%f")+"-"+uuid.uuid4().hex[:6]);folder.mkdir()
    report=dict(details,schema=2,mode="native",created_at=datetime.now().isoformat(timespec="seconds"))
    report["category"]=error_label(report["code"])
    (folder/"diagnostic.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")
    (folder/"report.html").write_text(render_report(report),encoding="utf8")
    bundles=sorted(p for p in root.iterdir() if re.fullmatch(r"failure-\d{8}-\d{6}-\d{6}-[0-9a-f]{6}",p.name) and p.is_dir() and not p.is_symlink() and (p/"diagnostic.json").is_file())
    for old in bundles[:-5]:
        if old.resolve().parent==root:
            try:shutil.rmtree(old)
            except OSError:pass
    return folder/"report.html"

def render_report(r):
    e=lambda v:escape(str(v))
    state=(r.get("observation") or {}).get("native") or r.get("error_details") or {}
    target=r.get("target") or {}
    rows=[("错误类型",r["category"]),("具体原因",r["reason"]),("任务",r.get("task") or "准备／只读状态"),
          ("步骤",r.get("step","准备")),("操作",target.get("operation","")),("时间",r["created_at"])]
    return '''<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<title>FlashLite · 游戏接口诊断</title><style>
body{max-width:1100px;margin:30px auto;padding:0 24px;background:#f4f6fa;color:#243247;font:15px/1.7 'Microsoft YaHei UI',sans-serif}
section{background:white;border:1px solid #dce3ef;border-radius:10px;padding:20px;margin:16px 0}
dl{display:grid;grid-template-columns:100px 1fr;gap:8px}dd{margin:0}pre{white-space:pre-wrap;overflow-wrap:anywhere}
</style><h1>日常助手 · 游戏接口诊断</h1><section><dl>'''+''.join(f'<dt>{e(k)}</dt><dd>{e(v)}</dd>' for k,v in rows)+'''</dl></section>
<section><h2>游戏返回状态</h2><p>phase 是当前阶段，blockedBy 是等待条件；仅收到完成状态才会进入下一任务。</p><pre>'''+e(json.dumps(state,ensure_ascii=False,indent=2))+'''</pre></section>
<section><h2>完整记录</h2><pre>'''+e(json.dumps(r,ensure_ascii=False,indent=2))+'''</pre></section><p>报告仅保存在本机，最多保留 5 份。</p></html>'''
