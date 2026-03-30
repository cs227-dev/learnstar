"""
LearnStar — KS2 Question Engine
Generates topic-specific question pools, tracks used questions,
and marks answers.
"""
import random
import re

TOPICS = {
    'maths': [
        'Addition', 'Subtraction', 'Times Tables', 'Division',
        'Rounding', 'Place Value', 'Fractions', 'Word Problems',
    ],
    'english': [
        'Word Types', 'Homophones', 'Synonyms', 'Comprehension',
        'Sentence Types', 'Apostrophes', 'Prefixes',
    ],
}

# ── Public API ────────────────────────────────────────────────────────────

def get_questions_for_topic(topic, used_ids, n=10):
    """Return n questions for topic, avoiding used_ids where possible."""
    generator = _GENERATORS.get(topic)
    if not generator:
        return []
    pool      = generator()
    available = [q for q in pool if q['id'] not in used_ids]
    if len(available) < n:          # pool exhausted — allow repeats
        available = pool
    random.shuffle(available)
    return available[:n]


def check_answer(question, user_answer):
    """Return True if user_answer is correct for question."""
    if not user_answer:
        return False
    norm = lambda s: str(s).lower().strip().rstrip('.!?').strip()
    ua   = norm(user_answer)
    if ua == norm(question['answer']):
        return True
    for alt in question.get('alt_answers', []):
        if ua == norm(alt):
            return True
    # Numeric check (strips units like p, m, %)
    try:
        n1 = float(re.sub(r'[^0-9.]', '', ua))
        n2 = float(re.sub(r'[^0-9.]', '', norm(question['answer'])))
        if n1 == n2 and n1 != 0:
            return True
    except (ValueError, ZeroDivisionError):
        pass
    return False

# ── Helpers ───────────────────────────────────────────────────────────────

def _ri(a, b):
    return random.randint(a, b)

def _shuf(lst):
    c = list(lst); random.shuffle(c); return c

def _dedupe(qs):
    seen, out = set(), []
    for q in qs:
        if q['id'] not in seen:
            seen.add(q['id']); out.append(q)
    return out

def _q(qid, topic, subject, text, answer, input_type='text',
       options=None, alt_answers=None, hint='', fb_ok='', fb_no=''):
    return dict(
        id=qid, topic=topic, subject=subject,
        text=text, answer=str(answer),
        input_type=input_type, options=options or [],
        alt_answers=alt_answers or [],
        hint=hint,
        feedback_correct=fb_ok or f'Brilliant! The answer is {answer}.',
        feedback_incorrect=fb_no or f'The correct answer is {answer}.',
    )

# ── Maths generators ──────────────────────────────────────────────────────

def _gen_addition():
    qs = []
    for _ in range(60):
        a, b = _ri(11, 499), _ri(11, 499)
        qs.append(_q(
            f'add_{a}_{b}', 'Addition', 'maths',
            f'What is {a} + {b}?', a + b,
            hint=f'Start with the units column: {a%10} + {b%10}. Then work left.',
            fb_ok=f'Brilliant! {a} + {b} = {a+b}. Great column addition!',
            fb_no=f'{a} + {b} = {a+b}. Line digits up in columns — units, tens, hundreds — and add from right to left.',
        ))
    return _dedupe(qs)


def _gen_subtraction():
    qs = []
    for _ in range(60):
        b = _ri(11, 399); a = b + _ri(1, 399)
        qs.append(_q(
            f'sub_{a}_{b}', 'Subtraction', 'maths',
            f'What is {a} \u2212 {b}?', a - b,
            hint=f'Try counting up from {b} to {a} to find the difference.',
            fb_ok=f'Excellent! {a} \u2212 {b} = {a-b}. Spot-on subtraction!',
            fb_no=f'{a} \u2212 {b} = {a-b}. Try counting up from {b} to {a}.',
        ))
    return _dedupe(qs)


def _gen_multiplication():
    qs = []
    for a in range(2, 13):
        for b in range(2, 13):
            qs.append(_q(
                f'mul_{a}_{b}', 'Times Tables', 'maths',
                f'What is {a} \u00d7 {b}?', a * b,
                hint=f'{a} \u00d7 {b} means {a} added {b} times.',
                fb_ok=f'Well done! {a} \u00d7 {b} = {a*b}. You know your tables!',
                fb_no=f'{a} \u00d7 {b} = {a*b}. Keep practising your {a} times table!',
            ))
    return qs


