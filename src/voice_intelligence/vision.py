from __future__ import annotations

import io
import math
import re
from typing import Any

import numpy as np
from PIL import Image
from pydantic import BaseModel, Field

from voice_intelligence.store import HIRAChromaStore, LocalHashEmbeddingFunction

_PRINTABLE_TOKEN_RE = re.compile(
    r"\b(?:QSHE-H-C&I-G-\d{2}|SG-\d+|RAL\s*-\s*\d+|CO|COG|BFG|LDG|PPM|TWA|STEAM|OXYGEN|TRANSMITTER|VALVE|GAUGE|PRESSURE|GAS|HAZARD|PPE|IMPULSE)\b",
    re.IGNORECASE,
)

_FILENAME_KEYWORD_MAP: dict[str, list[str]] = {
    "gas": ["Coke oven gas", "Blast furnace gas", "Carbon Monoxide", "CO", "50 ppm", "QSHE-H-C&I-G-01"],
    "co": ["Carbon Monoxide", "CO", "50 ppm", "portable monitor", "15 minutes", "QSHE-H-C&I-G-01"],
    "steam": ["Steam services", "high pressure steam", "Burns", "Root valves", "SG-04", "QSHE-H-C&I-G-02"],
    "oxygen": ["Oxygen service", "degreasing", "oil free", "QSHE-H-C&I-G-03"],
    "transmitter": ["pressure transmitter", "differential pressure transmitter", "impulse lines", "isolation"],
    "valve": ["Root valves", "Isolation valves", "impulse line", "draining"],
    "gauge": ["pressure transmitter", "portable monitor", "calibration"],
}


class ImageVectorContext(BaseModel):
    width: int
    height: int
    format: str
    vector_dim: int = Field(default=64)
    image_vector: list[float] = Field(default_factory=list)
    vector_preview: list[float] = Field(default_factory=list)
    vector_norm: float = Field(default=1.0)
    visual_archetype: str
    dominant_signals: dict[str, float] = Field(default_factory=dict)
    detected_cues: list[str] = Field(default_factory=list)
    matched_doc_ids: list[str] = Field(default_factory=list)
    context_summary: str
    augmented_query_terms: str


def create_synthetic_plant_image_bytes(
    color_rgb: tuple[int, int, int] = (240, 190, 20),
    width: int = 64,
    height: int = 64,
) -> bytes:
    img = Image.new("RGB", (width, height), color=color_rgb)
    pixels = img.load()
    if pixels is not None:
        for x in range(8, width - 8, 4):
            for y in range(8, height - 8):
                pixels[x, y] = (30, 30, 35)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def _extract_embedded_tokens(image_bytes: bytes, filename: str | None, info_dict: dict[str, Any]) -> list[str]:
    found: list[str] = []
    seen: set[str] = set()

    sources = [filename or ""]
    for k, v in info_dict.items():
        if isinstance(v, (str, bytes)):
            sources.append(v.decode("latin-1", errors="ignore") if isinstance(v, bytes) else v)

    latin_head = image_bytes[:16384].decode("latin-1", errors="ignore")
    sources.append(latin_head)

    for src in sources:
        for match in _PRINTABLE_TOKEN_RE.findall(src):
            norm = match.upper().strip()
            if norm not in seen:
                seen.add(norm)
                found.append(norm)

    if filename:
        lower_name = filename.lower()
        for key, terms in _FILENAME_KEYWORD_MAP.items():
            if key in lower_name:
                for term in terms:
                    if term not in seen:
                        seen.add(term)
                        found.append(term)

    return found


