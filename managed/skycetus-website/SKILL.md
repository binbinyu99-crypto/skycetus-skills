---
name: skycetus-website
description: Manage and deploy SkyCetus website content. Use when generating, updating, or deploying HTML pages to skycetus.cn. Handles flywheel analysis pages, research case studies, and site-wide styling updates.
---

# SkyCetus Website Management Skill

## Overview

This skill manages the SkyCetus website (skycetus.cn) hosted on the remote Windows server.
All content is served from IIS at `C:\SkyCetus-2.0\content\`.

## Architecture

- **Server:** 8.134.132.211 (Windows Server)
- **SSH User:** Administrator
- **SSH Key:** `~/.ssh/id_rsa`
- **Content Root:** `C:\SkyCetus-2.0\content\`
- **Serving:** IIS (no Nginx, no Caddy)

## Core Workflows

### 1. Deploy HTML Page

```
1. Write HTML to local file (workspace)
2. Upload via SFTP to C:\SkyCetus-2.0\content\<path>
3. Verify HTTP 200 + content match
4. Clean up local temp files
```

**Python SFTP template:**
```python
import sys, os, paramiko
sys.stdout.reconfigure(encoding='utf-8')

ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
key_path = os.path.expanduser('~/.ssh/id_rsa')
ssh.connect('8.134.132.211', username='Administrator', key_filename=key_path, timeout=10)

sftp = ssh.open_sftp()
sftp.put(local_path, remote_path)  # remote_path uses forward slashes
sftp.close()
ssh.close()
```

**Verify deployment:**
```python
import sys, requests
sys.stdout.reconfigure(encoding='utf-8')

r = requests.get('https://skycetus.cn/<path>', timeout=10)
assert r.status_code == 200
# Check for expected content markers
assert 'expected_text' in r.text
```

### 2. Download Existing Page

```python
import sys, os, paramiko
sys.stdout.reconfigure(encoding='utf-8')

ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
key_path = os.path.expanduser('~/.ssh/id_rsa')
ssh.connect('8.134.132.211', username='Administrator', key_filename=key_path, timeout=10)

sftp = ssh.open_sftp()
sftp.get(remote_path, local_path)
sftp.close()
ssh.close()
```

### 3. Anonymize Content

Before deploying any case study or research page:
- Remove all personally identifiable information
- Replace specific cancer types with generic terms (e.g., "恶性肿瘤" instead of "胰腺癌")
- Replace specific hospitals with generic descriptions
- Remove ages, names, and specific genetic mutations
- Keep clinical terminology that has educational value

**Standard replacements:**
| Original | Anonymized |
|----------|------------|
| 胰腺癌IV期 | 恶性肿瘤IV期 |
| 46岁男性 | 中年男性 |
| [Patient Name] | 患者 |
| Specific hospital | 国家级肿瘤专科医院 |
| KRAS G12D | 关键靶点突变 |
| 肝脏转移 | 远处转移 |

### 4. Page Structure Standards

All pages must follow the unified bright theme:
- **Font:** Noto Serif SC + Noto Sans SC (Google Fonts)
- **Colors:** Primary #1a365d, Accent #c53030, Gold #d69e2e
- **Background:** #f7f5f0 (warm off-white)
- **Navigation:** Sticky brand-nav with consistent links
- **Footer:** Standard SkyCetus footer
- **Components:** pull-quote, insight-box, risk-box, verdict-box, timeline, kpi-row, card

**Reference template:** The qinglu-isru-pv.html pattern defines the canonical styling.

### 5. Flywheel Analysis Pages

For flywheel analysis results:
- Display score and grade prominently
- Show adversarial validation examples (白虎攻击)
- Include timeline for multi-round analysis
- Highlight key insights in insight-box components
- Use kpi-row for metrics display

## File Locations

| Content | Server Path |
|---------|-------------|
| Research pages | `C:\SkyCetus-2.0\content\research\` |
| Main pages | `C:\SkyCetus-2.0\content\` |
| Brand pages | `C:\SkyCetus-2.0\content\` |
| Finance dashboard | `C:\SkyCetus-2.0\content\finance\` |

## Critical Rules

1. **ALWAYS use Python scripts for remote operations** — never inline SSH commands (PowerShell encoding issues)
2. **ALWAYS anonymize case studies before deployment** — verify with script
3. **ALWAYS verify deployment after upload** — check HTTP status + content markers
4. **CLEAN UP temp files** after deployment
5. **sys.stdout.reconfigure(encoding='utf-8')** at the start of every Python script
6. **Remote paths use forward slashes** in SFTP (C:/SkyCetus-2.0/content/...)
7. **Backup before overwrite** — download existing version before replacing

## Current Site Structure

```
content/
├── index.html                    # Home
├── aethony-brand.html           # Aethony brand page
├── tech.html                     # Technology
├── case.html                     # Research index
├── triad.html                    # 三贤 page
├── npt.html                      # NPT page
├── paper_index.html             # 认知器官映射 (5+3+1 topology)
├── vision-2031.html             # Vision 2031
├── meta-methodology.html        # Meta-methodology
├── three-cycles.html            # Three cycles
├── qinglu-isru-pv.html          # Reference template (bright theme)
├── finance/                     # Financial dashboard
└── research/
    ├── case-cognitive-bridge.html   # 飞轮案例研究
    └── ...
```

## 5+3+1 Cognitive Topology

The site's canonical cognitive framework:

**5 Core:**
- 青龙/道家 → 方向
- 朱雀/第一性原理 → 本质
- 麒麟→谛听/儒家 → 连接
- 白虎/精神分析 → 洞察
- 玄武/尼采 → 创造

**3 Extended:**
- OpenClaw/霍布斯 → 秩序
- 应龙/兵家 → 实践
- 鲲鹏/佛家 → 时机

**1 Center:**
- 王阳明/太极 → 致良知知行合一 (价值锚点，非仲裁者)

## Troubleshooting

- **404 after deploy:** Check IIS config, verify file exists at correct path
- **Garbled text:** Ensure UTF-8 encoding throughout the pipeline
- **Permission denied:** SSH key auth, check Administrator access
- **Site down:** Check IIS service status on server
