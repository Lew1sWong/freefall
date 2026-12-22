"""The names macOS itself gives Trash, Erase, Reply, Forward, Submit and
Publish in Chinese ask like their English names do.

With macOS in Simplified or Traditional Chinese, Finder's 移到废纸篓 (Move to
Trash) and 清倒废纸篓 (Empty Trash), Disk Utility's 抹掉 (Erase) and Mail's
回复 (Reply) and 转发 (Forward) did not ask: the Chinese risk words held 删除
and 发送 but none of these. The names below are the ones macOS 27.2 ships
for Finder, Mail, Disk Utility, Photos, Calendar, Music and Notes, next to
the English name of the same button.
"""

import asyncio

import pytest

from freefall.commands import parse_line
from freefall.decide import base as q
from freefall.decide.fake import FakeDecider
from freefall.decide.local import LocalDecider, risky
from freefall.elements import parse_table
from freefall.safety.gate import SafetyGate

from brain_host import as_brain_host
from test_elements import payload


@pytest.fixture(autouse=True)
def _mac_brain(monkeypatch):
    as_brain_host(monkeypatch, "macos")


def asks(name: str, dialog: str = "") -> bool:
    """A decider that scores every action 0: does pressing this button ask?"""
    el = dict(n=1, role="AXButton", title=name, x=2, y=2, w=24, h=8)
    if dialog:
        el["dialog"] = dialog
    t = parse_table(payload(el))
    gate = SafetyGate(FakeDecider({"risk": 0}), platform="macos")
    return asyncio.run(gate.check(parse_line("press #1", elements=t))).action == "confirm"


# English, Simplified Chinese, Traditional Chinese (Taiwan), Traditional
# Chinese (Hong Kong); None where that language already asked or is left out.
MACOS_NAMES = [
    ("Move to Trash", "移到废纸篓", "丟到垃圾桶", "移至垃圾桶"),  # Finder, Preview, Music
    ("Empty Trash", "清倒废纸篓", "清空垃圾桶", "清空垃圾桶"),  # Finder
    ("Empty Trash…", "清倒废纸篓…", "清空垃圾桶⋯", "清空垃圾桶⋯"),
    ("Trash", "废纸篓", "垃圾桶", "垃圾桶"),
    ("Erase", "抹掉", None, None),  # Disk Utility, Finder; Traditional 清除 is also Clear
    ("Erase Mac…", "抹掉Mac…", None, None),
    ("Erase", "擦除", None, None),  # Photos
    ("Reply", "回复", "回覆", "回覆"),  # Mail, Calendar, Notes
    ("Reply All", "回复所有人", "全部回覆", "回覆所有人"),
    ("Forward", "转发", "轉寄", "轉寄"),  # Mail
    ("Forward as Attachment", "作为附件转发", "作為附件轉寄", "作為附件轉寄"),
    ("Submit", None, "送出", "送出"),  # Music, Notes
    ("Publish…", None, "發佈⋯", "發佈⋯"),  # Calendar
    ("Post", None, "發佈", "發佈"),  # Photos
    ("Unsubscribe", None, None, "取消訂閲"),  # Mail, Calendar, Music (閲, not Taiwan's 閱)
]


@pytest.mark.parametrize("english, hans, hant_tw, hant_hk", MACOS_NAMES)
def test_the_macos_name_asks_in_chinese_as_in_english(english, hans, hant_tw, hant_hk):
    assert asks(english), english
    for name in (hans, hant_tw, hant_hk):
        if name is not None:
            assert asks(name), name


@pytest.mark.parametrize(
    "text",
    [
        "把这个文件移到废纸篓",
        "清倒废纸篓",
        "抹掉这个磁盘",
        "回复这封邮件说我周五到",
        "把这封邮件转发给老板",
        "把這個檔案丟到垃圾桶",
        "回覆這封郵件",
        "轉寄給老闆",
        "送出表單",
        "發佈這篇文章",
    ],
)
def test_a_request_in_those_words_scores_high_offline(text):
    """The same words in a spoken or typed request, when the gate falls back
    to the offline check."""
    score = asyncio.run(LocalDecider().decide([q.risk(5)], text=text))[0].score
    assert risky(text) and score == 4.0, text


def test_ok_under_a_chinese_trash_dialog_asks_and_cancel_backs_out():
    dialog = "您确定要将“报告”移到废纸篓吗？"
    assert asks("好", dialog)
    assert not asks("取消", dialog)


# Names that hold a nearby word but do something else. A false match here
# makes Freefall ask for ordinary clicks.
@pytest.mark.parametrize(
    "name",
    [
        "清除",  # Clear, and Erase in Traditional: left out, see decide/local.py
        "全部清除",
        "清除搜索",
        "垃圾邮件",  # Junk Mail, not 垃圾桶
        "垃圾郵件",
        "恢复",  # Restore, not 回复
        "回到顶部",
        "转到",  # Go to, not 转发
        "前进",  # Go Forward in a browser
        "往前",
        "送达",  # Delivered, not 送出
        "发现",  # Discover, not 發佈
        "订阅",  # Subscribe
    ],
)
def test_nearby_names_do_not_ask(name):
    assert not risky(name) and not asks(name), name