def _gen_division():
    qs = []
    for b in range(2, 13):
        for q in range(2, 13):
            a = b * q
            qs.append(_q(
                f'div_{a}_{b}', 'Division', 'maths',
                f'What is {a} \u00f7 {b}?', q,
                hint=f'Think: what number multiplied by {b} gives {a}? ({b} \u00d7 ? = {a})',
                fb_ok=f'Fantastic! {a} \u00f7 {b} = {q}. Division champion!',
                fb_no=f'{a} \u00f7 {b} = {q}, because {b} \u00d7 {q} = {a}.',
            ))
    return _dedupe(qs)


def _gen_rounding():
    qs = []
    for _ in range(40):
        num     = _ri(12, 9998)
        round_to = random.choice([10, 100])
        rounded = round(num / round_to) * round_to
        col     = 'units' if round_to == 10 else 'tens'
        qs.append(_q(
            f'round_{num}_{round_to}', 'Rounding', 'maths',
            f'Round {num} to the nearest {round_to}.',
            rounded,
            hint=f'Look at the {col} digit. If it\'s 5 or more, round up; otherwise round down.',
            fb_ok=f'Perfect! {num} rounded to the nearest {round_to} = {rounded}.',
            fb_no=f'{num} rounded to the nearest {round_to} is {rounded}. The {col} digit decides: 5+ rounds up, 0\u20134 rounds down.',
        ))
    return _dedupe(qs)


