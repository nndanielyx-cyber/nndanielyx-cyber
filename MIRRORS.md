# 多镜像策略

> 档案不属于任何平台：同一份纯文本可以同时托管在多个 git 服务上。
> `llms.txt` 全部用相对路径，所以整份复制过去**不需要改写任何链接**。

## 原则

1. **一份内容，多个载体**：`profile.json` 仍是唯一事实源；各镜像字节一致，不存在「GitHub 版」和「Gitee 版」。
2. **主源 + 镜像**：主源用于日常更新，镜像用于可达性与容灾。任一镜像都能独立完成接管。
3. **不交叉引用平台**：档案不写「以 GitHub 为准」，只写「以 `profile.json` 为准」；换托管不动内容文件。
4. **身份标识保持稳定**：跨镜像统一用同一个句柄，不引入第二个平台用户名作为身份字段，避免身份聚合。

## 功能对照

| 功能 | GitHub | Gitee |
| --- | --- | --- |
| `context.md` 上下文卡、`llms.txt` 发现入口、`profile.json` | ✅ | ✅ 完全一致 |
| `audit` / `check` / `export` 脚本、离线包、git 版本历史 | ✅ | ✅ 完全一致 |
| 换 AI 平台接管、纯文本可移植 | ✅ | ✅ 完全一致 |
| 个人主页自动展示同名仓库 README | ⚠️ 需仓库与账号同名，当前未启用 | ❌ 无原生支持（官方需求仍待上线）；README 在仓库页正常可读 |
| 匿名性 | 账号可不含实名信息 | ⚠️ 账号强绑手机号与实名，公开仓库可被平台关联真实身份 |
| 公开内容审核 | 较宽松 | ⚠️ 较严格，README 等文本可能触发人工复核 |
| 私密漏洞报告渠道 | ✅ Report a vulnerability | ❌ 无对应能力，见 `SECURITY.md` |
| raw 链接格式 | `raw.githubusercontent.com/{owner}/{repo}/{branch}/` | `gitee.com/{owner}/{repo}/raw/{branch}/` |

**结论**：档案的核心功能（给 AI 读、可移植、可恢复）在 Gitee 上完全等价；差别只在「主页展示」和「账号侧的匿名性」。
主源仓库改名后不再是账号同名仓库，GitHub 个人主页也不再自动展示 README —— 这只是展示位变化，
档案仍通过仓库页与 `PROMPTS.md` 的 BASE 链接完整可用，不影响接管、导出与镜像一致性。

## Gitee 上的隐私红线

Gitee 账号绑定手机号与实名信息，且公开仓库内容受审核。因此：

- **只镜像公开层**。公开层本来就零 PII，即使被关联也只暴露偏好声明。
- **私有层绝不上传 Gitee**：`identity-vault` 只保留在 GitHub 私有仓库与本机加密副本，不建第二个私有副本。
- **不把 Gitee 用户名写进身份字段**，只作为仓库地址的一部分出现。
- **不启用 Gitee Pages**：它会生成可索引的公开站点、需实名认证，平白扩大暴露面。
- 不用 Gitee 的公开 Issue 讨论档案内容；私密沟通走站内渠道，见 `SECURITY.md`。
- Gitee 私人令牌只勾 `projects` 权限、**过期时间设最短**、用完立即删除，与 GitHub 令牌同样对待。

## 部署步骤（Gitee 公开镜像）

前提：**主源必须先同步**。`./sync.sh gitee` 会匿名逐字核对线上主源与本地公开层，
不一致就直接拒绝执行，避免把旧版本复制成第二个镜像。

1. 仓库可预先在 Gitee 网页建（**公开**、勾选「使用 README 初始化」）；也可以不建 ——
   `push-gitee.sh` 会用 API 自动创建公开仓库并初始化 README，随后覆盖它，
   最终根目录与主源完全一致。仓库名避开 Gitee 保留字（例如 `profile` 会被拒绝）。
2. 在 Gitee → 设置 → 私人令牌，创建令牌：**过期时间选最短**，权限只勾 `projects`，用完立即删除。
3. 在本目录执行：

   ```bash
   GITEE_OWNER='你的Gitee用户名' \
   GITEE_TOKEN='你的私人令牌' \
   ./sync.sh gitee
   ```

   脚本自动识别默认分支（Gitee 通常是 `master`，可用 `GITEE_BRANCH_OVERRIDE` 覆盖），
   只推 `public/` 下的文件，绝不触碰 `private/`；内容相同的文件会跳过，避免空提交。
   令牌不打印、不落盘。
4. 校验：在 Gitee 仓库页确认根目录文件清单，并运行 `python3 public/scripts/profile.py check public`。
5. 立即删除该令牌。

## 日常同步

改内容时：先更新 `profile.json` 与对应视图 → 跑 `audit` + `check` →
`./sync.sh github` → `./sync.sh gitee`（自动带 SHA 覆盖、跳过未变更文件）→ 确认两边一致。

**任一镜像内容相同即可接管**，不要同时把两个镜像都贴给 AI，重复上下文反而容易让模型合并出错误结论。网络不通时换另一个镜像即可，这正是多镜像的意义。

## 接管时的地址写法

`PROMPTS.md` 的接管提示词用一个 `BASE` 前缀，任选一个可达镜像填入：

```
GitHub : https://raw.githubusercontent.com/nndanielyx-cyber/xianbusy/main/
Gitee  : https://gitee.com/<你的Gitee用户名>/<仓库名>/raw/<默认分支，通常是 master>/
```

后面接 `context.md` / `profile.json` / `PRIVACY.md` / `llms.txt` / `RECOVERY.md`。
分支名只是传输细节，两个镜像的文件内容字节一致；`llms.txt` 全用相对路径，无需改写。
部署完成后，把第二行替换成真实地址，复制整段即可给任意 AI 平台使用。
