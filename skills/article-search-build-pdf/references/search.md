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
