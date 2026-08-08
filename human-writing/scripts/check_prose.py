#!/usr/bin/env python3
"""檢查中文成稿的硬限制、常見模型化形狀與台灣繁中用語。

這個工具只提出問題，不自動改寫文章。預設情況下，台灣用語問題列為
提醒，避免誤傷專有名詞、來源原題與直接引言。使用 --strict-zh-tw
可將在地化問題視為失敗。
"""

from __future__ import annotations

import argparse
import collections
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, Pattern


HARD_STOPS = (
    "說白了",
    "說穿了",
    "先說結論",
)

HARD_JARGON = (
    "賦能",
    "抓手",
    "商業閉環",
    "價值閉環",
    "能力沉澱",
    "拉通",
    "底層邏輯",
    "頂層設計",
    "認知躍遷",
    "價值釋放",
    "能力建設",
    "降本增效",
    "內容矩陣",
    "全鏈路",
    "組合拳",
    "打開想像空間",
    "結構性機會",
    "關鍵命題",
    "深層邏輯",
    "技術底座",
    "公共底座",
    "技術主權",
    "單點風險",
    "主脊柱",
    "材料錨點",
    "認知增量",
    "迭代閉環",
)

CONTEXT_JARGON = (
    "沉澱",
    "顆粒度",
    "對齊",
    "協同",
    "鏈路",
    "生態位",
    "心智",
    "範式",
    "方法論",
    "核心變數",
    "打法",
    "想像空間",
    "閉環",
    "不丟",
)

LYRIC_WORDS = (
    "安放",
    "抵達",
    "微光",
    "褶皺",
    "豐盈",
    "滾燙",
    "輕盈",
    "赤裸",
    "剝開",
    "鋒利",
    "堅硬",
    "柔軟",
)

ROAD_SIGNS = (
    "更微妙的是",
    "還有一層",
    "只說對了一半",
    "值得注意的是",
    "需要指出的是",
    "從某種意義上說",
)

ROAD_STRIP_CHARS = "。！？!? \n"

FORBIDDEN_PUNCTUATION = {
    "：": "中文冒號",
    ":": "英文冒號",
    "—": "破折號",
    "–": "連接號式破折號",
}

PIVOT_PATTERNS = (
    re.compile(r"(?:並)?不是[^。！？\n]{0,90}而是"),
    re.compile(r"並非[^。！？\n]{0,90}而是"),
    re.compile(r"不在於[^。！？\n]{0,90}而在於"),
    re.compile(r"與其說[^。！？\n]{0,90}(?:不如|毋寧|倒不如)"),
    re.compile(r"[。！？!?]\s*而是"),
    re.compile(r"表面(?:上)?[^。！？\n]{0,90}(?:其實|實際|實則)"),
    re.compile(r"看似[^。！？\n]{0,90}(?:其實|實際|實則)"),
)

SEMANTIC_PIVOT_PATTERNS = (
    re.compile(r"(?:總|一直|曾|都)?以為[^！？\n]{2,60}?(?:其實|才發現|才明白|才知道|後來才)"),
    re.compile(r"(?:總|都|一直)以為[^！？\n]{2,60}?[。，](?:可|但|其實)"),
    re.compile(r"回頭(?:看|一看)?才(?:發現|明白|知道)"),
    re.compile(r"(?:並)?不是[^。！？\n]{1,40}，(?:更|才)?是[^，。！？\n]"),
    re.compile(r"從來(?:都)?(?:不是|與[^。！？，\n]{1,12}無關)"),
    re.compile(r"答案(?:是否定的|恰恰相反)|恰恰相反"),
    re.compile(r"表面(?:上)?[^！？\n]{0,60}。[^！？\n]{0,12}(?:其實|實際|實則)"),
    re.compile(r"看似[^！？\n]{0,60}。[^！？\n]{0,12}(?:其實|實際|實則)"),
    re.compile(r"[^，。！？\n]{1,12}不重要，(?:重要|要緊)的是"),
    re.compile(r"真正[^，。！？\n]{0,16}的(?:，)?是"),
    re.compile(r"不只(?:是)?[^。！？\n]{0,90}(?:還|也)"),
)

