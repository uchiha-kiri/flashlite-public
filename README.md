# FlashLite

FlashLite 是面向 Windows x64 的桌面启动器。请在 [最新版本](https://github.com/uchiha-kiri/flashlite-public/releases/latest) 的 Assets 中下载以 `FlashLite-full-` 开头的 ZIP，解压后运行 `FlashLite\FlashLite.exe`。只需键鼠录制时，可下载 [录制版](https://github.com/uchiha-kiri/flashlite-releases/releases/download/v2026.12.26/FlashLite-recorder-20261226-themes.zip)。

[更新记录](CHANGELOG.md) · [全部版本](https://github.com/uchiha-kiri/flashlite-public/releases) · [历史下载](https://github.com/uchiha-kiri/flashlite-releases/releases)

## 源码导览

| 目录 | 内容 |
| --- | --- |
| `src/` | 主窗口、账号管理、素材缓存、按键录制与战斗回放 |
| `src/automation/` | 日常助手、课程表、组队和商店设置 |
| `assets/` | 首页、阵容工具和界面脚本 |
| `build/native-daily/` 和 `build/native-gates/` | 游戏适配逻辑、模块校验和离线测试工具 |
| `tests/` | 单元测试、集成检查和测试样例 |
| `licenses/` | 第三方组件的来源记录和许可说明 |

## 构建与测试范围

此快照不含运行时、游戏资源、主题图片、编译后的 SWF、私有构建依赖和签名密钥。仅克隆本仓库无法直接构建完整发行包。依赖主题图片或游戏模块的集成测试需要另行准备这些文件。

在 Windows 上使用 Python 3.11，可从仓库根目录运行以下独立测试。

```powershell
python -B -m unittest discover -s tests -p test_account_settings_transfer.py
```

## 权利说明

本仓库公开源码供查阅。作者未为自有代码授予开源许可。第三方代码及相关内容的权利归各自权利人所有，适用各自的许可条款。
