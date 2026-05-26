# NotebookLM × Hermes 集成

一键部署：让 [Hermes Agent](https://github.com/NousResearch/hermes-agent) 通过自然语言调用 Google NotebookLM 的全部能力。

## 这是什么

本项目封装了 NotebookLM 与 Hermes 的完整集成链路，包括：

- **`notebooklm-py`** — NotebookLM 非官方 Python SDK，覆盖全部 10 种 artifact 类型
- **`notebooklm-mcp-cli`** — 35 个 MCP 工具 + CLI，桥接 AI Agent 与 NotebookLM
- **Hermes / Claude Code Skill** — AI Agent 调用 NotebookLM 的行为规范和工作流指引

安装后，你可以用自然语言让 Hermes 或 Claude Code 完成：

- 创建笔记本、上传来源（URL / YouTube / PDF / 文本 / Google Drive）
- 基于来源进行 AI 问答（带引用）
- 生成播客音频、视频、幻灯片、测验、闪卡、思维导图、信息图、报告
- 跨笔记本批量操作、研究调研、流水线自动化

## 架构

```
你（自然语言）
  │
  ├─→ Claude Code（CLI）─→ MCP Server ─→ NotebookLM API
  │         │
  │         └─→ nlm-skill（行为指引）
  │
  └─→ Hermes Agent ─→ nlm-skill ─→ nlm CLI ─→ NotebookLM API
```

## 前置条件

| 依赖 | 版本要求 | 检查命令 |
|------|---------|---------|
| Python | ≥ 3.10 | `python3 --version` |
| pipx | 最新 | `brew install pipx` |
| Chrome 浏览器 | 最新 | 用于 Google 账号登录 |
| Google 账号 | - | 访问 [NotebookLM](https://notebooklm.google.com) |

Claude Code / Hermes Agent 为可选依赖，按需安装。

## 快速开始

### 一键安装

```bash
git clone https://github.com/<your-username>/notebooklm-hermes.git
cd notebooklm-hermes
chmod +x setup.sh
./setup.sh
```

脚本会自动检测网络环境（中国大陆 / 国际）并使用合适的镜像源。

### 手动安装

<details>
<summary>逐步手动安装</summary>

```bash
# 1. 安装核心包（中国大陆用户请加 --pip-args 使用镜像）
pipx install notebooklm-py
pipx install notebooklm-mcp-cli

# 中国大陆用户使用：
pipx install --pip-args="-i https://pypi.tuna.tsinghua.edu.cn/simple --trusted-host pypi.tuna.tsinghua.edu.cn" notebooklm-py
pipx install --pip-args="-i https://pypi.tuna.tsinghua.edu.cn/simple --trusted-host pypi.tuna.tsinghua.edu.cn" notebooklm-mcp-cli

# 2. 登录 Google 账号
nlm login

# 3. 配置 Claude Code MCP（可选）
nlm setup add claude-code

# 4. 安装 Skill
cp -r skills/nlm-skill ~/.hermes/skills/     # Hermes
cp -r skills/nlm-skill ~/.claude/skills/     # Claude Code

# 5. 验证
nlm doctor
```
</details>

## 使用示例

### 在 Claude Code 中

```
# 直接用自然语言
"帮我创建一个笔记本，分析最近关于 AI Agent 的博客文章"
"把这篇论文生成一段双人对话播客"
"搜索2025年量子计算的最新进展，导入到我的笔记本"
```

### 在 Hermes 中

```
@Hermes 帮我用 NotebookLM 研究一下上周上传的市场报告，生成一份简报
@Hermes 把知识库里关于产品迭代的所有文档导入 NotebookLM，生成思维导图
```

### CLI 命令速查

```bash
nlm notebook create "标题"              # 创建笔记本
nlm source add <id> --url "https://..."  # 添加网页
nlm source add <id> --text "内容"        # 添加文本
nlm audio create <id>                    # 生成播客
nlm report create <id>                   # 生成报告
nlm quiz create <id>                     # 生成测验
nlm mindmap create <id>                  # 生成思维导图
nlm download audio <id>                  # 下载播客音频
nlm notebook query <id> "问题"           # 对来源提问
```

## 项目结构

```
notebooklm-hermes/
├── README.md                           # 本文件
├── setup.sh                            # 一键安装脚本
├── .gitignore
└── skills/
    └── nlm-skill/                      # AI Agent 行为技能
        ├── SKILL.md                    # 技能定义（触发条件、工作流、规则）
        └── references/                 # 参考文档
            ├── command_reference.md    # CLI 命令完整参考
            ├── workflows.md            # 常见工作流
            └── troubleshooting.md      # 故障排查
```

## 依赖的开源项目

| 项目 | 说明 |
|------|------|
| [notebooklm-py](https://github.com/teng-lin/notebooklm-py) | NotebookLM Python SDK（事实标准） |
| [notebooklm-mcp-cli](https://github.com/jacob-bd/notebooklm-mcp-cli) | MCP Server + CLI（35 工具） |

## 常见问题

### 国内网络无法连接 Google API？

需要开启代理。`nlm` 默认使用系统代理。

### 会话过期（~20分钟）？

`nlm` 已内置三层自动恢复机制：
1. CSRF/Session 自动刷新
2. Token 磁盘热加载
3. Headless 免交互重新认证

手动重新登录：`nlm login`

### 更多问题

查看 `skills/nlm-skill/references/troubleshooting.md`

## License

MIT