NOMINALIZATION_PATTERNS = (
    re.compile(r"進行(?:了|一次|一場|著)?[^。，！？\n]{0,10}(?:調整|優化|升級|分析|討論|溝通|梳理|復盤|迭代|探索|嘗試|思考|規劃|布局)"),
    re.compile(r"實現了?[^。，！？\n]{0,14}的?[^。，！？\n]{0,6}(?:提升|成長|突破|轉變|躍升|落地)"),
    re.compile(r"完成了?對[^。，！？\n]{0,16}的"),
    re.compile(r"起到了?[^。，！？\n]{0,12}的?作用"),
    re.compile(r"具有[^。，！？\n]{0,10}(?:意義|價值)"),
)

CONJUNCTIONS = (
    "因為",
    "所以",
    "但是",
    "然而",
    "同時",
    "此外",
    "而且",
    "並且",
    "因此",
    "不僅",
)

ROAD_SIGN_PATTERNS = tuple(
    re.compile(
        rf"(?:^|[。！？!?]\s*){re.escape(phrase)}[^。！？!?\n]{{0,24}}",
        re.MULTILINE,
    )
    for phrase in ROAD_SIGNS
)

SOFT_MARKERS = (
    "真正",
    "本質上",
    "更深層次",
    "歸根究柢",
    "換句話說",
    "不可否認",
    "核心是",
    "關鍵在於",
    "這意味著",
)

REPEATED_OPENERS = (
    "其實",
    "不過",
    "當然",
    "所以",
    "但是",
    "後來",
    "當時",
    "很多人",
    "問題是",
    "更重要的是",
    "說到這裡",
)

LEFT_BRANCH_PATTERNS = (
    re.compile(r"(?:^|[。！？]\s*)在[^，。！？\n]{12,70}(?:以後|之後|之前|以前|過程中|情況下|背景下)，"),
    re.compile(r"(?:^|[。！？]\s*)那些[^，。！？\n]{10,60}的[^，。！？\n]{2,30}[，。]"),
    re.compile(r"(?:^|[。！？]\s*)(?:真正|最終|最後)讓[^，。！？\n]{8,70}的，是"),
)

METAPHOR_FIELDS = {
    "溫度": ("降溫", "升溫", "冷卻", "餘溫", "溫度最高"),
    "生死戰爭": ("殺死", "死因", "槍響", "開火", "戰場", "引爆", "彈藥"),
    "建築災害": ("坍塌", "崩塌", "地基", "磚頭", "支柱", "廢墟"),
    "倉儲租賃": ("倉庫", "庫房", "租金", "取貨", "入庫", "庫存"),
    "道路競賽": ("賽道", "跑道", "岔路", "十字路口", "終點線", "門票"),
    "機器器官": ("齒輪", "引擎", "發動機", "血管", "骨架", "肌肉"),
    "海洋航行": ("藍海", "浪潮", "潮水", "航船", "燈塔", "彼岸"),
}

