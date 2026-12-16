"""Pure-Python speaking/listening sessions shared by Android and desktop tests."""
from difflib import SequenceMatcher
from random import Random
from grammar import normalize

PUNCT = '。！？!?，,；;：:、 '


def chinese_only(text):
    return ''.join(ch for ch in str(text or '') if '\u3400' <= ch <= '\u9fff')


def speech_match(target, heard):
    """Recognition text match, NOT a score for tones or acoustic pronunciation."""
    a, b = chinese_only(target), chinese_only(heard)
    if not a or not b:
        return 0
    return round(100 * SequenceMatcher(None, a, b).ratio())


def collect_items(grammar, entries=None):
    """Use actual imported grammar examples first, then vocab examples when available."""
    result, seen = [], set()
    for level in grammar.get('levels', []):
        for lesson in level.get('lessons', []):
            for example in lesson.get('examples', []):
                han = example.get('hantu', '').strip()
                vi = example.get('meaning', '').strip()
                if len(chinese_only(han)) < 2 or not vi or han in seen:
                    continue
                seen.add(han)
                result.append({'id': example.get('id') or lesson['id'] + ':' + str(len(result)),
                               'level': level.get('name', ''), 'han': han,
                               'pinyin': example.get('pinyin', ''), 'vi': vi})
    for i, entry in enumerate(entries or []):
        han = str(getattr(entry, 'hanzi', '') or '').strip()
        vi = str(getattr(entry, 'meaning', '') or '').strip()
        if not han or not vi or han in seen:
            continue
        seen.add(han)
        result.append({'id': 'VOC-' + str(i), 'level': 'Từ vựng', 'han': han,
                       'pinyin': str(getattr(entry, 'pinyin', '') or ''), 'vi': vi})
    return result


def distractors(item, pool, amount=3):
    other = list(dict.fromkeys(v['vi'] for v in pool if v['vi'] != item['vi']))
    return other[:amount]


def listening_question(item, pool, kind, seed=0):
    """Construct deterministic practice tasks from imported data, no media bundled."""
    rand = Random(seed)
    chinese = chinese_only(item['han'])
    q = {'id': 'LIST-' + kind + '-' + item['id'], 'type': kind,
         'audio_text': item['han'], 'pinyin': item['pinyin'], 'meaning': item['vi'],
         'answer': '', 'question': '', 'options': [], 'tokens': []}
    if kind in ('choose', 'comprehension'):
        options = [item['vi']] + distractors(item, pool)
        if len(options) < 2:
            raise ValueError('Cần ít nhất hai câu có nghĩa tiếng Việt khác nhau')
        rand.shuffle(options)
        q.update(question=('Nghe đoạn nói rồi chọn nội dung đúng.' if kind == 'comprehension' else
                           'Nghe và chọn nghĩa đúng.'), answer=item['vi'], options=options)
    elif kind == 'fill':
        if len(chinese) < 2:
            raise ValueError('Câu quá ngắn để điền từ')
        pos = len(chinese)//2
        q.update(question='Điền chữ Hán còn thiếu: ' + chinese[:pos] + ' ___ ' + chinese[pos+1:],
                 answer=chinese[pos])
    elif kind == 'reorder':
        if len(chinese) < 3:
            raise ValueError('Câu quá ngắn để sắp xếp')
        # Split at character boundaries; for Chinese this is always reversible.
        tokens = list(chinese)
        indices = list(range(len(tokens)))
        rand.shuffle(indices)
        if indices == list(range(len(tokens))):
            indices.reverse()
        q.update(question='Nghe rồi sắp xếp chữ thành câu.', answer=chinese,
                 tokens=[tokens[i] for i in indices])
    else:
        raise ValueError('Loại câu hỏi chưa hỗ trợ')
    return q


def answer_ok(question, answer):
    return normalize(answer) == normalize(question['answer'])
