# 迷宫探险提交校验

本记录仅适用于 2026 年 12 月 23 日的 Git 与分页修订版（37 页，含第二章第（6）节及表 2.5），共 154,449,207 字节。GitHub 源码下载包和单独发布的 EXE 有各自的校验值。

| 核验对象 | SHA-256 |
| --- | --- |
| 原始 ZIP | `C0D612880D383B0A1F61AD84CB63F7D39375C068BA4955872B1DAF96618C656B` |
| 公钥指纹（DER SubjectPublicKeyInfo） | `C220453DC08DB608D50086180F4D27AC332302BF8A4880C8D6D8F175FB0813F4` |
| 签名清单（verify/manifest.json） | `D5F6EF5A08544B6B1E18AC530D8196D410198C80030BA1B7AF29BBBB9193EFC4` |

请在运行包内程序前，在 ZIP 所在文件夹打开 PowerShell，执行以下命令。按提示输入收到的 ZIP 文件名（含扩展名）。

```powershell
$file = Read-Host 'ZIP 文件名'
Get-FileHash -Algorithm SHA256 -LiteralPath $file
```

核对 ZIP 哈希后，完整解压至空目录，双击“文件完整性校验.cmd”。它使用 RSA-3072 PKCS#1 v1.5 和 SHA-256 验证清单签名，逐项核对 60 个提交文件、校验程序、公钥和说明。请在运行项目或编辑文档之前校验。

重新压缩可能改变 ZIP 哈希。若结果不符，请先核实来源。历史记录包括[表 7.2 的 34 页测试样本](https://github.com/yifa069-glitch/maze-project/blob/4d7dafd/SUBMISSION-SHA256.md)和[上一份 37 页签名包](https://github.com/yifa069-glitch/maze-project/blob/21dc7a7/SUBMISSION-SHA256.md)。请用本页上方的校验值核对本次提交包。