# 只做詞組層級的在地化提醒，避免用單一漢字黑名單誤傷專有名詞。
ZH_TW_TERM_PATTERNS: tuple[tuple[Pattern[str], str], ...] = (
    (re.compile(r"用户|用戶"), "使用者"),
    (re.compile(r"视频|視頻"), "影片"),
    (re.compile(r"软件|軟件"), "軟體"),
    (re.compile(r"硬件"), "硬體"),
    (re.compile(r"网络|網絡"), "網路"),
    (re.compile(r"屏幕"), "螢幕"),
    (re.compile(r"默认|默認"), "預設"),
    (re.compile(r"文件夹|文件夾"), "資料夾"),
    (re.compile(r"复制(?:并)?粘贴|複製黏貼"), "複製貼上"),
    (re.compile(r"链接|鏈接"), "連結"),
    (re.compile(r"账号|賬號"), "帳號"),
    (re.compile(r"登录|登錄"), "登入"),
    (re.compile(r"加载|加載"), "載入"),
    (re.compile(r"(?:點擊|按下|自動|立即)?保存(?:檔案|文件|設定|設置|草稿|變更|內容|圖片|视频|影片|数据|資料)?"), "依語境改成「儲存」"),
    (re.compile(r"创建|創建"), "建立"),
    (re.compile(r"删除"), "刪除"),
    (re.compile(r"设置|設置"), "設定"),
    (re.compile(r"搜索|搜尋框中的搜索"), "搜尋"),
    (re.compile(r"代码|代碼"), "程式碼"),
    (re.compile(r"(?:软件|軟體|开源|開源|开发|開發|建立|创建|創建|管理)项目|項目管理|項目名稱"), "專案"),
    (re.compile(r"(?:产品|產品|内容|內容|服务|服務|提升|高|低)质量|(?:產品|內容|服務|提升|高|低)質量"), "品質"),
    (re.compile(r"字符"), "字元"),
    (re.compile(r"在线|在線"), "線上"),
    (re.compile(r"博客"), "部落格"),
    (re.compile(r"信息"), "資訊"),
    (re.compile(r"数据库|數據庫"), "資料庫"),
    (re.compile(r"服务器|服務器"), "伺服器"),
    (re.compile(r"应用程序|應用程序"), "應用程式"),
    (re.compile(r"移动端|移動端"), "行動版或行動裝置端"),
    (re.compile(r"手机号|手機號"), "手機號碼"),
    (re.compile(r"短信"), "簡訊"),
    (re.compile(r"打印"), "列印"),
    (re.compile(r"鼠标|鼠標"), "滑鼠"),
    (re.compile(r"芯片|芯片"), "晶片"),
    (re.compile(r"内存|內存"), "記憶體"),
    (re.compile(r"摄像头|攝像頭"), "攝影機或鏡頭"),
    (re.compile(r"网盘|網盤"), "雲端硬碟"),
    (re.compile(r"光盘|光盤"), "光碟"),
    (re.compile(r"回车|回車"), "Enter 鍵或換行"),
    (re.compile(r"刷新"), "依語境改成「重新整理」"),
    (re.compile(r"优化"), "優化或最佳化"),
    (re.compile(r"支持(?:此|該|这些|這些|多种|多種|以下)?(?:功能|格式|系统|系統|平台|设备|設備|装置|裝置|浏览器|瀏覽器|语言|語言|协议|協定|版本)"), "支援"),
)


@dataclass(frozen=True)
class Paragraph:
    position: int
    text: str
    han: int
    sentences: int


@dataclass
class CheckResult:
    total_han: int
    failures: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    counts: dict[str, int] = field(default_factory=dict)

    @property
    def exit_code(self) -> int:
        return 1 if self.failures else 0


def han_count(text: str) -> int:
    return len(re.findall(r"[\u4e00-\u9fff]", text))


def line_number(text: str, position: int) -> int:
    return text.count("\n", 0, position) + 1


def excerpt(value: str, width: int = 72) -> str:
    compact = re.sub(r"\s+", " ", value).strip()
    return compact if len(compact) <= width else compact[: width - 1] + "…"


def mask_non_prose(text: str) -> str:
    """遮蔽程式碼、網址與機器資料，同時保留字元位置及換行。"""

    def mask(match: re.Match[str]) -> str:
        return "".join("\n" if char == "\n" else " " for char in match.group())

    patterns = (
        re.compile(r"\A---\s*\n.*?\n---\s*(?:\n|\Z)", re.DOTALL),
        re.compile(r"```.*?```", re.DOTALL),
        re.compile(r"`[^`\n]*`"),
        re.compile(r"\]\([^\n)]*\)"),
        re.compile(r"https?://[^\s)>]+"),
        re.compile(r"<[^>\n]+>"),
    )
    masked = text
    for pattern in patterns:
        masked = pattern.sub(mask, masked)
    return masked


def non_overlapping_terms(text: str, terms: tuple[str, ...]) -> list[tuple[int, str]]:
    matches: list[tuple[int, str]] = []
    occupied: list[tuple[int, int]] = []
    for term in sorted(terms, key=len, reverse=True):
        for match in re.finditer(re.escape(term), text):
            start, end = match.span()
            if any(start < old_end and end > old_start for old_start, old_end in occupied):
                continue
            matches.append((start, term))
            occupied.append((start, end))
    return sorted(matches)


