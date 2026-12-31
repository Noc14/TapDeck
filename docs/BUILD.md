# 构建与测试

在 Windows x64 上使用 PowerShell 7。以下命令从项目根目录运行。签名材料只放在本机私有目录中。

## Windows

使用 CPython 3.10 和 [KeymouseGo 5.2.1 的原始 Windows EXE](https://github.com/taojy123/KeymouseGo/releases/tag/v5.2.1)。构建器验证 SHA-256，再将 desktop 中的功能模块编译到应用启动序列并替换图标。它复用上游已打包的 Python、Qt 和录制引擎，无需旧版 TapDeck。不要直接运行单个 desktop 模块。

```powershell
./tools/fetch-base.ps1
$base = 'build-upstream/KeymouseGo_v5.2.1_win.exe'
py -3.10 desktop/build.py $base TapDeck-6.0.0.exe
```

如果 GitHub API 限流，可自行下载上游 Windows EXE 保存到上述路径。原始文件应为 `cc11d0ed3aae4a8ad5782386e4746cc7ce611535bc7e5b98b75eacd4b2e88f43`。不要关闭校验。上游源代码固定在 [7a4bcce](https://github.com/taojy123/KeymouseGo/commit/7a4bccee0f1692be722bdfb2f6372d68a8cdddba)。随发布附带的 Source.zip 包含上游项目与本项目两棵目录树。上游的原始构建见其 README、buildcmd.txt 和依赖清单。自行从上游源码构建的二进制文件可能与发布版不同，默认构建器仅接受指定原版。

## Android

使用 JDK 17、Android SDK Platform 35 和 Build Tools 35.0.1。设置 `JAVA_HOME` 与 `ANDROID_HOME` 后运行以下命令。

```powershell
./android/build.ps1 -Keys "$HOME/.tapdeck-signing" -Build build-android
```

首次使用会生成签名文件和密码。二者请离线加密备份，禁止上传到公开仓库。请始终使用同一签名进行后续升级。自行生成的签名不能覆盖安装官方签名的 APK。需要清洁构建时指定新的 `-Build` 目录。CI 使用临时签名，产物仅作测试。

## 自动测试

```powershell
$python = py -3.10 -c "import sys; print(sys.executable)"
./tools/test.ps1 -Base $base -Python $python -Java $env:JAVA_HOME
```

测试使用新的 build-tests 目录，模拟录制和键盘事件，关闭键鼠钩子。在这个目录中使用真正的 Python、BAT 和 CMD 示例验证任务结果，创建临时的本地回环监听，并在 Java 和 Windows 实现之间传递测试数据。固定的测试密钥和示例设备 ID 只用于测试。禁止把测试版 Test.exe 当成正式版发布。

发布前请在实际 Android 设备上补测配对、数字键绑定、1×1 小组件、停止和换网。模拟丢包、乱序与重放的测试不能验证移动网络连通性。
