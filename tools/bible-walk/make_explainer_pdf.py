"""Build "The Living Voice: How it is made" (the explainer PDF linked from Help).

    python tools/bible-walk/make_explainer_pdf.py

Writes assets/bible-walk/the-living-voice-how-it-is-made.pdf and a copy in
docs/. Every figure (episodes written and recorded, hours, quotations,
key verses) and the list of walks not yet live is counted from plans.py, the
scripts and recorded.json, so re-run it whenever books are added or recorded.
Needs reportlab and the Windows fonts Georgia and Segoe UI.
"""
import datetime
import glob
import os
import re
import shutil
import sys

from reportlab.lib.colors import HexColor
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, CondPageBreak, Frame, KeepTogether, PageBreak,
                                PageTemplate, Paragraph, Spacer, Table, TableStyle)

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import build_bible_walk as bw  # noqa: E402
from plans import PLANS  # noqa: E402

OUT = os.path.join(ROOT, "assets", "bible-walk", "the-living-voice-how-it-is-made.pdf")
COPY = os.path.join(ROOT, "docs", "the-living-voice-how-it-is-made.pdf")

NAVY, GOLD, INK, GREY = HexColor("#1f3a5f"), HexColor("#a67c1e"), HexColor("#222222"), HexColor("#555555")
SAND, RULE, GREEN = HexColor("#f4efe3"), HexColor("#d9cfb8"), HexColor("#2f6b3a")
WPM = 175  # the build's own estimate of reading pace

FONTS = "C:/Windows/Fonts"
for name, file in [("Georgia", "georgia.ttf"), ("Georgia-Bold", "georgiab.ttf"),
                   ("Georgia-Italic", "georgiai.ttf"), ("Georgia-BoldItalic", "georgiaz.ttf"),
                   ("SegoeUI", "segoeui.ttf"), ("SegoeUI-Bold", "segoeuib.ttf")]:
    pdfmetrics.registerFont(TTFont(name, os.path.join(FONTS, file)))
pdfmetrics.registerFontFamily("Georgia", normal="Georgia", bold="Georgia-Bold",
                              italic="Georgia-Italic", boldItalic="Georgia-BoldItalic")
pdfmetrics.registerFontFamily("SegoeUI", normal="SegoeUI", bold="SegoeUI-Bold",
                              italic="SegoeUI", boldItalic="SegoeUI-Bold")

# Albums as listeners meet them, in walk order: (label, plan ids, why here).
ALBUMS = [
    ("First Steps (Mark)", ["first-steps"], "Meet Jesus in action: the shortest, fastest Gospel, with the least background needed. Begins with a short episode on how to walk through a chapter."),
    ("The Big Picture", ["big-picture"], "Thirty key chapters, Genesis 1 to Revelation 21, in story order: a map of the whole Bible."),
    ("Luke, Acts", ["luke", "acts"], "Luke’s “orderly” account of Jesus, then his second volume: what happened next."),
    ("Genesis, Exodus 1–20", ["genesis", "exodus"], "The beginnings the New Testament keeps pointing back to; the exodus and the commandments."),
    ("John", ["john"], "Who Jesus is, heard once the listener has met him in action."),
    ("Ruth, Jonah, Esther, Daniel 1–6", ["ruth", "jonah", "esther", "daniel"], "Complete stories, each finished in a week or less."),
    ("Joshua, Judges, 1 and 2 Samuel", ["joshua", "judges", "1samuel", "2samuel"], "The story continues into the land and to King David."),
    ("James, Philippians, 1 Kings, 1 John, 2 Kings", ["james", "philippians", "1kings", "1john", "2kings"], "Short letters on living faith, placed between the two long books of Kings."),
    ("Ezra, Nehemiah", ["ezra", "nehemiah"], "The return from exile and the rebuilding; the Old Testament story is complete."),
    ("Haggai, Matthew", ["haggai", "matthew"], "The prophet of the rebuilt temple; then Matthew, best heard after the Old Testament."),
    ("Proverbs", ["proverbs"], "One chapter a day: wise choices about words, friends, work and money."),
    ("Ephesians, Colossians, Philemon", ["ephesians", "colossians", "philemon"], "Who we are in Christ, Jesus above everything, and a one-chapter letter about forgiveness."),
    ("Psalms (thirty favourites)", ["psalms"], "Prayers and songs for every feeling, once the listener knows David’s story."),
    ("Exodus 21–40, Numbers, Deuteronomy", ["exodus-tabernacle", "numbers", "deuteronomy"], "The tabernacle, the wilderness journey, and Moses’ farewell, which Jesus quoted."),
    ("Galatians, 1 and 2 Thessalonians", ["galatians", "1thessalonians", "2thessalonians"], "The fruit of the Spirit, and Jesus coming again."),
    ("Romans", ["romans"], "The fullest teaching of the gospel, once the listener is ready for it."),
    ("1 and 2 Timothy, Titus", ["1timothy", "2timothy", "titus"], "Letters to young leaders: “Let no man despise thy youth”."),
    ("1 and 2 Peter, 2 and 3 John, Jude", ["1peter", "2peter", "2john", "3john", "jude"], "Hope in hard times, and several short wins."),
    ("Job", ["job"], "Why good people suffer; James 5:11 pointed to Job’s patience."),
    ("The shorter prophets", ["micah", "habakkuk", "joel", "amos", "obadiah", "nahum", "zephaniah", "zechariah", "malachi"], "Micah to Malachi, each placed among the kings the listener now knows. Malachi closes the Old Testament."),
    ("1 and 2 Corinthians", ["1corinthians", "2corinthians"], "The love chapter, and a group of believers with problems."),
    ("Isaiah", ["isaiah"], "The great prophet of the coming Saviour; long, so it waits until the listener has stamina."),
    ("Ecclesiastes", ["ecclesiastes"], "What life is for: deeper questions for older listeners."),
    ("Jeremiah, Lamentations", ["jeremiah", "lamentations"], "The weeping prophet and the fall of Jerusalem, heard from the inside."),
    ("Daniel 7–12", ["daniel-visions"], "The visions: symbolic, so they come after the stories of chapters 1–6."),
    ("Leviticus, Hebrews", ["leviticus", "hebrews"], "The offerings told as pictures that point to Jesus, then the letter that explains them."),
    ("1 and 2 Chronicles", ["1chronicles", "2chronicles"], "Samuel and Kings retold from the temple’s side: a review."),
    ("Hosea, Ezekiel", ["hosea", "ezekiel"], "Hard imagery, told gently, for older listeners."),
    ("Song of Solomon", ["song-of-solomon"], "A love poem, for teens and adults, told gently."),
    ("Revelation", ["revelation"], "Last of all, because it draws on the whole Bible."),
]


