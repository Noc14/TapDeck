# 发布 TapDeck 6.0.0

## 推荐流程

1. 新建空的 GitHub 仓库，例如 `TapDeck`。把解压后的项目根目录提交到默认分支。仓库首页应直接显示 README.md 和 desktop、android、tools 等目录。请确保隐藏目录 `.github/workflows` 也已上传。不要提交使用中的电脑程序目录。
2. 在 GitHub 的 **Actions → Prepare TapDeck draft → Run workflow** 选择默认分支。这会按固定提交获取 KeymouseGo 上游源码，把它与清单中的 TapDeck 源文件一起打包。成功后只创建 `v6.0.0` 草稿，并添加说明、完整源码包和校验清单。该工作流需要仓库允许 Actions 写入 Releases。
3. 在 **Releases** 编辑草稿，附上本次提供的 `TapDeck-6.0.0.exe` 和 `TapDeck-6.0.0.apk`。核对下表的四个附件及校验值。不要将 CI 临时签名的 APK 用于发布。
4. 先在自己的手机和电脑上测试。确认上游署名、许可证、下载文件和源码齐全后点击 **Publish release**。检查并开启仓库的私密漏洞报告功能。

| 发布附件 | 来源 |
| --- | --- |
| `TapDeck-6.0.0.exe` | 对应的 Windows 正式版 |
| `TapDeck-6.0.0.apk` | 同签名 Android 正式版 |
| `TapDeck-6.0.0-Source.zip` | 工作流自动组合上游代码与本仓库源码 |
| `SHA256SUMS.txt` | 工作流从 release 目录附加，包含上述两个安装包的 SHA-256 |

## 手动方式

如果仓库不能运行 Actions，使用 PowerShell 7 在仓库根目录执行下列命令。它只生成本地源码压缩包，不上传内容。

```powershell
./tools/bundle-source.ps1 -OutputFile "$PWD/TapDeck-6.0.0-Source.zip"
```

自行创建 Release，标题使用 **TapDeck 6.0.0**，标签使用 **v6.0.0**。复制 [release/NOTES.md](release/NOTES.md) 的正文，上传表中的四个附件。不要只上传 EXE 或把仓库自动生成的源码 ZIP 当成含上游代码的 Source.zip。如果上游下载失败，请等待恢复或在可连接 GitHub 的机器上重新运行。

## 核对安装包

在两个安装包所在目录运行以下命令，对照 [SHA256SUMS.txt](release/SHA256SUMS.txt)。

```powershell
Get-FileHash -Algorithm SHA256 TapDeck-6.0.0.exe,TapDeck-6.0.0.apk
```

后续若更改源码或自行构建，请同步更新版本、发布说明、校验值和 `release/source-files.txt`。签名密钥、密码文件、个人脚本和配对材料不属于发布附件。

**建议仓库简介**　Windows 键鼠录制与 Android 数字快捷键盘，支持电脑端授权的 Python、BAT 和 CMD 任务及无中转直连。

**建议 Topics**　windows、android、automation、hotkeys、macros、widget、python、pyside6
