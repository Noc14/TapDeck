# TapDeck

**用手机上的一个数字，启动电脑上的一项任务。**

Windows 录制键盘和鼠标动作，也能登记本地 Python、BAT 和 CMD 文件。Android 端可查看电脑脚本，把任务绑定到 1–99 号数字键，或将常用的数字放到系统桌面。

[快速开始](#快速开始) · [数字键](#把外部任务绑定到数字键) · [连接指南](docs/CONNECT.md) · [构建与测试](docs/BUILD.md) · [安全说明](SECURITY.md) · [发布指南](PUBLISH.md)

![TapDeck 电脑端动作编辑器](docs/preview.png)

## 快速开始

1. 在本仓库的 **Releases** 下载 `TapDeck-6.0.0.exe` 和 `TapDeck-6.0.0.apk`。建议对照 `SHA256SUMS.txt` 校验。Windows 程序没有 Authenticode 签名。
2. 把 EXE 放在独立、可信、可写的目录。已有脚本的用户先退出旧版，备份后放到原有 `scripts` 文件夹旁。不要同时启动旧版。
3. 在 Android 8.0 或更高版本安装 APK。在电脑打开「手机直连」。同一 Wi-Fi 优先选普通 TCP 和局域网 IPv4，在手机取消勾选双向模式。异地可试公网 IPv6 双向直连，见[连接指南](docs/CONNECT.md)。
4. 在电脑开启直连，复制完整连接码到手机并点「配对并读取脚本」。不要分享连接码或含配对码的截图。
5. 在电脑点「新建脚本」，选择热键并录制。手机点刷新，点脚本名称查看动作，点「运行」启动。

电脑需要在线、保持解锁并运行 TapDeck。鼠标和键盘会作用于当前桌面，请先用空白文档测试。连接过程不需要注册或第三方中转。路由器和手机网络均可能限制异地访问。

## 把外部任务绑定到数字键

| 位置 | 操作 |
| --- | --- |
| Windows | 点「外部任务 → 添加任务」，选择可信的 `.py`、`.bat` 或 `.cmd` 文件。Python 任务还要确认本机的 `python.exe`，可以选项目虚拟环境。 |
| Windows | 核对文件和依赖，勾选授权。可先点「在电脑运行」，在底部状态栏和日志查看结果。 |
| Android | 打开「数字键 → 刷新电脑任务」，点空白数字，选择刚才添加的文件。 |
| Android 桌面 | 选择「添加到桌面」，或从系统小组件中添加 TapDeck 的「脚本数字键」。点一次即运行。 |
| 更换绑定 | 长按数字或点「设置」。双位数字使用「管理数字 · 10–99」。 |

初次测试可选 [hello.py](examples/hello.py)、[hello.bat](examples/hello.bat) 或 [hello.cmd](examples/hello.cmd)，均只在所在文件夹的 `tapdeck-demo.log` 追加一行。BAT 和 CMD 使用 Windows 自带的命令处理器。运行 Python 任务时，电脑必须已经安装所需的 Python 环境和依赖。

![](docs/tasks.png)

外部任务以脚本所在文件夹为工作目录，适合无需交互的任务。手机无法指定命令、路径或参数，不能编辑外部任务的源码。修改文件或替换解释器后，请在电脑重新添加、在手机刷新并重新绑定。停止只针对 TapDeck 直接启动的进程，脚本自行启动的子程序可能继续运行。

## 录制和编辑

- 每个录制脚本可设独立快捷键，例如 F6 和 F7。切换脚本会先释放前一个脚本按住的键。默认 F9 停止、F10 录制。「跳过开头等待」只影响首次启动。
- Windows 双击动作即可编辑。源码页支持 JSON5，Ctrl+S 保存。动作编辑会重写格式并保留上一版 `.bak`。脚本管理支持搜索、重命名、创建副本和归档。归档文件保存在 `scripts/archive`。
- Android 可编辑普通录制动作，点「应用」后再点「保存」才会写回电脑。含高级逻辑的脚本在手机上只读。电脑重命名脚本后请重新绑定数字键。
- 手机设置中有六个启动图标。自选图片会生成新的桌面快捷方式，系统应用列表保留所选的内置图标。

![录制脚本管理](docs/library.png)

[录制设置](docs/settings.png) · [脚本热键](docs/KeyDialog.png) · [新建脚本](docs/CreateDialog.png) · [编辑动作](docs/StepDialog.png)

## 开源与致谢

Windows 端基于 [taojy123/KeymouseGo v5.2.1](https://github.com/taojy123/KeymouseGo/releases/tag/v5.2.1)，TapDeck 是独立维护的衍生版本。Android 客户端以 Java 编写。按 [GPL-2.0](LICENSE) 提供，详见 [NOTICE](NOTICE.md)。欢迎提交经过脱敏的复现步骤和改进建议。