# ---------------------------------------------------------------- figures

def gather():
    plans = {p["id"]: p for p in PLANS}
    listed = [pid for _, ids, _ in ALBUMS for pid in ids]
    missing = sorted(set(plans) - set(listed))
    unknown = sorted(set(listed) - set(plans))
    if missing or unknown:
        sys.exit(f"ALBUMS is out of step with plans.py: missing {missing}, unknown {unknown}")

    files = {os.path.splitext(os.path.basename(p))[0]: p
             for p in glob.glob(os.path.join(bw.SCRIPTS, "**", "*.txt"), recursive=True)}
    recorded = bw.read_recorded()
    words, quotes, keys, chapters = {}, 0, 0, set()
    for plan in PLANS:
        for eid in plan["episodes"]:
            fields, ks, _ = bw.read_script(files[eid])
            text = "\n".join(list(fields.values()) + [k["text"] for k in ks])
            words[eid] = len(text.split())
            quotes += len(bw.QUOTE.findall(text))
            keys += len(ks)
            if ks and not eid.startswith("bp-"):
                chapters.add((bw.book_slug(eid).rsplit("-", 1)[0], ks[0]["chapter"]))
    episodes = [e for p in PLANS for e in p["episodes"]]
    live = [e for e in episodes if recorded.get(e)]
    live_plans = [p for p in PLANS if all(recorded.get(e) for e in p["episodes"])]
    waiting = [p for p in PLANS if not any(recorded.get(e) for e in p["episodes"])]
    partly = [p for p in PLANS if p not in live_plans and p not in waiting]
    return {
        "plans": plans, "episodes": len(episodes), "albums": len(PLANS),
        "live": len(live), "live_hours": sum(recorded[e] for e in live) / 3600,
        "live_plans": live_plans, "waiting": waiting + partly, "partly": partly,
        "waiting_eps": sum(len(p["episodes"]) for p in waiting + partly),
        "waiting_hours": sum(words[e] for p in waiting + partly for e in p["episodes"]
                             if not recorded.get(e)) / WPM / 60,
        "quotes": quotes, "keys": keys, "chapters": len(chapters), "recorded": recorded, "words": words,
    }


def n(x):
    return f"{x:,}"


WORDS = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen " \
        "sixteen seventeen eighteen nineteen twenty".split()


def say(x):
    if x < len(WORDS):
        return WORDS[x]
    tens = "twenty thirty forty fifty sixty seventy eighty ninety".split()
    if x < 100:
        t, u = divmod(x, 10)
        return tens[t - 2] + (f"-{WORDS[u]}" if u else "")
    return n(x)


# ---------------------------------------------------------------- styles

def style(name, **kw):
    base = dict(fontName="Georgia", fontSize=10, leading=15, textColor=INK, spaceAfter=7)
    base.update(kw)
    return ParagraphStyle(name, **base)


BODY = style("body")
H1 = style("h1", fontName="SegoeUI-Bold", fontSize=17, leading=22, textColor=NAVY, spaceBefore=4, spaceAfter=8)
H2 = style("h2", fontName="SegoeUI-Bold", fontSize=12, leading=16, textColor=NAVY, spaceBefore=8, spaceAfter=4)
BULLET = style("bullet", leftIndent=14, bulletIndent=2, spaceAfter=4)
QUOTE = style("quote", fontName="Georgia-Italic", textColor=NAVY, leftIndent=18, rightIndent=30, spaceAfter=8)
CELL = style("cell", fontSize=8.5, leading=11.5, spaceAfter=0)
CELLB = style("cellb", fontName="Georgia-Bold", fontSize=8.5, leading=11.5, spaceAfter=0)
BOX = style("box", fontSize=8.5, leading=12.5, spaceAfter=0)
CENTER = style("center", alignment=TA_CENTER, textColor=GREY, fontSize=9.5, leading=14)


def P(text, st=BODY):
    return Paragraph(text, st)


def bullets(items):
    return [Paragraph(t, BULLET, bulletText="•") for t in items]


def quote(text, ref):
    return Paragraph(f"“{text}” <font name='Georgia' color='#555555'>({ref})</font>", QUOTE)


def table(rows, widths, header=True, bold_first=False):
    data = [[c if not isinstance(c, str) else Paragraph(c, CELLB if (header and r == 0) or (bold_first and i == 0) else CELL)
             for i, c in enumerate(row)] for r, row in enumerate(rows)]
    t = Table(data, colWidths=widths, repeatRows=1 if header else 0)
    cmds = [("GRID", (0, 0), (-1, -1), 0.5, RULE), ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ("LEFTPADDING", (0, 0), (-1, -1), 5), ("RIGHTPADDING", (0, 0), (-1, -1), 5)]
    if header:
        cmds.append(("BACKGROUND", (0, 0), (-1, 0), SAND))
    t.setStyle(TableStyle(cmds))
    return t


