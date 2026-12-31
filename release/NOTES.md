## TapDeck 6.0.0

让 Android 手机变成 Windows 的数字快捷键盘。录制脚本和电脑端授权的 Python、BAT、CMD 任务均可绑定到数字键和 1×1 桌面小组件。

- Windows 和 Android 统一采用深色界面。脚本管理支持搜索、重命名、复制、归档。
- 可在两端查看和编辑普通录制动作。外部文件和解释器只在 Windows 指定。
- 保留 IPv6 双向直连和普通 TCP 模式，无中转服务。异地可达性受实际网络限制。

### 安装

Windows 下载 `TapDeck-6.0.0.exe`，放在独立、可信且可写的目录。旧用户先退出 5.x，备份后放到原 `scripts` 文件夹旁。Android 8+ 安装 `TapDeck-6.0.0.apk`。APK 沿用旧版签名。EXE 未做 Authenticode 签名，请核对 `SHA256SUMS.txt`。

先用 examples 中的示例验证。脚本以当前账户权限运行，独立子进程可能继续存在。切勿分享配对码。文件或解释器变化后需要重新授权并绑定。

基于 KeymouseGo v5.2.1，随附 TapDeck 修改源码及上游代码。详见项目 README、SECURITY 和 LICENSE。
