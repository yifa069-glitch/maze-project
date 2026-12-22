# 迷宫探险提交校验

本记录仅适用于 2026 年 12 月 22 日的报告修订版签名提交包，共 154,406,548 字节。GitHub 源码下载包和单独发布的 EXE 有各自的校验值。

| 核验对象 | SHA-256 |
| --- | --- |
| 原始 ZIP | `7DAE42D5333C348290AA8E91B58F9E4986106A2F6F4297BA2211715DC37E633B` |
| 公钥指纹（DER SubjectPublicKeyInfo） | `C220453DC08DB608D50086180F4D27AC332302BF8A4880C8D6D8F175FB0813F4` |
| 签名清单（verify/manifest.json） | `DCF1AE06B590BFA8FCA2EA23A441463010F1DAD4E0B09ABEA94A49CEEAF20CA0` |

请在运行包内程序前，在 ZIP 所在文件夹打开 PowerShell，执行以下命令。若文件已改名，请替换文件名。

```powershell
Get-FileHash -Algorithm SHA256 -LiteralPath '.\迷宫探险_Python编程基础实验_正式提交版_已签名.zip'
```

核对 ZIP 哈希后，完整解压至空目录，双击“文件完整性校验.cmd”。它使用 RSA-3072 PKCS#1 v1.5 和 SHA-256 验证清单签名，逐项核对 60 个提交文件、校验程序、公钥和说明。请在运行项目或编辑文档之前校验。

重新压缩会改变 ZIP 哈希。若结果不符，请先核实原始文件来源。