def box(flowables, pad=10):
    t = Table([[flowables]], colWidths=[W])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), SAND), ("BOX", (0, 0), (-1, -1), 0.6, RULE),
                           ("LEFTPADDING", (0, 0), (-1, -1), pad), ("RIGHTPADDING", (0, 0), (-1, -1), pad),
                           ("TOPPADDING", (0, 0), (-1, -1), pad), ("BOTTOMPADDING", (0, 0), (-1, -1), pad)]))
    return t


W = A4[0] - 4 * cm


def footer(canvas, doc):
    if doc.page == 1:
        return
    canvas.saveState()
    canvas.setStrokeColor(RULE)
    canvas.setLineWidth(0.6)
    canvas.line(2 * cm, 1.55 * cm, A4[0] - 2 * cm, 1.55 * cm)
    canvas.setFont("SegoeUI", 7.5)
    canvas.setFillColor(GREY)
    canvas.drawString(2 * cm, 1.2 * cm, "The Living Voice · How it is made, and how it stays faithful")
    canvas.drawRightString(A4[0] - 2 * cm, 1.2 * cm, f"Daily Grace · page {doc.page}")
    canvas.restoreState()


# ---------------------------------------------------------------- content

def build(s):
    month = datetime.date.today().strftime("%B %Y")
    total_bible_books = 66
    story = []

    # Cover
    story += [Spacer(1, 6 * cm),
              P("DAILY GRACE", style("k", fontName="SegoeUI-Bold", fontSize=9, textColor=GOLD, alignment=TA_CENTER)),
              P("The Living Voice", style("t", fontName="SegoeUI-Bold", fontSize=28, leading=36, textColor=NAVY, alignment=TA_CENTER)),
              P("<i>Why it does not begin at Genesis, how each chapter is told,<br/>and how it stays faithful to the King James Bible</i>",
                style("st", fontSize=12, leading=18, textColor=GREY, alignment=TA_CENTER)),
              Spacer(1, 2 * cm),
              box([P("<i>“So they read in the book in the law of God distinctly, and gave the sense, and caused them to understand the reading.”</i>",
                     style("cq", fontSize=11, leading=17, textColor=NAVY, alignment=TA_CENTER, spaceAfter=6)),
                   P("Nehemiah 8:8", style("cr", fontSize=8, textColor=GREY, alignment=TA_CENTER, spaceAfter=0))], pad=12),
              Spacer(1, 2.6 * cm),
              P(f"A guide for listeners, parents, teachers and church leaders<br/>{month}", CENTER),
              PageBreak()]

    # In short
    live_albums = len(s["live_plans"])
    story += [P("In short", H1), box([
        P("<b>The Living Voice</b> is the audio Bible guide inside Daily Grace. Each episode walks through <b>one chapter of the Bible</b> "
          "in about six to eight minutes: where we are in the story, what happens, three verses explained, how the chapter connects to "
          "the rest of Scripture, one thing to carry into the day, a question and a prayer."),
        P("<b>It is not in Bible order on purpose.</b> The Bible is a library, arranged by kind of book, not a course arranged in the order "
          "a newcomer should learn it. Almost every teaching guide we consulted advises beginners not to start at Genesis 1 and read straight "
          "through, because many people who do give up in Leviticus. So The Living Voice begins with Jesus in the short Gospel of Mark, gives "
          "the whole story of the Bible in thirty chapters, and then walks book by book in an order that builds understanding step by step. "
          "<b>Genesis is not skipped:</b> its first chapter opens The Big Picture, and all fifty chapters are the fifth album."),
        P(f"<b>Every book of the Bible is now written.</b> All {total_bible_books} books have their place in the walk, and every chapter of every "
          f"book is walked, except the Psalms, where thirty favourites are chosen: {n(s['chapters'])} chapters in all. {n(s['live'])} episodes are "
          f"recorded and live; the rest are being recorded, and the walks still to come are listed in section 2."),
        P(f"<b>It does not change the Bible.</b> Every quotation of Scripture in an episode is the King James text, and a computer check compares "
          f"each quotation with the KJV, word for word, before any episode can be made. Across all {n(s['episodes'])} episodes, that is "
          f"<b>{n(s['quotes'])} quotations</b>. The episode never invents an event or puts invented words in Scripture’s mouth. It tells each "
          f"chapter in its own order, and the full KJV chapter is always one tap away to read along.", style("last", spaceAfter=0)),
    ]), Spacer(1, 10), P("At a glance", H2), table([
        ["Episodes written", f"{n(s['episodes'])}, in {s['albums']} albums (plans), covering all {total_bible_books} books of the Bible"],
        ["Episodes recorded and live", f"{n(s['live'])}, in {live_albums} albums, about {s['live_hours']:.0f} hours of listening"],
        ["Written, not yet live", f"{n(s['waiting_eps'])}, in {len(s['waiting'])} albums, about {s['waiting_hours']:.0f} hours more (listed in section 2)"],
        ["Length of an episode", "About 6–8 minutes (1,050–1,350 words); book introductions about 4 minutes"],
        ["Bible text", "King James Version only, from the same database the Daily Grace Bible uses"],
        ["Scripture quotations checked", f"{n(s['quotes'])}, each matched word for word with the KJV"],
        ["Verses explained in depth", f"{n(s['keys'])} (three in every chapter)"],
        ["Stance", "Non-sectarian: no denominational positions, holidays or church practices"],
    ], [W * 0.38, W * 0.62], header=False), PageBreak()]

    # 1. Why not Genesis
    story += [P("1. Why The Living Voice does not begin at Genesis", H1),
              P("It is a fair question. If the Bible begins with “In the beginning”, why does The Living Voice begin with the Gospel of Mark? "
                "There are five reasons, and none of them means Genesis is less important."),
              P("The Bible is a library, not a single story told from front to back", H2),
              P("The order of books in our Bibles groups them by <i>kind</i>, not by the order of events or the order of learning. In the Old "
                "Testament come the books of the law, then history, then poetry and wisdom, then the prophets. In the New Testament come the four "
                "Gospels, then Acts, then the letters, then Revelation."),
              P("Because of that, the printed order is often not the order things happened. A few examples from books The Living Voice walks:")]
    story += bullets([
        "Most of the prophets, such as Isaiah, Jeremiah and Amos, spoke during the reigns told in 1 and 2 Kings, yet they are printed many books later.",
        "The story of Esther happened between the sixth and seventh chapters of Ezra, yet Esther is printed after Nehemiah.",
        "The letters of Paul were written during the journeys told in Acts, but they follow Acts in the printed order.",
        "The book of Job is printed among the poetry books, though many believe its events are among the oldest in the Bible."])
    story += [P("Reading the Bible “in order” is therefore already a choice between two orders: the printed order, or the order of events. "
                "Neither is wrong. But neither is the order a teacher would use for someone meeting the Bible for the first time."),
              P("Many people who start at Genesis 1 do not finish", H2),
              P("Before choosing an order, Daily Grace reviewed the advice of about twenty five Bible teaching ministries, publishers and study "
                "guides. Nearly all of them say the same thing: do not make Genesis to Revelation a beginner’s first plan. Genesis and the first "
                "half of Exodus are full of stories and are easy to love. But Leviticus, the third book, is chapter after chapter of laws about "
                "sacrifices and cleanness. One guide calls it the place where “many a resolution to read through the Bible was wrecked.” Numbers "
                "and Deuteronomy follow. Readers who do not yet know where the story is going, or why these laws matter, lose heart and stop."),
              P("The Living Voice does include Leviticus. It comes later in the walk, just before the letter to the Hebrews, which explains what "
                "those sacrifices were pointing to. Heard in that place, it makes sense, and it is far more likely to be finished."),
              P("The whole Bible points to Jesus, so we begin by meeting him", H2),
              P("On the road to Emmaus, Jesus himself showed how to read the Old Testament:"),
              quote("And beginning at Moses and all the prophets, he expounded unto them in all the scriptures the things concerning himself.", "Luke 24:27"),
              quote("Search the scriptures; for in them ye think ye have eternal life: and they are they which testify of me.", "John 5:39"),
              P("A listener who first meets Jesus in the Gospels hears Genesis differently: the promise to Abraham, the lamb God provides, the king "
                "from the line of Judah. That is why the walk opens with Mark, the shortest and most story-driven Gospel, which begins, “The "
                "beginning of the gospel of Jesus Christ, the Son of God.” It needs the least background, and it can be heard in full in about two hours."),
              P("A map before the journey", H2),
              P("The second album, The Big Picture, walks thirty key chapters from Genesis 1 to Revelation 21 in the order of the story: creation, "
                "the fall, Noah, Abraham, Joseph, the exodus, the commandments, the promised land, David, the kings, the exile, the return, and then "
                "the coming of Jesus, the cross, the resurrection and the new creation. Once a listener has that map, every later book has a place on it."),
              P("Genesis is early, and complete", H2),
              P("Genesis is not skipped or demoted. Its first chapter is the first episode of The Big Picture, and the whole book, all fifty chapters, "
                "is the fifth album, straight after Mark, The Big Picture, Luke and Acts. By then the listener knows that the story of Genesis leads "
                "to Jesus, and the book is heard with fresh eyes."),
              P("Finally, <b>the order is a recommendation, not a lock.</b> Every live album is open in the player, and a listener may begin "
                "wherever they like."),
              PageBreak()]

    # 2. The order
    story += [P("2. The order, and the reason for each step", H1),
              P("The walk is arranged the way a good teacher would lead a student from the first lesson to the hardest one. These are the "
                "principles behind every step:")]
    story += bullets([
        "<b>Meet Jesus first.</b> Begin with a Gospel, then the big picture of the whole Bible.",
        "<b>Story before teaching.</b> Concrete stories come before arguments, visions and symbols.",
        "<b>Finish a story before starting a new one.</b> Once the story of Israel’s kings begins, it is followed to its end.",
        "<b>A short letter between long books.</b> A four to six chapter letter after each long history gives a change of pace and an early finish.",
        "<b>Jesus’ own words before deep teaching.</b> The Gospels and simpler letters come before Romans and Hebrews.",
        "<b>Background before the books that need it.</b> Kings before the prophets who spoke to those kings; Leviticus just before Hebrews.",
        "<b>Hard passages later.</b> Books with mature content come once the listener is older in the faith.",
        "<b>Each book picks up a thread from the last.</b> James 1:5 promises wisdom to those who ask, and the next long book, 1 Kings, "
        "opens with Solomon asking for it."])

    rec = s["recorded"]
    rows = [["", "Album", "Episodes", "Why here", "Status"]]
    for i, (label, ids, why) in enumerate(ALBUMS, 1):
        eps = [e for pid in ids for e in s["plans"][pid]["episodes"]]
        done = sum(1 for e in eps if rec.get(e))
        status = "Live" if done == len(eps) else ("Not yet live" if done == 0 else f"Partly live ({done} of {len(eps)})")
        colour = "#2f6b3a" if status == "Live" else "#a67c1e"
        rows.append([str(i), label, " + ".join(str(len(s["plans"][pid]["episodes"])) for pid in ids), why,
                     f"<font color='{colour}'><b>{status}</b></font>"])
    story += [Spacer(1, 4), P("The whole walk, album by album", H2),
              table(rows, [W * 0.05, W * 0.24, W * 0.13, W * 0.42, W * 0.16])]

    # Not yet live
    wait_rows = [["Walk", "Episodes", "What it is"]]
    for p in s["waiting"]:
        done = sum(1 for e in p["episodes"] if rec.get(e))
        count = f"{len(p['episodes'])}" + (f" ({done} live)" if done else "")
        wait_rows.append([f"<b>{p['title']}</b><br/><i>{p['subtitle']}</i>", count, p["about"]])
    story += [CondPageBreak(6 * cm), P("Not yet live", H2),
              P(f"Every book is written and has passed every check in section 6. These {say(len(s['waiting']))} walks, "
                f"{n(s['waiting_eps'])} episodes and about {s['waiting_hours']:.0f} hours of listening, are waiting to be recorded. "
                f"Each one appears in the player as soon as it is recorded; until then it is hidden, so no listener meets an empty album."),
              table(wait_rows, [W * 0.28, W * 0.12, W * 0.60]),
              Spacer(1, 6),
              P("Where a book is split, such as Exodus or Daniel, its second half has its own place later in the walk. The order changes when a "
                "chapter is heard, never what it says."),
              PageBreak()]

    # 3. How each chapter is told
    story += [P("3. How each chapter is told", H1),
              P("Every chapter episode follows the same shape, so listeners always know where they are. It is <b>story first</b>: the chapter is "
                "told before it is explained, the way the Bible itself presents it."),
              table([["Part", "What it does"],
                     ["Title", "A phrase from the King James text of the chapter, such as “Count It All Joy” or “A Still Small Voice”."],
                     ["Hook", "A short picture to draw the listener in, taken from the chapter or from everyday life."],
                     ["Where we are", "What happened in the previous chapter, and what to listen for in this one."],
                     ["The story", "The chapter retold in plain words, in the order the chapter gives it, with the important lines in the KJV words."],
                     ["Three verses to hold on to", "Three verses from the chapter, each quoted in the KJV and explained, including any old words."],
                     ["The thread", "One or two other passages of Scripture that this chapter connects to, quoted in the KJV."],
                     ["Today", "One practical thing to carry into the day."],
                     ["Today’s question", "A question to think about or answer in the Faith Journal."],
                     ["Prayer", "A short prayer drawn from the chapter."],
                     ["Next on the walk", "A line that points to the next chapter."]], [W * 0.3, W * 0.7]),
              Spacer(1, 6),
              P("Each book also has an <b>introduction episode</b>: who wrote it, when and to whom, how it fits the story so far, three things to "
                "watch for, and a gentle word for parents where a book contains hard passages."),
              P("Where the content comes from", H2)]
    story += bullets([
        "<b>The KJV chapter itself.</b> Before an episode is written, the whole chapter is taken from the same King James database the Daily Grace Bible uses, and read verse by verse.",
        "<b>Daily Grace’s book guides.</b> Author, setting, audience and outline for each book, used in the introductions.",
        "<b>Scripture explaining Scripture.</b> Connections are made to other passages, never to outside traditions. When background is needed, such as what a cupbearer did or what a cubit was, it is given plainly as background.",
        "<b>Other books of the Bible.</b> Where another book tells more of the same event, it is named. For example, the account of King Manasseh’s repentance comes from 2 Chronicles 33, and the episode says so."])
    steps = ["The KJV text of the chapter is gathered and read in full.",
             "Three key verses are chosen: the verses that carry the chapter.",
             "The script is written, following the shape above and the storytelling rules in section 5.",
             "The build program checks the script (section 6). If any check fails, nothing is produced until it is fixed.",
             "A narration text is made for the voice. Only here are a few names respelled so the voice says them correctly, such as “Meekal” for Michal; the written transcript keeps the KJV spelling.",
             "The episode is recorded with a text-to-speech voice and uploaded.",
             "The length of each recording is measured, and its reading pace is checked, to catch a recording that has been cut short.",
             "The episode appears in the player, with the full KJV chapter to read along and the transcript of every word spoken."]
    story += [KeepTogether([P("How an episode is made, step by step", H2),
                            table([[str(i), t] for i, t in enumerate(steps, 1)], [W * 0.05, W * 0.95], header=False)]),
              PageBreak()]

    # 4. Nehemiah 8
    ep = style("ep", fontSize=8.5, leading=12.5, spaceAfter=0)
    story += [P("4. An example: Nehemiah chapter 8", H1),
              P("Here is how one real episode handles one real chapter. In Nehemiah 8, Ezra reads the law to the people, the Levites explain it, "
                "the people weep, and Nehemiah tells them, “the joy of the LORD is your strength.”"),
              P("<b>The chapter is told in its own order.</b> The episode follows the chapter from the people gathering at the water gate, through "
                "the reading, the explaining, the weeping and the feast of booths, to Ezra reading “day by day”. Nothing is moved, added or left "
                "out of the order of events."),
              P("<b>Scripture speaks in its own words.</b> Where the chapter’s own words matter most, the episode quotes them. For example:"),
              box([P("<i>From the episode:</i> “And he read therein before the street that was before the water gate from the morning until midday, "
                     "before the men and the women, and those that could understand; and the ears of all the people were attentive unto the book "
                     "of the law.” For hours, they stood and listened.", ep)], pad=8), Spacer(1, 7),
              P("The quoted words are Nehemiah 8:3 exactly as the KJV has them. The sentence after it is the episode’s own, and it only restates "
                "what the verse says."),
              P("<b>Each key verse is quoted in full, then explained.</b> One of the three verses in this episode is Nehemiah 8:8:"),
              box([P("<i>From the episode:</i> “So they read in the book in the law of God distinctly, and gave the sense, and caused them to "
                     "understand the reading.” Distinctly means clearly. Gave the sense means explained the meaning. It is not enough just to hear "
                     "the Bible read. We need to understand it. That is why good teachers matter, and why it is good to ask questions, and why we "
                     "explain the old words as we walk. God wants us to understand his Word.", ep)], pad=8), Spacer(1, 7),
              P("This verse is also the best description of what The Living Voice tries to do. Ezra read the law, and the Levites “gave the "
                "sense”. They did not replace the Scripture, or add to it. They helped the people understand it."),
              P("<b>Old words are explained.</b> Because The Living Voice keeps the King James text, every episode explains the words a modern "
                "listener may not know: here, “distinctly” and “gave the sense”. Elsewhere it explains words such as “charity” (love), "
                "“conversation” (way of life), “wroth” (very angry) and “besought” (begged)."),
              P("<b>Connections come from Scripture.</b> The thread of this episode quotes Psalm 119:130, “The entrance of thy words giveth light; "
                "it giveth understanding unto the simple,” and the words of the two disciples on the road to Emmaus."),
              PageBreak()]

    # 5. Faithful?
    story += [P("5. Is a retelling faithful? Does it lose the essence?", H1),
              P("A retelling is not the same as the text, and The Living Voice never claims to be. It is a guide, like a faithful teacher in a Bible "
                "class, who reads a passage, tells it again in simple words, and explains what it means. Here is exactly what is kept, what is "
                "shortened, and what is never done."),
              P("What is always kept", H2)]
    story += bullets([
        "<b>Every chapter, in order.</b> Each episode covers one whole chapter, and the chapters of a book follow one another in Bible order.",
        "<b>The events of the chapter, in the chapter’s order.</b> Who did what, and what happened as a result.",
        "<b>The words of Scripture, word for word.</b> Every quotation is the King James text, marked as a quotation, and checked by computer.",
        "<b>Three verses quoted and explained.</b> The verses that carry the meaning of the chapter are heard in full and explained in plain words.",
        "<b>The full text, alongside.</b> The player shows the complete KJV chapter to read along, and a transcript of every word spoken."])
    story += [P("What is shortened, and why", H2),
              P("Some chapters are long lists: family records (Ezra 2, Nehemiah 7), builders and gates (Nehemiah 3), temple measurements (1 Kings 6 "
                "and 7), or the same instructions repeated. An eight-minute episode cannot read every name. So the episode tells what the list is, "
                "names a few of its people and places, and explains why the Bible recorded it: that God knows his people by name, or that every "
                "family had a part in the work. The full list is always there to read alongside."),
              P("Long speeches and prayers are sometimes told in part, with their key lines quoted. Speech that is told rather than quoted is "
                "clearly a retelling: it is introduced with words such as “he says” or “God tells him” and is not presented as Scripture’s exact words."),
              P("What is handled gently", H2),
              P("The Bible is honest about violence and sin, and so is The Living Voice. But it is heard by families. So hard events are told plainly, "
                "without dwelling on details. For example, David’s sin with Bathsheba is told as “David sends messengers, and takes her. And he sins "
                "with her.”, and battles are told without counts of the dead. A few King James words that are unsuitable for young listeners, or "
                "that a text-to-speech voice reads badly, are not quoted in those verses, but the events themselves are always told. Where a book "
                "has especially hard chapters, its introduction says so, and suggests that parents listen first."),
              P("What is never done", H2)]
    story += bullets([
        "<b>No invented events.</b> Vivid wording is used to help the listener picture a scene, but nothing happens in an episode that does not happen in the chapter.",
        "<b>No invented Scripture.</b> Nothing is ever put inside quotation marks as the Bible’s words unless it is the exact KJV text.",
        "<b>No denominational teaching.</b> Where faithful Christians understand a passage in different ways, the episode says so in one line "
        "and does not take sides. Examples include the medium at Endor, the “lying spirit” in 1 Kings 22, Jephthah’s vow, the meaning of "
        "“eat my flesh” in John 6, and the beasts and the thousand years in Revelation.",
        "<b>No dates or holidays added.</b> The Bible’s own dates stay inside its own words. Episodes never tie biblical events to calendar "
        "dates, never set a date for the end of the world, and never assume a particular day, holiday or church practice.",
        "<b>No tradition presented as Scripture.</b> When the episode mentions something that comes from history or tradition rather than "
        "the Bible, it says so; otherwise it leaves it out."])
    story += [P("“Ye shall not add… neither shall ye diminish”", H2),
              quote("Ye shall not add unto the word which I command you, neither shall ye diminish ought from it, that ye may keep the "
                    "commandments of the LORD your God which I command you.", "Deuteronomy 4:2"),
              P("The Living Voice takes this warning seriously. It does not add to the Bible, because everything it says in its own words is clearly "
                "explanation, the same as a sermon or a Bible class, and every word presented as Scripture is the Scripture itself. It does not take "
                "away from the Bible, because no chapter is skipped, the events are not changed, and the complete text is offered beside every episode."),
              P("Listeners are encouraged to do what the Bereans did:"),
              quote("These were more noble than those in Thessalonica, in that they received the word with all readiness of mind, and searched "
                    "the scriptures daily, whether those things were so.", "Acts 17:11"),
              PageBreak()]

    # 6. Safeguards
    story += [P("6. The safeguards: what the computer checks", H1),
              P("Good intentions are not enough, so the rules are also enforced by the build program. Every script must pass every check below "
                "before any narration text, transcript or app data is made. If one check fails anywhere, the whole build stops."),
              table([["Check", "What it means for the listener"],
                     ["<b>Every quotation is the KJV, word for word.</b> Each phrase in quotation marks is compared with the complete King James "
                      "text in the Daily Grace database. Only the capital letter at the start may differ.",
                      f"Scripture is never misquoted, even by one letter. Across all {n(s['episodes'])} scripts, {n(s['quotes'])} quotations pass this check."],
                     ["<b>Key verses belong to the chapter.</b> The three verses explained must be verses of the chapter being walked.",
                      "An episode on James 3 always explains verses of James 3."],
                     ["<b>Every part is present.</b> Title, hook, where we are, story, three verses, thread, today, question, prayer and next.",
                      "Nothing is skipped, and every episode has the same reliable shape."],
                     ["<b>References are spoken in full.</b> No written references such as “3:16” outside a quotation.",
                      "Listeners hear “John chapter three, verse sixteen”, not abbreviations."],
                     ["<b>No times, days or holidays.</b> No “this morning”, “tonight”, weekday, month or holiday outside a quotation.",
                      "Episodes are right on any day, at any hour, and stay non-sectarian."],
                     ["<b>The right length.</b> Chapter episodes 1,050 to 1,350 words; introductions 500 to 850.",
                      "Each step is small enough to finish, and long enough to do the chapter justice."]], [W * 0.5, W * 0.5]),
              Spacer(1, 6),
              P("Small errors the check has caught", H2),
              P("The quotation check is strict, and it works. These are real examples of mistakes it caught and that were corrected before recording:")]
    story += bullets([
        "James 3:3 was first written as “horses mouths”; the KJV reads “horses’ mouths”.",
        "1 Corinthians 15:58 was first written as “unmoveable”; the KJV reads “unmovable”.",
        "Ephesians 2:5 was first written with a small “even”; the KJV has “us, Even when”, with a capital in the middle of the verse.",
        "A misplaced comma or a modern spelling is enough to stop the build until the words match the King James text exactly."])
    story += [P("After recording", H2)]
    story += bullets([
        "The length of every recording is measured, and its reading pace is compared with the script. A recording that runs much faster or "
        "slower than usual is flagged to be listened to again, because it may have been cut short.",
        "Names the voice gets wrong are respelled only in the text sent to the voice. The scripts, transcripts and quotations keep the King James spelling.",
        "Each recording’s address includes its length, so a re-recorded episode reaches listeners straight away instead of an old copy."])
    story += [PageBreak()]

    # 7. FAQ
    faq = [
        ("Why not simply read the King James text aloud?",
         "That is a good thing to do, and many audio Bibles do it. The Living Voice is something different: a guide that tells, explains and "
         "applies each chapter, like a teacher beside you. The KJV text is still there in every episode, in its quotations and in the read-along "
         "text. The two belong together."),
        ("Why the King James Version?",
         "Daily Grace is a King James Bible app. Using one translation throughout means every quotation can be checked against one fixed text, "
         "and listeners hear the same words they read. Its older words are explained as they come."),
        ("Why only three verses explained per chapter?",
         "Three verses keep each episode short enough to finish in a few minutes. They are chosen because they carry the chapter: its main "
         "promise, command or turning point. The rest of the chapter is told in the story."),
        ("What about passages where Christians disagree?",
         "The Living Voice is non-sectarian. Where faithful Christians understand a passage differently, the episode says so in one plain line, "
         "tells what the text says, and leaves the interpretation to the listener and their church."),
        ("Is the voice a real person?",
         "No. The episodes are read by a text-to-speech voice, and we want to be open about that. The scripts are prepared by the Daily Grace "
         "team, with the help of AI writing tools, under the rules in this guide. Neither the voice nor the tools decide what Scripture says: "
         "every quotation must match the King James text, and the build will not produce an episode until it does."),
        ("Will every book of the Bible be covered?",
         f"Yes. Every book is now written: {s['albums']} albums and {n(s['episodes'])} episodes. {say(live_albums).capitalize()} albums are "
         f"recorded and live, and the other {say(len(s['waiting']))} are being recorded. The list in section 2 shows which walks are still to come."),
        ("Can I listen in a different order?",
         "Yes. The order is a recommendation for those who want a path. Every live album is open in the player."),
        ("Are hard chapters left out for children?",
         "No chapter is left out. Hard chapters are told gently and honestly, and book introductions point out chapters that parents may want to hear first."),
    ]
    story += [P("7. Questions people ask", H1)]
    for q, a in faq:
        story += [KeepTogether([P(q, H2), P(a)])]
    story += [P("A closing word", H2),
              P("The Living Voice exists for one reason: to help people hear the Bible, understand it, and live it. It is not a new Bible, a summary "
                "that replaces the Bible, or a commentary with an agenda. It is a walking companion, one chapter at a time, that keeps God’s own "
                "words at the centre and always points back to the full text."),
              quote("All scripture is given by inspiration of God, and is profitable for doctrine, for reproof, for correction, for instruction "
                    "in righteousness:", "2 Timothy 3:16"),
              P("<i>The Living Voice, in Daily Grace. Grace for Today. Our Faith Tomorrow.</i>",
                style("tag", textColor=NAVY, alignment=TA_CENTER, spaceBefore=4))]
    return story


