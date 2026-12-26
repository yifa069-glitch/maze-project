# 迷宫探险提交校验

2026 年 12 月 26 日的正式提交包为**完整源码版（无 EXE）**，ZIP 大小为 29,018,138 字节。包内共 64 个文件，包含 37 页报告（Word 和 PDF）、完整的 maze_project 项目目录、绘图笔记本、配图和校验材料。

| 核验对象 | SHA-256 |
| --- | --- |
| 原始 ZIP | `6F125BE6F38E401ADC733E92C61B1744D6393191A1AC5FAFB3775003881EEF72` |
| 公钥指纹（DER SubjectPublicKeyInfo） | `C220453DC08DB608D50086180F4D27AC332302BF8A4880C8D6D8F175FB0813F4` |
| 签名清单（verify/manifest.json） | `C0762C30117860C16AB55CC3ADC95149A10AA18A9686CF550EE8779582E45140` |

在 ZIP 所在文件夹打开 PowerShell，运行以下命令并输入文件名（含扩展名）。

```powershell
$file = Read-Host 'ZIP 文件名'
Get-FileHash -Algorithm SHA256 -LiteralPath $file
```

确认来源并核对 ZIP 后，将文件完整解压到空目录。在创建虚拟环境或运行项目前，双击“文件完整性校验.cmd”。脚本使用 RSA-3072、PKCS#1 v1.5 和 SHA-256 验证清单签名，并核对 59 个提交文件和 3 个辅助文件。另有清单与签名本身，共计 64 个文件。源码入口为 `maze_project/main.py`，安装和运行步骤见该目录中的 README.md。

重新压缩可能改变 ZIP 哈希。若结果不一致，请先核实来源。包内说明引用的[含 EXE 打印版](https://github.com/yifa069-glitch/maze-project/blob/d49f3d9/SUBMISSION-SHA256.md)为历史记录，公钥指纹沿用，ZIP 和清单校验值以本页为准。
