"""
Typer-based CLI with autocompletion for Whisper
"""

import os
import warnings
from enum import Enum
from pathlib import Path
from typing import List, Optional, Union, Tuple

import click
import numpy as np
import torch
import typer
from typer import Argument, Context, Option
from typing_extensions import Annotated
from rich import print

from . import available_models, load_model, _MODELS
from .tokenizer import LANGUAGES, TO_LANGUAGE_CODE
from .transcribe import transcribe
from .utils import get_writer
from .version import __version__


# Version callback
def version_callback(value: bool):
    if value:
        typer.echo(f"whisper {__version__}")
        raise typer.Exit()


# Enums for CLI options
class TaskType(str, Enum):
    TRANSCRIBE = "transcribe"
    TRANSLATE = "translate"


class OutputFormat(str, Enum):
    """Output format enum matching whisper.utils writers"""

    TXT = "txt"
    VTT = "vtt"
    SRT = "srt"
    TSV = "tsv"
    JSON = "json"
    ALL = "all"

    @classmethod
    def get_supported_formats(cls) -> list[str]:
        """Get list of all supported format values"""
        return [fmt.value for fmt in cls]


class ModelType(str, Enum):
    TINY_EN = "tiny.en"
    TINY = "tiny"
    BASE_EN = "base.en"
    BASE = "base"
    SMALL_EN = "small.en"
    SMALL = "small"
    MEDIUM_EN = "medium.en"
    MEDIUM = "medium"
    LARGE_V1 = "large-v1"
    LARGE_V2 = "large-v2"
    LARGE_V3 = "large-v3"
    LARGE = "large"
    LARGE_V3_TURBO = "large-v3-turbo"
    TURBO = "turbo"


# Model enum provides clean help display and validation


def get_default_model_dir() -> str:
    """Get the default model directory path matching whisper's load_model logic"""
    default = os.path.join(os.path.expanduser("~"), ".cache")
    return os.path.join(os.getenv("XDG_CACHE_HOME", default), "whisper")


# Custom Click option class to hide underscore aliases from help
class HiddenAliasOption(click.Option):
    """Custom Click Option that hides underscore aliases from help while keeping them functional"""

    def get_help_record(self, ctx):
        help_record = super().get_help_record(ctx)
        if help_record:
            # Only show the preferred names (hyphen versions), hide underscore versions
            preferred_names = [
                opt for opt in self.opts if "_" not in opt or opt.startswith("-h")
            ]  # Keep -h
            if preferred_names:
                opt_str = ", ".join(preferred_names)
                return (opt_str, help_record[1])
            else:
                # Fallback to original if no preferred names found
                return help_record
        return None


app = typer.Typer(
    name="whisper",
    help="Robust Speech Recognition via Large-Scale Weak Supervision",
    add_completion=True,
    context_settings={"help_option_names": ["--help", "-h"]},
    rich_markup_mode="rich",
)


# Autocompletion functions
def complete_model_names(incomplete: str):
    """Autocomplete available model names"""
    # Use enum values for consistency and completeness
    models = [model.value for model in ModelType]
    return [model for model in models if model.startswith(incomplete)]


def complete_languages(incomplete: str):
    """Autocomplete available languages"""
    # Combine language codes and names
    all_languages = list(LANGUAGES.keys()) + [
        lang.title() for lang in TO_LANGUAGE_CODE.keys()
    ]
    return [
        lang for lang in all_languages if lang.lower().startswith(incomplete.lower())
    ]


# Note: complete_output_formats and complete_tasks removed - now handled by enums


def complete_audio_files(incomplete: str):
    """Autocomplete audio files in current directory"""
    # Common audio file extensions
    audio_extensions = {
        ".wav",
        ".mp3",
        ".m4a",
        ".flac",
        ".ogg",
        ".aac",
        ".mp4",
        ".mkv",
        ".avi",
        ".mov",
    }

    try:
        # Get the current directory or parent directory of an incomplete path
        if os.path.sep in incomplete:
            directory = os.path.dirname(incomplete)
            filename_prefix = os.path.basename(incomplete)
        else:
            directory = "."
            filename_prefix = incomplete

        if not directory:
            directory = "."

        path = Path(directory)
        if not path.exists():
            return []

        matches = []
        for item in path.iterdir():
            if item.is_file():
                if any(item.name.lower().endswith(ext) for ext in audio_extensions):
                    full_path = str(item)
                    if item.name.startswith(filename_prefix):
                        matches.append(full_path)
            elif item.is_dir() and item.name.startswith(filename_prefix):
                matches.append(str(item) + os.path.sep)

        return matches
    except (PermissionError, OSError):
        return []