def _gen_place_value():
    qs = []
    numbers = [345,1247,5891,3062,7504,1830,4561,9003,2475,6180,3509,7812,4630,2081,5340]
    places  = [
        ('hundreds',  lambda n: (n % 1000) // 100),
        ('tens',      lambda n: (n % 100)  // 10),
        ('thousands', lambda n: n           // 1000),
        ('units',     lambda n: n           % 10),
    ]
    for num in numbers:
        for name, fn in places:
            val = fn(num)
            if val == 0:
                continue
            qs.append(_q(
                f'pv_{num}_{name}', 'Place Value', 'maths',
                f'In the number {num}, what digit is in the <strong>{name}</strong> column?',
                val,
                hint=f'In {num}, the columns from right to left are: units, tens, hundreds, thousands.',
                fb_ok=f'Brilliant! The {name} digit in {num} is {val}.',
                fb_no=f'The {name} digit in {num} is {val}. Remember: units → tens → hundreds → thousands from right to left.',
            ))
    return qs


def _gen_fractions():
    qs = []
    fracs = [(1,2),(1,4),(3,4),(1,3),(2,3),(1,5),(2,5),(1,10),(3,10),(1,8),(3,8)]
    mults = [8,10,12,15,16,20,24,25,30,40,50,60,100]
    for n, d in fracs:
        for m in mults:
            if m % d != 0:
                continue
            ans = (m // d) * n
            qs.append(_q(
                f'frac_{n}_{d}_{m}', 'Fractions', 'maths',
                f'What is {n}/{d} of {m}?', ans,
                hint=f'First find 1/{d} of {m} by dividing by {d}. Then multiply by {n}.',
                fb_ok=f'Excellent! {n}/{d} of {m} = {ans}. Fraction champion!',
                fb_no=f'{n}/{d} of {m} = {ans}. Divide {m}\u00f7{d}={m//d}, then multiply by {n}.',
            ))
    # Equivalent fractions (multiple choice)
    equiv = [
        ('equiv_0','1/2','2/4',['2/4','2/3','3/5','1/3'],'Multiply top and bottom by 2.'),
        ('equiv_1','2/3','4/6',['4/6','3/4','4/5','3/6'],'Multiply both numbers by 2.'),
        ('equiv_2','3/4','6/8',['6/8','5/6','4/5','2/4'],'Multiply top and bottom by 2.'),
        ('equiv_3','1/3','2/6',['2/6','2/5','3/6','1/4'],'Multiply both numbers by 2.'),
        ('equiv_4','4/6','2/3',['2/3','3/4','1/2','5/6'],'Divide top and bottom by 2.'),
        ('equiv_5','2/4','1/2',['1/2','2/3','3/4','1/4'],'Divide both numbers by 2.'),
    ]
    for eid, q_frac, ans, opts, hint in equiv:
        qs.append(_q(
            eid, 'Fractions', 'maths',
            f'Which fraction is equivalent to <strong>{q_frac}</strong>?',
            ans, input_type='multiple', options=_shuf(opts),
            hint=hint,
            fb_ok=f'Perfect! {ans} is equivalent to {q_frac}.',
            fb_no=f'The answer is {ans}. {hint}',
        ))
    return _dedupe(qs)


def _gen_word_problems():
    qs = []
    names = ['Emma','Tom','Lily','Jake','Ava','Ben','Mia','Sam','Noah','Isla']
    # Shopping
    items = [('apples','a banana'),('pencils','a rubber'),('sweets','a lolly'),
             ('stickers','a card'),('biscuits','a drink')]
    for i in range(10):
        p1, qty, p2 = _ri(2, 25), _ri(2, 6), _ri(1, 20)
        total = p1 * qty + p2
        nm    = names[i % len(names)]
        it1, it2 = items[i % len(items)]
        qs.append(_q(
            f'wp_shop_{p1}_{qty}_{p2}', 'Word Problems', 'maths',
            f'{nm} buys {qty} {it1} at {p1}p each and {it2} for {p2}p. How much altogether?',
            f'{total}p', alt_answers=[str(total)],
            hint=f'Work out the {it1} first: {qty} \u00d7 {p1}p = {p1*qty}p. Then add {p2}p.',
            fb_ok=f'Great problem-solving! {qty}\u00d7{p1}p = {p1*qty}p, plus {p2}p = {total}p.',
            fb_no=f'The answer is {total}p. {qty} \u00d7 {p1}p = {p1*qty}p, then add {p2}p = {total}p.',
        ))
    # Distance
    for i in range(8):
        d1, d2 = _ri(1, 15) * 100, _ri(1, 15) * 100
        total  = d1 + d2
        nm     = names[i % len(names)]
        qs.append(_q(
            f'wp_dist_{d1}_{d2}', 'Word Problems', 'maths',
            f'{nm} walks {d1}m to school and then {d2}m to the library. How far in total?',
            f'{total}m', alt_answers=[str(total)],
            hint=f'Add the two distances: {d1}m + {d2}m.',
            fb_ok=f'Spot on! {d1}m + {d2}m = {total}m.',
            fb_no=f'The answer is {total}m. Just add {d1} + {d2} = {total}.',
        ))
    # Sharing
    for i, p in enumerate([2, 3, 4, 5, 2, 4, 3, 5]):
        each  = _ri(2, 12); total = p * each
        things = ['stickers','sweets','cards','marbles','pencils','coins','stamps','balloons']
        qs.append(_q(
            f'wp_share_{total}_{p}_{i}', 'Word Problems', 'maths',
            f'{total} {things[i]} are shared equally between {p} friends. How many each?',
            str(each),
            hint=f'Divide: {total} \u00f7 {p}. Think about your {p} times table.',
            fb_ok=f'Brilliant! {total} \u00f7 {p} = {each}.',
            fb_no=f'{total} \u00f7 {p} = {each}, because {p} \u00d7 {each} = {total}.',
        ))
    # Time
    time_data = [(9,0,45),(10,30,60),(14,15,30),(11,0,90),(8,45,20),(13,30,75),(9,15,45),(15,0,40)]
    events    = ['a film','a match','a concert','a play','a show','a race','a lesson','a trip']
    for i, (h, m, dur) in enumerate(time_data):
        total_m = h * 60 + m + dur
        eh, em  = total_m // 60, total_m % 60
        start   = f'{h}:{m:02d}'
        end     = f'{eh}:{em:02d}'
        qs.append(_q(
            f'wp_time_{h}_{m}_{dur}', 'Word Problems', 'maths',
            f'{events[i].capitalize()} starts at {start} and lasts {dur} minutes. What time does it end?',
            end, alt_answers=[f'{eh}:{em:02d}'],
            hint=f'Add {dur} minutes to {start}.',
            fb_ok=f'Excellent! {start} + {dur} mins = {end}.',
            fb_no=f'It ends at {end}. Add {dur} minutes to {start}.',
        ))
    return _dedupe(qs)


# ── English generators ────────────────────────────────────────────────────

_GRAMMAR_SENTENCES = [
    ('The happy dog ran quickly across the field.',        'dog','ran','happy','quickly'),
    ('The enormous elephant drank slowly from the river.', 'elephant','drank','enormous','slowly'),
    ('A tiny bird sang beautifully in the garden.',        'bird','sang','tiny','beautifully'),
    ('The brave knight fought fiercely against the dragon.','knight','fought','brave','fiercely'),
    ('The clever fox jumped gracefully over the fence.',   'fox','jumped','clever','gracefully'),
    ('A loud thunderstorm rumbled suddenly overhead.',     'thunderstorm','rumbled','loud','suddenly'),
    ('The playful puppy chased eagerly after the ball.',   'puppy','chased','playful','eagerly'),
    ('The ancient wizard spoke softly to the children.',   'wizard','spoke','ancient','softly'),
    ('A colourful butterfly fluttered gently through the flowers.','butterfly','fluttered','colourful','gently'),
    ('The fierce lion prowled silently through the tall grass.','lion','prowled','fierce','silently'),
    ('A curious monkey climbed swiftly up the tall tree.', 'monkey','climbed','curious','swiftly'),
    ('The gentle teacher explained carefully how fractions work.','teacher','explained','gentle','carefully'),
]

_WORD_POOLS = {
    'noun':      ['cat','stone','river','cloud','school','garden','pencil','window','bridge','ocean'],
    'verb':      ['run','swim','think','laugh','write','sleep','dance','whisper','shout','fly'],
    'adjective': ['cold','bright','soft','shiny','rough','smooth','dark','young','wide','narrow'],
    'adverb':    ['loudly','bravely','happily','quietly','wildly','clumsily','warmly','boldly'],
}

_WT_HINTS = {
    'noun':      'A noun is a person, place or thing (e.g. cat, London, happiness).',
    'verb':      'A verb is a doing or being word (e.g. run, think, is).',
    'adjective': 'An adjective describes a noun — it tells us what something is like.',
    'adverb':    'An adverb describes a verb — it often ends in -ly.',
}

def _gen_word_types():
    qs = []
    for i, (sentence, noun, verb, adj, adv) in enumerate(_GRAMMAR_SENTENCES):
        for part, target in [('noun',noun),('verb',verb),('adjective',adj),('adverb',adv)]:
            pool        = _WORD_POOLS[part]
            distractors = _shuf([w for w in pool if w != target])[:3]
            opts        = _shuf([target] + distractors)
            qs.append(_q(
                f'wt_{i}_{part}', 'Word Types', 'english',
                f'In the sentence below, which word is the <strong>{part}</strong>?<br>'
                f'<em>"{sentence}"</em>',
                target, input_type='multiple', options=opts,
                hint=_WT_HINTS[part],
                fb_ok=f'Correct! "{target}" is the {part} in this sentence.',
                fb_no=f'The {part} is "{target}". {_WT_HINTS[part]}',
            ))
    return qs


_HOMOPHONES = [
    ('hom_0', 'The children played in _____ favourite park.',     'their','there', 'their', '"their" = belonging to them.', '"Their" = belonging to them. "There" = a place.'),
    ('hom_1', 'Look over _____, the sun is setting!',             'there','their', 'there', '"there" refers to a place.',   '"There" = a place. "Their" = belonging to them.'),
    ('hom_2', '_____ going to the cinema this evening.',          "they're",'their',"they're",'"they\'re" = they are.',   '"They\'re" = they are. "Their" = belonging to them.'),
    ('hom_3', 'I am going _____ the supermarket after school.',   'to','too',     'to',     '"to" shows direction or purpose.','Use "to" before verbs/places. "Too" = very or also.'),
    ('hom_4', 'This soup is _____ hot to eat right now.',         'too','to',     'too',    '"too" means very or excessively.','Use "too" to mean very. "To" goes before verbs.'),
    ('hom_5', 'Do you know _____ my coat is?',                    'where','wear', 'where',  '"where" asks about a place.',   '"Where" = location. "Wear" = put on clothing.'),
    ('hom_6', 'What will you _____ to the party?',                'wear','where', 'wear',   '"wear" = to put on clothes.',   '"Wear" = clothing. "Where" = location.'),
    ('hom_7', 'Can you _____ the music playing outside?',         'hear','here',  'hear',   '"hear" is what you do with your ears.','"Hear" = listen. "Here" = this place.'),
    ('hom_8', 'Please come _____ immediately!',                   'here','hear',  'here',   '"here" means this place.',      '"Here" = this place. "Hear" = to listen.'),
    ('hom_9', 'Turn _____ at the traffic lights.',                'right','write','right',  '"right" is the opposite of left.','"Right" = direction. "Write" = put words on paper.'),
    ('hom_10','Please _____ your name at the top of the page.',   'write','right','write',  '"write" = put words on paper.',  '"Write" = words on paper. "Right" = direction.'),
    ('hom_11','The cat licked _____ paw after dinner.',           'its',"it's",  'its',    '"its" (no apostrophe) = belonging to it.','"Its" = belonging to it. "It\'s" = it is.'),
    ('hom_12',"_____ a lovely day for a picnic!",                 "it's",'its',  "it's",   '"it\'s" = it is.',              '"It\'s" = it is. "Its" = belonging to it.'),
    ('hom_13','I _____ the answer to that question!',             'know','no',   'know',   '"know" = to have knowledge.',   '"Know" = to have knowledge. "No" = the opposite of yes.'),
    ('hom_14','The wind _____ my hat off in the park.',           'blew','blue', 'blew',   '"blew" = past tense of blow.',  '"Blew" = past tense of blow. "Blue" = a colour.'),
    ('hom_15','I would like _____ piece of cake, please.',        'a','an',      'a',      'Use "a" before consonant sounds.','Use "a" before consonant sounds; "an" before vowel sounds.'),
]

def _gen_homophones():
    return [_q(
        hid, 'Homophones', 'english',
        f'Choose the correct word to complete the sentence:<br><em>"{sent}"</em>',
        ans, input_type='multiple', options=_shuf([w1, w2]),
        hint=hint,
        fb_ok=f'Brilliant! "{ans}" is correct. {hint}',
        fb_no=f'The answer is "{ans}". {wrong}',
    ) for hid, sent, w1, w2, ans, hint, wrong in _HOMOPHONES]


_SYNONYMS = [
    ('syn_0','happy',     'joyful',       ['sad','angry','tired']),
    ('syn_1','big',       'enormous',     ['tiny','small','flat']),
    ('syn_2','fast',      'swift',        ['slow','clumsy','heavy']),
    ('syn_3','scary',     'frightening',  ['calming','gentle','safe']),
    ('syn_4','old',       'ancient',      ['young','new','fresh']),
    ('syn_5','angry',     'furious',      ['calm','peaceful','happy']),
    ('syn_6','beautiful', 'gorgeous',     ['ugly','plain','dull']),
    ('syn_7','cold',      'freezing',     ['warm','hot','boiling']),
    ('syn_8','smart',     'intelligent',  ['foolish','silly','lazy']),
    ('syn_9','small',     'tiny',         ['huge','tall','wide']),
    ('syn_10','shout',    'yell',         ['whisper','mumble','listen']),
    ('syn_11','walk',     'stroll',       ['sprint','drive','stop']),
]

def _gen_synonyms():
    return [_q(
        sid, 'Synonyms', 'english',
        f'Which word has a <strong>similar meaning</strong> (synonym) to "<strong>{word}</strong>"?',
        right, input_type='multiple', options=_shuf([right] + wrongs),
        hint=f'A synonym has a similar meaning. Think of other words for "{word}".',
        fb_ok=f'Brilliant! "{right}" is a synonym of "{word}" — they mean similar things.',
        fb_no=f'"{right}" is a synonym of "{word}". They have similar meanings.',
    ) for sid, word, right, wrongs in _SYNONYMS]


_COMPREHENSIONS = [
    {
        'title': 'The Lost Kitten',
        'passage': 'One cold morning, Mia found a tiny ginger kitten sitting by her front door. It was shivering and looked very thin. Mia gently picked it up and wrapped it in her warm scarf. She brought it inside and gave it some milk and a piece of fish. The kitten purred loudly and rubbed against Mia\'s leg. Mia\'s mum said they must put up posters to find the kitten\'s owner. A week later, nobody had called. "Can we keep it?" asked Mia hopefully. Her mum smiled and nodded. Mia named the kitten Marmalade.',
        'qs': [
            ('comp_A1','Where did Mia find the kitten?','by her front door',['at her front door','outside her house'],'Re-read the very first sentence.','Correct! The kitten was sitting by her front door.','The kitten was found "by her front door" — first sentence.'),
            ('comp_A2','What did Mia give the kitten to eat?','fish',['a piece of fish','milk and fish'],'Look for what Mia gave it after bringing it inside.','Well done! Mia gave the kitten fish (and milk).','Mia gave the kitten some milk and a piece of fish.'),
            ('comp_A3','What did Mia name the kitten?','marmalade',['Marmalade'],'Look at the very last sentence.','Brilliant! She named it Marmalade — perfect for a ginger cat!','The last sentence: Mia named the kitten Marmalade.'),
        ]
    },
    {
        'title': 'The Amazing Octopus',
        'passage': 'The octopus is one of the most fascinating creatures in the ocean. It has eight long arms covered with suckers, which it uses to grab food and explore its environment. An octopus has three hearts and blue blood! It is incredibly intelligent — scientists have observed octopuses solving puzzles and even opening jars to reach food inside. When an octopus feels threatened, it squirts a cloud of dark ink to confuse its enemy and make a speedy escape. Some octopuses can also change colour and texture to blend perfectly with their surroundings.',
        'qs': [
            ('comp_B1','How many hearts does an octopus have?','three',[],'Look for the sentence with facts about its body.','Correct! An octopus has three hearts.','The passage says THREE hearts — and blue blood too!'),
            ('comp_B2','What does an octopus do when threatened?','squirts dark ink',['squirts ink','shoots ink','releases ink'],'Find "When an octopus feels threatened…"','Excellent! It squirts dark ink to confuse its attacker.','When threatened, an octopus squirts a cloud of dark ink.'),
            ('comp_B3','What colour is an octopus\'s blood?','blue',[],'Look at the sentence that mentions hearts.','That\'s right! Octopus blood is blue.','The passage tells us octopus blood is BLUE.'),
        ]
    },
    {
        'title': 'The Great Fire of London',
        'passage': 'In September 1666, a devastating fire swept through the city of London. It began in a bakery on Pudding Lane early on a Sunday morning. The fire spread rapidly because the buildings were mostly made of wood and stood very close together. Strong winds fanned the flames across the city. The fire burned for four days and destroyed around 13,000 houses and 87 churches. Surprisingly, fewer than ten people were recorded as dying in the fire. After the fire, London was rebuilt with wider streets and buildings made of brick and stone.',
        'qs': [
            ('comp_C1','Where did the Great Fire of London start?','a bakery on pudding lane',['pudding lane','bakery on pudding lane'],'Look at the second sentence.','Correct! It started in a bakery on Pudding Lane.','The fire started in "a bakery on Pudding Lane" — second sentence.'),
            ('comp_C2','How many days did the fire burn?','four',['4','four days'],'Find the sentence about how long it lasted.','That\'s right! The fire burned for four days.','The fire burned for FOUR days.'),
            ('comp_C3','Why did the fire spread so quickly?','buildings were made of wood and stood close together',['wooden buildings close together','wood buildings'],'Look for the sentence explaining why it spread rapidly.','Excellent! Wooden buildings packed close together helped it spread.','Buildings were mostly made of wood and stood very close together.'),
        ]
    },
    {
        'title': 'Penguins',
        'passage': 'Penguins are remarkable birds that cannot fly, but they are superb swimmers. They live mainly in the Southern Hemisphere, with most species found in Antarctica. Penguins have a layer of fat beneath their skin and tightly packed, waterproof feathers that keep them warm in freezing temperatures. They waddle clumsily on land but glide gracefully through the water, using their flippers like wings to "fly" underwater at speeds of up to 25 kilometres per hour. Penguins live in large groups called colonies. Both parents take turns keeping their eggs warm.',
        'qs': [
            ('comp_D1','What is a large group of penguins called?','a colony',['colony'],'Look near the end of the passage.','Well done! A group of penguins is called a colony.','A group of penguins is called a COLONY.'),
            ('comp_D2','How fast can penguins swim?','25 kilometres per hour',['up to 25 kilometres per hour','25 km/h','25kph'],'Look for the sentence about speed.','Brilliant! Penguins can swim up to 25 km/h!','Penguins can swim at up to 25 kilometres per hour.'),
            ('comp_D3','How do penguins move on land?','they waddle clumsily',['waddling','they waddle'],'Look for the sentence comparing land and water movement.','Exactly right — they waddle on land but are graceful in water.','The passage says they "waddle clumsily on land".'),
        ]
    },
]

def _gen_comprehension():
    qs = []
    for comp in _COMPREHENSIONS:
        for qid, qtext, ans, alts, hint, fb_ok, fb_no in comp['qs']:
            qs.append(_q(
                qid, 'Comprehension', 'english', qtext, ans,
                alt_answers=alts,
                hint=hint, fb_ok=fb_ok, fb_no=fb_no,
            ) | {'passage_title': comp['title'], 'passage_text': comp['passage']})
    return qs


_SENTENCE_TYPES = [
    ('sent_0','What time does the film start?',          'Question',    'Questions end with ? and ask something.'),
    ('sent_1','The sun rises in the east.',              'Statement',   'Statements give information and end with a full stop.'),
    ('sent_2','Please sit down quietly.',                'Command',     'Commands tell someone to do something.'),
    ('sent_3','What a fantastic goal that was!',         'Exclamation', 'Exclamations start with "What" or "How" and end with !'),
    ('sent_4','Close the window before it rains.',       'Command',     'Commands give instructions and often start with a verb.'),
    ('sent_5','Elephants are the largest land animals.', 'Statement',   'Statements give facts and end with a full stop.'),
    ('sent_6','How wonderful this day has been!',        'Exclamation', 'Starts with "How" and ends with ! — that\'s an exclamation.'),
    ('sent_7','Where did you find that book?',           'Question',    'Questions end with ? and ask for information.'),
    ('sent_8','The library opens at nine o\'clock.',     'Statement',   'This gives a fact — it\'s a statement.'),
    ('sent_9','Always look both ways before crossing.',  'Command',     'Commands give instructions, often starting with a verb or adverb.'),
]

_SENT_OPTS = ['Statement', 'Question', 'Command', 'Exclamation']

def _gen_sentence_types():
    return [_q(
        sid, 'Sentence Types', 'english',
        f'What type of sentence is this?<br><em>"{sent}"</em>',
        ans, input_type='multiple', options=_SENT_OPTS,
        hint=hint,
        fb_ok=f'That\'s right! It\'s a {ans}. {hint}',
        fb_no=f'It\'s a {ans}. {hint}',
    ) for sid, sent, ans, hint in _SENTENCE_TYPES]


_APOSTROPHES = [
    ('apos_0',
     'Which sentence uses the apostrophe correctly?',
     "The dog's tail wagged.",
     ["The dogs tail wagged.", "The dog's tail wagged.", "The dogs' tail wagged.", "The dog tail wagged."],
     'Apostrophe + s after the owner shows possession (one dog = dog\'s).',
     'Correct! dog\'s = the tail belongs to the dog.',
     'Answer: "The dog\'s tail wagged." Apostrophe + s shows the tail belongs to the dog.'),
    ('apos_1',
     "Which is the correct contraction for 'do not'?",
     "don't",
     ["dont","do'nt","don't","dont'"],
     'The apostrophe replaces the missing letter. "do not" → remove the \'o\' from \'not\'.',
     'Brilliant! don\'t = do not. Apostrophe replaces the missing "o".',
     'The answer is don\'t — the apostrophe goes where "o" has been removed.'),
    ('apos_2',
     'Which sentence is correct?',
     "It's raining heavily today.",
     ["Its raining heavily today.","It's raining heavily today.","Its' raining heavily today.","I'ts raining heavily today."],
     '"It\'s" = it is. "Its" (no apostrophe) = belonging to it.',
     'Perfect! It\'s = it is. The apostrophe shows where "i" from "is" has been dropped.',
     '"It\'s raining" is correct. It\'s = it is. "Its" (no apostrophe) = belonging to it.'),
    ('apos_3',
     "Which correctly shows that the book belongs to Emma?",
     "Emma's book",
     ["The Emmas book","The Emma's book","Emma's book","Emmas' book"],
     'Add apostrophe + s after the owner\'s name (one person = \'s).',
     'Correct! Emma\'s book — apostrophe + s shows it belongs to Emma.',
     'Emma\'s book is correct — add \'s after Emma\'s name.'),
    ('apos_4',
     "Which correctly shows that the bikes belong to the boys?",
     "the boys' bikes",
     ["the boys bikes","the boy's bikes","the boys' bikes","the boys's bikes"],
     'When a plural noun ends in s, add just an apostrophe after the s (boys\').',
     'Exactly right! boys\' bikes — apostrophe after the s for a plural owner.',
     'For plural owners ending in s, add just an apostrophe: boys\' bikes.'),
    ('apos_5',
     "Which is the correct contraction for 'she is'?",
     "she's",
     ["shes","she's","sh'es","shes'"],
     'Remove the "i" from "is" and replace it with an apostrophe.',
     'Brilliant! she\'s = she is. The apostrophe replaces the missing "i".',
     'The answer is she\'s. Remove the "i" from "is" and add an apostrophe.'),
    ('apos_6',
     "Which sentence is correct?",
     "We're going to the park today.",
     ["Were going to the park today.","We're going to the park today.","We'are going to the park today.","Were' going to the park today."],
     '"We\'re" is a contraction of "we are". The apostrophe replaces the "a".',
     'Correct! We\'re = we are. Apostrophe replaces the missing "a".',
     '"We\'re" is correct — it\'s short for "we are".'),
    ('apos_7',
     "Add an apostrophe to this word to make a contraction: 'cant'",
     "can't",
     ["ca'nt","cant'","can't","c'ant"],
     '"Can\'t" = cannot. The apostrophe replaces the missing "no".',
     'Well done! can\'t = cannot. The apostrophe shows where letters are missing.',
     'The answer is can\'t — short for "cannot". Apostrophe replaces "no".'),
    ('apos_8',
     "Which sentence correctly shows possession?",
     "The teacher's pen ran out of ink.",
     ["The teachers pen ran out of ink.","The teacher's pen ran out of ink.","The teachers' pen ran out of ink.","The teacher pen ran out of ink."],
     'One teacher owns the pen, so add apostrophe + s after "teacher".',
     'Exactly! teacher\'s pen — apostrophe + s shows it belongs to the teacher.',
     '"The teacher\'s pen" is correct. Add apostrophe + s after the owner\'s name.'),
    ('apos_9',
     "Which is the correct way to write: the toys belonging to the children?",
     "the children's toys",
     ["the childrens toys","the children's toys","the childrens' toys","the children toys"],
     '"Children" is an irregular plural (not "childrens"), so add apostrophe + s.',
     'Correct! children\'s toys — because "children" is already plural, add \'s.',
     '"Children\'s" is correct. Irregular plurals that don\'t end in s need apostrophe + s.'),
]

def _gen_apostrophes():
    return [_q(
        aid, 'Apostrophes', 'english', text, ans,
        input_type='multiple', options=_shuf(opts),
        hint=hint, fb_ok=fb_ok, fb_no=fb_no,
    ) for aid, text, ans, opts, hint, fb_ok, fb_no in _APOSTROPHES]


_PREFIXES = [
    ('pre_0','un','happy',  'unhappy',      'not happy',           ['unhappy','rehappy','dishappy','prehappy']),
    ('pre_1','re','do',     'redo',         'do again',            ['redo','undo','misdo','prodo']),
    ('pre_2','dis','honest','dishonest',    'not honest',          ['dishonest','unhonest','rehonest','mishonest']),
    ('pre_3','im','possible','impossible',  'not possible',        ['impossible','unpossible','dispossible','expossible']),
    ('pre_4','mis','understand','misunderstand','understand incorrectly',['misunderstand','underunderstand','disunderstand','reunderstand']),
    ('pre_5','un','kind',   'unkind',       'not kind',            ['unkind','diskind','rekind','inkind']),
    ('pre_6','pre','heat',  'preheat',      'heat beforehand',     ['preheat','reheat','disheat','unheat']),
    ('pre_7','dis','appear','disappear',    'to vanish',           ['disappear','unappear','misappear','reappear']),
    ('pre_8','re','write',  'rewrite',      'write again',         ['rewrite','unwrite','diswrite','miswrite']),
    ('pre_9','over','sleep','oversleep',    'sleep too long',      ['oversleep','undersleep','missleep','resleep']),
]

def _gen_prefixes():
    return [_q(
        pid, 'Prefixes', 'english',
        f'Add the prefix <strong>{pfx}-</strong> to "<strong>{word}</strong>" '
        f'to make a word meaning "<em>{meaning}</em>".',
        ans, input_type='multiple', options=_shuf(opts),
        hint=f'A prefix goes at the START of a word. "{pfx}" + "{word}" = ?',
        fb_ok=f'Brilliant! {pfx}+{word} = {ans}, meaning {meaning}!',
        fb_no=f'The answer is "{ans}". The prefix "{pfx}-" goes at the start of "{word}".',
    ) for pid, pfx, word, ans, meaning, opts in _PREFIXES]


# ── Dispatch table ────────────────────────────────────────────────────────

_GENERATORS = {
    'Addition':      _gen_addition,
    'Subtraction':   _gen_subtraction,
    'Times Tables':  _gen_multiplication,
    'Division':      _gen_division,
    'Rounding':      _gen_rounding,
    'Place Value':   _gen_place_value,
    'Fractions':     _gen_fractions,
    'Word Problems': _gen_word_problems,
    'Word Types':    _gen_word_types,
    'Homophones':    _gen_homophones,
    'Synonyms':      _gen_synonyms,
    'Comprehension': _gen_comprehension,
    'Sentence Types':_gen_sentence_types,
    'Apostrophes':   _gen_apostrophes,
    'Prefixes':      _gen_prefixes,
}
