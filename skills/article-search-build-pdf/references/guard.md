# 缺项补查和反查

在私有任务目录用 UTF-8 JSON 数组 records.json 保存唯一文章，按批次隔离。脚本只依赖 Python 3.10+、lxml、PyMuPDF。缺依赖时用可用环境安装，若不可用用等效解析并说明。不要把下列文件当成附件。路径 P 代指本技能 scripts/field_guard.py。

每篇包含 title、year、journal（全称）、authors（按排版的完整字符串）、doi（裸 DOI）、pmid、pmcid、version、links（最终可点击的目标 URL 列表）。缺字段可省。abstract、conclusion 为已核实可收录原文，译文加 _zh。缺失留空，不把占位符或截断片段当原文。public_urls 最多两个已核验同版公开 HTTPS 全文链接，禁用含凭据、临时签名或私网链接。attempted 列出本次已查过的 crossref、epmc、xml、doi、public0、public1，避免重复。用户禁止访问全文时逐条设 full_text=false，不提供全文链接作补查，不运行正文浏览器补查。

1. 在独占目录执行 python P probe records.json。输出文件会在同目录覆盖，先保留原始记录。ready.json 是已有内容和缓存命中的集合。首次缺摘要时依次尝试 Crossref、Europe PMC，必要时用 Europe PMC 解析 PMCID；缺字段才试 XML、DOI 落地页和公开备选页。只在内存处理 PDF。每批只跑一次 probe，随后只跑离线 queue。脚本不把候选自动当成已核验原文。
2. 程序合并 review.json 中的 candidates 至 ready.json 对应零基 row，先核对同版、章节边界、段落完整性及使用许可，仅合并核验通过的字段，记录来源。结构化 XML 可程序核验。摘要内的结论小节、目录、参考文献、登录提示、节选、截断或跨栏乱序均不得作为正文结论。对疑似项只读必要片段。拒绝候选仍需补查。来源失败信息留在本地，不展示原始响应。
3. 运行 python P queue ready.json 刷新 browser.json。仅处理其中 missing 字段。先按 DOI/PMID 匹配已有授权的 PubMed、OpenAlex、Semantic Scholar 或其他已选库数据；无 DOI 用已核对的 PMID、题名与作者定位。仍缺才用可用浏览器打开 DOI 或已核验的原文页，等章节加载，展开必要内容，仅取目标标题至下一同级标题。若两项均缺只开一次；成功就停止该项。无权限时尝试一个尚未使用的同版开放来源。每来源至多一次临时失败重试，遇限速遵守 Retry-After，禁止反复开页或绕过验证。若浏览器不可用、无权限、无独立章节或无法收录，记录真实原因到 abstract_reason 或 conclusion_reason，区分“未核验”和“确实不存在”。不得仅因单库无结果放弃。不永久缓存失败。
4. 将核实后的入选记录按排版顺序存 final.json，运行 python P queue final.json。只读本轮 translate.json，每个对象只翻译一次，按 field 和 rows 回填 ready.json 的对应 _zh，保留段落。若原文变更，先删除对应旧译文及其 _hash；切勿复用其他版本。运行 python P queue ready.json，要求 translate.json 为空。queue 不联网，任何未解决的缺失都要有原因。只传译文和必要判断给模型，不回显整批源数据。
5. 从最终 ready.json 生成 PDF，运行 python P audit ready.json result.pdf。退出码 0 才算自动通过。issues.json 为一基页码与字段，0 表示总页数错误。逐页核对原文、译文、题名、作者、年、刊、DOI、链接和边界。只重排或补译问题页再复验。因字形映射、提取顺序等误报时定向目检，记录差异。程序不判定翻译的语义忠实度或所有视觉遮挡。缺失占位语使用 Abstract unavailable 和 Conclusion unavailable。
6. 默认仅使用任务目录 fields.sqlite 缓存；有可持续使用的同用户私人存储且内容许可允许时，probe 和 queue 统一追加 --cache "<私有路径>/fields.sqlite" 跨轮复用。不得跨账户共享。禁止缓存的文章设 cache=false。原文按标识符、标题、年份和版本保存，30 天后重新获取，发现修订设 refresh=true 并清除失效字段。译文按原文哈希复用。无需调用外部翻译服务。

## 增量核验与防漏（强制）

- 新检索照常询问。明确复核既有 PDF 时沿用原篇目，不重跑发现流程。用本地脚本批量处理，按 DOI 或稳定编号、版本、章节缓存来源、许可范围内的必要响应片段、目标章节、文本哈希、译文及核验结果。每次记录失败原因。版本和文本未变且核验通过则复用，来源变更、符号冲突或内容截断须回查，禁止空值、片段或失败覆盖有效数据。

- 优先本地去重、解析和比对。仅向模型提供异常编号、必要上下文及新增或变更的待译段落；不回传整批响应、全文、重复译文或日志。逐页渲染后批量检测，缩略图总览，异常页局部放大。不得为省额度减少检索范围、核验项目或删减原文。

- 摘要和结论独立核验，付费全文不妨碍查公开摘要。缺项先查缓存，再按需查出版社 DOI 页、Crossref JATS、OpenAlex、PubMed、Europe PMC、Semantic Scholar、机构库、开放 PDF 和授权浏览器；无 DOI 用题名及作者。遵守选库与用户明确的全文访问限制。核实完整且允许收录即停止该节补查。超时有限退避，429 遵守 Retry-After，TLS 或 403 换正常浏览器或可靠来源，不绕过限制。解析失败回看原始响应。原文可用而缺译文必须补译，禁止按译文键或文件存在性判缺。严格模式排除前也须补查。

### 成品反查（强制）

从最终 PDF 逐页按编号比对原文、译文和链接，扫描两种 unavailable、空节和缺段。每个缺项必须二次核验原始记录及 DOI 或替代来源，可复用本轮已完成的独立核验凭据，不重复请求同一未变来源。仅当所有适用渠道均无法核实可收录原文时才保留缺失标记。已有原文未收录、待译、缺少核验记录或提取失败未经人工复核均不得通过。补齐后仅重排受影响页，重新合并并全量复验。以成品重算四类统计，聊天区分访问受限、未核实与确无章节。
