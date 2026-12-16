"""Sentence practice for the bundled vocabulary lessons."""
import random

def word_exercises(entry, meanings, lesson_id):
    word = entry['hanzi']
    meaning = entry['translation']
    translations = entry.get('accepted', [])
    tokens = entry['tokens']
    sentence = ''.join(tokens)
    others = sorted(meanings - {meaning, *translations})
    blank = sentence.replace(word, '____', 1)
    steps = [
        ('multiple_choice', 'Chọn nghĩa đúng của câu', sentence, meaning,
         {'options': [meaning] + random.sample(others, min(3, len(others)))}),
        ('fill_blank', 'Điền phần còn thiếu', blank + '\n' + meaning, word, {}),
        ('reorder', 'Sắp xếp thành câu tiếng Trung', meaning, sentence, {'tokens': tokens}),
        ('zh_to_vi', 'Dịch câu sang tiếng Việt', sentence, meaning, {'acceptedAnswers': translations}),
        ('vi_to_zh', 'Dịch câu sang tiếng Trung', meaning, sentence, {}),
    ]
    return [dict(id=f'APPVOC-{lesson_id}-{word}-{kind}' if lesson_id else f'APPVOC-{word}-{kind}', type=kind, instruction=instruction,
                 question=prompt, answer=answer, audioText=sentence, **extra)
            for kind, instruction, prompt, answer, extra in steps]
