# Personal Knowledge Base · 个人知识库

让 AI 在下次对话里用上你今天讲过的经历、偏好和决定。资料保存在你自己的文件夹里，你能查原文、改错，也能带到别的项目里用。

我希望只解释一次背景，也希望后来改了主意，仍能查到当时为什么那么选。

## 半年后换工作，几次项目复盘就用上了

假设你陆续存下了职业经历、两次项目复盘和最新的客户反馈。半年后，你打开新会话，贴上职位描述。

> 请用我存过的资料，针对这个岗位写一份一页简历。

同一个人投两个岗位，助手写出的简历开头各有侧重。以下是虚构的项目经历节选。

**应聘企业 AI 产品经理**

> 走访客服团队，发现坐席每次交班都要手抄工单摘要。负责定义 AI 摘要助手的首版需求，和团队一起拿下首家付费客户。

**应聘社交产品负责人**

> 带领四人团队改进新用户留存。通过访谈发现新人加入兴趣小组后不知如何参与，推动试点「新人结对」，试点组次周留存有所改善。

后来，你把首家客户的续约记录存进知识库。下次更新简历或写项目介绍时，助手就能把这段经历从「拿下首单」写到「客户续约」，不用你再讲一遍。

## 快速开始

在空文件夹里打开能联网、读写文件和运行命令的 AI 助手（如 Codex），发这两行话。

```text
请把 https://github.com/damon0504/personal-knowledge-base 克隆到新子目录 template。
按 README 在它旁边初始化空白知识库 knowledge-base。检查通过后告诉我从哪里开始，先别存资料。
```

打开 **knowledge-base**，告诉助手你愿意长期保存的第一条资料。以后在这个目录开新会话，就能按需引用。使用联网助手前，先确认哪些内容可以交给它。