def chapters_label(episodes):
    nums = sorted(int(e.rsplit("-", 1)[1]) for e in episodes)
    intro = nums and nums[0] == 0
    ch = [x for x in nums if x]
    span = (f"{ch[0]}" if len(ch) == 1 else f"{ch[0]}–{ch[-1]}") if ch else ""
    return ("Intro + " if intro else "") + span


def listening(minutes):
    return f"{minutes:.0f} min" if minutes < 60 else f"{minutes / 60:.1f} h"


def summary_footer(canvas, doc):
    canvas.saveState()
    canvas.setStrokeColor(RULE)
    canvas.setLineWidth(0.6)
    canvas.line(2 * cm, 1.55 * cm, A4[0] - 2 * cm, 1.55 * cm)
    canvas.setFont("SegoeUI", 7.5)
    canvas.setFillColor(GREY)
    canvas.drawString(2 * cm, 1.2 * cm, "The Living Voice · Books not yet live")
    canvas.drawRightString(A4[0] - 2 * cm, 1.2 * cm, f"Daily Grace · page {doc.page}")
    canvas.restoreState()


def build_summary(s):
    """A short status sheet: every walk that is written but not yet live, in walk order."""
    rec, words = s["recorded"], s["words"]
    d = datetime.date.today()
    today = f"{d.day} {d:%B %Y}"
    waiting_ids = {p["id"] for p in s["waiting"]}
    books = sum(1 for p in s["waiting"])
    live_nos = [i for i, (_, ids, _) in enumerate(ALBUMS, 1) if not any(pid in waiting_ids for pid in ids)]
    live_span = f"{live_nos[0]}–{live_nos[-1]}" if live_nos == list(range(1, len(live_nos) + 1)) and live_nos else ", ".join(map(str, live_nos))
    story = [P("DAILY GRACE · THE LIVING VOICE", style("k2", fontName="SegoeUI-Bold", fontSize=8.5, textColor=GOLD, spaceAfter=2)),
             P("Books not yet live", style("t2", fontName="SegoeUI-Bold", fontSize=22, leading=28, textColor=NAVY, spaceAfter=2)),
             P(f"Written and checked, waiting to be recorded · status on {today}", style("s2", textColor=GREY, spaceAfter=10))]
    figures = table([
        ["Not yet live", f"<b>{books} walks · {n(s['waiting_eps'])} episodes · about {s['waiting_hours']:.0f} hours</b>"],
        ["Already live", f"{len(s['live_plans'])} walks · {n(s['live'])} episodes · about {s['live_hours']:.0f} hours"],
        ["Whole walk", f"{s['albums']} walks · {n(s['episodes'])} episodes · all 66 books of the Bible"],
    ], [W * 0.22, W * 0.78], header=False, bold_first=True)
    story += [figures, Spacer(1, 8)]

    rows = [["No.", "Walk", "Episodes", "Chapters", "Listening", "Theme"]]
    shade = []
    for i, (label, ids, _) in enumerate(ALBUMS, 1):
        todo = [pid for pid in ids if pid in waiting_ids]
        if not todo:
            continue
        first = len(rows)
        for j, pid in enumerate(todo):
            p = s["plans"][pid]
            eps = [e for e in p["episodes"] if not rec.get(e)]
            done = len(p["episodes"]) - len(eps)
            mins = sum(words[e] for e in eps) / WPM
            rows.append([str(i) if j == 0 else "", f"<b>{p['title']}</b>",
                         f"{len(eps)}" + (f" (+{done} live)" if done else ""),
                         chapters_label(p["episodes"]), listening(mins), f"<i>{p['subtitle']}</i>"])
        if len(shade) % 2 == 0:
            shade.append(("BACKGROUND", (0, first), (-1, len(rows) - 1), HexColor("#faf8f3")))
        else:
            shade.append(None)
    rows.append(["", "<b>Total</b>", f"<b>{n(s['waiting_eps'])}</b>", "", f"<b>{s['waiting_hours']:.0f} h</b>", ""])
    t = table(rows, [W * 0.08, W * 0.2, W * 0.12, W * 0.14, W * 0.11, W * 0.35])
    t.setStyle(TableStyle([c for c in shade if c] + [("BACKGROUND", (0, -1), (-1, -1), SAND),
                            ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5)]))
    story += [P("The list, in walk order", H2), t, Spacer(1, 10),
              P(f"<b>No.</b> is the album’s place in the recommended walk (albums {live_span} are live). <b>Chapters</b>: “Intro” is the book’s "
                "introduction episode. <b>Listening</b> is estimated from the script length at about 175 words a minute; the real length is "
                "measured when each episode is recorded. Each walk stays hidden in the app until it is recorded, then appears in the player.",
                style("note", fontSize=8.5, leading=12.5, textColor=GREY))]
    return story


