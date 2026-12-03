# verify-gate

**面向 AI Coding 工作流的硬证据验收 CLI 与 Agent Skill 套件。**  
帮助你在使用 Claude Code、Codex、Cursor、Antigravity 高频写代码时，把批判性思考焊进日常流程，防止滑向**“顺手采信”**、**“认知投降”**与**“绿灯幻觉”**。

[English README](./README.md) · [作者主页 · 拾栗随笔 (mybanli.fun)](https://mybanli.fun)

---

## 为什么做 `verify-gate`？

当 AI Coding Agent 写代码的速度远超人类逐行 Review 的带宽时，最危险的不是模型“报错”，而是它**写得太流畅、测试又刚好亮起绿灯**：

- **绿灯幻觉（Green-Check Fallacy）**：同一个 Agent 既写代码又写测试，甚至为了跑通测试悄悄删断言、加 `@pytest.mark.skip`。
- **意图债（Intent Debt）**：需求边界没钉死，Agent 在长会话里悄悄改动非目标模块，或者加一句 `except Exception: pass` 把错误静默吞掉。
- **总结锚定**：每次先看 Agent 天花乱坠的“已完成”总结，而不是先看原始 `git diff` 和终端真实输出，不知不觉就交出了判断权。

`verify-gate` 零第三方依赖（纯 Python 3.10+ 标准库），提供 4 个极简、可直接进终端与 CI 的硬门禁命令：

1. **`verify-gate init`**：开工前生成 `.verify-gate/preflight.md`，把初始假设、非目标目录和完工硬证据白纸黑字钉死。
2. **`verify-gate audit`**：自动扫描 `git diff`，一秒揪出测试断言净减少、新增 skip/xfail、静默吞异常、屏蔽 lint/类型检查以及越界改动非目标目录等高危信号。
3. **`verify-gate run --cmd "..."`**：真实执行验收命令，把原始终端输出、退出码、耗时、diff 统计、审计告警和 SHA-256 指纹汇总成一份防篡改的 `VERIFICATION_RECEIPT.md`（附强制人工署名自检清单）。
4. **`verify-gate install-skill`**：一键将内置的 `ai-coding-critical-thinking` `SKILL.md` 安装到 **Claude Code / Codex / Cursor / Antigravity**。

---

## 快速上手

```bash
pip install -e .

# 1. 开工前生成 Pre-Flight 契约
verify-gate init

# 2. 审计当前 git diff 的隐式妥协与绿灯陷阱
verify-gate audit --strict

# 3. 执行真实命令并生成 VERIFICATION_RECEIPT.md 硬证据回执
verify-gate run --cmd "python -m unittest discover -s tests -v" --strict

# 4. 一键安装批判性思考 Agent Skill
verify-gate install-skill --target claude
verify-gate install-skill --target codex
verify-gate install-skill --target cursor
verify-gate install-skill --target antigravity
```

---

## 许可证

MIT © [徐家伟 Jiawei Xu (Joran1101)](https://github.com/Joran1101)
