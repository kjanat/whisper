#!/usr/bin/env python3
"""
Test script to demonstrate the autocompletion functions without loading torch
"""


# Mock available_models function to avoid importing torch
def available_models():
    return [
        "tiny.en",
        "tiny",
        "base.en",
        "base",
        "small.en",
        "small",
        "medium.en",
        "medium",
        "large-v1",
        "large-v2",
        "large-v3",
        "large",
        "large-v3-turbo",
        "turbo",
    ]


# Mock LANGUAGES and TO_LANGUAGE_CODE to avoid importing from tokenizer
LANGUAGES = {
    "en": "english",
    "zh": "chinese",
    "de": "german",
    "es": "spanish",
    "ru": "russian",
    "ko": "korean",
    "fr": "french",
    "ja": "japanese",
    "pt": "portuguese",
    "tr": "turkish",
    "pl": "polish",
    "ca": "catalan",
    "nl": "dutch",
    "ar": "arabic",
    "sv": "swedish",
    "it": "italian",
    "id": "indonesian",
    "hi": "hindi",
    "fi": "finnish",
    "vi": "vietnamese",
    "he": "hebrew",
    "uk": "ukrainian",
    "el": "greek",
    "ms": "malay",
}

TO_LANGUAGE_CODE = {
    **{language: code for code, language in LANGUAGES.items()},
    "burmese": "my",
    "valencian": "ca",
    "flemish": "nl",
    "haitian": "ht",
    "letzeburgesch": "lb",
    "pushto": "ps",
    "panjabi": "pa",
    "moldavian": "ro",
    "moldovan": "ro",
    "sinhalese": "si",
    "castilian": "es",
    "mandarin": "zh",
}


# Autocompletion functions (copied from cli.py)
def complete_model_names(incomplete: str):
    """Autocomplete available model names"""
    models = available_models()
    return [model for model in models if model.startswith(incomplete)]


def complete_languages(incomplete: str):
    """Autocomplete available languages"""
    all_languages = list(LANGUAGES.keys()) + [
        lang.title() for lang in TO_LANGUAGE_CODE.keys()
    ]
    return [
        lang for lang in all_languages if lang.lower().startswith(incomplete.lower())
    ]


def complete_output_formats(incomplete: str):
    """Autocomplete output formats"""
    formats = ["txt", "vtt", "srt", "tsv", "json", "all"]
    return [fmt for fmt in formats if fmt.startswith(incomplete)]


def complete_tasks(incomplete: str):
    """Autocomplete tasks"""
    tasks = ["transcribe", "translate"]
    return [task for task in tasks if task.startswith(incomplete)]


if __name__ == "__main__":
    print("=== Testing Whisper CLI Autocompletion Functions ===\n")

    print("Model name completions for 't':", complete_model_names("t"))
    print("Model name completions for 'large':", complete_model_names("large"))
    print("Model name completions for 'tiny':", complete_model_names("tiny"))

    print("\nLanguage completions for 'en':", complete_languages("en"))
    print("Language completions for 'ch':", complete_languages("ch"))
    print("Language completions for 'ger':", complete_languages("ger"))

    print("\nOutput format completions for 'j':", complete_output_formats("j"))
    print("Output format completions for 's':", complete_output_formats("s"))

    print("\nTask completions for 't':", complete_tasks("t"))
    print("Task completions for 'trans':", complete_tasks("trans"))

    print("\n=== Autocompletion Test Complete ===")