def all_matches(text: str, patterns: Iterable[Pattern[str]]) -> list[re.Match[str]]:
    matches: list[re.Match[str]] = []
    for pattern in patterns:
        matches.extend(pattern.finditer(text))
    return sorted(matches, key=lambda match: match.start())


def heavy_de_sentences(text: str) -> list[re.Match[str]]:
    """找出主幹可能被多個「的」壓到後面的長句。"""

    matches: list[re.Match[str]] = []
    for match in re.finditer(r"[^。！？!?\n]+(?:[。！？!?]|$)", text):
        value = match.group()
        if han_count(value) >= 38 and value.count("的") >= 4:
            matches.append(match)
    return matches


def anaphora_runs(text: str, minimum: int = 3) -> list[re.Match[str]]:
    """找出同一句裡三個以上小句使用相同開頭的排比。"""

    matches: list[re.Match[str]] = []
    for sentence in re.finditer(r"[^。！？!?\n]+(?:[。！？!?]|$)", text):
        clauses = [
            clause.strip()
            for clause in re.split(r"[，、；,;]", sentence.group())
            if han_count(clause) >= 3
        ]
        if len(clauses) < minimum:
            continue
        run = 1
        for previous, current in zip(clauses, clauses[1:]):
            if previous[:2] == current[:2] and re.match(r"[\u4e00-\u9fff]{2}", current):
                run += 1
                if run >= minimum:
                    matches.append(sentence)
                    break
            else:
                run = 1
    return matches


def sentence_length_cv(text: str) -> tuple[float, int] | None:
    """計算句長變異係數。真人散文通常有較明顯的長短差。"""

    lengths = [
        han_count(match.group())
        for match in re.finditer(r"[^。！？!?\n]+[。！？!?]", text)
        if han_count(match.group()) >= 4
    ]
    if len(lengths) < 12:
        return None
    mean = sum(lengths) / len(lengths)
    if mean == 0:
        return None
    variance = sum((value - mean) ** 2 for value in lengths) / len(lengths)
    return (variance**0.5) / mean, len(lengths)


def bracket_highlights(text: str) -> list[re.Match[str]]:
    """找出「」括住的短語。太密可能正在批量製造金句。"""

    return list(re.finditer(r"[「『][^」』\n]{1,6}[」』]", text))


def prose_paragraphs(text: str) -> list[Paragraph]:
    paragraphs: list[Paragraph] = []
    cursor = 0
    for block in re.split(r"\n\s*\n", text):
        position = text.find(block, cursor)
        cursor = max(position + len(block), cursor)
        clean = re.sub(r"[>*_`]", "", block).strip()
        if not clean or clean.startswith(("#", "http", "![", "```")):
            continue
        if re.match(r"^(?:[-+*]|\d+[.、])\s", clean):
            continue
        count = han_count(clean)
        if count < 4:
            continue
        sentences = max(1, len(re.findall(r"[。！？!?]", clean)))
        paragraphs.append(Paragraph(position, clean, count, sentences))
    return paragraphs


def metaphor_cluster(text: str, distance: int = 800) -> tuple[list[tuple[int, str, str]], set[str]] | None:
    hits: list[tuple[int, str, str]] = []
    for field_name, words in METAPHOR_FIELDS.items():
        for word in words:
            for match in re.finditer(re.escape(word), text):
                hits.append((match.start(), field_name, word))
    hits.sort()
    for index, (start, _, _) in enumerate(hits):
        window = [hit for hit in hits[index:] if hit[0] - start <= distance]
        fields = {hit[1] for hit in window}
        if len(fields) >= 3:
            return window, fields
    return None


def short_streak(paragraphs: list[Paragraph], limit: int = 4) -> list[Paragraph] | None:
    streak: list[Paragraph] = []
    for paragraph in paragraphs:
        if paragraph.han <= 24 and paragraph.sentences <= 1:
            streak.append(paragraph)
            if len(streak) >= limit:
                return streak
        else:
            streak = []
    return None


