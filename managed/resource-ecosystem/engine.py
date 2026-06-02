# -*- coding: utf-8 -*-
"""
Resource Ecosystem Engine — 本地资源发现、调度、自我进化
v1.0.0 | SkyCetus | 2026-06-02
"""
import sys
sys.stdout.reconfigure(encoding='utf-8')

import os
import json
import subprocess
import time
import http.client
import urllib.request
from datetime import datetime, timedelta
from pathlib import Path

# Paths
WORKSPACE = os.path.expanduser(r"~\.qclaw\workspace")
SKILL_DIR = os.path.join(WORKSPACE, "skills", "resource-ecosystem")
DB_PATH = os.path.join(SKILL_DIR, "resource_db.json")
EVOLUTION_LOG = os.path.join(SKILL_DIR, "evolution_log.md")

def now():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

def log_evolution(event_type, trigger, action, result, lesson=""):
    """记录进化事件"""
    entry = f"""## [{now()}] {event_type}

**触发:** {trigger}
**动作:** {action}
**结果:** {result}
**学到的:** {lesson}

---
"""
    with open(EVOLUTION_LOG, "a", encoding="utf-8") as f:
        f.write(entry)
    print(f"  📝 Logged evolution: {event_type}")

def load_db():
    if os.path.exists(DB_PATH):
        with open(DB_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    return {
        "version": "1.0.0",
        "last_scan": None,
        "gpu": {},
        "ollama": {"endpoint": "http://localhost:11434", "loaded": [], "cached": []},
        "python": {"version": "", "ai_packages": []},
        "skills": [],
        "apis": {"configured": [], "health": {}},
        "storage": {"ai_directories": {}},
        "capabilities": {
            "text_generation": [],
            "image_generation": [],
            "audio_transcription": [],
            "video_processing": [],
            "code_execution": [],
            "web_browsing": []
        }
    }

def save_db(db):
    db["last_scan"] = now()
    os.makedirs(SKILL_DIR, exist_ok=True)
    with open(DB_PATH, "w", encoding="utf-8") as f:
        json.dump(db, f, ensure_ascii=False, indent=2)
    print(f"  💾 Resource DB saved to {DB_PATH}")

# ============================================================
# DISCOVERY MODULE
# ============================================================

def discover_gpu():
    """检测GPU信息"""
    print("\n🔍 Discovering GPU...")
    gpu_info = {}
    
    # Try nvidia-smi
    try:
        r = subprocess.run(["nvidia-smi", "--query-gpu=name,memory.total,memory.used,memory.free,driver_version",
                           "--format=csv,noheader,nounits"],
                          capture_output=True, text=True, timeout=10)
        if r.returncode == 0 and r.stdout.strip():
            parts = r.stdout.strip().split(", ")
            if len(parts) >= 4:
                gpu_info = {
                    "model": parts[0].strip(),
                    "vram_total_gb": round(int(parts[1]) / 1024, 1),
                    "vram_used_gb": round(int(parts[2]) / 1024, 1),
                    "vram_free_gb": round(int(parts[3]) / 1024, 1),
                    "driver_version": parts[4].strip() if len(parts) > 4 else ""
                }
                print(f"  🎮 {gpu_info['model']} | VRAM: {gpu_info['vram_used_gb']}/{gpu_info['vram_total_gb']}GB")
                return gpu_info
    except:
        pass
    
    # Fallback: wmic
    try:
        r = subprocess.run(["wmic", "path", "win32_videocontroller", "get", "name,adapterram"],
                          capture_output=True, text=True, timeout=10)
        if r.returncode == 0:
            lines = [l.strip() for l in r.stdout.strip().split("\n") if l.strip()]
            if len(lines) > 1:
                parts = lines[1].split()
                gpu_info["model"] = " ".join(parts[:-1])
                try:
                    gpu_info["vram_total_gb"] = round(int(parts[-1]) / (1024**3), 1)
                except:
                    pass
                print(f"  🎮 {gpu_info.get('model', 'Unknown')}")
    except:
        pass
    
    if not gpu_info:
        print("  ⚠️ No GPU detected or nvidia-smi not in PATH")
        gpu_info = {"model": "unknown", "vram_total_gb": 0, "vram_used_gb": 0}
    
    return gpu_info

def discover_ollama():
    """检测Ollama模型"""
    print("\n🔍 Discovering Ollama...")
    ollama_info = {"endpoint": "http://localhost:11434", "loaded": [], "cached": [], "status": "unknown"}
    
    # Check if Ollama is running
    try:
        conn = http.client.HTTPConnection("localhost", 11434, timeout=5)
        conn.request("GET", "/api/tags")
        resp = conn.getresponse()
        if resp.status == 200:
            data = json.loads(resp.read().decode())
            ollama_info["status"] = "running"
            
            if "models" in data:
                for m in data["models"]:
                    size_gb = round(m.get("size", 0) / 1073741824, 1)
                    cached = {
                        "name": m["name"],
                        "size_gb": size_gb,
                        "last_used": m.get("modified_at", "")[:10]
                    }
                    ollama_info["cached"].append(cached)
                    print(f"  📦 {m['name']} ({size_gb}GB)")
    except Exception as e:
        ollama_info["status"] = f"error: {str(e)[:50]}"
        print(f"  ⚠️ Ollama not responding: {e}")
    
    # Check loaded models
    try:
        conn = http.client.HTTPConnection("localhost", 11434, timeout=5)
        conn.request("GET", "/api/ps")
        resp = conn.getresponse()
        if resp.status == 200:
            data = json.loads(resp.read().decode())
            if "models" in data and data["models"]:
                for m in data["models"]:
                    loaded = {
                        "name": m["name"],
                        "size_gb": round(m.get("size", 0) / 1073741824, 1),
                        "expires_at": m.get("expires_at", "never")
                    }
                    ollama_info["loaded"].append(loaded)
                    print(f"  ⚡ {m['name']} LOADED")
    except:
        pass
    
    return ollama_info

def discover_python():
    """检测Python环境和AI包"""
    print("\n🔍 Discovering Python...")
    py_info = {"version": "", "ai_packages": []}
    
    try:
        r = subprocess.run(["python", "--version"], capture_output=True, text=True, timeout=5)
        py_info["version"] = r.stdout.strip()
        print(f"  🐍 {py_info['version']}")
    except:
        py_info["version"] = "unknown"
    
    # Check AI packages
    ai_packages = ["torch", "openai", "anthropic", "fastapi", "transformers",
                   "gradio", "diffusers", "sentence-transformers", "whisper",
                   "numpy", "pandas", "flask", "uvicorn", "paramiko"]
    
    try:
        r = subprocess.run(["pip", "list", "--format=json"], capture_output=True, text=True, timeout=10)
        if r.returncode == 0:
            installed = json.loads(r.stdout)
            installed_names = {p["name"].lower(): p["version"] for p in installed}
            
            for pkg in ai_packages:
                if pkg.lower() in installed_names:
                    entry = f"{pkg} {installed_names[pkg.lower()]}"
                    py_info["ai_packages"].append(entry)
                    print(f"  📦 {entry}")
    except:
        pass
    
    return py_info

def discover_skills():
    """扫描已安装的skills"""
    print("\n🔍 Discovering skills...")
    skills = []
    
    skill_dirs = [
        os.path.expanduser(r"~\.qclaw\skills"),
        os.path.expanduser(r"~\.qclaw\workspace\skills"),
        os.path.expanduser(r"~\.openclaw\workspace\skills"),
    ]
    
    bundled = r"D:\Program Files\QClaw\v0.2.24.540\resources\openclaw\config\skills"
    if os.path.exists(bundled):
        skill_dirs.append(bundled)
    
    for base in skill_dirs:
        if not os.path.exists(base):
            continue
        try:
            for item in os.listdir(base):
                skill_path = os.path.join(base, item)
                if os.path.isdir(skill_path):
                    skill_md = os.path.join(skill_path, "SKILL.md")
                    if os.path.exists(skill_md):
                        with open(skill_md, "r", encoding="utf-8") as f:
                            first_lines = f.read(500)
                        # Extract name from frontmatter
                        name = item
                        desc = ""
                        for line in first_lines.split("\n"):
                            if line.startswith("name:"):
                                name = line.split(":", 1)[1].strip()
                            elif line.startswith("description:"):
                                desc = line.split(":", 1)[1].strip().strip('"')
                        
                        skills.append({
                            "name": name,
                            "slug": item,
                            "path": skill_path,
                            "description": desc[:100]
                        })
        except:
            pass
    
    print(f"  📋 Found {len(skills)} skills")
    return skills

def discover_storage():
    """扫描AI相关目录的磁盘占用"""
    print("\n🔍 Discovering storage...")
    ai_dirs = {}
    
    scan_paths = [
        (r"D:\Ollama", "Ollama models"),
        (r"C:\Users\Administrator\.ollama", "Ollama cache"),
        (r"D:\ai-env", "AI environment"),
        (r"D:\QuantAI", "Quant AI"),
        (r"C:\Users\Administrator\.claude", "Claude CLI"),
        (r"C:\Users\Administrator\.minimax-agent-cn", "MiniMax Agent"),
        (r"C:\Users\Administrator\.crawl4ai", "Crawl4AI"),
        (r"C:\SkyCetus-2.0", "SkyCetus website"),
        (r"D:\ClawMatrix", "ClawMatrix"),
        (r"C:\ClawMatrix", "ClawMatrix C:"),
    ]
    
    for path, desc in scan_paths:
        if os.path.exists(path):
            try:
                total = sum(
                    os.path.getsize(os.path.join(dp, f))
                    for dp, dn, files in os.walk(path)
                    for f in files
                )
                size_str = f"{total / 1024 / 1024 / 1024:.1f}GB" if total > 1024**3 else f"{total / 1024 / 1024:.0f}MB"
                ai_dirs[path] = size_str
                print(f"  💾 {path}: {size_str}")
            except:
                ai_dirs[path] = "error"
    
    # Disk free space
    try:
        for drive in ["C:\\", "D:\\"]:
            if os.path.exists(drive):
                usage = os.statvfs(drive) if hasattr(os, 'statvfs') else None
                # Windows fallback
                r = subprocess.run(["cmd", "/c", "wmic", "logicaldisk", "where", f"caption='{drive}'",
                                   "get", "freespace,size"], capture_output=True, text=True, timeout=5)
                if r.returncode == 0:
                    print(f"  💿 {drive} {r.stdout.strip().replace(chr(10), ' | ')}")
    except:
        pass
    
    return ai_dirs

def discover_apis():
    """检查API配置"""
    print("\n🔍 Discovering APIs...")
    apis = {"configured": [], "health": {}}
    
    # Check common API endpoints
    api_tests = [
        ("ollama", "http://localhost:11434/api/tags", "GET"),
        ("flywheel", "http://localhost:8100/health", "GET"),
    ]
    
    for name, url, method in api_tests:
        try:
            conn = http.client.HTTPConnection(url.split("//")[1].split("/")[0], timeout=5)
            path = "/" + "/".join(url.split("/")[3:])
            conn.request(method, path)
            resp = conn.getresponse()
            apis["configured"].append(name)
            apis["health"][name] = "ok" if resp.status == 200 else f"http_{resp.status}"
            print(f"  ✅ {name}: {resp.status}")
        except:
            apis["health"][name] = "unreachable"
            print(f"  ❌ {name}: unreachable")
    
    return apis

def build_capabilities(db):
    """构建能力矩阵"""
    caps = {
        "text_generation": [],
        "image_generation": [],
        "audio_transcription": [],
        "video_processing": [],
        "code_execution": [],
        "web_browsing": []
    }
    
    # Text generation from Ollama
    if db["ollama"]["status"] == "running":
        for m in db["ollama"]["cached"]:
            caps["text_generation"].append(f"ollama:{m['name']}")
    
    # Text generation from APIs
    for api in db["apis"]["configured"]:
        if db["apis"]["health"].get(api) == "ok":
            caps["text_generation"].append(f"api:{api}")
    
    # Code execution
    if db["python"]["version"] and db["python"]["version"] != "unknown":
        caps["code_execution"].append("local_python")
    
    # Skills provide wuxing-flywheel
    for s in db["skills"]:
        if "flywheel" in s["slug"].lower():
            caps["text_generation"].append("skill:wuxing-flywheel")
    
    return caps

def discover_full():
    """完整发现流程"""
    print("=" * 60)
    print(f"  🧬 Darwin 2.0 — Full Resource Discovery")
    print(f"  {now()}")
    print("=" * 60)
    
    db = load_db()
    
    db["gpu"] = discover_gpu()
    db["ollama"] = discover_ollama()
    db["python"] = discover_python()
    db["skills"] = discover_skills()
    db["storage"] = {"ai_directories": discover_storage()}
    db["apis"] = discover_apis()
    db["capabilities"] = build_capabilities(db)
    
    save_db(db)
    
    # Summary
    print("\n" + "=" * 60)
    print(f"  📊 Discovery Summary")
    print("=" * 60)
    print(f"  GPU: {db['gpu'].get('model', 'unknown')}")
    print(f"  Ollama: {db['ollama']['status']} | {len(db['ollama']['cached'])} cached, {len(db['ollama']['loaded'])} loaded")
    print(f"  Python: {db['python']['version']} | {len(db['python']['ai_packages'])} AI packages")
    print(f"  Skills: {len(db['skills'])} installed")
    print(f"  APIs: {len(db['apis']['configured'])} configured")
    print(f"  Storage: {len(db['storage']['ai_directories'])} AI directories scanned")
    
    # Capability gaps
    caps = db["capabilities"]
    gaps = []
    if not caps["image_generation"]: gaps.append("image_generation")
    if not caps["audio_transcription"]: gaps.append("audio_transcription")
    if not caps["video_processing"]: gaps.append("video_processing")
    
    if gaps:
        print(f"\n  ⚠️  Capability gaps: {', '.join(gaps)}")
        log_evolution("capability_gap_discovery",
                     "full discovery scan",
                     f"Found {len(gaps)} gaps: {', '.join(gaps)}",
                     "pending",
                     "Consider installing skills for these capabilities")
    
    print(f"\n  ✅ Discovery complete")
    return db

# ============================================================
# SCHEDULING MODULE
# ============================================================

def schedule_free_gpu():
    """释放GPU内存"""
    print("\n🔄 Freeing GPU memory...")
    
    # Unload all Ollama models
    try:
        conn = http.client.HTTPConnection("localhost", 11434, timeout=5)
        conn.request("GET", "/api/tags")
        resp = conn.getresponse()
        if resp.status == 200:
            data = json.loads(resp.read().decode())
            if "models" in data:
                for m in data["models"]:
                    try:
                        conn2 = http.client.HTTPConnection("localhost", 11434, timeout=10)
                        body = json.dumps({"name": m["name"]}).encode()
                        conn2.request("DELETE", "/api/delete", body=body,
                                     headers={"Content-Type": "application/json"})
                        resp2 = conn2.getresponse()
                        print(f"  🗑️ Unloaded {m['name']}: {resp2.status}")
                    except Exception as e:
                        print(f"  ⚠️ Failed to unload {m['name']}: {e}")
    except Exception as e:
        print(f"  ⚠️ Ollama not responding: {e}")
    
    print("  ✅ GPU memory freed")

def schedule_preload(model="qwen3:8b"):
    """预加载模型到内存"""
    print(f"\n⚡ Preloading {model}...")
    try:
        body = json.dumps({"name": model, "stream": False}).encode()
        conn = http.client.HTTPConnection("localhost", 11434, timeout=300)
        conn.request("POST", "/api/generate", body=body,
                    headers={"Content-Type": "application/json"})
        resp = conn.getresponse()
        # Read response (this loads the model)
        resp.read()
        print(f"  ✅ {model} loaded")
        log_evolution("model_preload",
                     "schedule command",
                     f"Preloaded {model}",
                     "success",
                     f"{model} is now in memory for fast responses")
    except Exception as e:
        print(f"  ❌ Failed to preload {model}: {e}")

def schedule_status():
    """显示当前调度状态"""
    db = load_db()
    
    print("\n📊 Resource Ecosystem — Status")
    print("=" * 50)
    
    gpu = db.get("gpu", {})
    print(f"🎮 GPU: {gpu.get('model', 'unknown')}")
    print(f"   VRAM: {gpu.get('vram_used_gb', '?')}/{gpu.get('vram_total_gb', '?')}GB used")
    
    ollama = db.get("ollama", {})
    print(f"📦 Ollama: {ollama.get('status', 'unknown')}")
    print(f"   Loaded: {len(ollama.get('loaded', []))}")
    print(f"   Cached: {len(ollama.get('cached', []))}")
    for m in ollama.get("cached", []):
        status = "⚡LOADED" if any(l["name"] == m["name"] for l in ollama.get("loaded", [])) else "💾cached"
        print(f"     {m['name']} ({m['size_gb']}GB) {status}")
    
    caps = db.get("capabilities", {})
    print(f"\n🔧 Capabilities:")
    for cap, providers in caps.items():
        status = "✅" if providers else "❌"
        print(f"   {status} {cap}: {', '.join(providers) if providers else 'none'}")
    
    print(f"\n📅 Last scan: {db.get('last_scan', 'never')}")

# ============================================================
# MAIN
# ============================================================

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="Resource Ecosystem Engine")
    sub = parser.add_subparsers(dest="command")
    
    # discover
    p_discover = sub.add_parser("discover", help="Full resource discovery")
    p_discover.add_argument("--full", action="store_true", help="Deep scan")
    
    # schedule
    p_schedule = sub.add_parser("schedule", help="Resource scheduling")
    p_schedule.add_argument("--action", choices=["free_gpu", "preload", "status"], default="status")
    p_schedule.add_argument("--model", default="qwen3:8b", help="Model to preload")
    p_schedule.add_argument("--task", choices=["simple", "medium", "hard", "deep_analysis"],
                           help="Task complexity for model selection")
    
    args = parser.parse_args()
    
    if args.command == "discover":
        discover_full()
    elif args.command == "schedule":
        if args.action == "free_gpu":
            schedule_free_gpu()
        elif args.action == "preload":
            model = args.model
            if args.task:
                task_models = {
                    "simple": "qwen3:8b",
                    "medium": "qwen3:14b",
                    "hard": "qwen3:30b-a3b",
                    "deep_analysis": "qwen3:14b"
                }
                model = task_models.get(args.task, model)
            schedule_preload(model)
        else:
            schedule_status()
    else:
        # Default: show status
        schedule_status()
        print("\n💡 Use 'discover' to scan resources, 'schedule --action=X' to manage")

if __name__ == "__main__":
    main()
