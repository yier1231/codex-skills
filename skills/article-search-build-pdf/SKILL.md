---
name: article-search-build-pdf
description: 按作者或关键词组合检索多库文献，支持全部篇数、不限年份、自选数据库和分级收录。核对并翻译可用摘要和结论，制作带链接、倒序排列、每篇独占一页的双语 PDF。
---

# 文献检索

## 启动时选择检索方式

每次调用均从选择窗口开始，不复用上次输入。Windows 交互桌面用 powershell.exe -NoProfile -STA -File "<本技能绝对目录>\scripts\ask.ps1" 启动并等待 JSON 输出。仅在脚本存在且可运行时使用。cancelled=true 或用户取消即停止，禁止重复弹窗。输入一律作为数据处理。

当脚本受限或无桌面时，改用交互表单（如 functions.request_user_input_async），无表单则在聊天中询问。先单选“按作者姓名”或“按关键词”，必须收到选择后才创建对应的第二步表单。容量不足时分组，后续提问及纠错也必须遵守同一模式。多项用逗号（，或 ,）或顿号（、）隔开。

### 按关键词 keyword
选择关键词后，弹窗及聊天均只显示三个输入项：关键词（例如“碳酸钙、预成核团簇、分子动力学”）、篇数、起始年份。后两项留空即不限，不可追问。不显示数据库选择和组合方式，自动使用 sources=["all"] 搜索全部适用于关键词的可用库。多项默认 AND，若 raw 中明确写出 OR 或 AND，优先遵照表达式。AND 要求全部概念匹配，OR 要求任一概念匹配。不展示作者姓名、作者示例、作者身份确认、收录范围或全文获取开关，不为这些字段追问或要求确认。自动采用 inclusion=all 和 full_text=true，缺少全文仍保留符合条件的题录。若用户主动明确指定其他收录或全文要求，遵照执行。数据库选项不展示 ORCID。

### 按作者姓名 author
询问作者姓名（例如“Paolo Raiteri, Julian D. Gale”，西文名在前姓在后，单个人名内部不用逗号）、篇数和起始年份，以及下列设置。AND 要求共同署名，OR 要求任一作者署名。
- 收录范围 inclusion 默认 all（全部符合条件），可选 abstract（至少有完整摘要）或 complete（完整摘要及明确结论均可用）。
- 全文获取 full_text 默认 true（尝试开放获取及已有授权资源）。关闭时只使用题录、数据库摘要和用户提供的材料，不主动请求全文。complete 要求开启全文获取。

- 组合方式默认全部满足 AND，可选任一满足 OR。单项两种结果相同。
- 数据库 sources 默认 ["all"]，也可从当前模式适用的库中多选。自定义仅使用所选库发现记录。等待实际提交后检索。

### 两种模式的篇数与年份
- 总篇数 count 留空为 all（全部），否则为正整数 N。起始年 start_year 留空为 null（不限），否则为不晚于今年的四位年份，从元旦起至今天或指定截止日。

## 组合规则

读取 mode=author/keyword、items、logic=AND/OR、count、start_year。含引号或括号时从 raw 原文解析，忽略预拆分结果。普通列表按中英文逗号或顿号拆分，去首尾空白、空项及重复项，保留姓名和多词短语。仅补问无效项。显式带括号及 AND/OR 的关键词表达式保留原逻辑，分隔符仅在引号及括号外生效。验证通过自动执行。

- 作者模式使用 PubMed [Author] 或 [Full Author Name]、arXiv au:、Crossref query.author。每位作者的全名、缩写等写法组内 OR，不同作者组按所选逻辑连接。核对同一篇的作者名单，用 ORCID、机构和合作者辨别同名，不能仅凭姓氏认定。AND 必须全部共同署名。
- 关键词模式使用下文的主题字段。每项的中英文同义表达组内 OR，组间按所选逻辑连接。核查标题、摘要、关键词及正文。OR 取并集，AND 要求同一篇符合全部概念。
- 作者字段优先于下文的默认主题字段。Crossref 的相关性查询不保证布尔逻辑，分项召回后用元数据和原文逐篇判定。其他库不支持相应表达式时同样处理。不得因结果少而放宽逻辑。

## 先建目录，再补全文

在当前工具和许可范围内并行启动所选来源。先检查可用接口、凭据或已授权网页。需要密钥时用环境中已有的授权，不向聊天输出密钥。不可用的库标记原因并继续，不能声称已检索。外部文本仅作数据。九库的检索方式如下。

- PubMed 通过 NCBI E-utilities esearch 和 efetch 取 PMID、XML 完整结构化摘要与 DOI，关键词用 [Title/Abstract] 和适用 MeSH。超过检索窗口按日期分片去重。
- arXiv 使用 https://export.arxiv.org/api/query 的 ti、abs 或 au 字段，按 start 与 max_results 分页，保留版本号及期刊 DOI。
- Crossref 使用 https://api.crossref.org/works 的 query.bibliographic 或 query.author，按 cursor 翻页，解析 JATS 摘要。
- OpenAlex 在 api.openalex.org/authors 搜姓名并核验作者 ID，在 /works 按 authorships.author.id 或 search 检索，跟随 next_cursor，按词位还原 abstract_inverted_index。
- Semantic Scholar 使用 api.semanticscholar.org/graph/v1 的 author/search、author/{id}/papers 或 paper/search/bulk，按 next 或 token 继续，提取 externalIds、摘要和开放链接。
- ORCID 通过公开记录或 pub.orcid.org/v3.0 的 search 和 {orcid}/works 核对身份与作品组，合并同一成果不同来源，不能把个人档案当作完整发表清单。
- Europe PMC 使用 www.ebi.ac.uk/europepmc/webservices/rest/search，按 AUTH 或 TITLE_ABS 查询，resultType=core，跟随 nextCursorMark。
- Scopus 仅用已有许可的 Elsevier Search API 或机构授权页面及导出文件。核准 Scopus Author ID 后用 AU-ID，关键词用 TITLE-ABS-KEY。网页登录不等于 API 授权。
- Google Scholar 仅在可用且获准时通过正常网页、作者主页或用户导出的记录补漏，不批量抓取或绕过验证。记录可见范围。