def opener_counts(paragraphs: list[Paragraph]) -> tuple[collections.Counter[str], dict[str, int]]:
    counts: collections.Counter[str] = collections.Counter()
    examples: dict[str, int] = {}
    for paragraph in paragraphs:
        value = paragraph.text.lstrip("“‘\"（(")
        for opener in REPEATED_OPENERS:
            if value.startswith(opener):
                counts[opener] += 1
                examples.setdefault(opener, paragraph.position)
                break
    return counts, examples


def locale_findings(text: str) -> list[tuple[int, str, str]]:
    findings: list[tuple[int, str, str]] = []
    occupied: list[tuple[int, int]] = []
    for pattern, suggestion in ZH_TW_TERM_PATTERNS:
        for match in pattern.finditer(text):
            start, end = match.span()
            if any(start < old_end and end > old_start for old_start, old_end in occupied):
                continue
            findings.append((start, match.group(), suggestion))
            occupied.append((start, end))
    return sorted(findings)


def check_text(text: str, *, strict_zh_tw: bool = False) -> CheckResult:
    prose = mask_non_prose(text)
    total_han = han_count(prose)
    result = CheckResult(total_han=total_han)

    quote_colons: list[re.Match[str]] = []
    punctuation_count = 0
    for symbol, label in FORBIDDEN_PUNCTUATION.items():
        matches = list(re.finditer(re.escape(symbol), prose))
        if symbol in ("：", ":"):
            hard: list[re.Match[str]] = []
            for match in matches:
                tail = prose[match.end() : match.end() + 3].lstrip()
                if tail[:1] in ("「", "『", "“", "‘", '"'):
                    quote_colons.append(match)
                else:
                    hard.append(match)
            matches = hard
        punctuation_count += len(matches)
        if matches:
            lines = "、".join(str(line_number(text, match.start())) for match in matches[:8])
            result.failures.append(f"{label}共 {len(matches)} 處，出現在第 {lines} 行。")

    if quote_colons:
        lines = "、".join(str(line_number(text, match.start())) for match in quote_colons[:8])
        result.warnings.append(
            f"引出原話的冒號共 {len(quote_colons)} 處，第 {lines} 行。請確認引號內真的是人物原話。"
        )

    stop_matches = non_overlapping_terms(prose, HARD_STOPS)
    for position, phrase in stop_matches:
        result.failures.append(f"硬停詞，第 {line_number(text, position)} 行，{phrase}")

    jargon_matches = non_overlapping_terms(prose, HARD_JARGON)
    for position, phrase in jargon_matches:
        result.failures.append(f"黑話，第 {line_number(text, position)} 行，{phrase}")

    context_matches = non_overlapping_terms(prose, CONTEXT_JARGON)
    hard_spans = [(position, position + len(phrase)) for position, phrase in jargon_matches]
    context_matches = [
        (position, phrase)
        for position, phrase in context_matches
        if not any(
            position < end and position + len(phrase) > start
            for start, end in hard_spans
        )
    ]
    if context_matches:
        samples = "、".join(dict.fromkeys(phrase for _, phrase in context_matches))
        lines = "、".join(
            dict.fromkeys(str(line_number(text, position)) for position, _ in context_matches[:8])
        )
        result.warnings.append(
            f"有 {len(context_matches)} 處詞語需要依語境判斷。第 {lines} 行出現 {samples}。"
            "本義準確時保留，只用來抬價時改寫。"
        )

    road_signs = all_matches(prose, ROAD_SIGN_PATTERNS)
    for match in road_signs:
        result.failures.append(
            f"模型路標，第 {line_number(text, match.start())} 行，"
            f"「{excerpt(match.group().lstrip(ROAD_STRIP_CHARS))}」"
        )

    pivots = all_matches(prose, PIVOT_PATTERNS)
    for match in pivots:
        result.failures.append(
            f"禁用翻案句，第 {line_number(text, match.start())} 行，「{excerpt(match.group())}」"
        )

    occupied_spans = [match.span() for match in pivots]
    semantic_pivots: list[re.Match[str]] = []
    for match in all_matches(prose, SEMANTIC_PIVOT_PATTERNS):
        if any(match.start() < end and match.end() > start for start, end in occupied_spans):
            continue
        semantic_pivots.append(match)
        occupied_spans.append(match.span())
    for match in semantic_pivots:
        result.warnings.append(
            f"疑似翻案腔變形，第 {line_number(text, match.start())} 行，"
            f"「{excerpt(match.group(), 44)}」。若先設誤解再推翻，請改成正面陳述。"
        )

    anaphoras = anaphora_runs(prose)
    for match in anaphoras[:4]:
        result.warnings.append(
            f"三連以上同構排比，第 {line_number(text, match.start())} 行，"
            f"「{excerpt(match.group(), 44)}」。保留兩項，第三項換說法或刪除。"
        )

    lyric_matches = non_overlapping_terms(prose, LYRIC_WORDS)
    if len(lyric_matches) >= 2:
        samples = "、".join(dict.fromkeys(term for _, term in lyric_matches))
        result.warnings.append(
            f"模型偏愛的抒情詞共 {len(lyric_matches)} 處。{samples}。"
            "寫具體事物時可保留，替抽象概念穿衣服時刪除。"
        )

    nominalizations = all_matches(prose, NOMINALIZATION_PATTERNS)
    for match in nominalizations[:4]:
        result.warnings.append(
            f"名詞化句式，第 {line_number(text, match.start())} 行，"
            f"「{excerpt(match.group(), 36)}」。請還原成直接動詞。"
        )

    conjunction_hits = non_overlapping_terms(prose, CONJUNCTIONS)
    if total_han >= 600 and len(conjunction_hits) * 1000 / total_han > 7:
        samples = "、".join(
            f"{term} {count} 次"
            for term, count in collections.Counter(term for _, term in conjunction_hits).most_common(4)
        )
        result.warnings.append(
            f"連接詞密度偏高，每千字約 {len(conjunction_hits) * 1000 // total_han} 個。{samples}。"
            "中文小句可依語序與事理相接，先刪掉一半試讀。"
        )

    highlights = bracket_highlights(prose)
    highlight_limit = max(3, total_han // 700)
    if len(highlights) > highlight_limit:
        samples = "、".join(dict.fromkeys(match.group() for match in highlights[:6]))
        result.warnings.append(
            f"「」括住的短語共 {len(highlights)} 處。{samples}。太密可能是在批量製造金句。"
        )

    cv_result = sentence_length_cv(prose)
    if cv_result and cv_result[0] < 0.42:
        result.warnings.append(
            f"全文 {cv_result[1]} 個句子的長度過於接近，變異係數 {cv_result[0]:.2f}。"
            "放開幾句，壓短幾句，讓長短有明顯高低差。"
        )

    marker_matches = non_overlapping_terms(prose, SOFT_MARKERS)
    marker_limit = max(2, total_han // 900)
    if len(marker_matches) > marker_limit:
        samples = "、".join(dict.fromkeys(term for _, term in marker_matches))
        result.warnings.append(
            f"洞察路標共 {len(marker_matches)} 處，目前提醒線為 {marker_limit} 處。"
            f"請重點檢查 {samples}。"
        )

    left_branches = all_matches(prose, LEFT_BRANCH_PATTERNS)
    left_limit = max(2, total_han // 1200)
    if len(left_branches) > left_limit:
        samples = "；".join(
            f"第 {line_number(text, match.start())} 行「{excerpt(match.group(), 44)}」"
            for match in left_branches[:4]
        )
        result.warnings.append(
            f"長前置成分共 {len(left_branches)} 處，可能讓主幹來得太晚。{samples}"
        )

    dense_de = heavy_de_sentences(prose)
    dense_de_limit = max(1, total_han // 1500)
    if len(dense_de) > dense_de_limit:
        samples = "；".join(
            f"第 {line_number(text, match.start())} 行「{excerpt(match.group(), 44)}」"
            for match in dense_de[:4]
        )
        result.warnings.append(
            f"有 {len(dense_de)} 個長句包含四個以上的「的」，可能要先交代人與行動。{samples}"
        )

    paragraphs = prose_paragraphs(prose)
    if len(paragraphs) >= 10:
        one_sentence = sum(paragraph.sentences <= 1 for paragraph in paragraphs)
        ratio = one_sentence / len(paragraphs)
        if ratio >= 0.75:
            result.warnings.append(
                f"可辨識段落中有 {ratio:.0%} 只有一句話，可能形成統一的短段鼓點。"
            )

    streak = short_streak(paragraphs)
    if streak:
        first = streak[0]
        result.warnings.append(
            f"從第 {line_number(text, first.position)} 行起連續出現 {len(streak)} 個短促單句段，"
            "請檢查是否在排隊喊結論。"
        )

    counts, opener_examples = opener_counts(paragraphs)
    repeated = [(opener, count) for opener, count in counts.items() if count >= 4]
    if repeated:
        details = "、".join(f"{opener} {count} 次" for opener, count in repeated)
        first_position = min(opener_examples[opener] for opener, _ in repeated)
        result.warnings.append(
            f"段落開場重複，從第 {line_number(text, first_position)} 行附近開始。{details}。"
        )

    metaphors = metaphor_cluster(prose)
    if metaphors:
        window, fields = metaphors
        samples = "、".join(dict.fromkeys(hit[2] for hit in window))
        result.warnings.append(
            f"八百字內出現 {len(fields)} 套借喻。{'、'.join(sorted(fields))}。例詞有 {samples}。"
        )

    zh_tw_findings = locale_findings(prose)
    if zh_tw_findings:
        grouped: collections.Counter[tuple[str, str]] = collections.Counter(
            (matched, suggestion) for _, matched, suggestion in zh_tw_findings
        )
        samples = "、".join(
            f"{matched}→{suggestion}（{count}）"
            for (matched, suggestion), count in grouped.most_common(8)
        )
        lines = "、".join(
            dict.fromkeys(str(line_number(text, position)) for position, _, _ in zh_tw_findings[:8])
        )
        message = (
            f"台灣繁中用語檢查發現 {len(zh_tw_findings)} 處，第 {lines} 行。{samples}。"
            "專有名詞、來源原題與直接引言可保留，其餘請依台灣語境調整。"
        )
        if strict_zh_tw:
            result.failures.append(message)
        else:
            result.warnings.append(message)

    result.counts = {
        "標點": punctuation_count,
        "翻案句": len(pivots),
        "翻案腔變形": len(semantic_pivots),
        "同構排比": len(anaphoras),
        "名詞化": len(nominalizations),
        "黑話": len(jargon_matches),
        "硬停詞": len(stop_matches),
        "模型路標": len(road_signs),
        "需辨語境詞": len(context_matches),
        "抒情詞": len(lyric_matches),
        "洞察路標": len(marker_matches),
        "長前置成分": len(left_branches),
        "重修飾句": len(dense_de),
        "台灣用語": len(zh_tw_findings),
    }
    return result


def read_text(path: str) -> str:
    if path == "-":
        return sys.stdin.read()
    return Path(path).read_text(encoding="utf-8")


def print_result(result: CheckResult) -> None:
    print(f"漢字數 {result.total_han}")
    print("，".join(f"{label} {count}" for label, count in result.counts.items()))

    if result.failures:
        print("\n需要修改")
        for item in result.failures:
            print(f"- {item}")

    if result.warnings:
        print("\n需要人工判斷")
        for item in result.warnings:
            print(f"- {item}")

    if not result.failures and not result.warnings:
        print("\n沒有發現這份檢查器涵蓋的問題。")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="檢查中文成稿的硬限制、模型化形狀與台灣繁中用語"
    )
    parser.add_argument("path", help="Markdown 或文字檔路徑。使用 - 從標準輸入讀取")
    parser.add_argument(
        "--strict-zh-tw",
        action="store_true",
        help="將台灣繁中用語問題視為失敗，而非只提出提醒",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        text = read_text(args.path)
    except (OSError, UnicodeError) as error:
        print(f"無法讀取稿件。{error}", file=sys.stderr)
        return 2

    result = check_text(text, strict_zh_tw=args.strict_zh_tw)
    if result.total_han == 0:
        print("沒有偵測到漢字。", file=sys.stderr)
        return 2

    print_result(result)
    return result.exit_code


if __name__ == "__main__":
    raise SystemExit(main())
