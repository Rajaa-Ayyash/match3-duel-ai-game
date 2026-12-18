import argparse
import sys
import wave

from pathlib import Path

from piper_tts import PiperVoice, SynthesisConfig


def main():

    parser = argparse.ArgumentParser(
        description="Local Piper speech synthesis worker."
    )

    parser.add_argument("--model", required=True)
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)

    args = parser.parse_args()

    model_path = Path(args.model)
    input_path = Path(args.input)
    output_path = Path(args.output)

    text = input_path.read_text(
        encoding="utf-8"
    ).strip()

    if not text:
        raise ValueError("Speech text cannot be empty.")

    voice = PiperVoice.load(str(model_path))

    synthesis_config = None

    if model_path.name.startswith("ar_"):

        synthesis_config = SynthesisConfig(
            length_scale=0.85,
            sentence_silence=0.0
        )

    with wave.open(str(output_path), "wb") as wav_file:

        voice.synthesize_wav(
            text,
            wav_file,
            syn_config=synthesis_config
        )


if __name__ == "__main__":

    try:

        main()

    except Exception as error:

        print(str(error), file=sys.stderr)

        sys.exit(1)