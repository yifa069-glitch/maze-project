# 迷宫探险提交校验

2026 年 12 月 26 日的正式提交包为**自动配置依赖的源码版（无 EXE）**，ZIP 大小为 29,019,797 字节。包内共 64 个文件，包含 37 页报告（Word 和 PDF）、完整的 maze_project 项目目录、绘图笔记本、配图和校验材料。

| 核验对象 | SHA-256 |
| --- | --- |
| 原始 ZIP | `2C6F1D0A4A0A5B4D17D1A361A97EEF2CF6EA02BDDB521EDB777D174AF05B9AD4` |
| 公钥指纹（DER SubjectPublicKeyInfo） | `C220453DC08DB608D50086180F4D27AC332302BF8A4880C8D6D8F175FB0813F4` |
| 签名清单（verify/manifest.json） | `3E5C0BB8AD30F307B0AA000C0A13750882653940983624374197D3F296EEA4C1` |

在 ZIP 所在文件夹打开 PowerShell，运行以下命令并输入文件名（含扩展名）。

```powershell
$file = Read-Host 'ZIP 文件名'
Get-FileHash -Algorithm SHA256 -LiteralPath $file
```

确认来源并核对 ZIP 后，将文件完整解压到空目录。在创建虚拟环境或运行项目前，双击“文件完整性校验.cmd”。脚本使用 RSA-3072、PKCS#1 v1.5 和 SHA-256 验证清单签名，并核对 59 个提交文件和 3 个辅助文件。另有清单与签名本身，共计 64 个文件。在 Windows 安装带 Tkinter 和 pip 的 64 位 Python 3.11 后，双击 `maze_project/启动体感迷宫.cmd`。首次运行需联网，脚本会在当前用户目录创建专用虚拟环境、安装依赖并检查 OpenCV 和 MediaPipe。后续启动复用该环境，不在提交包中写入依赖。运行 `启动体感迷宫.cmd --check` 可单独检查环境。

重新压缩可能改变 ZIP 哈希。若校验值不一致，请先核实来源。[手动安装依赖的旧版](https://github.com/yifa069-glitch/maze-project/blob/e1ec999/SUBMISSION-SHA256.md)保留在提交历史中。
