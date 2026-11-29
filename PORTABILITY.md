# 可移植性与迁移

## 六条原则

1. **纯文本**：只有 Markdown 与 JSON，任何编辑器、任何系统、任何 AI 平台都能读。
2. **内容与载体分离**：GitHub 只是托管位置，不是档案的一部分。整体复制到别处仍是同一份档案。
3. **单一事实源**：`profile.json` 是唯一权威数据，其余文件是它的视图；避免多处各写一份逐渐漂移。
4. **零外部依赖**：无徽章、无外链图片、无平台 API、无数据库、无专有 SDK。
5. **相对链接**：`llms.txt` 用相对路径，仓库迁移后链接不失效。
6. **版本即历史**：git 承担版本管理，换平台不丢历史，也不需要导出平台专有备份格式。

## 目录约定

```
任意位置/
├── nndanielyx-cyber/          # 公开层（本仓库，可公开镜像）
│   ├── profile.json           # 单一事实源
│   ├── context.md             # 脱敏上下文卡
│   └── scripts/profile.py
└── identity-vault/            # 私有层（私有仓库，仅本机）
    └── private-context.md     # 完整上下文，从不上传
```

## 换 AI 平台：标准流程

```bash
# 1. 取回两个仓库（新平台、新设备都一样）
git clone https://github.com/nndanielyx-cyber/nndanielyx-cyber.git
git clone https://github.com/nndanielyx-cyber/identity-vault.git

# 2. 本地合并导出，产物只写在本机 dist/
cd nndanielyx-cyber
python3 scripts/profile.py export --private ../identity-vault/private-context.md

# 3. 把 dist/context-bundle.md 全文粘贴到新平台的自定义指令 / 记忆 / 项目上下文
# 4. 校验：新平台复述出的偏好应与 context.md 一致；不一致以本仓库为准
python3 scripts/profile.py check .
```

要点：**不要把旧平台的「记忆导出」当作事实来源**。它是平台的解释，可能已漂移；
以仓库里的 `context.md` 为准重新灌入，再按需补充。

只换托管平台（GitHub → 其他 git 服务）时更简单：
`git clone --mirror` 后 `git push --mirror` 到新远端，改掉 `profile.json` 里的 `id`，无需改任何内容文件。

## 只想轻量使用

不粘贴任何东西也可以：只把 `context.md` 的链接或全文给新平台即可。
私有层是可选的，公开层单独就能工作。

## 更新流程

1. 改 `profile.json`。
2. 同步 `context.md` / `README.md` / `llms.txt` 中对应表述。
3. `python3 scripts/profile.py audit . && python3 scripts/profile.py check .`
4. 提交；`updated` 字段改为当天日期。
5. 若偏好已变，在各平台的上下文里重新粘贴一次最新版。

## 年度演练

每年一次：假想 GitHub 与当前 AI 平台同时不可用，仅凭本地两份 clone，
能否在十分钟内于一个全新平台恢复完整上下文？做不到就说明出现了隐含依赖，补文档。
