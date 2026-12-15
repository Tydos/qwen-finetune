# Simple word-overlap helpers: word lists, word runs, overlap scores (ROUGE-style), copying and repeats.
import re


def words_of(text):
    return re.findall(r"[a-z0-9]+(?:'[a-z]+)?", text.lower())


def word_runs(words, size):
    return [tuple(words[start:start + size]) for start in range(len(words) - size + 1)]


def f1(matches, answer_total, reference_total):
    if matches == 0 or answer_total == 0 or reference_total == 0:
        return 0.0
    precision = matches / answer_total
    recall = matches / reference_total
    return 2 * precision * recall / (precision + recall)


def run_overlap(answer_words, reference_words, size):
    answer_runs = word_runs(answer_words, size)
    reference_runs = word_runs(reference_words, size)
    reference_counts = {}
    for run in reference_runs:
        reference_counts[run] = reference_counts.get(run, 0) + 1
    matches = 0
    for run in answer_runs:
        if reference_counts.get(run, 0) > 0:
            reference_counts[run] -= 1
            matches += 1
    return f1(matches, len(answer_runs), len(reference_runs))


def longest_common_run_length(first, second):
    previous = [0] * (len(second) + 1)
    for first_word in first:
        current = [0]
        for index, second_word in enumerate(second):
            if first_word == second_word:
                current.append(previous[index] + 1)
            else:
                current.append(max(previous[index + 1], current[index]))
        previous = current
    return previous[-1]


def in_order_overlap(answer_words, reference_words):
    common = longest_common_run_length(answer_words, reference_words)
    return f1(common, len(answer_words), len(reference_words))


def copied_share(answer_words, source_words, size=3):
    answer_runs = word_runs(answer_words, size)
    if not answer_runs:
        return 0.0
    source_runs = set(word_runs(source_words, size))
    copied = sum(1 for run in answer_runs if run in source_runs)
    return copied / len(answer_runs)


def repeated_share(answer_words, size=3):
    answer_runs = word_runs(answer_words, size)
    if not answer_runs:
        return 0.0
    return 1 - len(set(answer_runs)) / len(answer_runs)
