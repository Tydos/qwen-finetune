# Removes the end marker the Base model prints as text ("<|im_end|>") so it does not unblind or skew scoring.
END_MARKER = "<|im_end|>"


def leaked_end_marker(text):
    return END_MARKER in text


def strip_end_marker(text):
    return text.replace(END_MARKER, "").rstrip()