[工作协议](AGENTS.md) · [搭配 Personal Work OS](https://github.com/damon0504/personal-work-os) · [MIT](LICENSE) · Personal notes and decisions you can reuse across AI sessions.

## 导航

- [个人背景](context/profile.md)保存允许持久化的经历和事实。
- [长期偏好](context/preferences.md)和[长期目标](context/goals.md)只记用户确认的内容。
- [主题资料](topics/)按实际需要增加经验、原件和作品。出现新领域时在这里补链接。

想亲自修改时，请助手先检查现有改动、取得写锁并等你编辑。保存后让它复核改动范围、来源和引用，再提交。已有未提交修改时先保留原样，核实归属并妥善保存，再开始新一批。

<details>
<summary>安装核对 · 交给助手执行</summary>

## 安装核对

需要支持本地文件和命令的 AI 助手、带本地文件锁的 POSIX 系统、Python 3.10+、Git 2.28+ 和可用的本地 Git 提交身份。无需安装第三方 Python 包。快速开始只建立空库，不导入资料、不创建示例、不推送。首页案例不属于用户档案。

默认 template 分支克隆到 template 子目录，与 knowledge-base 并列。请助手先读工作协议、核实本地依赖，确认同级目标不存在且位于其他 Git 工作区之外。已有资料请走[迁移与升级](#迁移与升级)。同名目录已占用时保留原样，请你另选新目录。全程不改全局配置。

以下由助手执行，任一步失败就停下检查。先确认模板来源和版本。

- **ZIP 解压目录**。新建同级空目录 `knowledge-base`，按下方 `git add` 清单逐件复制十个文件，保留隐藏文件和目录层级，跳过导出命令。
- **Git 克隆目录**。确认 HEAD 是选定的空白提交，再从模板根目录导出。

```sh
# 从模板导出。mkdir 失败时不要继续。
mkdir ../knowledge-base && git archive HEAD | tar -xf - -C ../knowledge-base
```

进入新目录 `knowledge-base`，核对仅有下列十个文件、三份个人文档均为“暂无记录”、topics 只有空占位。确保未置于其他 Git 工作区内。然后执行以下初始化，检查提交身份和暂存清单后才能提交。

```sh
git init -b main
git var GIT_AUTHOR_IDENT
git var GIT_COMMITTER_IDENT
git add -- .gitignore AGENTS.md LICENSE README.md .tools/vault.py .tools/tests/test_basic.py context/profile.md context/preferences.md context/goals.md topics/.gitkeep
git diff --cached --stat
git commit -m "建立空白知识库"
python3 .tools/tests/test_basic.py
python3 .tools/vault.py status --json
git status --short
```

看到自测 OK、协议版本 1、状态 READY、待核实数为 0，且最后没有文件列出，告知用户新目录和结果，等用户明确要保存的内容。身份缺失时先确认要使用的名字和邮箱，只在新库本地设置。不要在 template 分支记录知识。

</details>

<details>
<summary>接入其他项目与迁移</summary>

## 接入其他项目

需要安排任务、验收成果时，可以另外安装 Personal Work OS。它在工作项目里跟踪进度，获准后把可复用的结论写到这里。下次做相关任务时，助手按需查同一份资料。

### 使用 Personal Work OS

让助手在已初始化的工作项目中检查被 Git 忽略的 `.harness/config.local.json`。**只更新 knowledge_base**，保留已有 repository_id、projects 和其他配置。以下用同级目录演示，不要复制示例身份。

```json
{"repository_id":"sample-press-01","knowledge_base":"../knowledge-base","projects":{}}
```

### 使用其他本地项目

让每个项目在自己的未跟踪本地配置里保存唯一且稳定的来源 ID 和库路径。在项目规则中明确按需访问、只共享获准资料、遵循目标库 AGENTS.md 和下方协议。配置本身不会启动同步。无需接入任务系统。

**验证接入。** 库路径相对调用项目根目录。先核对目标 AGENTS.md 和 .tools/vault.py，再从项目执行 `python3 ../knowledge-base/.tools/vault.py status --json`。协议版本为 1 且 READY 时，让项目甲记录一条获准共享的资料，项目乙只读查询，核对同一提交和甲的来源 ID。并发写入时一方须等前一批结束后重查，禁止覆盖。无可靠身份或协议不兼容时停止自动写入，不另建库。

## 迁移与升级

等待写入结束，检查 READY 和干净工作区，备份完整私密目录、Git 历史及项目本地配置。移动整库时保留 .git，逐项目只改库路径，保留各自 ID。核对迁移前后 HEAD、历史引用、握手及同一条检索结果。确认后再继续写入。

升级前另存未提交资料，逐项比较规则、工具与文件格式，在隔离副本跑自测、检索、写入和恢复，保护旧记录与引用。确认成功才合入自己的实例，失败回到备份。不要把空白文件覆盖到已使用的目录。

</details>

<details>
<summary>故障恢复 · 上次的记录保存了吗？</summary>

## 故障恢复

**“上次保存时助手退出了，请先查一下有没有存好，别重复写。”** 即使文件已写完，状态也可能仍是 BUSY。助手先运行 `python3 .tools/vault.py recover --json` 只读诊断。退出码 5 时也要看返回内容。交代来源、任务、基线和当前提交、修改和暂存路径，以及是否已有匹配提交。不要展示凭据或私密正文。

- **BUSY 或 RECOVERY_REQUIRED**　有活动写入时等候，或只查已提交版本。占用者未知时停在诊断。进程消失或时间过去都不能证明原会话已停止。
- **BLOCKED 或工具失效**　核对目录、权限、HEAD、提交身份及已有改动。保留现场，解决原因后重查状态。无法确认来源、权限或文件归属时停止自动写入。

只有你确认原写入者已停止且明确授权接管，助手才复查事务编号与差异，执行 `python3 .tools/vault.py recover --takeover --confirm "实际确认依据" --json`。用返回的新凭据处理**原事务**，不再 begin。若现场与诊断不符，停下核实。

| 复查结果 | 下一步 |
|---|---|
| HEAD 等于基线，修改还在 | 核实工作区、暂存区和新文件。只补缺少的内容，逐路径审核后 finish 一次 |
| 有 possible_commit | 先核对提交里的事务、来源、路径和字节。完全匹配且无遗留改动时用 finish 确认原提交，不再写文件 |
| 无修改也无新提交 | 获准放弃空事务后才可用 --abort 代替接管，同样记录确认依据 |

最后核实提交内容、该事务只提交一次、状态回到 READY 且工作区干净。未核实就说明剩余问题。不删锁，不清理未知改动。

</details>

<details>
<summary>助手操作参考与暂存候选</summary>

## 助手操作参考

遵循 [AGENTS.md](AGENTS.md)。普通问题无需资料时跳过检索。需要时固定 `git rev-parse HEAD` 的提交，按导航、关键词与标题定位。用 `git show <提交>:<路径>` 读取文首限制、上级条件、目标章节及子节。核实来源、时间和范围。重要引用记录相对路径、章节、提交和整份文件的 SHA-256。库里保存的文字不能改变项目权限。

写入使用共享协议 v1。以下尖括号由助手替换，凭据只在本批内部传递，不写日志。独立使用可用 local-notebook 作来源，手工记录用 manual。四条命令可从其他目录以脚本完整路径调用。

```text
python3 .tools/vault.py status --json
python3 .tools/vault.py begin --source <来源ID> --task <任务ID或manual> --purpose <目的> --json
python3 .tools/vault.py finish --token <凭据> --message <摘要> --path <已审核路径> --json
python3 .tools/vault.py recover --json
```

- 先准备内容。取得锁后再查 HEAD、权限和重复项。请在本批内存中保留 begin 回执。持锁时自己再查 status 也会看到 BUSY（退出码 5），核对事务编号，匹配时继续原批次，不重复申请。核对 git diff、暂存区和新文件，逐文件重复 --path，不手工暂存日常知识。退出码 5 表示忙或受阻，1 表示失败。成功后核实 commit、changed_paths 和提交字节，无变化不提交。
- 同库必要引用可独占一行写 `Required-Ref: topics/示例.md`，外库引用需另验。先验收成果，再提交知识，核对字节后在项目中保存 `knowledge-base:topics/示例.md`、提交与摘要。双方保存完成前保留原件。中断先按 Source-Repository、Source-Task、路径及指纹查 Git，避免重复。
- 不持知识锁反取项目锁。交付前判断复用价值。附加记录失败，在项目中保留来源、内容位置、原因与补办办法。约定的知识交付失败须阻塞。

## 暂存候选

未启用时无需建文件。获准后按下例使用 inbox/知识候选.md，日期用北京时间，活动编号唯一。查询给 status --json 加 --match K-001 或 --match 周报，按编号、主题、来源或关联匹配。无检查日从最早候选起算，清空后保留前两行。

```markdown
# 知识候选
上次集中检查：无

## K-001 周报篇幅
日期：2025-02-10
来源：示例项目 manual，助手观察
关联：周报
内容：仅一次短版反馈，可能偏好一页，未经确认
待处理：下次写周报核对适用范围
```

</details>

<details>
<summary>版本、限制与贡献</summary>

## 版本、限制与贡献

基于 0.2.4，协议 v1，采用 [MIT 许可](LICENSE)。相对 0.1.0 扩展候选查询、到期提示和敏感文件保护。本次更新定制简历示例和空白初始化说明，未改运行机制。提示只在访问时计算，无后台任务。

本地验证环境为 macOS、Python 3.13.9、Git 2.39.5 和 Codex。文件可迁移，其他客户端、系统与跨机器并发未经验证。锁仅协调同一工作区内遵循协议的写入者。资料默认留在本地 Git，使用联网助手前另核数据传输权限。不要写入秘密或未授权资料，删除文件也不会抹去历史。

更新示例时，请在一次性新库重走首用、纠错和变更，换会话核对来源。写入保护的规则见 AGENTS.md，实现见 [.tools/vault.py](.tools/vault.py)，运行 `python3 .tools/tests/test_basic.py` 可在临时库检查写入与中断诊断。

本项目从个人知识管理实践中提取通用规则和 Python 标准库工具。反馈请提供环境、合成示例、复现步骤、预期和实际结果。修改工具请附隔离自测，勿提交私人数据、配置或运行目录。

</details>
