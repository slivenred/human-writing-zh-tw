<p align="center">
  <img src="./assets/readme-cover.svg" alt="活人感寫作・台灣繁中版" width="100%">
</p>

<p align="center">
  <img alt="Version 1.1.0 zh-TW" src="https://img.shields.io/badge/version-1.1.0%20zh--TW-C4473A?style=flat-square">
  <img alt="Locale zh-TW" src="https://img.shields.io/badge/locale-zh--TW-313131?style=flat-square">
  <a href="./LICENSE"><img alt="MIT License" src="https://img.shields.io/badge/license-MIT-6B6258?style=flat-square"></a>
  <a href="https://github.com/KKKKhazix/human-writing"><img alt="Upstream human-writing" src="https://img.shields.io/badge/upstream-human--writing-A69784?style=flat-square"></a>
</p>

<p align="center">
  <a href="#快速安裝">快速安裝</a> ·
  <a href="#它解決什麼">寫作流程</a> ·
  <a href="#台灣繁中不是機械式簡轉繁">在地化原則</a> ·
  <a href="#檢查工具">檢查工具</a> ·
  <a href="#專案結構">專案結構</a>
</p>

> 讓 AI 寫出的繁體中文，讀起來像一個真的知道自己在說什麼的人。

AI 寫中文常有一個問題。句子看起來流暢，讀完卻說不出是誰寫的，也找不到真正支撐文章的材料。

「活人感寫作」先檢查手上有沒有東西可寫，再處理說話位置、內容推進、中文節奏與改稿。它適合社群長文、論壇文章、部落格、電子報、專欄、人物故事、新聞與產業解讀、科普、教學、實測、小說、對白、旁白與演講稿。

