# 可移植性与迁移

## 六条原则

1. **纯文本**：只有 Markdown 与 JSON，任何编辑器、任何系统、任何 AI 平台都能读。
2. **内容与载体分离**：GitHub、Gitee 都只是托管位置，不是档案的一部分。整体复制到别处仍是同一份档案；同一份内容可同时放在多个镜像。
3. **单一事实源**：`profile.json` 是唯一权威数据，其余文件是它的视图；避免多处各写一份逐渐漂移。
4. **零外部依赖**：无徽章、无外链图片、无平台 API、无数据库、无专有 SDK。
5. **相对链接**：`llms.txt` 用相对路径，仓库迁移后链接不失效。
6. **版本即历史**：git 承担版本管理，换平台不丢历史，也不需要导出平台专有备份格式。

## 目录约定

```
任意位置/
├── profile/                   # 公开层（可镜像到 GitHub / Gitee / 任意 git 服务）
│   ├── profile.json           # 单一事实源
│   ├── context.md             # 脱敏上下文卡
│   └── scripts/profile.py
└── identity-vault/            # 私有层（仅主源私有仓库 + 本机，不镜像）
    └── private-context.md     # 完整上下文，从不上传
```

## 换 AI 平台：标准流程

```bash
# 1. 从任一可达镜像取回公开层（两个地址内容相同，选一个即可）
git clone https://github.com/nndanielyx-cyber/xianbusy.git profile
# 或：git clone https://gitee.com/<Gitee用户名>/<仓库名>.git profile
# 私有层只从主源取，且需要本人凭据
git clone https://github.com/nndanielyx-cyber/identity-vault.git

# 2. 本地合并导出，产物只写在本机 dist/
cd profile
python3 scripts/profile.py export --private ../identity-vault/private-context.md

# 3. 把 dist/context-bundle.md 全文粘贴到新平台的自定义指令 / 记忆 / 项目上下文
# 4. 校验：新平台复述出的偏好应与 context.md 一致；不一致以本仓库为准
python3 scripts/profile.py check .
```

要点：**不要把旧平台的「记忆导出」当作事实来源**。它是平台的解释，可能已漂移；
以仓库里的 `context.md` 为准重新灌入，再按需补充。

档案不记录对话 / 训练过程，也不会自动同步到新平台；恢复是「显式灌入一次」。
能力边界、换电脑与离线兜底、偏好演进规则见 [RECOVERY.md](RECOVERY.md)。

只加一个托管镜像时更简单：直接把公开层整份推到新远端（`git clone --mirror` → `git push --mirror`），
**无需改动任何内容文件**——`llms.txt` 的相对路径、`profile.json` 的 `id` 都是平台无关的。
镜像清单与 Gitee 特有差异见 [MIRRORS.md](MIRRORS.md)。

## 只想轻量使用

不粘贴任何东西也可以：只把 `context.md` 的链接或全文给新平台即可。
私有层是可选的，公开层单独就能工作。

## 更新流程

1. 改 `profile.json`。
2. 同步 `context.md` / `README.md` / `llms.txt` 中对应表述。
3. `python3 scripts/profile.py audit . && python3 scripts/profile.py check .`
4. 提交；`updated` 字段改为当天日期。
5. 同步到每个公开镜像（例如 `./push-gitee.sh`），保持各镜像字节一致。
6. 若偏好已变，在各 AI 平台的上下文里重新粘贴一次最新版。

## 年度演练

每年一次：假想所有托管平台与当前 AI 平台同时不可用，仅凭本地 clone 与离线包，
能否在十分钟内于一个全新平台恢复完整上下文？做不到就说明出现了隐含依赖，补文档。
