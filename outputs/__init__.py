# outputs/__init__.py

from .pdf_report import create_pdf, _build_location_map_png
from .voice import (
    generate_audio_report, 
    transcribe_location_audio, 
    resolve_spoken_location,
    build_audio_narrative,
    _sanitize_for_speech
)

__all__ = [
    "create_pdf",
    "_build_location_map_png",
    "generate_audio_report",
    "transcribe_location_audio",
    "resolve_spoken_location",
    "build_audio_narrative",
    "_sanitize_for_speech"
]