這個 fork 以原始專案 [`KKKKhazix/human-writing`](https://github.com/KKKKhazix/human-writing) 1.1.0 為基礎，完整改寫為台灣繁體中文，並加入台灣用語檢查。它不是把簡體字批次轉換後就結束。

## 它解決什麼

寫作前先確認材料是否足夠。現實題材若缺少事實、數字、流程、原話或可靠案例，就先研究、詢問或縮短篇幅，不用抽象道理反覆換句話說來灌字數。虛構題材可以自由創作，但每個場景仍要有目標、行動、變化與結果。

材料過關後，Skill 主要處理三件事。

| 材料 | 推進 | 中文 |
| :--- | :--- | :--- |
| 現實內容核對事實、數字、引言與使用者親歷；虛構內容檢查人物、行動與因果。 | 每個段落都要加入新事實、新動作、新例子、新差異或新結果，不能原地打轉。 | 以自然白話為底，調整詞序、停頓與長短句，清除報告腔、模型腔與不自然的中國用語。 |

初稿完成後，再逐段檢查重複解釋、假深刻、裝飾性細節、過度整齊的排比、翻案腔、商業黑話、名詞化動詞與不合台灣習慣的詞彙。檢查腳本只負責找出可疑形狀，不替作者決定文體。

## 快速安裝

把下面這句話交給支援 Agent Skills 的工具。

```text
幫我安裝這個 Skill：https://github.com/slivenred/human-writing-zh-tw
```

安裝完成後，Skill 名稱仍是 `human-writing`，顯示名稱為「活人感寫作・台灣繁中版」。

<details>
<summary><strong>工具不支援直接安裝時</strong></summary>

下載這個 repository，將 [`human-writing`](./human-writing) 資料夾完整複製到 Agent 的 Skills 目錄。資料夾名稱請保留為 `human-writing`。

常見位置如下。

```text
~/.agents/skills/human-writing/
~/.claude/skills/human-writing/
```

</details>

安裝後可以這樣使用。

```text
使用 $human-writing，把以下材料整理成一篇自然的台灣繁體中文文章。保留我的判斷與語氣，不要寫成 AI 報告。
```

也可以指定形式與限制。

```text
使用 $human-writing，將這些訪談筆記改寫成一篇 1,500 字左右的人物專訪。事實不足的地方不要補寫，語氣自然，不要替受訪者虛構心理活動。
```

## 台灣繁中不是機械式簡轉繁

這個版本除了字形，也處理台灣讀者實際會感受到的差異。

- 使用「使用者、部落格、影片、軟體、硬體、網路、螢幕、預設、資料夾、複製貼上、連結、帳號、登入、載入、儲存、設定、搜尋、程式碼、專案、品質」等台灣慣用詞。
- 「資料」與「數據」依語境選擇，不把所有 `data` 機械翻成同一個詞。
- 將「知乎回答、微信公眾號文章」等平台中心描述，改成問答文章、社群長文、論壇文章、部落格、電子報與專欄等較中性的形式。
- 專有名詞、來源原題與直接引言不會為了統一字形而失真。需要翻譯時會清楚標示。
- 不會為了證明「台灣化」而硬塞夜市、捷運、便利商店或台語口頭禪。語境自然比表面符號重要。

## 檢查工具

將成稿存成文字檔或 Markdown 後執行。

```bash
python3 human-writing/scripts/check_prose.py 稿件.md
```

檢查器會將破折號、提示性冒號、硬停詞、明確翻案句與絕對禁用黑話判定為失敗，並提醒句長過度一致、連接詞密度偏高、同構排比、名詞化句式、模型偏愛的抒情詞與台灣用語問題。

台灣用語預設只提出提醒，避免誤傷專有名詞與直接引言。需要嚴格檢查時使用。

```bash
python3 human-writing/scripts/check_prose.py --strict-zh-tw 稿件.md
```

## 專案結構

```text
human-writing-zh-tw/
├── README.md
├── CHANGELOG.md
├── LICENSE
├── UPSTREAM.md
├── assets/
│   └── readme-cover.svg
├── human-writing/
│   ├── SKILL.md
│   ├── VERSION
│   ├── LICENSE
│   ├── agents/
│   │   └── openai.yaml
│   ├── dist/
│   │   └── human-writing-lite.md
│   ├── references/
│   │   ├── forum-prose.md
│   │   ├── reality.md
│   │   ├── fiction.md
│   │   ├── formats.md
│   │   └── revision.md
│   └── scripts/
│       └── check_prose.py
└── tests/
    └── test_check_prose.py
```

| 位置 | 用途 |
| :--- | :--- |
| [`SKILL.md`](./human-writing/SKILL.md) | 材料門檻、現實與虛構分流、寫作流程、台灣繁中規則與交付限制 |
| [`forum-prose.md`](./human-writing/references/forum-prose.md) | 社群長文、論壇文章、部落格與專欄的說話位置、推進方式與中文節奏 |
| [`reality.md`](./human-writing/references/reality.md) | 真人、歷史、新聞、資料、產品、商業內容與使用者親歷的事實邊界 |
| [`fiction.md`](./human-writing/references/fiction.md) | 小說、故事、虛構散文、劇本與對白的創作規則 |
| [`formats.md`](./human-writing/references/formats.md) | 問答、短文、電子報、教學、實測、Podcast、演講、劇本與詩歌等形式 |
| [`revision.md`](./human-writing/references/revision.md) | 初稿完成後的八遍改稿流程 |
| [`check_prose.py`](./human-writing/scripts/check_prose.py) | 寫作形狀與台灣繁中用語檢查器 |
| [`human-writing-lite.md`](./human-writing/dist/human-writing-lite.md) | 可直接貼進 ChatGPT、Claude、Gemini 或 Codex 的精簡提示詞 |

## 上游與授權

本專案是 [`KKKKhazix/human-writing`](https://github.com/KKKKhazix/human-writing) 的台灣繁體中文衍生版本。核心方法、原始規則與專案架構來自上游專案；在地化版本保留原 MIT License，並於 [`UPSTREAM.md`](./UPSTREAM.md) 說明來源與修改範圍。

這套 Skill 的目標是提升寫作品質，不保證通過任何 AI 文字偵測器，也不應用來偽造個人經歷、來源或專業資格。

<p align="center">
  <sub>活人感寫作・台灣繁中版 · Human Writing zh-TW · upstream 1.1.0</sub>
</p>
