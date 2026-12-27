"""Pasa un audio a texto con Whisper (faster-whisper, sin internet una vez descargado el modelo).
Se ejecuta como programa aparte:  python -m piker.voz.transcribir audio.wav [modelo] [idioma]
Asi el modelo (que ocupa memoria) solo esta cargado mientras se usa."""
import sys


def main(argv=None):
    a = sys.argv[1:] if argv is None else argv
    if not a:
        print("uso: transcribir audio.wav [modelo] [idioma]", file=sys.stderr)
        return 2
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        print("Falta faster-whisper (ejecuta: sudo /opt/piker/bin/piker-voz-instalar)", file=sys.stderr)
        return 3
    modelo = a[1] if len(a) > 1 else "base"
    idioma = a[2] if len(a) > 2 else "es"
    m = WhisperModel(modelo, device="cpu", compute_type="int8")
    segmentos, _ = m.transcribe(a[0], language=idioma, vad_filter=True, beam_size=1)
    print(" ".join(s.text.strip() for s in segmentos).strip())
    return 0


if __name__ == "__main__":
    sys.exit(main())
