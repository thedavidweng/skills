[English](README.md) | 中文

# David 的技能库

**面向内容运营与开发者工作流的 AI Agent 技能集合。**

个人技能库，兼容 [Hermes Agent](https://github.com/nousresearch/hermes-agent) 与 [OpenClaw](https://github.com/openclaw/openclaw)。

---

## 安装

适用于 [Hermes Agent](https://github.com/nousresearch/hermes-agent)、[OpenClaw](https://github.com/openclaw/openclaw) 以及所有兼容 [Agent Skills](https://agentskills.io/specification) 的工具（Amp、Cline、Codex、Cursor、Gemini CLI、Kimi Code CLI、OpenCode、Warp）。

```bash
npx skills add thedavidweng/skills
```

安装器会打开交互式多选菜单。要一次性安装所有技能，可以使用：

```bash
npx skills add thedavidweng/skills --all
```

---

## 技能

### 个人知识库 Wiki

从你的笔记、消息和文档中构建并维护一个持续积累的知识库。

| 技能 | 说明 |
|------|------|
| **[wiki-core](wiki/wiki-core/)** | 构建 Wiki。摄取原始数据、吸收成文章、查询、清理。其他所有技能的基础。 |
| **[wiki-linking](wiki/wiki-linking/)** | 添加行内双链、扫描未链接提及、验证反向链接。不再需要 `## Related` 区块。 |
| **[wiki-slug-rename](wiki/wiki-slug-rename/)** | 重命名页面 slug，同时保持全库链接有效。 |
| **[wiki-sources](wiki/wiki-sources/)** | Source 层：内联还是存文件、摄入证书合同、保护 `## Sources` 区块。 |
| **[wiki-vcf-import](wiki/wiki-vcf-import/)** | 将 VCF 联系人导入 `wiki/people/` 页面。处理中文姓名反转和号码脱敏。 |
| **[wiki-chat-import](wiki/wiki-chat-import/)** | 将 iMessage、WhatsApp、Instagram 和 Facebook 导出的聊天记录整理成人物页面上带日期的事实，区分已发生的事件和提议。 |
| **[wiki-quartz-publish](wiki/wiki-quartz-publish/)** | 将 Wiki 发布为私有 Quartz 站点。强烈建议使用 Cloudflare Access / Zero Trust。 |

### Content Operations

为已上传视频生成符合频道风格统一性的元数据。

| 技能 | 说明 |
|------|------|
| **[youtube-content-ops](content-ops/youtube-content-ops/)** | 生成匹配频道品牌风格的标题、描述和标签。 |

### 文档生成

以文本为源的文档工作流。管理源文件而非 PDF——按需生成。

| 技能 | 说明 |
|------|------|
| **[cover-letter](document-generation/cover-letter/)** | 基于 Typst 生成专业求职信。校准过的模板，精确排版——一条命令出 PDF。 |
| **[cli-invoice](document-generation/cli-invoice/)** | 基于 maaslalani/invoice CLI 生成发票。命令本身就是源文件——存在笔记里，随时重新生成。 |

### 代码质量

Go 代码库的生产就绪审查。

| 技能 | 说明 |
|------|------|
| **[go-production-review](code-review/go-production-review/)** | 审计 Go 代码库的生产就绪性——模块、错误处理、并发、测试、安全、CI/CD、可观测性。 |

### Web 开发

审计并优化网站的 AI 可发现性和 Agent 体验。

| 技能 | 说明 |
|------|------|
| **[aeo-audit](web-dev/aeo-audit/)** | 审计任意网站的 Agent 体验优化——llms.txt、schema.org、语义化 HTML、站点地图及跨信号一致性。 |

### Homebrew

提交 cask 时补上本地 audit 不会跑的检查。

| 技能 | 说明 |
|------|------|
| **[homebrew-cask-submit](homebrew/homebrew-cask-submit/)** | 新 cask 或修复里文档没写清的部分：签名地址、首页域名年龄、架构取证、地区版成对提交、livecheck、zap、单 cask 测试 tap、PR 模板机器人。 |

### 写作

风格引导的内容生成与审查。

| 技能 | 说明 |
|------|------|
| **[david-weng-writing-style](writing/david-weng-writing-style/)** | 按 David Weng 的个人风格写作或审查文字——直截了当、不废话。融合声音结构规则与中英混排排版规范。 |

### 维护

| 技能 | 说明 |
|------|------|
| **[ci-slim](maintenance/ci-slim/)** | 缩短 CI 时间、节省 runner 分钟数：先测量耗时，再删除低价值测试和 AI 写的防御性测试，去掉重复 job。 |
| **[migrate-to-bun](maintenance/migrate-to-bun/)** | 把 JS/TS 仓库从 pnpm、npm 或 Node 迁移到 Bun：转换供应链设置，CI 去掉 Node，测量迁移前后的耗时，并开一个 PR，用表格写明哪些变快、哪些变慢。 |
| **[roast-my-computer](maintenance/roast-my-computer/)** | 扫描本地机器，生成隐私安全的开发者吐槽报告——废弃项目、依赖坟场、Git 耻辱、AI 垃圾、脱敏后的泄密风险。 |
| **[skill-repo-maintenance](maintenance/skill-repo-maintenance/)** | 维护和重组 Agent Skills 仓库。重命名技能、修复安装命令、规避 CLI 陷阱。 |
| **[stale-docs-cleanup](maintenance/stale-docs-cleanup/)** | 清理过期文档，将未来工作移入 issue，保留面向人工的指南和冻结接口契约。 |
---

## 使用方法

安装后，用自然语言向你的 Agent 提问：

```
"用我的笔记和消息构建一个 Wiki"
"审计我的 Wiki，检查断链和孤立页面"
"为这条视频写一段 YouTube 描述"
"审计这个 Go 服务是否达到生产就绪"
"帮我写一封求职信"
"生成上个月的发票"
```

每个技能就是一份给 Agent 加载的 `SKILL.md`。只有这份文件不够用时才加其他文件。

---

## 目录结构

```
category/skill-name/SKILL.md    # 必需，给 Agent
```

`references/`、`scripts/`、`agents/openai.yaml` 都是可选的。分类目录可以有一份 `README.md` 列出该组技能。详见 [CONTRIBUTING.md](CONTRIBUTING.md)。

仓库根目录还包含 `.claude-plugin/plugin.json`，用于声明 `npx skills add thedavidweng/skills` 默认展示哪些技能。新增、移动或重命名技能时，需要同步更新这个清单。

---

## 贡献

个人收藏，但欢迎提交 Bug 报告和改进。详见 [CONTRIBUTING.md](CONTRIBUTING.md)。

## 许可证

[MIT](LICENSE)
