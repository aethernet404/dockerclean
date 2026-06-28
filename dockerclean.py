#!/usr/bin/env python3
"""DockerClean — Docker disk space recovery. One command to clean up everything."""
import argparse, json, subprocess, time
from datetime import datetime
from pathlib import Path

VERSION = "1.0.0"
CFG = Path.home() / ".config" / "dockerclean" / "config.json"

def run(cmd, timeout=60):
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    return r.stdout.strip(), r.stderr.strip(), r.returncode

def get_size():
    o,_,_ = run(["docker","system","df","--format","{{.Type}}|{{.TotalCount}}|{{.Size}}|{{.Reclaimable}}"])
    items = [l.split("|") for l in o.split("\n") if l.strip()]
    return items

def clean_images():
    print("  Cleaning unused images...")
    o,_,_ = run(["docker","image","prune","-af","--filter","until=24h"])
    lines = [l for l in o.split("\n") if l.strip()]
    return lines

def clean_containers():
    print("  Cleaning stopped containers...")
    o,_,_ = run(["docker","container","prune","-f"])
    return [l for l in o.split("\n") if l.strip()]

def clean_volumes():
    print("  Cleaning unused volumes...")
    o,_,_ = run(["docker","volume","prune","-f"])
    return [l for l in o.split("\n") if l.strip()]

def clean_build():
    print("  Cleaning build cache...")
    o,_,_ = run(["docker","builder","prune","-af"])
    return [l for l in o.split("\n") if l.strip()]

def clean_networks():
    print("  Cleaning unused networks...")
    o,_,_ = run(["docker","network","prune","-f"])
    return [l for l in o.split("\n") if l.strip()]

def html(before, after, results):
    rows = ""
    for b, a in zip(before, after):
        bsize = b[2] if len(b) > 2 else "?"
        asize = a[2] if len(a) > 2 else "?"
        btype = b[0]
        rows += f"<tr><td>{btype}</td><td>{bsize}</td><td>{asize}</td><td style='color:#3fb950;'>-</td></tr>"
    return f"""<!DOCTYPE html><html><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1.0"><title>DockerClean</title><style>
    body {{ font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif; background:#0d1117; color:#c9d1d9; padding:20px; }}
    h1 {{ color:#58a6ff; }}
    table {{ width:100%; border-collapse:collapse; margin-top:20px; }}
    th {{ text-align:left; padding:8px; border-bottom:2px solid #30363d; color:#8b949e; text-transform:uppercase; font-size:0.75rem; }}
    td {{ padding:8px; border-bottom:1px solid #21262d; }}
    pre {{ background:#161b22; padding:12px; border-radius:8px; margin-top:12px; font-size:0.8rem; overflow-x:auto; }}
    .footer {{ margin-top:20px; color:#484f58; font-size:0.75rem; text-align:center; }}
  </style></head><body><h1>🧹 DockerClean</h1>
  <table><tr><th>Type</th><th>Before</th><th>After</th><th>Recovered</th></tr>{rows}</table>
  <pre>{"\\n".join(results[:30])}</pre>
  <div class="footer">DockerClean v{VERSION} · {datetime.now().isoformat()[:19]}</div></body></html>"""

def main():
    p = argparse.ArgumentParser(description="DockerClean — Docker disk space recovery")
    p.add_argument("--all", action="store_true", help="Clean everything")
    p.add_argument("--images", action="store_true"); p.add_argument("--containers", action="store_true")
    p.add_argument("--volumes", action="store_true"); p.add_argument("--cache", action="store_true")
    p.add_argument("--auto", action="store_true", help="Run on schedule (add to crontab)")
    p.add_argument("--version", action="store_true")
    a = p.parse_args()
    if a.version: print(f"DockerClean v{VERSION}"); return

    print(f"\n  🧹 DockerClean — {'Full Cleanup' if a.all or not any([a.images,a.containers,a.volumes,a.cache]) else 'Partial Cleanup'}")
    print(f"  {'='*40}")

    before = get_size()
    results = []

    if a.all or a.images or not any([a.containers,a.volumes,a.cache]): results += clean_images()
    if a.all or a.containers: results += clean_containers()
    if a.all or a.volumes: results += clean_volumes()
    if a.all or a.cache: results += clean_build()
    results += clean_networks()

    after = get_size()

    print(f"\n  {'-'*40}")
    for b, a_ in zip(before, after):
        bsize = b[2] if len(b) > 2 else "?"
        asize = a_[2] if len(a_) > 2 else "?"
        print(f"  {b[0]:15} {bsize:>10} → {asize:<10}")

    p = Path.home() / ".config" / "dockerclean" / "report.html"
    p.parent.mkdir(parents=True,exist_ok=True); p.write_text(html(before, after, results))
    print(f"\n  → Report: {p}")

if __name__ == "__main__": main()
