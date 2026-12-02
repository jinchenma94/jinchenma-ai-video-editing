# 飞书与本地审稿

只在用户选择飞书后使用其已接入的文档工具。确认目标文件夹或知识库节点，用本期本地待审稿创建子文档。保留片段标题、分隔线、编号、删除线和疑问标记。回读核对位置、内容和链接，再把 URL 保存到工程 edit.json 的 review_doc_url。续作或重试先核对该链接，复用同一篇。

使用已登录的 lark-cli 时，可在本地稿所在目录执行以下命令。parent 是用户指定的文件夹或 Wiki 节点 token；doc 是创建后得到的文档链接。具体参数可用各命令的 --help 核对。

```sh
lark-cli docs +create --parent-token "$parent" --title "$title" --doc-format markdown --content @口播逐字稿-待审.md
lark-cli docs +fetch --doc "$doc" --doc-format markdown
lark-cli docs +update --doc "$doc" --command append --doc-format markdown --content @动效剪辑脚本.md
```

用户说改好了，回读最新正文，只将逐字稿片段同步到 edit.json 指定的本地稿。保留原稿副本，核对删除线、编号和段落归属，剔除文档标题、评论、审核说明及「动效剪辑脚本」以后的内容；只把正文交给 cut。追加表格后回读核对行列；实际工具的 Markdown 表格导入若丢失结构，使用文档工具原生表格。用户在表中补的附件存进本项目，核对素材和行的对应关系。

选本地时直接编辑待审 Markdown，动效另存本项目的「动效剪辑脚本.md」。素材栏填项目文件路径。飞书写入失败时保留本地稿并说明现状；若用户已经在云端改过而最新版读不到，先请用户导出或提供最新稿，避免用旧稿开剪。
