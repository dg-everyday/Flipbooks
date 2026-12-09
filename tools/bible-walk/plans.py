# -*- coding: utf-8 -*-
"""The plans of The Living Voice (files and paths keep its working name, Bible Walk),
in the order the page shows them.

Each plan lists its episodes by id (docs/bible-walk/where-to-start.md). A chapter is
recorded once and used by every plan that walks through it. An episode with no script
or no recording yet shows in its plan as coming soon.

cover: {"symbol": "<Book>"} uses the book's symbol already on R2
       (images/symbols/<Book>-symbol.svg); {"image": "media:..."} a picture of its own.
"""

PLANS = [
    {
        "id": "first-steps",
        "title": "First Steps",
        "subtitle": "Meet Jesus in the book of Mark",
        "about": "Start here. How to walk through a chapter, then the shortest and fastest "
                 "Gospel, one chapter at a time.",
        "cover": {"symbol": "Mark"},
        "episodes": ["walk-00", "mark-00"] + [f"mark-{n:02d}" for n in range(1, 17)],
    },
    {
        "id": "big-picture",
        "title": "The Big Picture",
        "subtitle": "The whole Bible in 30 chapters",
        "about": "From the first chapter of Genesis to the last chapters of Revelation: the "
                 "one story every book belongs to.",
        "cover": {"image": "media:images/bible-walk/big-picture-cover.webp"},
        # Its own telling of each chapter (bp-…): where it stands in the whole
        # story, and what comes next in this plan. In the story's order.
        "episodes": ["big-picture-00"] + [f"bp-{c}" for c in [
            "genesis-01", "genesis-03", "genesis-06", "genesis-12", "genesis-22", "genesis-45",
            "exodus-03", "exodus-14", "exodus-20", "deuteronomy-06", "joshua-06", "ruth-01",
            "1samuel-17", "2samuel-07", "psalms-23", "proverbs-03", "1kings-18", "isaiah-53",
            "2kings-25", "jeremiah-31", "daniel-06", "nehemiah-02", "luke-02", "matthew-05",
            "luke-15", "john-11", "mark-15", "luke-24", "acts-02", "revelation-21",
        ]],
    },
    {
        "id": "luke",
        "title": "Luke",
        "subtitle": "Good Tidings of Great Joy",
        "about": "The whole Gospel of Luke, chapter by chapter: an orderly account of Jesus, "
                 "from the angel’s good tidings to the road to Emmaus.",
        "cover": {"symbol": "Luke"},
        "episodes": [f"luke-{n:02d}" for n in range(0, 25)],
    },
    {
        "id": "acts",
        "title": "Acts",
        "subtitle": "Ye Shall Be Witnesses unto Me",
        "about": "The Acts of the Apostles, chapter by chapter: Luke’s second book, from the "
                 "coming of the Holy Ghost in Jerusalem to Paul preaching in Rome.",
        "cover": {"symbol": "Acts"},
        "episodes": [f"acts-{n:02d}" for n in range(0, 29)],
    },
    {
        "id": "genesis",
        "title": "Genesis",
        "subtitle": "In the Beginning",
        "about": "The book of beginnings, chapter by chapter: creation, the fall and the flood, "
                 "and God’s promise carried through Abraham, Isaac, Jacob and Joseph.",
        "cover": {"symbol": "Genesis"},
        "episodes": [f"genesis-{n:02d}" for n in range(0, 51)],
    },
    {
        "id": "exodus",
        "title": "Exodus",
        "subtitle": "Let My People Go",
        "about": "The great rescue, chapter by chapter: Moses and the burning bush, the plagues "
                 "and the Passover, the Red Sea, and the commandments at Mount Sinai. Chapters 1 to 20.",
        "cover": {"symbol": "Exodus"},
        "episodes": [f"exodus-{n:02d}" for n in range(0, 21)],
    },
    {
        "id": "john",
        "title": "John",
        "subtitle": "That Ye Might Believe",
        "about": "The Gospel of John, chapter by chapter: the Word made flesh, seven signs, "
                 "the great I AM sayings, the cross, and the empty tomb.",
        "cover": {"symbol": "John"},
        "episodes": [f"john-{n:02d}" for n in range(0, 22)],
    },
    # The short wins: whole stories finished in a week or less, one album each.
    {
        "id": "ruth",
        "title": "Ruth",
        "subtitle": "Whither Thou Goest",
        "about": "A whole book in four chapters: Naomi’s loss, Ruth’s loyalty, the kindness of "
                 "Boaz, and a redeemer in Bethlehem. A short win, finished in a week.",
        "cover": {"symbol": "Ruth"},
        "episodes": [f"ruth-{n:02d}" for n in range(0, 5)],
    },
    {
        "id": "jonah",
        "title": "Jonah",
        "subtitle": "Salvation Is of the LORD",
        "about": "A whole book in four chapters: the prophet who ran from God, the storm and "
                 "the great fish, a city that turned back, and the God who is slow to anger.",
        "cover": {"symbol": "Jonah"},
        "episodes": [f"jonah-{n:02d}" for n in range(0, 5)],
    },
    {
        "id": "esther",
        "title": "Esther",
        "subtitle": "For Such a Time as This",
        "about": "A whole book in ten chapters: an orphan who becomes queen, a plot to destroy "
                 "her people, and a God who is never named, yet is at work in every turn.",
        "cover": {"symbol": "Esther"},
        "episodes": [f"esther-{n:02d}" for n in range(0, 11)],
    },
    {
        "id": "daniel",
        "title": "Daniel",
        "subtitle": "Our God Whom We Serve Is Able",
        "about": "The stories of Daniel, chapters 1 to 6: faithful young men in Babylon, a "
                 "king’s dream, the fiery furnace, the writing on the wall, and the lions’ den.",
        "cover": {"symbol": "Daniel"},
        "episodes": [f"daniel-{n:02d}" for n in range(0, 7)],
    },
    {
        "id": "joshua",
        "title": "Joshua",
        "subtitle": "Be Strong and of a Good Courage",
        "about": "Israel crosses the Jordan into the land God promised: Rahab and the scarlet "
                 "line, the walls of Jericho, the sun standing still, the land shared out by "
                 "lot, and Joshua’s last call to choose whom we will serve.",
        "cover": {"symbol": "Joshua"},
        "episodes": [f"joshua-{n:02d}" for n in range(0, 25)],
    },
    {
        "id": "judges",
        "title": "Judges",
        "subtitle": "The LORD Raised Up Judges",
        "about": "Israel forgets God again and again, and again and again he raises up a deliverer: "
                 "Deborah, Gideon, Samson and more. An honest book about a dark time, told gently, "
                 "that leaves us longing for a true King.",
        "cover": {"symbol": "Judges"},
        "episodes": [f"judges-{n:02d}" for n in range(0, 22)],
    },
    {
        "id": "1samuel",
        "title": "1 Samuel",
        "subtitle": "The LORD Looketh on the Heart",
        "about": "Hannah’s prayer, the boy Samuel who heard God’s voice, a nation that asked for a "
                 "king, Saul’s rise and fall, and a shepherd boy named David, chosen by God and "
                 "tested on the run.",
        "cover": {"symbol": "1 Samuel"},
        "episodes": [f"1samuel-{n:02d}" for n in range(0, 32)],
    },
    {
        "id": "2samuel",
        "title": "2 Samuel",
        "subtitle": "A Man After God’s Own Heart",
        "about": "David becomes king, brings the ark to Jerusalem and receives God’s promise of a "
                 "throne for ever. Then comes his great sin, his true repentance, and the sorrows "
                 "that follow in his family, and God’s mercy through it all.",
        "cover": {"symbol": "2 Samuel"},
        "episodes": [f"2samuel-{n:02d}" for n in range(0, 25)],
    },
    {
        "id": "james",
        "title": "James",
        "subtitle": "Be Ye Doers of the Word",
        "about": "A short, practical letter from James, the Lord’s brother: joy in trials, wisdom "
                 "from God, faith that shows itself in what we do, taming the tongue, drawing near "
                 "to God, and patient, earnest prayer.",
        "cover": {"symbol": "James"},
        "episodes": [f"james-{n:02d}" for n in range(0, 6)],
    },
    {
        "id": "philippians",
        "title": "Philippians",
        "subtitle": "Rejoice in the Lord Alway",
        "about": "Paul’s letter of joy, written in chains to the church that began with Lydia and a "
                 "jailer: to live is Christ, the mind of Christ who became a servant, pressing toward "
                 "the mark, and the peace of God that passeth all understanding.",
        "cover": {"symbol": "Philippians"},
        "episodes": [f"philippians-{n:02d}" for n in range(0, 5)],
    },
    {
        "id": "1kings",
        "title": "1 Kings",
        "subtitle": "A Wise and an Understanding Heart",
        "about": "Solomon asks God for wisdom and builds the temple of the LORD. Then his heart turns "
                 "away, the kingdom is torn in two, and the prophet Elijah stands alone against "
                 "Ahab, Jezebel and the prophets of Baal.",
        "cover": {"symbol": "1 Kings"},
        "episodes": [f"1kings-{n:02d}" for n in range(0, 23)],
    },
    {
        "id": "1john",
        "title": "1 John",
        "subtitle": "Beloved, Let Us Love One Another",
        "about": "A warm, simple letter from an eyewitness of Jesus to his little children: God is "
                 "light, so walk in the light; God is love, so love one another; and believe on the "
                 "Son of God, that ye may know that ye have eternal life.",
        "cover": {"symbol": "1 John"},
        "episodes": [f"1john-{n:02d}" for n in range(0, 6)],
    },
    {
        "id": "2kings",
        "title": "2 Kings",
        "subtitle": "They That Be with Us Are More",
        "about": "Elijah is taken up in a chariot of fire, and Elisha brings God’s mercy to widows, "
                 "children and even a Syrian general. Then Israel falls to Assyria, good kings "
                 "Hezekiah and Josiah turn Judah back to God, and at last Jerusalem falls to Babylon.",
        "cover": {"symbol": "2 Kings"},
        "episodes": [f"2kings-{n:02d}" for n in range(0, 26)],
    },
    {
        "id": "ezra",
        "title": "Ezra",
        "subtitle": "The Good Hand of Our God",
        "about": "God stirs the heart of Cyrus, and the exiles come home to rebuild the house of the "
                 "LORD. Through opposition and delay the temple is finished with joy, and Ezra the "
                 "scribe teaches the people to seek God’s Word, and to do it.",
        "cover": {"symbol": "Ezra"},
        "episodes": [f"ezra-{n:02d}" for n in range(0, 11)],
    },
    {
        "id": "nehemiah",
        "title": "Nehemiah",
        "subtitle": "Let Us Rise Up and Build",
        "about": "A king’s cupbearer weeps for Jerusalem’s broken walls, prays, and goes home to "
                 "rebuild them. Through mockery, threats and hardship the wall is finished in "
                 "fifty two days, and the people gather to hear God’s Word and renew their covenant.",
        "cover": {"symbol": "Nehemiah"},
        "episodes": [f"nehemiah-{n:02d}" for n in range(0, 14)],
    },
    {
        "id": "haggai",
        "title": "Haggai",
        "subtitle": "I Am with You, Saith the LORD",
        "about": "Four short messages from the prophet Haggai to the people home from Babylon: "
                 "consider your ways, and build the house of the LORD. When the work feels small, "
                 "God says be strong, and work, for I am with you, and promises that the glory of "
                 "this latter house shall be greater than of the former.",
        "cover": {"symbol": "Haggai"},
        "episodes": [f"haggai-{n:02d}" for n in range(0, 3)],
    },
    {
        "id": "matthew",
        "title": "Matthew",
        "subtitle": "The Kingdom of Heaven Is at Hand",
        "about": "The whole Gospel of Matthew, chapter by chapter: Jesus the promised King, the son "
                 "of David, in whom the prophets are fulfilled. The Sermon on the Mount, the parables "
                 "of the kingdom, the cross and the empty tomb, from Emmanuel, God with us, to lo, "
                 "I am with you alway.",
        "cover": {"symbol": "Matthew"},
        "episodes": [f"matthew-{n:02d}" for n in range(0, 29)],
    },
    {
        "id": "proverbs",
        "title": "Proverbs",
        "subtitle": "The Fear of the LORD Is the Beginning of Wisdom",
        "about": "One chapter a day of wise words from Solomon and others: a father’s counsel to his "
                 "son, Wisdom calling in the streets, and hundreds of short sayings about words, work, "
                 "money, friends and family, ending with the virtuous woman.",
        "cover": {"symbol": "Proverbs"},
        "episodes": [f"proverbs-{n:02d}" for n in range(0, 32)],
    },
    {
        "id": "ephesians",
        "title": "Ephesians",
        "subtitle": "Rooted and Grounded in Love",
        "about": "Paul’s letter about who we are in Christ: chosen, saved by grace, made one family, "
                 "filled with God’s love, walking in love and light at home and at work, and standing "
                 "strong in the whole armour of God.",
        "cover": {"symbol": "Ephesians"},
        "episodes": [f"ephesians-{n:02d}" for n in range(0, 7)],
    },
    {
        "id": "colossians",
        "title": "Colossians",
        "subtitle": "Christ Is All, and in All",
        "about": "Paul’s letter about how great Jesus is: the image of the invisible God, who made "
                 "all things and holds them together. In him we are complete, our sins are nailed to "
                 "his cross, and our lives are hid with Christ in God.",
        "cover": {"symbol": "Colossians"},
        "episodes": [f"colossians-{n:02d}" for n in range(0, 5)],
    },
    {
        "id": "philemon",
        "title": "Philemon",
        "subtitle": "Not Now as a Servant, but a Brother Beloved",
        "about": "Paul’s shortest letter: a runaway servant named Onesimus has found Christ, and "
                 "Paul sends him home to his master, asking him to welcome him back as a brother. "
                 "A one-chapter story of forgiveness and new beginnings.",
        "cover": {"symbol": "Philemon"},
        "episodes": [f"philemon-{n:02d}" for n in range(0, 2)],
    },
    {
        "id": "psalms",
        "title": "Psalms",
        "subtitle": "Let Every Thing That Hath Breath Praise the LORD",
        "about": "Thirty favourite psalms, arranged by theme: the two ways and God’s Word, God the "
                 "Creator, trusting God our shepherd and refuge, the God who knows us, songs for "
                 "sorrow, repentance and forgiveness, and praise. Israel’s song book teaches us to "
                 "bring every feeling to God.",
        "cover": {"symbol": "Psalms"},
        "episodes": [f"psalms-{n:03d}" for n in (
            0, 1, 2, 19, 119, 8, 104, 23, 121, 91, 46, 27, 62, 139, 13, 42, 22, 32, 51, 130,
            37, 90, 34, 103, 107, 84, 127, 133, 100, 145, 150)],
    },
    {
        "id": "exodus-tabernacle",
        "title": "Exodus 21–40",
        "subtitle": "Let Them Make Me a Sanctuary",
        "about": "The second half of Exodus: laws for daily life, the covenant sealed at Sinai, "
                 "the tabernacle where God would dwell among his people, the golden calf, and "
                 "the glory of the LORD filling the tabernacle. Chapters 21 to 40.",
        "cover": {"symbol": "Exodus"},
        "episodes": [f"exodus-{n:02d}" for n in range(21, 41)],
    },
    {
        "id": "numbers",
        "title": "Numbers",
        "subtitle": "The LORD Bless Thee, and Keep Thee",
        "about": "Israel follows the cloud through the wilderness: the twelve spies, the years of "
                 "wandering, water from the rock, the bronze serpent, Balaam and his donkey, and a "
                 "new generation on the edge of the promised land.",
        "cover": {"symbol": "Numbers"},
        "episodes": [f"numbers-{n:02d}" for n in range(0, 37)],
    },
    {
        "id": "deuteronomy",
        "title": "Deuteronomy",
        "subtitle": "Hear, O Israel",
        "about": "Moses speaks to a new generation on the edge of the promised land: the Ten "
                 "Commandments, “Hear, O Israel”, the words Jesus quoted in the wilderness, "
                 "the call to choose life, and Moses’ last look at the land.",
        "cover": {"symbol": "Deuteronomy"},
        "episodes": [f"deuteronomy-{n:02d}" for n in range(0, 35)],
    },
    {
        "id": "galatians",
        "title": "Galatians",
        "subtitle": "Stand Fast in the Liberty",
        "about": "Paul’s urgent letter about grace: we are made right with God by faith in Christ, "
                 "not by keeping the law. Christ has set us free, and his Spirit grows fruit in us: "
                 "love, joy, peace.",
        "cover": {"symbol": "Galatians"},
        "episodes": [f"galatians-{n:02d}" for n in range(0, 7)],
    },
    {
        "id": "1thessalonians",
        "title": "1 Thessalonians",
        "subtitle": "So Shall We Ever Be with the Lord",
        "about": "Paul writes to a young church that has suffered for its faith: thank God for "
                 "you, keep growing in love, do not grieve without hope, for the Lord himself "
                 "will come. Rejoice evermore, pray without ceasing, in every thing give thanks.",
        "cover": {"symbol": "1 Thessalonians"},
        "episodes": [f"1thessalonians-{n:02d}" for n in range(0, 6)],
    },
    {
        "id": "2thessalonians",
        "title": "2 Thessalonians",
        "subtitle": "The Lord Is Faithful",
        "about": "Paul’s second letter to Thessalonica: your faith is growing, do not be shaken "
                 "by rumours about the Lord’s coming, keep working while you wait, and be not "
                 "weary in well doing.",
        "cover": {"symbol": "2 Thessalonians"},
        "episodes": [f"2thessalonians-{n:02d}" for n in range(0, 4)],
    },
    {
        "id": "romans",
        "title": "Romans",
        "subtitle": "Not Ashamed of the Gospel",
        "about": "Paul’s fullest explanation of the good news: all have sinned, all may be made "
                 "right with God by faith in Jesus, there is no condemnation in Christ, and nothing "
                 "can separate us from the love of God. Then, a living sacrifice: how to live it out.",
        "cover": {"symbol": "Romans"},
        "episodes": [f"romans-{n:02d}" for n in range(0, 17)],
    },
    {
        "id": "1timothy",
        "title": "1 Timothy",
        "subtitle": "Let No Man Despise Thy Youth",
        "about": "Paul writes to young Timothy, leading the church in Ephesus: Christ Jesus came "
                 "into the world to save sinners; pray for everyone; be an example; godliness with "
                 "contentment is great gain; fight the good fight of faith.",
        "cover": {"symbol": "1 Timothy"},
        "episodes": [f"1timothy-{n:02d}" for n in range(0, 7)],
    },
    {
        "id": "2timothy",
        "title": "2 Timothy",
        "subtitle": "I Have Fought a Good Fight",
        "about": "Paul’s last letter, written from prison in Rome to his dear son in the faith: "
                 "God hath not given us the spirit of fear; be a good soldier; all scripture is "
                 "given by inspiration of God; I have finished my course, I have kept the faith.",
        "cover": {"symbol": "2 Timothy"},
        "episodes": [f"2timothy-{n:02d}" for n in range(0, 5)],
    },
    {
        "id": "titus",
        "title": "Titus",
        "subtitle": "The Grace of God That Bringeth Salvation",
        "about": "Paul writes to Titus on the island of Crete: choose good leaders, teach sound "
                 "doctrine to young and old, and be ready to every good work, because God saved us "
                 "not by works of righteousness, but according to his mercy.",
        "cover": {"symbol": "Titus"},
        "episodes": [f"titus-{n:02d}" for n in range(0, 4)],
    },
    {
        "id": "1peter",
        "title": "1 Peter",
        "subtitle": "A Lively Hope",
        "about": "Peter writes to believers scattered far from home and suffering for their faith: "
                 "a living hope through the risen Jesus, a chosen people, ready to give an answer, "
                 "and casting all your care upon him, for he careth for you.",
        "cover": {"symbol": "1 Peter"},
        "episodes": [f"1peter-{n:02d}" for n in range(0, 6)],
    },
    {
        "id": "2peter",
        "title": "2 Peter",
        "subtitle": "Grow in Grace",
        "about": "Peter’s last letter: add to your faith, remember that we saw his majesty on the "
                 "holy mount, beware of false teachers, and wait patiently, for one day is with the "
                 "Lord as a thousand years, and he is not willing that any should perish.",
        "cover": {"symbol": "2 Peter"},
        "episodes": [f"2peter-{n:02d}" for n in range(0, 4)],
    },
    {
        "id": "2john",
        "title": "2 John",
        "subtitle": "Walking in Truth and Love",
        "about": "A short letter from John the elder to the elect lady and her children: walk in "
                 "truth, love one another, and do not be fooled by those who deny that Jesus Christ "
                 "is come in the flesh.",
        "cover": {"symbol": "2 John"},
        "episodes": [f"2john-{n:02d}" for n in range(0, 2)],
    },
    {
        "id": "3john",
        "title": "3 John",
        "subtitle": "No Greater Joy",
        "about": "John the elder writes to his friend Gaius: I have no greater joy than to hear "
                 "that my children walk in truth. Welcome travelling believers, and follow not that "
                 "which is evil, but that which is good.",
        "cover": {"symbol": "3 John"},
        "episodes": [f"3john-{n:02d}" for n in range(0, 2)],
    },
    {
        "id": "jude",
        "title": "Jude",
        "subtitle": "Able to Keep You from Falling",
        "about": "A short, urgent letter from Jude, brother of James: earnestly contend for the "
                 "faith, keep yourselves in the love of God, and trust him that is able to keep you "
                 "from falling.",
        "cover": {"symbol": "Jude"},
        "episodes": [f"jude-{n:02d}" for n in range(0, 2)],
    },
    {
        "id": "job",
        "title": "Job",
        "subtitle": "I Know That My Redeemer Liveth",
        "about": "A good man loses everything, and asks why. His friends think they know the "
                 "answer, but they are wrong. Job pours out his heart to God, holds on to hope, "
                 "and at last meets God in the whirlwind, and finds that God is enough.",
        "cover": {"symbol": "Job"},
        "episodes": [f"job-{n:02d}" for n in range(0, 43)],
    },
    {
        "id": "micah",
        "title": "Micah",
        "subtitle": "To Do Justly, and to Love Mercy",
        "about": "A country prophet speaks up for the poor in the days of King Hezekiah: swords "
                 "beaten into plowshares, a ruler born in little Bethlehem, what the LORD requires, "
                 "and a God who delights in mercy.",
        "cover": {"symbol": "Micah"},
        "episodes": [f"micah-{n:02d}" for n in range(0, 8)],
    },
    {
        "id": "habakkuk",
        "title": "Habakkuk",
        "subtitle": "The Just Shall Live by His Faith",
        "about": "A prophet asks God hard questions, waits on the watchtower for the answer, and "
                 "learns to rejoice in the LORD even when the fig tree does not blossom.",
        "cover": {"symbol": "Habakkuk"},
        "episodes": [f"habakkuk-{n:02d}" for n in range(0, 4)],
    },
    {
        "id": "joel",
        "title": "Joel",
        "subtitle": "I Will Pour Out My Spirit",
        "about": "After a plague of locusts, Joel calls the people to rend their hearts, promises "
                 "that God will restore the years the locust hath eaten, and that he will pour out "
                 "his Spirit on all flesh.",
        "cover": {"symbol": "Joel"},
        "episodes": [f"joel-{n:02d}" for n in range(0, 4)],
    },
    {
        "id": "amos",
        "title": "Amos",
        "subtitle": "Let Judgment Run Down as Waters",
        "about": "A shepherd from Tekoa goes north to warn a rich, comfortable kingdom that cheats "
                 "the poor: seek the LORD and live, and let justice roll down like a river.",
        "cover": {"symbol": "Amos"},
        "episodes": [f"amos-{n:02d}" for n in range(0, 10)],
    },
    {
        "id": "obadiah",
        "title": "Obadiah",
        "subtitle": "The Kingdom Shall Be the LORD’s",
        "about": "The shortest book of the Old Testament: proud Edom, who stood by when Jerusalem "
                 "fell, is warned, and the kingdom shall be the LORD’s.",
        "cover": {"symbol": "Obadiah"},
        "episodes": [f"obadiah-{n:02d}" for n in range(0, 2)],
    },
    {
        "id": "nahum",
        "title": "Nahum",
        "subtitle": "The LORD Is Good, a Strong Hold",
        "about": "The fall of cruel Nineveh, the city that once repented in Jonah’s day: the LORD "
                 "is slow to anger, and a strong hold in the day of trouble.",
        "cover": {"symbol": "Nahum"},
        "episodes": [f"nahum-{n:02d}" for n in range(0, 4)],
    },
    {
        "id": "zephaniah",
        "title": "Zephaniah",
        "subtitle": "He Will Rejoice over Thee with Singing",
        "about": "In young King Josiah’s day, Zephaniah warns of the day of the LORD, calls the meek "
                 "to seek him, and ends with God rejoicing over his people with singing.",
        "cover": {"symbol": "Zephaniah"},
        "episodes": [f"zephaniah-{n:02d}" for n in range(0, 4)],
    },
    {
        "id": "zechariah",
        "title": "Zechariah",
        "subtitle": "Not by Might, nor by Power",
        "about": "Visions to encourage the builders who came home from Babylon: not by might, nor by "
                 "power, but by my spirit; and a king who comes lowly, riding upon a colt.",
        "cover": {"symbol": "Zechariah"},
        "episodes": [f"zechariah-{n:02d}" for n in range(0, 15)],
    },
    {
        "id": "malachi",
        "title": "Malachi",
        "subtitle": "Behold, I Will Send My Messenger",
        "about": "The last book of the Old Testament: God says, I have loved you, calls his people "
                 "back from careless worship, and promises a messenger to prepare the way.",
        "cover": {"symbol": "Malachi"},
        "episodes": [f"malachi-{n:02d}" for n in range(0, 5)],
    },
    {
        "id": "1corinthians",
        "title": "1 Corinthians",
        "subtitle": "The Greatest of These Is Charity",
        "about": "Paul writes to a gifted but quarrelling church in the busy city of Corinth: the "
                 "foolishness of the cross, one body with many members, the love chapter, and the "
                 "great chapter on the resurrection: O death, where is thy sting?",
        "cover": {"symbol": "1 Corinthians"},
        "episodes": [f"1corinthians-{n:02d}" for n in range(0, 17)],
    },
    {
        "id": "2corinthians",
        "title": "2 Corinthians",
        "subtitle": "My Grace Is Sufficient for Thee",
        "about": "Paul opens his heart to the church in Corinth: the God of all comfort, treasure in "
                 "earthen vessels, a new creature in Christ, a cheerful giver, and strength made "
                 "perfect in weakness.",
        "cover": {"symbol": "2 Corinthians"},
        "episodes": [f"2corinthians-{n:02d}" for n in range(0, 14)],
    },
    {
        "id": "isaiah",
        "title": "Isaiah",
        "subtitle": "Unto Us a Child Is Born",
        "about": "The great prophet who saw the Lord, high and lifted up: warnings to a proud "
                 "nation, the promise of Immanuel, comfort for God’s people, the suffering servant "
                 "wounded for our transgressions, and new heavens and a new earth.",
        "cover": {"symbol": "Isaiah"},
        "episodes": [f"isaiah-{n:02d}" for n in range(0, 67)],
    },
    {
        "id": "ecclesiastes",
        "title": "Ecclesiastes",
        "subtitle": "Remember Now Thy Creator",
        "about": "A wise old king searches for what life is for: pleasure, work, money and wisdom "
                 "all vanish like breath under the sun. A time for everything, two are better than "
                 "one, enjoy God’s gifts, and in the end, fear God and keep his commandments.",
        "cover": {"symbol": "Ecclesiastes"},
        "episodes": [f"ecclesiastes-{n:02d}" for n in range(0, 13)],
    },
    {
        "id": "jeremiah",
        "title": "Jeremiah",
        "subtitle": "The Weeping Prophet",
        "about": "Called when he was young, Jeremiah warns Judah for a lifetime to turn back to God "
                 "before Babylon comes. He is mocked, beaten and dropped into a muddy pit, yet he buys "
                 "a field in hope, and promises a new covenant written on the heart.",
        "cover": {"symbol": "Jeremiah"},
        "episodes": [f"jeremiah-{n:02d}" for n in range(0, 53)],
    },
    {
        "id": "lamentations",
        "title": "Lamentations",
        "subtitle": "Great Is Thy Faithfulness",
        "about": "Five sad poems about Jerusalem after it fell, honest tears poured out to God. "
                 "And right in the middle, a shining hope: his compassions fail not, they are new "
                 "every day; great is thy faithfulness.",
        "cover": {"symbol": "Lamentations"},
        "episodes": [f"lamentations-{n:02d}" for n in range(0, 6)],
    },
    {
        "id": "daniel-visions",
        "title": "Daniel 7–12",
        "subtitle": "One like the Son of Man",
        "about": "The second half of Daniel: visions of beasts and kingdoms, the Ancient of days on "
                 "his throne, one like the Son of man, Daniel’s great prayer, an angel’s visit, and "
                 "the promise that the wise shall shine as the stars. Chapters 7 to 12.",
        "cover": {"symbol": "Daniel"},
        "episodes": [f"daniel-{n:02d}" for n in range(7, 13)],
    },
    {
        "id": "leviticus",
        "title": "Leviticus",
        "subtitle": "Ye Shall Be Holy",
        "about": "How a holy God can live among his people: the offerings, the priests, clean and "
                 "unclean, the great Day of Atonement, the feasts, and the call to love thy "
                 "neighbour as thyself. A book full of pictures that point to Jesus.",
        "cover": {"symbol": "Leviticus"},
        "episodes": [f"leviticus-{n:02d}" for n in range(0, 28)],
    },
    {
        "id": "hebrews",
        "title": "Hebrews",
        "subtitle": "Looking unto Jesus",
        "about": "Jesus is better: greater than the angels, greater than Moses, our great High "
                 "Priest who offered himself once for all. Then the great roll call of faith, and "
                 "the race set before us, looking unto Jesus the author and finisher of our faith.",
        "cover": {"symbol": "Hebrews"},
        "episodes": [f"hebrews-{n:02d}" for n in range(0, 14)],
    },
    {
        "id": "1chronicles",
        "title": "1 Chronicles",
        "subtitle": "Seek His Face Continually",
        "about": "God’s family tree from Adam to the people who came home from Babylon, then the "
                 "story of King David told again: the ark brought to Jerusalem with singing, God’s "
                 "promise of a house for ever, and everything made ready for the temple.",
        "cover": {"symbol": "1 Chronicles"},
        "episodes": [f"1chronicles-{n:02d}" for n in range(0, 30)],
    },
    {
        "id": "2chronicles",
        "title": "2 Chronicles",
        "subtitle": "If My People Shall Humble Themselves",
        "about": "Solomon builds the temple and the glory of the LORD fills it. Then the kings of "
                 "Judah, good and bad, from Rehoboam to the fall of Jerusalem, and a promise of "
                 "mercy for all who turn back and seek God’s face.",
        "cover": {"symbol": "2 Chronicles"},
        "episodes": [f"2chronicles-{n:02d}" for n in range(0, 37)],
    },
    {
        "id": "hosea",
        "title": "Hosea",
        "subtitle": "I Will Love Them Freely",
        "about": "A prophet whose own family story shows God’s faithful love for a people who keep "
                 "wandering away: a wife brought home again, a son called out of Egypt, a God whose "
                 "heart cannot give his people up, and an invitation to return and be healed.",
        "cover": {"symbol": "Hosea"},
        "episodes": [f"hosea-{n:02d}" for n in range(0, 15)],
    },
    {
        "id": "ezekiel",
        "title": "Ezekiel",
        "subtitle": "They Shall Know That I Am the LORD",
        "about": "A priest far away in Babylon sees the glory of God and becomes a watchman for his "
                 "people. He acts out God’s warnings, watches the glory leave the temple, and then "
                 "brings hope: a new heart, a good shepherd, dry bones that live, and a river of life.",
        "cover": {"symbol": "Ezekiel"},
        "episodes": [f"ezekiel-{n:02d}" for n in range(0, 49)],
    },
    {
        "id": "song-of-solomon",
        "title": "Song of Solomon",
        "subtitle": "Many Waters Cannot Quench Love",
        "about": "A song of love between a bride and her beloved, celebrating love and faithfulness "
                 "as good gifts from God. Christians have also heard in it a picture of the love "
                 "between God and his people: his banner over me was love.",
        "cover": {"symbol": "Song of Solomon"},
        "episodes": [f"song-of-solomon-{n:02d}" for n in range(0, 9)],
    },
    {
        "id": "revelation",
        "title": "Revelation",
        "subtitle": "Behold, I Make All Things New",
        "about": "John, exiled on a small island, sees Jesus in glory and writes letters to seven "
                 "groups of believers. Then heaven opens: a throne, a Lamb who is worthy, the long "
                 "battle between good and evil, and at last a new heaven and a new earth, where God "
                 "wipes away every tear.",
        "cover": {"symbol": "Revelation"},
        "episodes": [f"revelation-{n:02d}" for n in range(0, 23)],
    },
]

# Pictures for episodes that are not a chapter of a book (an intro to the walk or a plan).
EPISODE_ART = {
    "walk-00": "media:images/bible-walk/walk-00-cover.webp",
    "big-picture-00": "media:images/bible-walk/big-picture-cover.webp",
}

# Labels for episodes that are not a chapter of a book.
EPISODE_LABELS = {
    "walk-00": "Start here",
    "big-picture-00": "The Big Picture",
}