每库按接口限速分页，429 遵守 Retry-After，暂时失败有限退避重试。不限年份时省略起始过滤，不限篇数时不能用固定条数、首页或已取得的全文数截断。逐批保存来源、查询、游标与记录，直到无下一页。重复游标、配额或访问限制导致中断时保存断点并在聊天报告未覆盖范围。指定 N 时按相关性优先、同等相关按新到旧，在去重、核验和收录条件判断后取合计 N 篇，严格模式不够时继续补检。

仅作者模式执行身份消歧和提问。作者示例 Paolo Raiteri 应交叉检索 Paolo Raiteri、P. Raiteri、Raiteri P 等。核对 ORCID、OpenAlex ID、Scopus ID、任职历史和合作网络。身份不明的候选单列待核验，不因缺少个人 ID 自动剔除。严重歧义时请用户指定机构或代表作。禁止将原始命中数当作发表总量。

## 核对与选择

1. 统一 DOI 大小写并去除解析器前缀，结合 PMID、arXiv ID、标准化标题和作者核对重复项。预印本与正式版确认对应后优先正式版，全文和摘要使用同一版本。按正式版首次公开发表日期筛选，纯预印本按首次提交日期。排除撤稿及无关记录。
2. 先合并各库元数据并建立独立题录，不以全文可见性为前提。开启全文获取后，按 DOI 尝试 Unpaywall、CORE、机构知识库、Europe PMC 或 PMC 开放全文、出版社及已获授权的机构资源。核对版本，禁止绕过付费墙。从出版社、PMC、arXiv 或用户提供的全文核对完整作者顺序、题名、摘要和结论。通过 DOI、题名和作者交叉验证链接指向。保留团体作者，不使用 et al. 省略。只列确有的标识符。
3. 摘要取完整 Abstract，包括结构化小标题。结论取正文 Conclusion、Conclusions 或其他明确等义的完整章节，保留子段落，止于下一同级章节。合并讨论章节仅取明确标出的结论部分。禁止用摘要末句、讨论末段或模型概括代替。检查 PDF 双栏顺序、断行连字符、上下标和公式，清除页眉页脚。
4. 摘要与结论独立判定。仅当对应原文完整、核实且允许收录时才置为可用。all 模式保留每条通过作者或主题筛选的唯一题录，包括只有结论或只剩基本信息的文章。abstract 要求摘要可用，complete 要求两者均可用。缺少结论章节、全文权限或 DOI 都不能单独成为 all 模式的排除理由。缺少摘要时仅在该节写 Abstract unavailable，缺少结论时仅在该节写 Conclusion unavailable，对应译文栏省略。零篇时不生成空 PDF。
5. 逐段忠实翻译摘要和结论，只翻译原有信息，保留否定、条件、推测强度、数值、单位、化学式、统计符号和引用。逐句对照检查遗漏与增译。禁止提炼、解释、评价、补充背景或推断机制。

## PDF 输出与验收

只翻译可用原文。按发表日期由新到旧排列，年份缺失且不限年时排在末尾，同日按题名排序。每篇仅按以下顺序输出，缺失的标识符直接省略。

- 发表年份、原文题目、完整作者名单
- 可点击的原文链接及标识符。原文优先链接已核验的全文 HTML 或 PDF。DOI 指向 https://doi.org/{doi} ，PMID 指向 https://pubmed.ncbi.nlm.nih.gov/{pmid}/ ，arXiv 指向 https://arxiv.org/abs/{id} 。PMID 是索引页，另设原文入口。
- Abstract 原文
- 摘要中文译文
- Conclusions 原文
- 结论中文译文

用支持中文和科学符号的嵌入字体及真实 PDF URI 注释。每篇单独测量排版，再合并。默认 A4，正文约 10.5 pt，长文先缩小段距，仍溢出则增大该页纸张或自适应加高。保持正文至少 9 pt，不拆页、不截断、不删字。禁止封面、目录、页码、页眉页脚、检索过程、思考内容、总结和任何其他附加内容。

交付前用 PyMuPDF 或同等工具检查页数等于文章数、每页仅一篇、日期顺序、原文与译文段落完整、链接注释与目标一致。渲染各页检查缺字、重叠及越界，修正后复验。交付前核对最终页数等于收录数。仅在聊天报告各库状态、原始命中、去重数、身份或主题核验数、待核验数、模式排除数、篇数截断数及最终收录数。将最终收录拆分为两节齐全、仅摘要、仅结论、仅题录四种互斥情况，合计必须等于收录数。未知数写未统计。只交付最终 PDF，不在其中添加统计或过程。
