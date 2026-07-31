# Prompt Picker

[English](README.en.md) | 简体中文

[![Tests](https://github.com/super-newbie94/prompt-picker/actions/workflows/tests.yml/badge.svg)](https://github.com/super-newbie94/prompt-picker/actions/workflows/tests.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-blue.svg)](https://www.python.org/)

一个面向 macOS 的轻量终端提示词工具。用 `fzf` 快速检索本地 Markdown
提示词，回车后将正文输出到终端并复制到剪贴板。

新增提示词时，Prompt Picker 可以调用 DeepSeek，只提炼标题、标签和描述，
不会改写正文。

## 三分钟上手

安装依赖与 Prompt Picker：

```bash
brew install fzf
uv tool install git+https://github.com/super-newbie94/prompt-picker.git
```

查看完整帮助：

```bash
prompt help
```

搜索提示词：

```bash
prompt
prompt 代码审查
```

复制一条完整提示词后，将其加入提示词库：

```bash
prompt add
```

`prompt add` 需要 DeepSeek API Key，配置方法见
[配置 DeepSeek API Key](#配置-deepseek-api-key)。

## 功能

- 使用标题、标签、描述和正文进行模糊检索。
- 在终端中选择并预览提示词。
- 回车后同时输出正文并复制到 macOS 剪贴板。
- 每条提示词使用独立 Markdown 文件存储，可直接编辑。
- 从剪贴板或标准输入导入一条完整提示词。
- 使用 DeepSeek 提炼元数据，同时原样保留正文。
- 内置运行环境诊断和中文命令帮助。

## 环境要求

- macOS
- Python 3.11 或更高版本
- [`fzf`](https://github.com/junegunn/fzf)
- [`uv`](https://docs.astral.sh/uv/)（推荐）

安装 `fzf`：

```bash
brew install fzf
```

如果尚未安装 `uv`，请参考
[`uv` 官方安装说明](https://docs.astral.sh/uv/getting-started/installation/)。

## 安装

### 从 GitHub 安装

```bash
uv tool install git+https://github.com/super-newbie94/prompt-picker.git
```

更新到最新代码：

```bash
uv tool install --force git+https://github.com/super-newbie94/prompt-picker.git
```

### 从本地源码安装

```bash
git clone https://github.com/super-newbie94/prompt-picker.git
cd prompt-picker
uv tool install .
```

安装后可在任意目录使用两个等价命令：

```bash
prompt --version
pmt --version
```

短命令使用 `pmt`，是为了避开 macOS 上可能已经存在的 `pp` 命令。

卸载：

```bash
uv tool uninstall prompt-picker-cli
```

## 命令帮助

以下入口都可以直接使用：

```bash
prompt help
prompt --help
prompt -h
prompt add --help
prompt doctor --help
pmt --help
```

## 搜索提示词

打开完整提示词列表：

```bash
prompt
```

预填搜索关键词：

```bash
prompt 代码审查
pmt 周报
```

列表操作：

- 输入文字：检索标题、标签、描述和正文。
- `↑` / `↓`：切换选择。
- `Enter`：输出正文并复制到剪贴板。
- `Esc`：取消。
- 右侧窗口：预览元数据和完整提示词。

状态消息写入标准错误，提示词正文单独写入标准输出，因此可以继续通过管道
处理：

```bash
prompt 总结 > selected-prompt.txt
```

搜索已有提示词完全离线，不需要 DeepSeek API Key 或网络。

## 新增提示词

### 从剪贴板读取

先复制一条完整提示词，再运行：

```bash
prompt add
```

工具将：

1. 读取剪贴板。
2. 检查空内容和重复正文。
3. 请求确认是否将正文发送给 DeepSeek。
4. 提炼 `title`、`tags` 和 `description`。
5. 展示元数据和正文预览。
6. 请求确认并保存 Markdown。

### 从标准输入读取

```bash
prompt add --stdin
```

粘贴多行内容后按 `Ctrl-D`。也可以使用管道：

```bash
pbpaste | prompt add --stdin
```

确认提示会通过控制终端读取，不会与管道正文混在一起。

## 配置 DeepSeek API Key

不要把真实密钥写进项目、提交到 Git、放进命令历史，或粘贴到聊天中。

在 zsh 中安全输入新 Key：

```bash
read -s "DEEPSEEK_API_KEY?请输入新的 DeepSeek API Key: "
export DEEPSEEK_API_KEY
echo
prompt doctor
```

输入内容不会显示，并且只对当前终端会话生效。

工具默认使用：

- API：`https://api.deepseek.com/chat/completions`
- 模型：`deepseek-v4-flash`
- JSON Output
- 非思考模式

> `prompt add` 会在你确认后把完整提示词正文发送给 DeepSeek。涉及公司机密、
> 个人隐私或其他敏感信息时，请先确认你接受相应的数据处理边界。

## 提示词存储

默认目录：

```text
~/.config/prompt-picker/prompts/
```

每条提示词是一个 Markdown 文件：

```markdown
---
title: 代码审查
tags: 开发, review, 安全
description: 检查代码质量、潜在缺陷和安全风险
---

你是一名资深代码审查专家。

请检查我提供的代码，并按指定结构输出结果。
```

可以直接用编辑器新增、修改和删除这些文件。Frontmatter 支持：

- `title`：必填。
- `tags`：可选，使用英文或中文逗号分隔。
- `description`：可选。

选择后只会输出 Frontmatter 后面的正文。

## 环境诊断

```bash
prompt doctor
```

它会检查：

- Python 版本
- `fzf`
- `pbcopy`
- `pbpaste`
- `DEEPSEEK_API_KEY` 是否存在
- 提示词目录是否可写

诊断只显示密钥是否存在，不会显示密钥内容。

## 常见问题

### 提示找不到 `fzf`

```bash
brew install fzf
```

### 提示词库为空

复制一条提示词并运行：

```bash
prompt add
```

也可以直接在默认目录创建符合格式的 Markdown 文件。

### DeepSeek 认证失败

安全检查当前终端是否已经设置环境变量：

```bash
test -n "$DEEPSEEK_API_KEY" && echo "已设置"
```

该命令不会输出密钥。

### DeepSeek 限流或网络错误

稍后重新运行 `prompt add`。失败和取消都不会创建残缺文件。

## 开发

运行测试：

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

构建 sdist 和 wheel：

```bash
uv build
```

测试使用替身命令和模拟 HTTP 响应，不读取真实剪贴板，不访问 DeepSeek，
也不消耗 API 额度。

贡献前请阅读 [CONTRIBUTING.md](CONTRIBUTING.md)。安全问题请按照
[SECURITY.md](SECURITY.md) 私下报告。

## 许可证

本项目使用 [MIT License](LICENSE)。
