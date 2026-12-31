# 文献查询skill

在 Codex 中发送以下消息安装。

    $skill-installer 请安装 https://github.com/yier1231/codex-skills/tree/main/skills/article-search-build-pdf

重启 Codex，新建对话并输入 `$article-search-build-pdf`。填写检索主题、目标篇数和起始年份。

Windows 桌面通过 PowerShell 打开中文窗口。脚本只收集参数，关闭窗口会取消任务。若客户端无法显示窗口，则由 Codex 在对话中收集参数。

Codex 按 SKILL.md 并行检索 PubMed、arXiv 和 Crossref，核对完整摘要和结论，制作按时间倒序、每篇单页的双语 PDF。运行需要网络访问、可用的原文和支持中文的 PDF 排版环境。安装本身不会授予付费文章访问权限。
