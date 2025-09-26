# Shell Tab-Autocompletion for Whisper CLI

This document describes the shell tab-autocompletion feature added to the Whisper command-line interface.

## Overview

The Whisper CLI now supports intelligent tab-autocompletion for:
- **Model names**: Complete from available Whisper models (tiny, base, small, medium, large variants, turbo)
- **Languages**: Complete from supported languages (both language codes and full names)
- **Output formats**: Complete from supported output formats (txt, vtt, srt, tsv, json, all)  
- **Tasks**: Complete from available tasks (transcribe, translate)
- **Audio files**: Complete from audio files in the current directory
- **All other options**: Standard option name completion

## Installation

### 1. Install Whisper with Typer Support

Make sure you have the latest version with Typer support:

```bash
pip install -e ".[dev]"  # If installing from source
# or
pip install openai-whisper[dev]  # If installing from PyPI (when available)
```

### 2. Install Shell Completion

#### For Bash
```bash
# Install completion for the current user
whisper --install-completion bash

# Or add to your ~/.bashrc manually
echo 'eval "$(whisper --show-completion bash)"' >> ~/.bashrc
source ~/.bashrc
```

#### For Zsh  
```bash
# Install completion for the current user
whisper --install-completion zsh

# Or add to your ~/.zshrc manually  
echo 'eval "$(whisper --show-completion zsh)"' >> ~/.zshrc
source ~/.zshrc
```

#### For Fish
```bash
# Install completion for the current user
whisper --install-completion fish

# Or add to your fish config manually
echo 'whisper --show-completion fish | source' >> ~/.config/fish/config.fish
```

#### For PowerShell (Windows)
```powershell
# Show the completion script
whisper --show-completion powershell

# Add to your PowerShell profile
whisper --show-completion powershell | Out-String | Invoke-Expression
```

### 3. Test Completion

After installing completion, restart your terminal or source your shell configuration file. Then test:

```bash
whisper --model [TAB]           # Shows: tiny, base, small, medium, large, turbo, etc.
whisper --language [TAB]        # Shows: en, es, fr, de, etc. 
whisper --output-format [TAB]   # Shows: txt, vtt, srt, tsv, json, all
whisper --task [TAB]            # Shows: transcribe, translate
whisper audio.wav --model l[TAB] # Shows: large, large-v1, large-v2, large-v3, large-v3-turbo
```

## Completion Features

### Model Name Completion
Completes from all available Whisper models:
- `tiny.en`, `tiny`
- `base.en`, `base` 
- `small.en`, `small`
- `medium.en`, `medium`
- `large-v1`, `large-v2`, `large-v3`, `large`, `large-v3-turbo`
- `turbo`

### Language Completion  
Supports completion for:
- Language codes: `en`, `es`, `fr`, `de`, `zh`, `ja`, etc.
- Full language names: `English`, `Spanish`, `French`, `German`, `Chinese`, `Japanese`, etc.
- Alternative names: `Mandarin` → `zh`, `Castilian` → `es`, etc.

### Audio File Completion
Automatically detects and suggests audio files in the current directory with common extensions:
- `.wav`, `.mp3`, `.m4a`, `.flac`, `.ogg`, `.aac` 
- `.mp4`, `.mkv`, `.avi`, `.mov` (video with audio)

### Intelligent Context-Aware Completion
The completion system is context-aware and will filter suggestions based on what you've already typed.

## Implementation Details

### Technology Stack
- **Typer**: Modern CLI framework with built-in completion support
- **Click**: Underlying completion engine
- **Shellingham**: Automatic shell detection for installation

### Migration from argparse
The original argparse-based CLI has been replaced with a Typer-based implementation that:
- Maintains 100% backward compatibility with all existing options
- Adds comprehensive autocompletion support
- Provides better help formatting and error messages
- Supports modern CLI patterns and validation

### Autocompletion Functions
The completion system includes specialized functions for each completion type:
- `complete_model_names()`: Dynamically loads available models
- `complete_languages()`: Supports both codes and full names  
- `complete_output_formats()`: Lists supported output formats
- `complete_audio_files()`: Scans directory for audio files
- Standard Typer completion for other options

## Troubleshooting

### Completion Not Working
1. Verify installation: `whisper --help` should work
2. Check if completion is installed: `whisper --show-completion [shell]`
3. Restart your terminal or source your shell config
4. For Bash/Zsh, ensure `bash-completion` is installed

### Slow Completion
If completion feels slow, it may be due to:
- Large directories with many files (audio file completion)
- Network delays (shouldn't affect offline completion)
- First-time model enumeration

### Shell-Specific Issues

#### Bash
- Requires `bash-completion` package
- Completion scripts go to `~/.bash_completion` or `/etc/bash_completion.d/`

#### Zsh  
- Make sure `compinit` is called in your `.zshrc`
- Completion may cache results - use `compinit -D` to rebuild cache

#### Fish
- Completions go to `~/.config/fish/completions/`
- Use `complete -c whisper` to see loaded completions

## Examples

```bash
# Complete model names
whisper audio.wav --model [TAB]
# Shows: tiny, base, small, medium, large, turbo, etc.

# Complete languages  
whisper audio.wav --language [TAB]
# Shows: en, es, fr, de, zh, ja, etc.

# Partial completion
whisper audio.wav --model lar[TAB] 
# Shows: large, large-v1, large-v2, large-v3, large-v3-turbo

whisper audio.wav --language spa[TAB]
# Completes to: --language spanish

# Audio file completion
whisper [TAB]
# Shows all audio files in current directory

# Output format completion
whisper audio.wav --output-format s[TAB]
# Shows: srt

# Option completion  
whisper audio.wav --[TAB]
# Shows all available options: --model, --language, --output-format, etc.
```

This enhancement makes the Whisper CLI much more user-friendly and efficient for daily use!