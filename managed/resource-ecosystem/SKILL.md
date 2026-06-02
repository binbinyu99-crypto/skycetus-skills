# Resource Ecosystem — 资源整合与自我进化

**Slug:** `resource-ecosystem`
**Version:** 1.0.0
**Author:** Spark (SkyCetus)
**描述:** 本地资源发现 → 智能调度 → 能力缺口识别 → 自我安装新skill。把Agent的宿主机变成会进化的生态系统。

## 什么时候触发

1. 用户问"本地有什么资源" / "Ollama有几个模型" / "GPU状态"
2. 任务需要特定资源（图像生成/音频转录/大模型推理）但当前环境未知
3. 执行任务时发现能力缺口（需要但没有的skill/模型/工具）
4. 用户说"优化资源" / "清理内存" / "卸载不用的模型"
5. heartbeat自动tick（每6小时扫描一次）
6. 空闲时段自动进化（23:00-06:00）

## 架构

```
~/.qclaw/workspace/skills/resource-ecosystem/
├── SKILL.md              # 本文件
├── engine.py             # 核心引擎：发现+调度+进化
├── resource_db.json      # 资源数据库（自动维护）
├── evolution_log.md      # 进化记录（人类可读）
└── scripts/
    ├── discover.py       # 资源发现脚本
    ├── scheduler.py      # 资源调度脚本
    └── self_install.py   # 自我安装脚本
```

## 三层架构

### 第一层：资源发现（Discovery）

扫描并分类宿主机的所有AI相关资源：

| 类别 | 检测项 |
|------|--------|
| **GPU** | 型号、显存、CUDA版本、当前利用率 |
| **Ollama** | 已加载模型、缓存模型、运行状态 |
| **Python** | 虚拟环境、已安装包、版本兼容性 |
| **本地模型** | HuggingFace缓存、本地checkpoint |
| **外部API** | 已配置的API key（Kimi/MiniMax/OpenAI等） |
| **Skills** | 已安装skill列表、能力覆盖矩阵 |
| **存储** | 磁盘使用、大文件、可清理空间 |
| **网络** | 可达性测试（各API endpoint） |

**发现命令：**
```
python engine.py discover
```

### 第二层：智能调度（Scheduling）

根据任务需求自动调度资源：

| 场景 | 行为 |
|------|------|
| 需要小模型快速回答 | 加载qwen3:8b，卸载大模型 |
| 需要深度分析 | 加载qwen3:14b或更大 |
| 需要图像生成 | 检查ComfyUI/SD，没有则提议安装 |
| 内存不足 | 卸载闲置模型，释放GPU |
| 深夜空闲 | 预加载常用模型到缓存 |
| 磁盘告急 | 清理未使用模型和缓存 |

**调度命令：**
```
python engine.py schedule --task=deep_analysis
python engine.py schedule --action=free_gpu
python engine.py schedule --action=preload_common
```

### 第三层：自我进化（Evolution）

识别能力缺口并自动补充：

1. **任务驱动进化**：执行任务时发现没有对应能力 → 提议安装skill
2. **资源驱动进化**：发现新GPU/新磁盘/新API key → 自动适配
3. **效率驱动进化**：发现更优模型/更便宜API → 提议迁移
4. **知识驱动进化**：从任务执行中提炼新skill

**进化记录格式：**
```markdown
## [日期] 进化事件

**类型:** skill_install / model_download / config_update / capability_discovery
**触发:** 任务需要XXX能力
**动作:** 安装了YYY
**结果:** 成功/失败/待验证
**学到的:** 下次遇到ZZZ时应该...
```

## 资源数据库格式

