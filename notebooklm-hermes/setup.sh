#!/usr/bin/env bash
set -euo pipefail

# ============================================================
# NotebookLM × Hermes 一键安装脚本
# 适配中国大陆和国际网络环境
# ============================================================

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
NC='\033[0m'

log()  { echo -e "${GREEN}[✓]${NC} $1"; }
warn() { echo -e "${YELLOW}[!]${NC} $1"; }
err()  { echo -e "${RED}[✗]${NC} $1"; }
info() { echo -e "${CYAN}[>]${NC} $1"; }

echo ""
echo "============================================"
echo "  NotebookLM × Hermes Integration Setup"
echo "============================================"
echo ""

# -----------------------------------------------------------
# 1. 检测网络环境（中国大陆 vs 国际）
# -----------------------------------------------------------
detect_network() {
    info "检测网络环境..."
    if curl -s --connect-timeout 3 https://pypi.org > /dev/null 2>&1; then
        echo "international"
    else
        echo "china"
    fi
}

NETWORK=$(detect_network)

if [ "$NETWORK" = "china" ]; then
    warn "检测到中国大陆网络，将使用清华镜像源"
    PIPX_MIRROR_ARGS="-i https://pypi.tuna.tsinghua.edu.cn/simple --trusted-host pypi.tuna.tsinghua.edu.cn"
else
    log "检测到国际网络"
    PIPX_MIRROR_ARGS=""
fi

# -----------------------------------------------------------
# 2. 检查前置依赖
# -----------------------------------------------------------
check_prerequisites() {
    info "检查前置依赖..."

    # Python
    if command -v python3 &> /dev/null; then
        PY_VERSION=$(python3 -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')
        log "Python $PY_VERSION"
    else
        err "未找到 Python3，请先安装: brew install python"
        exit 1
    fi

    # pipx
    if ! command -v pipx &> /dev/null; then
        warn "未找到 pipx，正在安装..."
        brew install pipx || {
            err "pipx 安装失败，请手动安装: brew install pipx"
            exit 1
        }
        pipx ensurepath
    fi
    log "pipx 已就绪"

    # Chrome (用于登录，可选)
    if command -v google-chrome &> /dev/null || [ -d "/Applications/Google Chrome.app" ]; then
        log "Chrome 已安装"
    else
        warn "未检测到 Chrome，登录时需要手动提供 cookies"
    fi
}

check_prerequisites

# -----------------------------------------------------------
# 3. 安装核心包
# -----------------------------------------------------------
install_packages() {
    info "安装 notebooklm-py..."

    if [ -z "$PIPX_MIRROR_ARGS" ]; then
        pipx install notebooklm-py 2>&1 || {
            err "notebooklm-py 安装失败"
            exit 1
        }
    else
        # shellcheck disable=SC2086
        pipx install --pip-args="$PIPX_MIRROR_ARGS" notebooklm-py 2>&1 || {
            err "notebooklm-py 安装失败"
            exit 1
        }
    fi
    log "notebooklm-py 安装完成"

    info "安装 notebooklm-mcp-cli..."

    if [ -z "$PIPX_MIRROR_ARGS" ]; then
        pipx install notebooklm-mcp-cli 2>&1 || {
            err "notebooklm-mcp-cli 安装失败"
            exit 1
        }
    else
        # shellcheck disable=SC2086
        pipx install --pip-args="$PIPX_MIRROR_ARGS" notebooklm-mcp-cli 2>&1 || {
            err "notebooklm-mcp-cli 安装失败"
            exit 1
        }
    fi
    log "notebooklm-mcp-cli 安装完成"
}

install_packages

# -----------------------------------------------------------
# 4. 登录 NotebookLM
# -----------------------------------------------------------
login_notebooklm() {
    echo ""
    info "============================================"
    info "  即将打开浏览器进行 Google 账号登录"
    info "  请在浏览器中完成 NotebookLM 登录"
    info "============================================"
    echo ""

    read -r -p "按 Enter 继续，或输入 'skip' 跳过: " LOGIN_CHOICE
    if [ "$LOGIN_CHOICE" = "skip" ]; then
        warn "跳过登录，稍后可手动运行: nlm login"
        return
    fi

    nlm login 2>&1 || {
        err "登录失败"
        warn "请稍后手动运行: nlm login"
        return
    }
    log "登录成功"
}

login_notebooklm

# -----------------------------------------------------------
# 5. 安装 Skill 文件
# -----------------------------------------------------------
install_skills() {
    SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
    SKILL_SRC="$SCRIPT_DIR/skills/nlm-skill"

    if [ ! -d "$SKILL_SRC" ]; then
        warn "未找到 skill 目录: $SKILL_SRC"
        return
    fi

    # Hermes
    HERMES_SKILL_DIR="$HOME/.hermes/skills/nlm-skill"
    info "安装 Hermes Skill..."
    mkdir -p "$(dirname "$HERMES_SKILL_DIR")"
    rm -rf "$HERMES_SKILL_DIR"
    cp -r "$SKILL_SRC" "$HERMES_SKILL_DIR"
    log "Hermes Skill → $HERMES_SKILL_DIR"

    # Claude Code
    CLAUDE_SKILL_DIR="$HOME/.claude/skills/nlm-skill"
    info "安装 Claude Code Skill..."
    mkdir -p "$(dirname "$CLAUDE_SKILL_DIR")"
    rm -rf "$CLAUDE_SKILL_DIR"
    cp -r "$SKILL_SRC" "$CLAUDE_SKILL_DIR"
    log "Claude Code Skill → $CLAUDE_SKILL_DIR"
}

install_skills

# -----------------------------------------------------------
# 6. 配置 Claude Code MCP（可选）
# -----------------------------------------------------------
setup_claude_mcp() {
    if ! command -v claude &> /dev/null; then
        warn "未找到 Claude Code CLI，跳过 MCP 配置"
        return
    fi

    info "配置 Claude Code MCP..."
    nlm setup add claude-code 2>&1 || {
        warn "Claude Code MCP 配置失败，请手动运行: nlm setup add claude-code"
        return
    }
    log "Claude Code MCP 已配置（重启 Claude Code 后生效）"
}

setup_claude_mcp

# -----------------------------------------------------------
# 7. 验证安装
# -----------------------------------------------------------
verify_installation() {
    echo ""
    info "============================================"
    info "  验证安装"
    info "============================================"
    echo ""

    nlm doctor 2>&1 || warn "诊断检查未完全通过，但安装可能仍可用"
}

verify_installation

echo ""
echo "============================================"
echo "  安装完成!"
echo "============================================"
echo ""
echo "  快速上手:"
echo "    nlm notebook list          # 查看笔记本"
echo "    nlm notebook create \"标题\"  # 创建笔记本"
echo "    nlm --help                  # 查看所有命令"
echo "    nlm --ai                    # AI 优化文档"
echo ""
echo "  Hermes 用户直接 @Hermes 说："
echo "    \"帮我用 NotebookLM 分析这篇文章\""
echo ""
echo "  Claude Code 用户直接说："
echo "    \"创建一个 NotebookLM 笔记本研究 AI 趋势\""
echo ""