SUMMARY = os.path.join(ROOT, "docs", "bible-walk", "living-voice-not-yet-live.pdf")


def main():
    s = gather()
    sdoc = BaseDocTemplate(SUMMARY, pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=1.8 * cm, bottomMargin=2.2 * cm,
                           title="The Living Voice: Books not yet live", author="Daily Grace",
                           subject="Walks that are written and checked but not yet recorded")
    sframe = Frame(sdoc.leftMargin, sdoc.bottomMargin, sdoc.width, sdoc.height, id="s", leftPadding=0, rightPadding=0,
                   topPadding=0, bottomPadding=0)
    sdoc.addPageTemplates([PageTemplate(id="s", frames=[sframe], onPage=summary_footer)])
    sdoc.build(build_summary(s))
    print(f"Wrote {os.path.relpath(SUMMARY, ROOT)}")
    doc = BaseDocTemplate(OUT, pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=2 * cm, bottomMargin=2.2 * cm,
                          title="The Living Voice: How it is made, and how it stays faithful", author="Daily Grace",
                          subject="Why The Living Voice is not in Bible order, how each chapter is told faithfully, and which walks are still to come")
    frame = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id="f", leftPadding=0, rightPadding=0,
                  topPadding=0, bottomPadding=0)
    doc.addPageTemplates([PageTemplate(id="p", frames=[frame], onPage=footer)])
    doc.build(build(s))
    if os.path.isdir(os.path.dirname(COPY)):
        shutil.copyfile(OUT, COPY)
    print(f"Wrote {os.path.relpath(OUT, ROOT)}: {s['episodes']} episodes, {s['live']} live ({s['live_hours']:.1f} h), "
          f"{len(s['waiting'])} walks not yet live ({s['waiting_eps']} episodes), {s['quotes']} quotes, {s['keys']} keys, "
          f"{s['chapters']} chapters.")


if __name__ == "__main__":
    main()