def compute_image_feature_vector(rgb_array: np.ndarray) -> tuple[list[float], dict[str, float]]:
    arr = rgb_array.astype(np.float32) / 255.0
    r = arr[:, :, 0]
    g = arr[:, :, 1]
    b = arr[:, :, 2]

    hist_r, _ = np.histogram(r, bins=8, range=(0.0, 1.0), density=False)
    hist_g, _ = np.histogram(g, bins=8, range=(0.0, 1.0), density=False)
    hist_b, _ = np.histogram(b, bins=8, range=(0.0, 1.0), density=False)
    total_px = float(arr.shape[0] * arr.shape[1])
    color_hist_24 = np.concatenate([hist_r, hist_g, hist_b]).astype(np.float32) / max(1.0, total_px)

    lum = 0.299 * r + 0.587 * g + 0.114 * b
    h_step = max(1, lum.shape[0] // 4)
    w_step = max(1, lum.shape[1] // 4)
    spatial_16: list[float] = []
    for gy in range(4):
        for gx in range(4):
            patch = lum[gy * h_step : (gy + 1) * h_step, gx * w_step : (gx + 1) * w_step]
            spatial_16.append(float(np.mean(patch)) if patch.size > 0 else 0.0)

    gx_grad = np.abs(np.diff(lum, axis=1, prepend=lum[:, :1]))
    gy_grad = np.abs(np.diff(lum, axis=0, prepend=lum[:1, :]))
    grad_mag = np.sqrt(gx_grad ** 2 + gy_grad ** 2)
    grad_hist_8, _ = np.histogram(grad_mag, bins=8, range=(0.0, 1.0), density=False)
    grad_hist_8 = grad_hist_8.astype(np.float32) / max(1.0, total_px)

    quad_edges: list[float] = []
    half_h = max(1, lum.shape[0] // 2)
    half_w = max(1, lum.shape[1] // 2)
    for qy in range(2):
        for qx in range(2):
            q_gx = gx_grad[qy * half_h : (qy + 1) * half_h, qx * half_w : (qx + 1) * half_w]
            q_gy = gy_grad[qy * half_h : (qy + 1) * half_h, qx * half_w : (qx + 1) * half_w]
            quad_edges.append(float(np.mean(q_gx)) if q_gx.size > 0 else 0.0)
            quad_edges.append(float(np.mean(q_gy)) if q_gy.size > 0 else 0.0)

    yellow_mask = (r > 0.55) & (g > 0.45) & (b < 0.35)
    red_mask = (r > 0.55) & (g < 0.38) & (b < 0.38)
    blue_mask = (b > 0.48) & (b > r + 0.10)
    gray_mask = (np.abs(r - g) < 0.08) & (np.abs(g - b) < 0.08) & (lum > 0.20) & (lum < 0.85)
    bright_doc_mask = (lum > 0.78) & (np.abs(r - b) < 0.10)
    dark_mask = lum < 0.22

    yellow_ratio = float(np.mean(yellow_mask))
    red_ratio = float(np.mean(red_mask))
    blue_ratio = float(np.mean(blue_mask))
    gray_ratio = float(np.mean(gray_mask))
    bright_ratio = float(np.mean(bright_doc_mask))
    dark_ratio = float(np.mean(dark_mask))
    edge_density = float(np.mean(grad_mag > 0.12))
    mean_lum = float(np.mean(lum))

    hazard_signals_8 = np.array(
        [
            yellow_ratio,
            red_ratio,
            blue_ratio,
            gray_ratio,
            bright_ratio,
            dark_ratio,
            edge_density,
            mean_lum,
        ],
        dtype=np.float32,
    )

    raw_64 = np.concatenate(
        [
            color_hist_24,
            np.array(spatial_16, dtype=np.float32),
            grad_hist_8,
            np.array(quad_edges, dtype=np.float32),
            hazard_signals_8,
        ]
    )

    norm = float(np.linalg.norm(raw_64))
    if norm > 0.0:
        normed_64 = [round(float(x / norm), 5) for x in raw_64]
    else:
        normed_64 = [0.0] * 64
        normed_64[0] = 1.0

    signals = {
        "yellow_amber_hazard_ratio": round(yellow_ratio, 4),
        "red_thermal_ratio": round(red_ratio, 4),
        "blue_instrument_ratio": round(blue_ratio, 4),
        "metallic_gray_ratio": round(gray_ratio, 4),
        "bright_document_ratio": round(bright_ratio, 4),
        "edge_density": round(edge_density, 4),
    }
    return normed_64, signals


def _classify_visual_archetype(
    signals: dict[str, float],
    embedded_tokens: list[str],
) -> tuple[str, list[str]]:
    token_upper = " ".join(embedded_tokens).upper()

    if any(k in token_upper for k in ("STEAM", "QSHE-H-C&I-G-02", "SG-04")) or (
        signals["red_thermal_ratio"] >= 0.18
        and signals["red_thermal_ratio"] > signals["yellow_amber_hazard_ratio"]
    ):
        cues = [
            "QSHE-H-C&I-G-02",
            "Steam services",
            "Contact with high pressure steam",
            "Burns",
            "Root valves",
            "Isolation valves",
            "impulse line",
            "SG-04",
            "SG-18",
        ]
        return "High-Pressure Steam Service & Thermal Line (QSHE-H-C&I-G-02)", cues

    if any(k in token_upper for k in ("OXYGEN", "QSHE-H-C&I-G-03")) or (
        signals["blue_instrument_ratio"] >= 0.22
        and signals["blue_instrument_ratio"] > signals["yellow_amber_hazard_ratio"]
    ):
        cues = [
            "QSHE-H-C&I-G-03",
            "Oxygen service",
            "field instruments",
            "pressure transmitter",
            "isolation",
            "PPEs",
        ]
        return "Oxygen / Pneumatic Field Instrument & Control Line (QSHE-H-C&I-G-03)", cues

    if (
        signals["bright_document_ratio"] >= 0.55
        and signals["edge_density"] >= 0.08
        and signals["yellow_amber_hazard_ratio"] < 0.15
    ):
        cues = [
            "QSHE-H-C&I-G-01",
            "Hazard identification",
            "Existing controls",
            "Carbon Monoxide",
            "50 ppm",
            "15 minutes",
            "RAL - 4",
        ]
        return "HIRA Safety Document / Technical Specification Table", cues

    cues = [
        "QSHE-H-C&I-G-01",
        "Poisonous / Hazardous Gas Systems",
        "Coke oven gas",
        "Blast furnace gas",
        "Converter gas",
        "Carbon Monoxide",
        "CO",
        "50 ppm",
        "15 minutes",
        "pressure transmitter",
        "impulse lines",
        "portable monitor",
        "Non-sparking tools",
        "SG-21",
        "RAL - 4",
    ]
    return "Hazardous Gas Pipeline / CO Monitor & Field Transmitter (QSHE-H-C&I-G-01)", cues


class ImageVectorAnalyzer:
    def __init__(self, store: HIRAChromaStore | None = None) -> None:
        self.store = store
        self._text_embedder = LocalHashEmbeddingFunction(dim=512)

    def analyze_image(
        self,
        image_bytes: bytes,
        filename: str | None = None,
    ) -> ImageVectorContext:
        if not image_bytes:
            raise ValueError("image_bytes cannot be empty")

        try:
            with Image.open(io.BytesIO(image_bytes)) as img:
                fmt = str(img.format or "PNG").upper()
                width, height = img.size
                info_dict = dict(img.info or {})
                rgb_resized = img.convert("RGB").resize((32, 32))
                rgb_array = np.asarray(rgb_resized, dtype=np.uint8)
        except Exception as exc:
            raise ValueError(f"Could not decode uploaded image: {exc}") from exc

        vec_64, signals = compute_image_feature_vector(rgb_array)
        vec_norm = round(math.sqrt(sum(v * v for v in vec_64)), 4)

        embedded_tokens = _extract_embedded_tokens(image_bytes, filename, info_dict)
        archetype, archetype_cues = _classify_visual_archetype(signals, embedded_tokens)

        merged_cues: list[str] = []
        seen_cues: set[str] = set()
        for cue in embedded_tokens + archetype_cues:
            if cue.lower() not in seen_cues:
                seen_cues.add(cue.lower())
                merged_cues.append(cue)

        augmented_query = " ".join(merged_cues)
        _ = self._text_embedder([augmented_query])[0]

        matched_docs: list[str] = []
        if self.store is not None and self.store.count() > 0:
            chunks = self.store.query(
                query_text=augmented_query,
                top_k=3,
                source_tier="hira_verbatim",
            )
            for c in chunks:
                if c.doc_id not in matched_docs:
                    matched_docs.append(c.doc_id)

        if not matched_docs:
            first_doc = next((c for c in merged_cues if c.startswith("QSHE-")), "QSHE-H-C&I-G-01")
            matched_docs = [first_doc]

        summary = (
            f"Converted {width}x{height} {fmt} image into 64-D L2-normalized feature vector "
            f"(norm={vec_norm}, edge_density={signals['edge_density']}). "
            f"Classified visual profile as '{archetype}' and matched HIRA documents: "
            f"{', '.join(matched_docs)}."
        )

        return ImageVectorContext(
            width=width,
            height=height,
            format=fmt,
            vector_dim=len(vec_64),
            image_vector=vec_64,
            vector_preview=vec_64[:8],
            vector_norm=vec_norm,
            visual_archetype=archetype,
            dominant_signals=signals,
            detected_cues=merged_cues[:12],
            matched_doc_ids=matched_docs,
            context_summary=summary,
            augmented_query_terms=augmented_query,
        )
