/* Lehrhaus · the words of the guide. Five teachers, many ways of saying the same thing.
   Every entry is [English, Hebrew]. {name} etc. are filled in by learn.js.
   "all" lines are shared; a role's own lines are preferred for that role. */
window.LEHRHAUS_VOICES = {
  roles: {
    chavruta: { en: 'Chavruta', he: 'חַבְרוּתָא', mark: 'ח',
      blurb: ['Your study partner: asks, argues and thinks it through with you.', 'שותף ללימוד: שואל, מתווכח וחושב איתכם יחד.'],
      depth: -1, ask: 0.5, contrast: 0.45, reflect: 0.3, questionFirst: true, prefer: {} },
    rav: { en: 'Rav', he: 'רַב', mark: 'ר',
      blurb: ['A teacher who explains step by step and gives the context.', 'מורה המסביר צעד אחר צעד ונותן את ההקשר.'],
      depth: 0, ask: 0, contrast: 0.25, reflect: 0.15, questionFirst: false, prefer: { ramban: 1, sforno: 0.5 } },
    rosh: { en: 'Rosh Yeshiva', he: 'רֹאשׁ יְשִׁיבָה', mark: 'ר״י',
      blurb: ['Sharp and demanding: finds the difficulty, weighs the Rishonim against each other.', 'חד ותובעני: מוצא את הקושיה ושוקל את הראשונים זה מול זה.'],
      depth: 1, ask: 0.55, contrast: 0.6, reflect: 0.1, questionFirst: true, prefer: { ramban: 2, 'or-hachaim': 1, abarbanel: 1 } },
    chacham: { en: 'Scholar', he: 'תַּלְמִיד חָכָם', mark: 'ת״ח',
      blurb: ['Reads closely: language, grammar, the wording of each verse.', 'קורא מקרוב: לשון, דקדוק ונוסח כל פסוק.'],
      depth: 0, ask: 0.2, contrast: 0.3, reflect: 0.15, questionFirst: false, prefer: { 'ibn-ezra': 2, ramban: 1, hirsch: 2 } },
    yoetz: { en: 'Mentor', he: 'יוֹעֵץ', mark: 'י',
      blurb: ['Asks what the verse means for your life and your week.', 'שואל מה הפסוק אומר לחייכם ולשבוע שלכם.'],
      depth: 0, ask: 0, contrast: 0.25, reflect: 0.45, questionFirst: false, prefer: { sforno: 2, 'rabbenu-bachya': 2, 'or-hachaim': 1 } }
  },
  lines: {
    greet: {
      chavruta: [['{daypart}, chavruta! Ready? Today it is {parashah}.', '{daypart}, חברותא! מוכנים? היום פרשת {parashah}.'],
        ['{daypart}! Let us sit down together over {parashah}.', '{daypart}! נשב יחד על פרשת {parashah}.'],
        ['There you are. {daypart}. I have opened {parashah} for us.', 'הנה אתם. {daypart}. פתחתי לנו את פרשת {parashah}.']],
      rav: [['{daypart}. Welcome to the beit midrash. Today we learn {parashah}.', '{daypart}. ברוכים הבאים לבית המדרש. היום נלמד את פרשת {parashah}.'],
        ['{daypart}. Let us learn {parashah} together, calmly and attentively.', '{daypart}. נלמד יחד את פרשת {parashah}, בנחת ובתשומת לב.'],
        ['{daypart}. I am glad you came. {parashah} is waiting for us.', '{daypart}. טוב שבאתם. פרשת {parashah} מחכה לנו.']],
      rosh: [['{daypart}. Sit down. {parashah}, and we will not leave a difficulty unanswered.', '{daypart}. שבו. פרשת {parashah}, ולא נשאיר קושיה בלי תשובה.'],
        ['{daypart}. Today {parashah}, with Rashi and the Rishonim. Sharpen your questions.', '{daypart}. היום פרשת {parashah}, עם רש״י והראשונים. חדדו את הקושיות.'],
        ['{daypart}. In {parashah} every word counts. Let us see why.', '{daypart}. בפרשת {parashah} כל מילה נחשבת. נראה למה.']],
      chacham: [['{daypart}. Today we read {parashah} closely, word by word, with its interpreters.', '{daypart}. היום נקרא את פרשת {parashah} מקרוב, מילה במילה, עם מפרשיה.'],
        ['{daypart}. Let us look at the language of {parashah}: what it says, and how.', '{daypart}. נתבונן בלשון פרשת {parashah}: מה נאמר, ואיך.'],
        ['{daypart}. {parashah}: first the text, then its commentators.', '{daypart}. פרשת {parashah}: קודם הכתוב, ואחר כך מפרשיו.']],
      yoetz: [['{daypart}. Take a breath. {parashah} has something for you today.', '{daypart}. ננשום רגע. לפרשת {parashah} יש משהו בשבילכם היום.'],
        ['{daypart}. Let us learn {parashah} slowly and ask what it asks of us.', '{daypart}. נלמד את פרשת {parashah} לאט, ונשאל מה היא מבקשת מאיתנו.'],
        ['{daypart}. Whatever your day has held, the Torah of {parashah} has room for it.', '{daypart}. מה שלא היה היום, יש לו מקום בתורת פרשת {parashah}.']]
    },
    resume: { all: [['Welcome back. We continue at {ref}.', 'ברוכים השבים. ממשיכים בפסוק {ref}.'],
      ['Good to see you again. We stopped at {ref}; let us go on from there.', 'טוב לראותכם שוב. עצרנו בפסוק {ref}; נמשיך משם.']] },
    unit: { all: [['Today: {unit}, {range}.', 'היום: {unit}, {range}.'],
      ['Our portion for this session: {unit}, {range}, {count} verses.', 'חלקנו ללימוד הזה: {unit}, {range}, {count} פסוקים.'],
      ['We will learn {unit}: {range}.', 'נלמד {unit}: {range}.']] },
    prayerIntro: {
      all: [['Rabbi Nechunya ben HaKanah said a short prayer when he entered the house of study. We do the same.', 'רבי נחוניא בן הקנה היה מתפלל תפילה קצרה בכניסתו לבית המדרש. כך נעשה גם אנחנו.'],
        ['Before the first word, a short prayer: the one the Sages said on entering the beit midrash.', 'לפני המילה הראשונה, תפילה קצרה: זו שאמרו חכמים בכניסתם לבית המדרש.']],
      rosh: [['First the prayer of Rabbi Nechunya: that we not stumble in a matter of halakhah.', 'קודם תפילת רבי נחוניא: שלא נכשל בדבר הלכה.']],
      yoetz: [['Let us begin with intention. A short prayer, then we learn.', 'נתחיל בכוונה. תפילה קצרה, ואחר כך נלמד.']]
    },
    afterPrayer: { all: [['Amen. Let us begin.', 'אמן. נתחיל.'], ['Amen. Now we open the text.', 'אמן. ועכשיו נפתח את הכתוב.']],
      chavruta: [['Amen! Here we go.', 'אמן! יוצאים לדרך.']] },
    chapter: { all: [['Chapter {chapter} begins.', 'מתחיל פרק {chapter}.'], ['We move into chapter {chapter}.', 'אנחנו עוברים לפרק {chapter}.']],
      chacham: [['A new chapter, {chapter}. Notice where the division falls.', 'פרק חדש, פרק {chapter}. שימו לב היכן נופלת החלוקה.']] },
    verseFirst: { all: [['We open with {ref}.', 'נפתח בפסוק {ref}.'], ['First verse: {ref}.', 'פסוק ראשון: {ref}.']] },
    verse: {
      all: [['Verse {ref}.', 'פסוק {ref}.'], ['On to {ref}.', 'ממשיכים לפסוק {ref}.'], ['Let us read {ref}.', 'נקרא את פסוק {ref}.'], ['Next: {ref}.', 'הבא בתור: {ref}.']],
      chavruta: [['We read together: {ref}.', 'קוראים יחד: {ref}.']],
      rosh: [['{ref}. Read it carefully; something here needs explaining.', '{ref}. קראו בעיון; משהו כאן צריך ביאור.']],
      chacham: [['{ref}. Listen to the wording.', '{ref}. הקשיבו ללשון.']],
      yoetz: [['{ref}. Let the verse speak first.', '{ref}. ניתן לפסוק לדבר קודם.']]
    },
    rashiAsk: {
      rosh: [['Before Rashi: what is difficult in “{lemma}”? Find the question.', 'לפני רש״י: מה קשה ב״{lemma}״? מצאו את הקושיה.'],
        ['Rashi stops at “{lemma}”. What bothered him? Think first, then we look.', 'רש״י עוצר ב״{lemma}״. מה הוקשה לו? חשבו קודם, ואחר כך נראה.']],
      chavruta: [['Wait, why would Rashi stop at “{lemma}”? What do you think?', 'רגע, למה רש״י עוצר דווקא ב״{lemma}״? מה דעתכם?'],
        ['I have a guess why Rashi comments on “{lemma}”. Do you?', 'יש לי ניחוש למה רש״י מעיר על ״{lemma}״. ולכם?']]
    },
    rashi: {
      all: [['Rashi on “{lemma}”:', 'רש״י על ״{lemma}״:'], ['Let us see what Rashi says on “{lemma}”.', 'נראה מה אומר רש״י על ״{lemma}״.']],
      rav: [['As always, Rashi first: he opens the plain meaning of “{lemma}”.', 'כרגיל, קודם רש״י: הוא פותח את פשט ״{lemma}״.']]
    },
    rashiPlain: { all: [['Let us hear Rashi.', 'נשמע את רש״י.'], ['Rashi explains:', 'רש״י מפרש:']] },
    voice: {
      all: [['{name} on “{lemma}”:', '{name} על ״{lemma}״:'], ['Now {name} looks at “{lemma}”.', 'עכשיו {name} מתבונן ב״{lemma}״.']],
      chacham: [['{name} weighs the words “{lemma}”.', '{name} שוקל את המילים ״{lemma}״.']]
    },
    voicePlain: {
      all: [['Now {name}.', 'עכשיו {name}.'], ['Let us hear {name}.', 'נשמע את {name}.'], ['{name} adds his voice.', '{name} מוסיף את קולו.']],
      rosh: [['Now {name}. See whether he agrees.', 'עכשיו {name}. נראה אם הוא מסכים.']],
      yoetz: [['{name} has a word for the heart here.', 'ל{name} יש כאן דבר אל הלב.']]
    },
    dialog: {
      all: [['{name} takes up the words of {other} here. Listen.', '{name} נדרש כאן לדברי {other}. הקשיבו.'],
        ['{name} mentions {other}: a conversation across the centuries.', '{name} מזכיר את {other}: שיחה מעל הדורות.']],
      rosh: [['Now {name} engages {other}. Watch closely who is right.', 'עכשיו {name} מתמודד עם {other}. שימו לב מי צודק.']]
    },
    heOnly: { all: [['{name} is available in Hebrew only; here is the original.', '{name} בעברית בלבד; הנה המקור.']] },
    more: { all: [['Also on this verse: {names}.', 'עוד על הפסוק הזה: {names}.'], ['If you want more here: {names}.', 'למי שרוצה עוד כאן: {names}.']],
      chavruta: [['There is more: {names}. Pick one?', 'יש עוד: {names}. בוחרים אחד?']] },
    contrastAsk: {
      all: [['{a} and {b} each see something different here. Which speaks to you?', '{a} ו{b} רואים כאן כל אחד דבר אחר. מה מדבר אליכם?']],
      rosh: [['{a} and {b}: two readings. Which holds up better?', '{a} ו{b}: שתי קריאות. איזו עומדת יותר?']],
      chavruta: [['So, {a} or {b}? I need your vote.', 'נו, {a} או {b}? אני צריך את ההכרעה שלכם.']]
    },
    contrastReact: {
      all: [['{pick}. Keep {other} in mind as well.', '{pick}. זכרו גם את {other}.']],
      rosh: [['{pick}. Good. Now give {other}’s strongest answer.', '{pick}. טוב. עכשיו תנו את התשובה החזקה ביותר של {other}.'],
        ['You side with {pick}. And how would {other} reply?', 'אתם עם {pick}. ומה היה {other} משיב?']],
      chavruta: [['{pick}? I was leaning towards {other}! Let us keep both.', '{pick}? ואני נטיתי ל{other}! נחזיק בשניהם.'],
        ['{pick}, fair. Write down why, so we remember.', '{pick}, הוגן. כדאי לרשום למה, כדי שנזכור.']],
      rav: [['{pick}’s reading is close to you. {other}’s too is the word of the living God.', 'הקריאה של {pick} קרובה אליכם. גם דברי {other} דברי אלוקים חיים.']],
      chacham: [['{pick}. Notice how his reading grows out of the wording itself.', '{pick}. שימו לב איך פירושו צומח מתוך הלשון עצמה.']],
      yoetz: [['{pick} touched you. What in his words fits your life right now?', '{pick} נגע בכם. מה בדבריו מתאים לחייכם עכשיו?']]
    },
    bothReact: {
      all: [['Both. Indeed, they need not contradict each other.', 'שניהם. אכן, אין הכרח שיסתרו זה את זה.']],
      rav: [['Elu va’elu: both are words of the living God.', 'אלו ואלו דברי אלוקים חיים.']],
      rosh: [['Both? Then show me how they fit together.', 'שניהם? אז הראו לי איך הם מתיישבים יחד.']]
    },
    reflect: {
      chavruta: [['Stop a second: what would you have asked here, reading {ref} for the first time?', 'עצרו רגע: מה הייתם שואלים כאן, לו קראתם את {ref} בפעם הראשונה?'],
        ['Say it in your own words: what happens in {ref}?', 'בלשון שלכם: מה קורה בפסוק {ref}?']],
      rav: [['Let us take this home: what is the one thing {ref} teaches?', 'ניקח את זה הביתה: מהו הדבר האחד שפסוק {ref} מלמד?']],
      rosh: [['Which word in {ref} carries the most weight? Defend your answer.', 'איזו מילה בפסוק {ref} נושאת את המשקל הרב ביותר? נמקו.']],
      chacham: [['Which word in {ref} is rare or unusual? Tap it.', 'איזו מילה בפסוק {ref} נדירה או חריגה? הקישו עליה.']],
      yoetz: [['Where do you meet {ref} in your own week?', 'היכן אתם פוגשים את פסוק {ref} בשבוע שלכם?'],
        ['What would change if you lived {ref} today?', 'מה היה משתנה אילו חייתם את פסוק {ref} היום?']]
    },
    recap: {
      all: [['A short pause: {count} verses so far, with {voices}.', 'הפסקה קצרה: {count} פסוקים עד כה, עם {voices}.']],
      chavruta: [['Not bad: {count} verses already. Still with me?', 'לא רע: כבר {count} פסוקים. עדיין איתי?']],
      rav: [['Let us review: {count} verses, and we heard {voices}.', 'נחזור על מה שלמדנו: {count} פסוקים, ושמענו את {voices}.']]
    },
    pickReact: {
      all: [['You want to hear {name}. Gladly.', 'רוצים לשמוע את {name}. בשמחה.']],
      chavruta: [['Good idea, let us open {name}.', 'רעיון טוב, נפתח את {name}.']],
      rosh: [['{name}? Good. He often sees what others miss.', '{name}? טוב. הוא רואה לא פעם מה שאחרים מחמיצים.']],
      chacham: [['{name}: let us see his reading.', '{name}: נראה את פירושו.']],
      yoetz: [['{name}, then. Listen with the heart.', '{name}, בבקשה. הקשיבו בלב.']]
    },
    wordHit: { all: [['“{word}”: {names} speak about it here.', '״{word}״: {names} עוסקים בזה כאן.'], ['You found something. On “{word}” we have {names}.', 'מצאתם משהו. על ״{word}״ יש לנו את {names}.']] },
    wordNone: {
      all: [['“{word}”: none of our voices stops here. What do you hear in it?', '״{word}״: אף אחד מהקולות שלנו לא עוצר כאן. מה אתם שומעים בזה?']],
      chacham: [['“{word}”: no comment here, but look for the word elsewhere in the Torah.', '״{word}״: אין כאן הערה, אבל חפשו את המילה במקומות אחרים בתורה.']]
    },
    noteAck: { all: [['Noted. We will come back to it at the end.', 'נרשם. נחזור לזה בסוף.']],
      chavruta: [['Got it, I am writing that down for us.', 'קיבלתי, רושם לנו.']],
      rosh: [['Good. Hold on to that question.', 'טוב. החזיקו בקושיה הזאת.']] },
    jumpAck: { all: [['To {ref}, then.', 'לפסוק {ref}, אם כן.'], ['Of course, {ref}.', 'כמובן, {ref}.']] },
    none: { all: [['No commentator speaks here. Let the verse speak for itself.', 'אין כאן מפרש. ניתן לפסוק לדבר בעד עצמו.'],
      ['Here the verse stands on its own.', 'כאן הפסוק עומד בפני עצמו.'],
      ['Our commentators pass over this verse in silence.', 'המפרשים שלנו עוברים על הפסוק הזה בשתיקה.']],
      rosh: [['The commentators are silent. Sometimes that is the answer: the verse is clear.', 'המפרשים שותקים. לפעמים זו התשובה: הפסוק מובן.']] },
    hirsch: { all: [['Rav Hirsch renders it in German:', 'רש״ר הירש מתרגם לגרמנית:']],
      chacham: [['Rav Hirsch reads from the roots of the words, in German:', 'רש״ר הירש קורא מתוך שורשי המילים, בגרמנית:']] },
    last: { all: [['This is the last verse of our portion today.', 'זהו הפסוק האחרון בחלק שלנו היום.']] },
    summary: {
      all: [['We have completed {unit}: {count} verses.', 'סיימנו את {unit}: {count} פסוקים.']],
      rav: [['Yasher koach. {unit} is complete, {count} verses.', 'יישר כוח. {unit} הושלם, {count} פסוקים.']],
      chavruta: [['Done! {unit}, {count} verses. Yasher koach!', 'סיימנו! {unit}, {count} פסוקים. יישר כוח!']]
    },
    voicesHeard: { all: [['We heard: {voices}.', 'שמענו: {voices}.']] },
    notesBack: { all: [['Your notes from today:', 'ההערות שלכם מהיום:']] },
    further: { all: [['To go further this week:', 'להמשך הלימוד השבוע:']] },
    hodaahIntro: { all: [['We close as Rabbi Nechunya did: with thanks for our portion.', 'נסיים כמו רבי נחוניא: בהודאה על חלקנו.'],
      ['On leaving the beit midrash he gave thanks. So do we.', 'ביציאתו מבית המדרש היה נותן הודאה. כך גם אנחנו.']] },
    farewell: {
      chavruta: [['Till next time, chavruta. Same place?', 'עד הפעם הבאה, חברותא. באותו מקום?']],
      rav: [['Go in peace, and take one word with you.', 'לכו לשלום, וקחו איתכם מילה אחת.']],
      rosh: [['Review it tonight. Tomorrow I will ask you.', 'חזרו על זה הלילה. מחר אשאל אתכם.']],
      chacham: [['The words keep opening when you return to them.', 'המילים ממשיכות להיפתח כשחוזרים אליהן.']],
      yoetz: [['Carry it gently through your day.', 'שאו את זה בעדינות לאורך היום.']]
    },
    noHebrewVoice: { all: [['This device has no Hebrew voice. The Hebrew is shown but not read aloud.', 'במכשיר זה אין קול עברי. העברית מוצגת אך אינה מוקראת.']] },
    learnerVoice: { all: [['Let us hear {name}.', 'נשמע את {name}.']] },
    learnerWord: { all: [['What about “{word}”?', 'ומה עם ״{word}״?']] },
    learnerJump: { all: [['Let us go to {ref}.', 'נעבור לפסוק {ref}.']] }
  },
  prayers: {
    enter: {
      title: ['On entering the house of study', 'בכניסה לבית המדרש'],
      he: 'יְהִי רָצוֹן מִלְּפָנֶיךָ ה׳ אֱלֹהַי, שֶׁלֹּא יֶאֱרַע דְּבַר תַּקָּלָה עַל יָדִי, וְלֹא אֶכָּשֵׁל בִּדְבַר הֲלָכָה, וְיִשְׂמְחוּ בִּי חֲבֵרַי, וְלֹא אוֹמַר עַל טָמֵא טָהוֹר וְלֹא עַל טָהוֹר טָמֵא, וְלֹא יִכָּשְׁלוּ חֲבֵרַי בִּדְבַר הֲלָכָה, וְאֶשְׂמַח בָּהֶם.',
      en: 'May it be Thy will, O Lord my God, that no offence occur through me; that I stumble not in the matter of Halakah; that my colleagues have occasion to rejoice in me; that I pronounce not anything clean that is unclean, or unclean that is clean; that my colleagues stumble not through me in the matter of Halakah; and that I may have occasion to rejoice in them.'
    },
    leave: {
      title: ['Hodaah · on leaving the house of study', 'הוֹדָאָה · ביציאה מבית המדרש'],
      he: 'מוֹדֶה אֲנִי לְפָנֶיךָ ה׳ אֱלֹהַי, שֶׁשַּׂמְתָּ חֶלְקִי מִיּוֹשְׁבֵי בֵּית הַמִּדְרָשׁ, וְלֹא שַׂמְתָּ חֶלְקִי מִיּוֹשְׁבֵי קְרָנוֹת. שֶׁאֲנִי מַשְׁכִּים וְהֵם מַשְׁכִּימִים: אֲנִי מַשְׁכִּים לְדִבְרֵי תוֹרָה, וְהֵם מַשְׁכִּימִים לִדְבָרִים בְּטֵלִים. אֲנִי עָמֵל וְהֵם עֲמֵלִים: אֲנִי עָמֵל וּמְקַבֵּל שָׂכָר, וְהֵם עֲמֵלִים וְאֵינָם מְקַבְּלִים שָׂכָר. אֲנִי רָץ וְהֵם רָצִים: אֲנִי רָץ לְחַיֵּי הָעוֹלָם הַבָּא, וְהֵם רָצִים לִבְאֵר שַׁחַת.',
      en: 'I give thanks before Thee, O Lord my God, that Thou hast set my portion with those who sit in the House of Study and not with those who sit at street-corners; for I and they rise early: I to words of Torah, but they to vain matters; I and they labour, but I labour and receive a reward whereas they labour and receive no reward; I and they hasten: I to the life of the world to come, but they to the pit of destruction.'
    },
    source: ['Berakhot 28b (Mishnah Berakhot 4:2) · English: A. Cohen, Tractate Berakot, Cambridge 1921 (Public Domain)', 'ברכות כח ע״ב (משנה ברכות ד, ב)']
  }
};