# Model validation is handled automatically by the enum


# Output format validation is automatically handled by the enum system
# The OutputFormat enum values are kept in sync with whisper.utils writers


@app.command()
def transcribe_audio(
    audio: List[str] = Argument(
        ...,
        help="Audio file(s) to transcribe",
        autocompletion=complete_audio_files,
    ),
    model: ModelType = Option(
        ModelType.TURBO,
        "--model",
        help="Name of the Whisper model to use",
    ),
    model_dir: Annotated[
        Optional[Path],
        typer.Option(
            exists=False,
            file_okay=False,
            dir_okay=True,
            writable=False,
            readable=True,
            resolve_path=True,
            help=f"The path to save model files; uses [green]{get_default_model_dir()}[/green] by default",
        ),
    ] = None,
    # Hidden backward compatibility option
    model_dir_: Optional[str] = Option(
        None,
        "--model_dir",
        hidden=True,
    ),
    device: str = Option(
        "cuda" if torch.cuda.is_available() else "cpu",
        "--device",
        help="Device to use for PyTorch inference",
    ),
    output_dir: Path = Option(
        Path("."),
        "--output-dir",
        "-o",
        dir_okay=True,
        file_okay=False,
        resolve_path=True,
        help="Directory to save the outputs",
    ),
    # Hidden backward compatibility option
    output_dir_: Optional[str] = Option(
        None,
        "--output_dir",
        hidden=True,
    ),
    output_format: OutputFormat = Option(
        OutputFormat.ALL,
        "--output-format",
        "-f",
        help="Output format",
    ),
    # Hidden backward compatibility option
    output_format_: Optional[str] = Option(
        None,
        "--output_format",
        hidden=True,
    ),
    verbose: bool = Option(
        True,
        "--verbose/",
        help="Print progress and debug messages",
    ),
    task: TaskType = Option(
        TaskType.TRANSCRIBE,
        "--task",
        help="Task to perform: 'transcribe' for X->X speech recognition, 'translate' for X->English translation only",
    ),
    language: Optional[str] = Option(
        None,
        "--language",
        help="Language spoken in the audio",
        autocompletion=complete_languages,
    ),
    temperature: float = Option(
        0,
        "--temperature",
        min=0.0,
        max=1.0,
        help="Temperature for sampling. Used successively upon failures with fallback temperatures",
    ),
    best_of: Optional[int] = Option(
        5,
        "--best-of",
        help="Number of candidates when sampling with non-zero temperature",
    ),
    # Hidden backward compatibility option
    best_of_: Optional[int] = Option(
        None,
        "--best_of",
        hidden=True,
    ),
    beam_size: Optional[int] = Option(
        5,
        "--beam-size",
        help="Number of beams in beam search, only applicable when temperature is zero",
    ),
    # Hidden backward compatibility option
    beam_size_: Optional[int] = Option(
        None,
        "--beam_size",
        hidden=True,
    ),
    patience: Optional[float] = Option(
        None,
        "--patience",
        help="Patience value for beam decoding ([green][link=https://arxiv.org/abs/2204.05424]paper[/link][/green])",
    ),
    length_penalty: Optional[float] = Option(
        None,
        "--length-penalty",
        help="Token length penalty coefficient ([green][link=https://arxiv.org/abs/1609.08144]paper[/link][/green])",
    ),
    # Hidden backward compatibility option
    length_penalty_: Optional[float] = Option(
        None,
        "--length_penalty",
        hidden=True,
    ),
    suppress_tokens: str = Option(
        "-1",
        "--suppress-tokens",
        help="Token IDs to suppress during sampling",
    ),
    # Hidden backward compatibility option
    suppress_tokens_: Optional[str] = Option(
        None,
        "--suppress_tokens",
        hidden=True,
    ),
    initial_prompt: Optional[str] = Option(
        None,
        "--initial-prompt",
        help="Text prompt for first window; useful for context, custom vocabularies, or proper nouns",
    ),
    # Hidden backward compatibility option
    initial_prompt_: Optional[str] = Option(
        None,
        "--initial_prompt",
        hidden=True,
    ),
    carry_initial_prompt: bool = Option(
        False,
        "--carry-initial-prompt/",
        help="Prepend initial prompt to every decode call",
    ),
    # Hidden backward compatibility option
    carry_initial_prompt_: Optional[bool] = Option(
        None,
        "--carry_initial_prompt/",
        hidden=True,
    ),
    condition_on_previous_text: bool = Option(
        True,
        "--condition-on-previous-text/",
        help="Use previous output as prompt for next window; disabling reduces repetition loops but may cause inconsistencies",
    ),
    # Hidden backward compatibility option
    condition_on_previous_text_: Optional[bool] = Option(
        None,
        "--condition_on_previous_text/--no_condition_on_previous_text",
        hidden=True,
    ),
    fp16: bool = Option(
        True,
        "--fp16/",
        help="Whether to perform inference in fp16; True by default",
    ),
    temperature_increment_on_fallback: Optional[float] = Option(
        0.2,
        "--temperature-increment-on-fallback",
        help="Temperature to increase when falling back when the decoding fails to meet either of the thresholds below",
    ),
    # Hidden backward compatibility option
    temperature_increment_on_fallback_: Optional[float] = Option(
        None,
        "--temperature_increment_on_fallback",
        hidden=True,
    ),
    compression_ratio_threshold: Optional[float] = Option(
        2.4,
        min=0.0,
        help="If the gzip compression ratio is above this value, treat as failed",
    ),
    # Hidden backward compatibility option
    compression_ratio_threshold_: Optional[float] = Option(
        None,
        "--compression_ratio_threshold",
        hidden=True,
    ),
    logprob_threshold: Optional[float] = Option(
        -1.0,
        "--logprob-threshold",
        max=0.0,
        help="If the average log probability over sampled tokens is below this value, treat as failed",
    ),
    # Hidden backward compatibility option
    logprob_threshold_: Optional[float] = Option(
        None,
        "--logprob_threshold",
        hidden=True,
    ),
    no_speech_threshold: Optional[float] = Option(
        0.6,
        min=0.0,
        max=1.0,
        help="If no_speech probability is higher than this value AND average log probability is below logprob_threshold, consider segment as silent",
    ),
    # Hidden backward compatibility option
    no_speech_threshold_: Optional[float] = Option(
        None,
        "--no_speech_threshold",
        hidden=True,
    ),
    word_timestamps: bool = Option(
        False,
        "--word-timestamps/",
        help="Extract word-level timestamps using cross-attention pattern and dynamic time warping",
    ),
    # Hidden backward compatibility option
    word_timestamps_: Optional[bool] = Option(
        None,
        "--word_timestamps/",
        hidden=True,
    ),
    prepend_punctuations: str = Option(
        "\"'“¿([{-",
        "--prepend-punctuations",
        help="If word_timestamps is True, merge these punctuation symbols with the next word",
    ),
    # Hidden backward compatibility option
    prepend_punctuations_: Optional[str] = Option(
        None,
        "--prepend_punctuations",
        hidden=True,
    ),
    append_punctuations: str = Option(
        "\"'.。,，!！?？:：”)]}、",
        "--append-punctuations",
        help="If word_timestamps is True, merge these punctuation symbols with the previous word",
    ),
    # Hidden backward compatibility option
    append_punctuations_: Optional[str] = Option(
        None,
        "--append_punctuations",
        hidden=True,
    ),
    highlight_words: bool = Option(
        False,
        "--highlight-words/",
        help="(requires --word-timestamps True) Underline each word as it is spoken in srt and vtt",
    ),
    # Hidden backward compatibility option
    highlight_words_: Optional[bool] = Option(
        None,
        "--highlight_words/",
        hidden=True,
    ),
    max_line_width: Optional[int] = Option(
        None,
        "--max-line-width",
        help="(requires --word-timestamps True) The maximum number of characters in a line before breaking the line",
    ),
    # Hidden backward compatibility option
    max_line_width_: Optional[int] = Option(
        None,
        "--max_line_width",
        hidden=True,
    ),
    max_line_count: Optional[int] = Option(
        None,
        "--max-line-count",
        help="(requires --word-timestamps True) The maximum number of lines in a segment",
    ),
    # Hidden backward compatibility option
    max_line_count_: Optional[int] = Option(
        None,
        "--max_line_count",
        hidden=True,
    ),
    max_words_per_line: Optional[int] = Option(
        None,
        "--max-words-per-line",
        help="(requires --word-timestamps True, no effect with --max-line-width) The maximum number of words in a segment",
    ),
    # Hidden backward compatibility option
    max_words_per_line_: Optional[int] = Option(
        None,
        "--max_words_per_line",
        hidden=True,
    ),
    threads: int = Option(
        0,
        "--threads",
        help="Number of threads used by torch for CPU inference; supercedes MKL_NUM_THREADS/OMP_NUM_THREADS",
    ),
    clip_timestamps: str = Option(
        "0",
        "--clip-timestamps",
        help="Comma-separated list start,end,start,end,... timestamps (in seconds) of clips to process, where the last end timestamp defaults to the end of the file",
    ),
    # Hidden backward compatibility option
    clip_timestamps_: Optional[str] = Option(
        None,
        "--clip_timestamps",
        hidden=True,
    ),
    hallucination_silence_threshold: Optional[float] = Option(
        None,
        "--hallucination-silence-threshold",
        help="(requires --word-timestamps True) Skip silent periods longer than this threshold (in seconds) when a possible hallucination is detected",
    ),
    # Hidden backward compatibility option
    hallucination_silence_threshold_: Optional[float] = Option(
        None,
        "--hallucination_silence_threshold",
        hidden=True,
    ),
    version: Annotated[
        Optional[bool],
        typer.Option(
            "--version",
            "-v",
            help="Show version and exit",
            callback=version_callback,
            is_eager=True,
        ),
    ] = None,
):
    """
    Transcribe audio file(s) using Whisper
    """
    # Handle backward compatibility: use underscore values when hyphen values are not set
    if model_dir is None and model_dir_ is not None:
        model_dir = Path(model_dir_)
    if output_dir == Path(".") and output_dir_ is not None:
        output_dir = Path(output_dir_)
    if output_format == OutputFormat.ALL and output_format_ is not None:
        output_format = OutputFormat(output_format_)
    if best_of == 5 and best_of_ is not None:
        best_of = best_of_
    if beam_size == 5 and beam_size_ is not None:
        beam_size = beam_size_
    if length_penalty is None and length_penalty_ is not None:
        length_penalty = length_penalty_
    if suppress_tokens == "-1" and suppress_tokens_ is not None:
        suppress_tokens = suppress_tokens_
    if initial_prompt is None and initial_prompt_ is not None:
        initial_prompt = initial_prompt_
    if not carry_initial_prompt and carry_initial_prompt_ is not None:
        carry_initial_prompt = carry_initial_prompt_
    if condition_on_previous_text and condition_on_previous_text_ is not None:
        condition_on_previous_text = condition_on_previous_text_
    if (
        temperature_increment_on_fallback == 0.2
        and temperature_increment_on_fallback_ is not None
    ):
        temperature_increment_on_fallback = temperature_increment_on_fallback_
    if compression_ratio_threshold == 2.4 and compression_ratio_threshold_ is not None:
        compression_ratio_threshold = compression_ratio_threshold_
    if logprob_threshold == -1.0 and logprob_threshold_ is not None:
        logprob_threshold = logprob_threshold_
    if no_speech_threshold == 0.6 and no_speech_threshold_ is not None:
        no_speech_threshold = no_speech_threshold_
    if not word_timestamps and word_timestamps_ is not None:
        word_timestamps = word_timestamps_
    if prepend_punctuations == "\"'“¿([{-" and prepend_punctuations_ is not None:
        prepend_punctuations = prepend_punctuations_
    if (
        append_punctuations == "\"'.。,，!！?？:：”)]}、"
        and append_punctuations_ is not None
    ):
        append_punctuations = append_punctuations_
    if not highlight_words and highlight_words_ is not None:
        highlight_words = highlight_words_
    if max_line_width is None and max_line_width_ is not None:
        max_line_width = max_line_width_
    if max_line_count is None and max_line_count_ is not None:
        max_line_count = max_line_count_
    if max_words_per_line is None and max_words_per_line_ is not None:
        max_words_per_line = max_words_per_line_
    if clip_timestamps == "0" and clip_timestamps_ is not None:
        clip_timestamps = clip_timestamps_
    if (
        hallucination_silence_threshold is None
        and hallucination_silence_threshold_ is not None
    ):
        hallucination_silence_threshold = hallucination_silence_threshold_

    # Output format validation is now handled by the enum automatically

    # Create output directory
    os.makedirs(str(output_dir), exist_ok=True)

    # Handle English-only models
    if model.endswith(".en") and language not in {"en", "English"}:
        if language is not None:
            warnings.warn(
                f"{model} is an English-only model but received '{language}'; using English instead."
            )
        language = "en"

    # Handle temperature fallback
    temperature_values: Union[float, Tuple[float, ...]]
    if temperature_increment_on_fallback is not None:
        temperature_values = tuple(
            float(t)
            for t in np.arange(
                temperature, 1.0 + 1e-6, temperature_increment_on_fallback
            )
        )
    else:
        temperature_values = temperature

    # Set the number of threads
    if threads > 0:
        torch.set_num_threads(threads)

    # Load the model
    model_dir_str = str(model_dir) if model_dir else get_default_model_dir()
    whisper_model = load_model(model.value, device=device, download_root=model_dir_str)

    # Get the writer
    writer = get_writer(output_format, str(output_dir))

    # Validate word timestamp options
    word_options = [
        "highlight_words",
        "max_line_count",
        "max_line_width",
        "max_words_per_line",
    ]
    if not word_timestamps:
        for option_name in word_options:
            option_value = locals()[option_name]
            if option_value:
                raise typer.BadParameter(
                    f"--{option_name.replace('_', '-')} requires --word-timestamps"
                )

    if max_line_count and not max_line_width:
        warnings.warn("--max-line-count has no effect without --max-line-width")

    if max_words_per_line and max_line_width:
        warnings.warn("--max-words-per-line has no effect with --max-line-width")

    # Prepare writer arguments
    writer_args = {
        "highlight_words": highlight_words,
        "max_line_count": max_line_count,
        "max_line_width": max_line_width,
        "max_words_per_line": max_words_per_line,
    }

    # Process each audio file
    audio_path: str
    for audio_path in audio:
        try:
            # Prepare transcription arguments
            transcribe_args = {
                "verbose": verbose,
                "temperature": temperature_values,
                "compression_ratio_threshold": compression_ratio_threshold,
                "logprob_threshold": logprob_threshold,
                "no_speech_threshold": no_speech_threshold,
                "condition_on_previous_text": condition_on_previous_text,
                "initial_prompt": initial_prompt,
                "carry_initial_prompt": carry_initial_prompt,
                "word_timestamps": word_timestamps,
                "prepend_punctuations": prepend_punctuations,
                "append_punctuations": append_punctuations,
                "clip_timestamps": clip_timestamps,
                "hallucination_silence_threshold": hallucination_silence_threshold,
                "task": task.value,
                "language": language,
                "best_of": best_of,
                "beam_size": beam_size,
                "patience": patience,
                "length_penalty": length_penalty,
                "suppress_tokens": suppress_tokens,
                "fp16": fp16,
            }

            # Remove None values
            transcribe_args = {
                k: v for k, v in transcribe_args.items() if v is not None
            }

            result = transcribe(whisper_model, audio_path, **transcribe_args)
            writer(result, audio_path, writer_args)

        except Exception as e:
            typer.echo(f"Error processing {audio_path}: {str(e)}", err=True)
            raise typer.Exit(1)


def cli():
    """Main CLI entry point"""
    app()


if __name__ == "__main__":
    app()