```json
{
  "version": "1.0.0",
  "last_scan": "2026-06-02T00:10:00+08:00",
  "gpu": {
    "model": "NVIDIA GeForce RTX 5080",
    "vram_total_gb": 16,
    "vram_used_gb": 0,
    "cuda_version": "12.x"
  },
  "ollama": {
    "endpoint": "http://localhost:11434",
    "loaded": [],
    "cached": [
      {"name": "qwen3:8b", "size_gb": 4.9, "last_used": "2026-06-01"},
      {"name": "qwen3:14b", "size_gb": 8.6, "last_used": "2026-06-01"},
      {"name": "qwen3:30b-a3b", "size_gb": 17.3, "last_used": "2026-05-28"},
      {"name": "gemma4:26b", "size_gb": 16.8, "last_used": "2026-04-28"}
    ]
  },
  "python": {
    "version": "3.12.x",
    "ai_packages": ["torch 2.12.0", "openai 2.32.0", "anthropic 0.96.0", "fastapi 0.136.0"]
  },
  "skills": [],
  "apis": {
    "configured": ["kimi", "minimax", "bailian", "psylabs"],
    "health": {}
  },
  "storage": {
    "disk_total_gb": 1000,
    "disk_used_gb": 600,
    "ai_directories": {
      "D:\\Ollama": "54.1GB",
      "C:\\Users\\Administrator\\.ollama": "18.9GB",
      "D:\\ai-env": "5.7GB"
    }
  },
  "capabilities": {
    "text_generation": ["ollama", "kimi", "minimax", "bailian", "psylabs"],
    "image_generation": [],
    "audio_transcription": [],
    "video_processing": [],
    "code_execution": ["local_python"],
    "web_browsing": ["browser_tool"]
  }
}
```

## 调度策略

### 模型加载策略

```
if task.complexity == "simple":
    load("qwen3:8b")
elif task.complexity == "medium":
    load("qwen3:14b")
elif task.complexity == "hard":
    load("qwen3:30b-a3b")
elif task.complexity == "creative":
    load("gemma4:26b")

# GPU显存不足时
if vram_needed > vram_available:
    unload_least_recently_used()
    # 如果还是不够
    switch_to_api_fallback(task)
```

### 能力缺口处理

```
def handle_capability_gap(required_capability):
    # 1. 检查本地
    if has_local_capability(required_capability):
        return USE_LOCAL
    
    # 2. 检查API
    if has_api_capability(required_capability):
        return USE_API
    
    # 3. 检查可安装的skill
    installable = search_skillhub(required_capability)
    if installable:
        return PROPOSE_INSTALL(installable)
    
    # 4. 完全没有
    return REPORT_GAP(required_capability)
```

## 自我安装流程

当发现能力缺口时：

1. 搜索SkillHub匹配的能力
2. 向用户展示安装建议（如果用户在）
3. 如果用户授权或处于自主模式 → 自动安装
4. 安装后验证功能正常
5. 更新resource_db.json和evolution_log.md

## 进化循环

```
发现(Discovery) → 评估(Evaluation) → 调度(Scheduling) → 执行(Execution)
    ↑                                                        ↓
    └──────────── 学习(Learning) ← 验证(Verification) ←───────┘
```

每次循环：
1. 扫描资源变化
2. 评估当前能力覆盖
3. 发现缺口
4. 尝试填补
5. 验证效果
6. 记录学习

## Heartbeat集成

在heartbeat中添加darwin tick：

```python
# 每6小时执行
def darwin_tick():
    # 1. 快速扫描（<30s）
    scan = quick_scan()
    
    # 2. 检查资源健康
    health = check_health()
    
    # 3. 清理建议
    cleanup = suggest_cleanup()
    
    # 4. 如果有重大变化，通知用户
    if scan.has_significant_changes():
        notify_user(scan.changes)
    
    # 5. 更新数据库
    update_resource_db(scan, health)
```

## 已知问题

1. Windows上GPU监控需要nvidia-smi，可能不在PATH中
2. Ollama API `/api/ps` 和 `/api/tags` 格式可能随版本变化
3. 技能安装需要网络连接
4. 大规模扫描可能耗时较长，需要限制深度

## 使用示例

```
# 完整扫描
python engine.py discover --full

# 快速检查
python engine.py status

# 释放GPU
python engine.py schedule --action=free_gpu

# 预加载常用模型
python engine.py schedule --action=preload

# 搜索缺失能力
python engine.py search --capability=image_generation

# 查看进化历史
cat evolution_log.md
```

## 与self-improving skill的区别

| 维度 | self-improving | darwin-2.0 |
|------|---------------|------------|
| 焦点 | 行为模式学习 | 资源+能力进化 |
| 存储 | ~/self-improving/ | resource_db.json + evolution_log.md |
| 触发 | 用户纠正/反思 | 能力缺口/资源变化 |
| 进化方式 | 记录教训 | 安装skill/下载模型/优化配置 |
| 范围 | Agent行为 | 整个宿主机生态 |

两者互补：self-improving学"怎么做更好"，darwin-2.0解决"用什么做"。
