# FlashLite

FlashLite 是面向 Windows x64 的桌面启动器。本仓库提供桌面版源码快照。要直接运行程序，请从 [下载页](https://github.com/uchiha-kiri/flashlite-releases/releases/latest) 获取完整版或录制版。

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
