# csv-encoding-doctor

[中文](#中文文档) | [English](#english-documentation)

---

## 中文文档

### 这个项目是什么

`csv-encoding-doctor` 是一个给 AI 助手（QwenPaw、AgentScope 等）使用的 Skill，同时附带一个可以直接运行的 Python 脚本。它专门解决 CSV/TSV 文件「打开是乱码、列对不上、分隔符不对」的问题。

你可以把它理解成一个「CSV 体检工具」：先告诉你这个文件是什么编码、用了什么分隔符、有多少行多少列、哪些行列数不对，再按你的确认把它安全地另存为 UTF-8 新文件。

### 为什么需要它

CSV 是一种很常见的表格文本格式，但它在中文环境里经常出问题：

- **编码不一致**：中文 Windows 上的 Excel 保存 CSV 时常用 GBK/GB18030；很多程序默认按 UTF-8 读取，于是「姓名」变成「濮撳悕」之类的乱码。
- **BOM 问题**：有些文件开头带 UTF-8 BOM（三个看不见的字节）。某些工具会把第一列表头读成 `\ufeff姓名`，看起来像多了一个奇怪字符。
- **分隔符不对**：有些系统用分号 `;` 或制表符 `\t` 分隔，而不是逗号 `,`。如果直接按逗号读，整行会被当成一列。
- **列数不齐**：某一行少一列、多一列，肉眼很难发现，导入数据库或表格时才报错。
- **靠猜不可靠**：直接让 AI 猜「这是 GBK 还是 UTF-8」容易猜错，而且没有可复核的报告。

这个 Skill 会把这些检查变成可重复的步骤，并给出一份看得懂的报告。

### 它做什么

1. 检测文件开头有没有 BOM。
2. 尝试多种编码：ASCII、UTF-8、UTF-8 BOM、GB18030/GBK、Big5、UTF-16、Latin-1（兜底），并按可读性打分。
3. 自动判断分隔符：逗号 `,`、制表符 `\t`、分号 `;`、竖线 `|`。
4. 解析 CSV/TSV，报告行数、列数、表头、空行，以及列数与首行不一致的行。
5. 打印前几行预览和警告。
6. 可选：把文件转成新的 UTF-8 或 UTF-8 BOM 文件，也可以改输出分隔符。

### 它不做什么

- **不会修改原文件**。默认只读；转换时也只写新文件，并且拒绝覆盖已经存在的输出文件。
- **不处理 `.xlsx`/`.xls` 二进制工作簿**。那是表格工具的工作；本工具只处理 CSV/TSV 这类文本表格。
- **不联网、不上传、不收集数据**。
- **不保证编码判断 100% 正确**。UTF-8 和 GB18030 有时都能解码同一段字节，Big5 和 GB18030 也可能都解码成功；所以它会给预览，并允许你用 `--encoding` 手动指定。
- **不做数据清洗**：不去重、不校验业务规则、不计算公式、不修复错误数据。
- **不解析 Excel 公式、合并单元格、样式**。

### 适合谁

- 拿到 CSV 文件打开是乱码的人。
- 需要把 GBK/GB18030 CSV 转成 UTF-8 的人。
- 需要把分号/制表符分隔的 CSV 转成标准逗号分隔的人。
- 用 QwenPaw/AgentScope 的 AI 助手处理本地 CSV 的人。
- 想在 CI 或批处理里检查 CSV 结构的人。

### 在 QwenPaw / AgentScope 里使用

1. 在 AgentScope Platform 的 Skill 广场打开 `csv-encoding-doctor` 页面，按平台提示安装到 QwenPaw（也可以把本仓库打包成 zip 上传到 Skill 市场）。
2. 确认 Skill 已经启用。
3. 直接对 AI 助手说：
   - 「帮我检查这个 CSV 为什么乱码：/path/to/file.csv」
   - 「这个 CSV 是 GBK 吗？帮我转成 UTF-8」
   - 「检查这个 CSV 的分隔符和列数」
   - 「把这份分号分隔的 CSV 转成逗号分隔的 UTF-8」
4. AI 会先运行只读诊断，把报告给你看；你确认输出路径后，它才会写新文件。
5. 如果你不知道文件路径：macOS 可以把文件拖进终端窗口；Windows 可以右键文件 →「复制文件地址」（不同 Windows 版本文字略有不同）。

> 不同 AI 助手的措辞可能不同，但都会读取本 Skill 的说明并按步骤执行。

### 不想用 AI，直接运行脚本（零基础）

#### 第一步：准备 Python

本脚本只需要 Python，不需要安装任何第三方库。

- 检查是否已安装：
  - macOS/Linux：打开终端，输入 `python3 --version`
  - Windows：打开 PowerShell，输入 `py --version` 或 `python --version`
- 如果提示找不到命令，请到 [python.org](https://www.python.org/downloads/) 下载安装 Python。建议安装 Python 3.11 或更高版本（3.10 也可以运行本脚本）。
- Windows 安装时请勾选「Add Python to PATH」。

#### 第二步：打开终端

- **macOS**：打开「终端」（Terminal）。可以在「应用程序 → 实用工具」里找到，也可以用 Spotlight 搜索「终端」。
- **Windows**：打开「PowerShell」或「命令提示符」。
- **Linux**：打开 Terminal。

#### 第三步：进入项目文件夹

先把你下载的仓库解压到一个你找得到的位置，例如 `Downloads/csv-encoding-doctor`。

```bash
cd "/path/to/csv-encoding-doctor"
```

说明：

- `cd` 是「切换当前文件夹」。
- 路径有空格时，建议用英文双引号包起来。
- Windows 示例：

```powershell
cd "C:\Users\你的用户名\Downloads\csv-encoding-doctor"
```

#### 第四步：运行只读诊断

```bash
python3 scripts/csv_encoding_doctor.py "/path/to/your-file.csv"
```

Windows 示例：

```powershell
py scripts\csv_encoding_doctor.py "C:\Users\你的用户名\Downloads\your-file.csv"
```

这一步**不会修改文件**，只会打印报告。

#### 第五步：看懂报告

报告里的每一行含义如下：

| 报告行 | 含义 |
| --- | --- |
| 文件 | 你传入的文件路径 |
| 大小 | 文件字节数 |
| BOM | 有没有 BOM；BOM 是文件开头的隐藏标记，用来提示编码 |
| 编码 | 脚本选择的编码，括号里是更容易读的名字 |
| 分隔符 | `comma` 逗号、`tab` 制表符、`semicolon` 分号、`pipe` 竖线；括号里是实际字符 |
| 行数 / 列数 | 解析出的总行数（含表头）和首行列数 |
| 表头 | 第一行内容 |
| 列数不一致的行 | 第几行、实际几列、期望几列 |
| 空行 | 空行的行号 |
| 预览 | 前几行内容（默认 3 行） |
| 警告 | 例如「多个编码都能解码」「文件是纯 ASCII」「未检测到分隔符」 |

#### 示例：一个 GBK 编码、分号分隔的文件

假设你有一个文件 `sample-gbk.csv`，在 Excel 里内容是这样的：

```text
姓名;城市;备注
张三;北京;测试
李四;上海;正常
```

它实际是以 GBK 编码保存的。运行：

```bash
python3 scripts/csv_encoding_doctor.py "sample-gbk.csv"
```

你会看到类似下面的输出：

```text
文件: sample-gbk.csv
大小: 45 bytes
BOM: 无
编码: gb18030 (GB18030 / GBK)
分隔符: semicolon (';')
行数: 3，列数: 3
表头: 姓名 | 城市 | 备注
预览（前几行）:
  姓名 | 城市 | 备注
  张三 | 北京 | 测试
  李四 | 上海 | 正常
```

这说明脚本判断它是 GB18030/GBK 编码，分隔符是分号，表头有 3 列，三行数据都能正常显示。

#### 第六步：转换成 UTF-8 新文件

确认报告没问题后，运行：

```bash
python3 scripts/csv_encoding_doctor.py "sample-gbk.csv" --write-utf8 "sample-gbk.utf8.csv"
```

这会做三件事：

1. 读取 `sample-gbk.csv`；
2. 按检测到的编码解码；
3. 把结果写入新文件 `sample-gbk.utf8.csv`，编码为 UTF-8。

原文件 `sample-gbk.csv` 不会被改动。如果 `sample-gbk.utf8.csv` 已经存在，脚本会拒绝覆盖，你需要换一个输出文件名。

再检查一下新文件：

```bash
python3 scripts/csv_encoding_doctor.py "sample-gbk.utf8.csv"
```

应该看到「编码: utf-8」。

#### 其他常用参数

- 输出带 BOM 的 UTF-8（某些 Excel 版本需要）：

  ```bash
  python3 scripts/csv_encoding_doctor.py "sample-gbk.csv" --write-utf8-bom "sample-gbk.utf8-bom.csv"
  ```

- 转换时把分隔符改成逗号：

  ```bash
  python3 scripts/csv_encoding_doctor.py "sample-gbk.csv" --write-utf8 "sample-gbk.comma.csv" --out-delimiter ","
  ```

- 手动指定编码（自动判断不对时）：

  ```bash
  python3 scripts/csv_encoding_doctor.py "sample-gbk.csv" --encoding gb18030
  ```

- 手动指定分隔符：

  ```bash
  python3 scripts/csv_encoding_doctor.py "sample-gbk.csv" --delimiter ";"
  ```

- 输出 JSON（方便脚本或 CI 使用）：

  ```bash
  python3 scripts/csv_encoding_doctor.py "sample-gbk.csv" --json
  ```

- 只看前 5 行预览：

  ```bash
  python3 scripts/csv_encoding_doctor.py "sample-gbk.csv" --preview 5
  ```

#### 常见错误与解决办法

| 现象 | 原因 | 解决办法 |
| --- | --- | --- |
| `python3: command not found` | 没装 Python，或 Python 不在 PATH | 安装 Python；Windows 可试 `py` 或 `python` |
| `错误: 文件不存在或不是普通文件` | 路径写错、文件名写错、路径有空格但没加引号 | 检查路径；用双引号包住路径 |
| `错误: 输出文件已存在，拒绝覆盖` | 目标文件已经存在 | 换一个输出文件名；脚本不会替你覆盖 |
| `无法用 xxx 解码` | `--encoding` 指定了错误编码 | 换 `gb18030`、`utf-8-sig`、`big5` 等再试 |
| 预览仍然乱码 | 自动判断的编码不对 | 用 `--encoding` 指定；对照源系统确认 |
| Excel 打开转换后的文件仍然乱码 | Excel 没有自动识别 UTF-8 | 改用 `--write-utf8-bom`，或在 Excel 里用「数据 → 从文本/CSV」并选择 UTF-8 |
| 提示「多个编码都能解码」 | 这是正常现象 | 看预览确认；必要时手动指定编码 |
| 文件特别大 | 当前脚本会把整个文件读入内存 | 先拆分文件，或改用流式处理工具 |

#### 安全与隐私

- 完全离线运行，不访问网络。
- 不安装第三方 Python 包。
- 默认只读；转换只写新文件，且不覆盖已有文件。
- 不上传、不收集、不记录你的数据。
- 处理的是本地文件，请你自己确认文件权限和备份。

#### 仓库结构

```text
csv-encoding-doctor/
├── SKILL.md
├── README.md
├── CHANGELOG.md
├── VERSION
├── LICENSE
├── scripts/
│   └── csv_encoding_doctor.py
└── tests/
    └── test_csv_encoding_doctor.py
```

#### 运行测试

```bash
cd csv-encoding-doctor
python3 -m unittest discover -s tests -v
```

预期会看到 10 项测试全部通过。

#### 版本与许可

- 当前版本：`1.0.0`
- 许可：Apache License 2.0（见 `LICENSE`）
- 变更记录：见 `CHANGELOG.md`

#### 常见问题（FAQ）

**问：会改坏我的原文件吗？**
不会。默认只读；转换只写新文件，且拒绝覆盖已有文件。

**问：为什么不用 Excel 直接另存为 UTF-8？**
可以，但如果你有很多文件、或者想在 AI 助手/脚本里自动检查，这个 Skill 会更可复核，也能先报告列数不一致等问题。

**问：为什么 GBK 和 Big5 有时都能解码？**
因为两种编码的字节范围有重叠。脚本会尽量用常见字符打分，并给出预览；如果还不确定，请用 `--encoding` 指定，或对照源系统。

**问：能批量处理吗？**
当前脚本一次处理一个文件。你可以用循环命令批量跑，例如 macOS/Linux：

```bash
for f in *.csv; do
  python3 scripts/csv_encoding_doctor.py "$f" --write-utf8 "${f%.csv}.utf8.csv"
done
```

**问：需要联网吗？需要安装第三方库吗？**
不需要。只需要 Python 标准库。

**问：能处理 `.xlsx` 吗？**
不能。请先用 Excel 或表格工具导出为 CSV，再用本工具处理。

---

## English Documentation

### What this project is

`csv-encoding-doctor` is a Skill for AI assistants (QwenPaw, AgentScope, etc.) and a standalone Python script. It fixes the common "CSV/TSV opens as gibberish, columns are shifted, or the delimiter is wrong" problems.

Think of it as a CSV health check: it tells you the encoding, delimiter, row/column counts, and rows with inconsistent widths, then lets you safely save a UTF-8 copy after you confirm the report.

### Why it is needed

CSV is a common tabular text format, but it often breaks in Chinese-language environments:

- **Encoding mismatch**: Excel on Chinese Windows often saves CSV as GBK/GB18030, while many tools expect UTF-8. Chinese text becomes mojibake.
- **BOM issues**: Some files start with a UTF-8 BOM (three invisible bytes). Some tools read the first header cell as `\ufeffName`, which looks like a stray character.
- **Wrong delimiter**: Some systems use semicolons `;` or tabs `\t` instead of commas `,`. Reading such a file as comma-separated collapses each row into one column.
- **Ragged rows**: A row with one missing or extra column is hard to spot by eye and only fails later during import.
- **Guessing is unreliable**: Asking an AI to guess "GBK or UTF-8?" can be wrong, and there is no reproducible report.

This Skill turns those checks into repeatable steps and produces a readable report.

### What it does

1. Detects a BOM at the start of the file.
2. Tries multiple encodings: ASCII, UTF-8, UTF-8 BOM, GB18030/GBK, Big5, UTF-16, and Latin-1 as a fallback, scoring readability.
3. Detects the delimiter: comma `,`, tab `\t`, semicolon `;`, or pipe `|`.
4. Parses CSV/TSV and reports row count, column count, header, empty rows, and rows whose column count differs from the first row.
5. Prints a preview of the first few rows and warnings.
6. Optionally writes a new UTF-8 or UTF-8 BOM file, and can change the output delimiter.

### What it does not do

- **It never modifies the original file.** It is read-only by default; conversion writes a new file and refuses to overwrite an existing output file.
- **It does not handle `.xlsx`/`.xls` binary workbooks.** Use a spreadsheet tool for those; this tool works on CSV/TSV text tables.
- **No network, no upload, no data collection.**
- **It does not guarantee a 100% correct encoding guess.** UTF-8 and GB18030 can both decode some byte sequences, and Big5 and GB18030 may both succeed. That is why it shows a preview and supports `--encoding`.
- **It does not clean data**: no deduplication, business-rule validation, formula calculation, or data repair.
- **It does not parse Excel formulas, merged cells, or styles.**

### Who it is for

- Anyone who opens a CSV and sees garbled Chinese text.
- Anyone who needs to convert GBK/GB18030 CSV to UTF-8.
- Anyone who needs to convert semicolon/tab-separated CSV to standard comma-separated CSV.
- QwenPaw/AgentScope users who process local CSV files with an AI assistant.
- Anyone who wants to check CSV structure in CI or batch jobs.

### Using it in QwenPaw / AgentScope

1. Open the `csv-encoding-doctor` page in the AgentScope Platform Skill Market and install it into QwenPaw (or upload this repository as a zip to the Skill Market).
2. Make sure the Skill is enabled.
3. Ask the AI assistant:
   - "Check why this CSV is garbled: /path/to/file.csv"
   - "Is this CSV GBK? Convert it to UTF-8."
   - "Check this CSV's delimiter and column counts."
   - "Convert this semicolon-separated CSV to comma-separated UTF-8."
4. The AI first runs a read-only diagnosis and shows you the report. It only writes a new file after you confirm the output path.
5. If you do not know the file path: on macOS you can drag the file into the Terminal window; on Windows you can right-click the file and choose "Copy file address" (wording varies by Windows version).

> Different AI assistants may phrase things differently, but they all read this Skill's instructions and follow the workflow.

### Running the script directly (no programming experience needed)

#### Step 1: Prepare Python

This script only needs Python; no third-party packages are required.

- Check whether Python is installed:
  - macOS/Linux: open Terminal and run `python3 --version`
  - Windows: open PowerShell and run `py --version` or `python --version`
- If the command is not found, download Python from [python.org](https://www.python.org/downloads/). Python 3.11 or newer is recommended (3.10 also works).
- On Windows, tick "Add Python to PATH" during installation.

#### Step 2: Open a terminal

- **macOS**: open Terminal (Applications → Utilities, or search with Spotlight).
- **Windows**: open PowerShell or Command Prompt.
- **Linux**: open Terminal.

#### Step 3: Enter the project folder

Unzip the repository to a location you can find, for example `Downloads/csv-encoding-doctor`.

```bash
cd "/path/to/csv-encoding-doctor"
```

Notes:

- `cd` means "change the current folder".
- If the path contains spaces, wrap it in double quotes.
- Windows example:

```powershell
cd "C:\Users\your-name\Downloads\csv-encoding-doctor"
```

#### Step 4: Run a read-only diagnosis

```bash
python3 scripts/csv_encoding_doctor.py "/path/to/your-file.csv"
```

Windows example:

```powershell
py scripts\csv_encoding_doctor.py "C:\Users\your-name\Downloads\your-file.csv"
```

This step **does not modify the file**; it only prints a report.

#### Step 5: Read the report

| Report line | Meaning |
| --- | --- |
| File | The path you passed in |
| Size | File size in bytes |
| BOM | Whether a BOM is present; a BOM is a hidden marker that signals encoding |
| Encoding | The chosen encoding; the parentheses contain a friendly name |
| Delimiter | `comma`, `tab`, `semicolon`, or `pipe`; the parentheses show the actual character |
| Rows / Columns | Total parsed rows (including header) and the first row's column count |
| Header | The first row |
| Inconsistent rows | Row number, actual columns, expected columns |
| Empty rows | Line numbers of empty rows |
| Preview | First few rows (3 by default) |
| Warnings | For example "multiple encodings decode successfully", "pure ASCII", or "no delimiter detected" |

#### Example: a GBK file with semicolon delimiters

Suppose you have `sample-gbk.csv`, which looks like this in Excel:

```text
姓名;城市;备注
张三;北京;测试
李四;上海;正常
```

It is actually stored as GBK. Run:

```bash
python3 scripts/csv_encoding_doctor.py "sample-gbk.csv"
```

You will see output similar to:

```text
文件: sample-gbk.csv
大小: 45 bytes
BOM: 无
编码: gb18030 (GB18030 / GBK)
分隔符: semicolon (';')
行数: 3，列数: 3
表头: 姓名 | 城市 | 备注
预览（前几行）:
  姓名 | 城市 | 备注
  张三 | 北京 | 测试
  李四 | 上海 | 正常
```

This means the script detected GB18030/GBK, semicolon delimiters, three columns, and all three rows display correctly.

#### Step 6: Convert to a new UTF-8 file

After checking the report, run:

```bash
python3 scripts/csv_encoding_doctor.py "sample-gbk.csv" --write-utf8 "sample-gbk.utf8.csv"
```

It does three things:

1. Reads `sample-gbk.csv`.
2. Decodes it with the detected encoding.
3. Writes the result to a new file `sample-gbk.utf8.csv` in UTF-8.

The original `sample-gbk.csv` is untouched. If `sample-gbk.utf8.csv` already exists, the script refuses to overwrite it; choose another output name.

Check the new file:

```bash
python3 scripts/csv_encoding_doctor.py "sample-gbk.utf8.csv"
```

You should see `编码: utf-8`.

#### Other common options

- Write UTF-8 with BOM (some Excel versions need it):

  ```bash
  python3 scripts/csv_encoding_doctor.py "sample-gbk.csv" --write-utf8-bom "sample-gbk.utf8-bom.csv"
  ```

- Change the delimiter to comma while converting:

  ```bash
  python3 scripts/csv_encoding_doctor.py "sample-gbk.csv" --write-utf8 "sample-gbk.comma.csv" --out-delimiter ","
  ```

- Force an encoding when automatic detection is wrong:

  ```bash
  python3 scripts/csv_encoding_doctor.py "sample-gbk.csv" --encoding gb18030
  ```

- Force a delimiter:

  ```bash
  python3 scripts/csv_encoding_doctor.py "sample-gbk.csv" --delimiter ";"
  ```

- JSON output for scripts or CI:

  ```bash
  python3 scripts/csv_encoding_doctor.py "sample-gbk.csv" --json
  ```

- Show the first 5 preview rows:

  ```bash
  python3 scripts/csv_encoding_doctor.py "sample-gbk.csv" --preview 5
  ```

#### Common errors and fixes

| Symptom | Cause | Fix |
| --- | --- | --- |
| `python3: command not found` | Python is not installed or not on PATH | Install Python; on Windows try `py` or `python` |
| `错误: 文件不存在或不是普通文件` | Wrong path or unquoted spaces | Check the path; wrap it in double quotes |
| `错误: 输出文件已存在，拒绝覆盖` | The output file already exists | Choose another output name; the script never overwrites |
| `无法用 xxx 解码` | Wrong `--encoding` | Try `gb18030`, `utf-8-sig`, `big5`, etc. |
| Preview is still garbled | Automatic detection is wrong | Use `--encoding`; confirm with the source system |
| Excel still shows garbled text after conversion | Excel did not auto-detect UTF-8 | Use `--write-utf8-bom`, or use Excel's Data → From Text/CSV and select UTF-8 |
| "Multiple encodings decode successfully" | Normal | Check the preview; specify `--encoding` if needed |
| Very large file | This script reads the whole file into memory | Split the file or use a streaming tool |

#### Safety and privacy

- Fully offline; no network access.
- No third-party Python packages.
- Read-only by default; conversion writes a new file and never overwrites an existing one.
- No upload, collection, or logging of your data.
- You are working with local files; check file permissions and keep backups.

#### Repository layout

```text
csv-encoding-doctor/
├── SKILL.md
├── README.md
├── CHANGELOG.md
├── VERSION
├── LICENSE
├── scripts/
│   └── csv_encoding_doctor.py
└── tests/
    └── test_csv_encoding_doctor.py
```

#### Running the tests

```bash
cd csv-encoding-doctor
python3 -m unittest discover -s tests -v
```

You should see 10 tests pass.

#### Version and license

- Current version: `1.0.0`
- License: Apache License 2.0 (see `LICENSE`)
- Changelog: see `CHANGELOG.md`

#### FAQ

**Will it damage my original file?**
No. It is read-only by default; conversion writes a new file and refuses to overwrite an existing file.

**Why not just use Excel's "Save as UTF-8"?**
You can, but this Skill is more reproducible, can run inside an AI assistant or script, and reports structural issues such as ragged rows before conversion.

**Why can GBK and Big5 both decode successfully?**
Their byte ranges overlap. The script uses common-character scoring and shows a preview; if you are still unsure, specify `--encoding` or check the source system.

**Can it process multiple files?**
The script handles one file at a time. You can loop over files, for example on macOS/Linux:

```bash
for f in *.csv; do
  python3 scripts/csv_encoding_doctor.py "$f" --write-utf8 "${f%.csv}.utf8.csv"
done
```

**Does it need network access or third-party libraries?**
No. It only uses the Python standard library.

**Can it handle `.xlsx`?**
No. Export to CSV with Excel or a spreadsheet tool first, then use this tool.
