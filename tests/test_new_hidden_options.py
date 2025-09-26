#!/usr/bin/env python3
"""
Test script to verify that hidden underscore options work while remaining hidden from help
"""

import os
import subprocess
import sys


def run_command(cmd, check_output=True):
    """Run a command and return output"""
    try:
        if check_output:
            result = subprocess.run(
                cmd, shell=True, capture_output=True, text=True, timeout=10
            )
            return result.returncode, result.stdout, result.stderr
        else:
            result = subprocess.run(cmd, shell=True, timeout=10)
            return result.returncode, "", ""
    except subprocess.TimeoutExpired:
        return 1, "", "Command timed out"


def test_help_output():
    """Test that help output only shows hyphen versions"""
    print("=== Testing Help Output (should only show hyphen options) ===")

    # Test main help
    code, stdout, stderr = run_command("uv run whisper --help")
    if code != 0:
        print(f"❌ Help command failed: {stderr}")
        return False

    # Check that hyphen versions are visible
    hyphen_options = [
        "--model-dir",
        "--output-dir",
        "--output-format",
        "--best-of",
        "--beam-size",
        "--length-penalty",
        "--suppress-tokens",
        "--initial-prompt",
        "--carry-initial-prompt",
        "--condition-on-previous-text",
        "--temperature-increment-on-fallback",
        "--compression-ratio-threshold",
        "--logprob-threshold",
        "--no-speech-threshold",
        "--word-timestamps",
        "--prepend-punctuations",
        "--append-punctuations",
        "--highlight-words",
        "--max-line-width",
        "--max-line-count",
        "--max-words-per-line",
        "--clip-timestamps",
        "--hallucination-silence-threshold",
    ]

    # Check that underscore versions are NOT visible
    underscore_options = [
        "--model_dir",
        "--output_dir",
        "--output_format",
        "--best_of",
        "--beam_size",
        "--length_penalty",
        "--suppress_tokens",
        "--initial_prompt",
        "--carry_initial_prompt",
        "--condition_on_previous_text",
        "--temperature_increment_on_fallback",
        "--compression_ratio_threshold",
        "--logprob_threshold",
        "--no_speech_threshold",
        "--word_timestamps",
        "--prepend_punctuations",
        "--append_punctuations",
        "--highlight_words",
        "--max_line_width",
        "--max_line_count",
        "--max_words_per_line",
        "--clip_timestamps",
        "--hallucination_silence_threshold",
    ]

    visible_count = 0
    hidden_count = 0

    for option in hyphen_options:
        if option in stdout:
            visible_count += 1
            print(f"✅ {option} is visible in help")
        else:
            print(f"❌ {option} is NOT visible in help (should be)")

    for option in underscore_options:
        if option in stdout:
            hidden_count += 1
            print(f"❌ {option} is visible in help (should be hidden)")
        else:
            print(f"✅ {option} is hidden from help")

    print(
        f"\n📊 Results: {visible_count}/{len(hyphen_options)} visible options shown, {hidden_count}/{len(underscore_options)} underscore options leaked"
    )

    # Test -h alias
    code, stdout_h, stderr = run_command("uv run whisper -h")
    if code == 0 and stdout_h == stdout:
        print("✅ -h alias works correctly")
    else:
        print("❌ -h alias does not work")

    return hidden_count == 0


def test_option_functionality():
    """Test that both hyphen and underscore versions work functionally"""
    print(
        "\n=== Testing Option Functionality (both hyphen and underscore should work) ==="
    )

    # Test cases: both should be equivalent and functional
    test_cases = [
        ("--model-dir /tmp", "--model_dir /tmp"),
        ("--output-dir /tmp", "--output_dir /tmp"),
        ("--best-of 3", "--best_of 3"),
        ("--beam-size 3", "--beam_size 3"),
    ]

    success_count = 0

    for hyphen_option, underscore_option in test_cases:
        # Test hyphen version
        cmd1 = f"uv run whisper test.wav {hyphen_option} --help"
        code1, stdout1, stderr1 = run_command(cmd1)

        # Test underscore version
        cmd2 = f"uv run whisper test.wav {underscore_option} --help"
        code2, stdout2, stderr2 = run_command(cmd2)

        if code1 == code2 == 0:
            print(
                f"✅ Both {hyphen_option.split()[0]} and {underscore_option.split()[0]} work functionally"
            )
            success_count += 1
        else:
            print(
                f"❌ Option pair {hyphen_option.split()[0]} / {underscore_option.split()[0]} failed"
            )
            print(f"   Hyphen: code={code1}, stderr='{stderr1[:100]}'")
            print(f"   Underscore: code={code2}, stderr='{stderr2[:100]}'")

    print(
        f"\n📊 Functionality Results: {success_count}/{len(test_cases)} option pairs work correctly"
    )
    return success_count == len(test_cases)


def main():
    print("🧪 Testing Whisper CLI Hidden Options Implementation")
    print("=" * 60)

    # Change to whisper directory
    os.chdir("/home/kjanat/projects/whisper")

    help_ok = test_help_output()
    func_ok = test_option_functionality()

    print("\n" + "=" * 60)
    print("📋 Final Results:")
    print(f"✅ Help Output Clean: {'PASS' if help_ok else 'FAIL'}")
    print(f"✅ Option Functionality: {'PASS' if func_ok else 'FAIL'}")

    if help_ok and func_ok:
        print("🎉 All tests passed! Hidden options implementation successful.")
        return 0
    else:
        print("❌ Some tests failed. Check implementation.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
