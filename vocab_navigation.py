"""Group flat vocabulary lessons without modifying their IDs or content."""
import re
import random

HSK_ID = re.compile(r'^HSK\s*(\d+)(?:\s*[-–]\s*(\d+))?(?=$|[-_\s])', re.I)
EXERCISE_TYPES = ('multiple_choice', 'fill_blank', 'reorder', 'zh_to_vi', 'vi_to_zh')


def level_key(lesson):
    match = HSK_ID.match(lesson['id'])
    if not match:
        return 'other'
    first, last = match.groups()
    return 'HSK' + first + ('–' + last if last else '')


def group_lessons(lessons):
    groups = {}
    for lesson in lessons:
        groups.setdefault(level_key(lesson), []).append(lesson)
    return dict(sorted(groups.items(), key=lambda item: (item[0] == 'other',
        int(re.search(r'\d+', item[0]).group()) if item[0] != 'other' else 0, item[0])))


def select_word_questions(word, rng=random):
    """Pick one existing question per type independently; keep all stored examples."""
    questions = word['exercises']
    by_type = {kind: [] for kind in EXERCISE_TYPES}
    for question in questions:
        if question['type'] not in by_type:
            return list(questions)
        by_type[question['type']].append(question)
    if not all(by_type.values()):
        return list(questions)
    return [rng.choice(by_type[kind]) for kind in EXERCISE_TYPES]
