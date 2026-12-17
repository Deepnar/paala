"""Single source of truth for Paala's thresholds and settings.

Values marked (tune) are starting points from planning (PAALA_PLAN.md §4) and are fixed on the training seasons
of the backtest only, never on the held-out season.
"""

from __future__ import annotations

# --- Region and grid -------------------------------------------------------------------------------------------
TIMEZONE = "Asia/Kolkata"
GRID_DEG = 0.25  # forecast cell size; Paala warns about an area (~25 km), never an exact field
# The public "tonight" map covers a fixed box of the frost belt on a coarser grid, whether or not anyone farms
# there, so the map never reveals where signed-up farms are. Each map cell is also a normal 0.25° cell.
MAP_LAT: tuple[float, float] = (26.0, 32.5)
MAP_LON: tuple[float, float] = (73.0, 79.0)
MAP_STEP_DEG = 0.5

# --- Forecast sources ------------------------------------------------------------------------------------------
# Models fetched for every cell. Agreement between them is the main signal. (verify names for India)
MODELS: tuple[str, ...] = ("ecmwf_ifs025", "gfs_seamless", "icon_seamless")
HOURLY_VARS: tuple[str, ...] = (
    "temperature_2m",
    "dew_point_2m",
    "cloud_cover",
    "wind_speed_10m",
    "precipitation",
)
# Live runs use today's 00 UTC run: ready by ~10:30 IST, well before the 16:30 IST decision (plan §5a).
LIVE_RUN_HOUR_UTC = 0

# --- Night window (local time) ---------------------------------------------------------------------------------
NIGHT_START_HOUR = 18  # 18:00 on the night's date
NIGHT_END_HOUR = 9  # 09:00 the next morning (inclusive)
COLD_HOURS = 6  # cloud and wind are averaged over the coldest hours of the night

# --- Radiative cooling (clear sky + calm wind) -----------------------------------------------------------------
CLEAR_CLOUD_PCT = 30.0  # (tune)
CLEAR_WIND_MS = 1.5  # (tuned 17 Dec on the tune split; planning start 2.0)
PARTLY_CLOUD_PCT = 60.0  # (tune)
PARTLY_WIND_MS = 3.5  # (tune)
# On a clear, calm night the ground/crop surface runs colder than the 2 m screen temperature.
OFFSET_CLEAR_C = 4.0  # (tuned 17 Dec on the tune split; planning start 3.0)

# Warm bias of each model's 2 m Tmin over North Indian winter nights, °C, subtracted before anything else. Gridded
# forecasts run warm on clear, calm nights over the plains. Fitted on the tune split only. (tune)
# Fitted 17 Dec: median forecast minus station Tmin over 848 station nights of the tune split (7 towns).
MODEL_BIAS_C: dict[str, float] = {"ecmwf_ifs025": 0.8, "gfs_seamless": 3.1, "icon_seamless": 1.4}

# --- Levels and uncertainty ------------------------------------------------------------------------------------
HIGH_SEVERITY_MARGIN_C = 1.0  # HIGH needs the median ground estimate at least this far below the crop threshold
NOT_SURE_SPREAD_C = 6.0  # models disagreeing by more than this on Tmin -> "not sure tonight" (tuned; was 4.0)
MAX_RUN_LAG_H = 12.0  # run more than this many hours older than the night's 00 UTC run -> "not sure tonight"
MIN_MODELS = 2  # fewer usable models than this -> "not sure tonight"

# --- Alert caps -
MAX_ALERTS_PER_NIGHT = 1
MAX_ALERTS_PER_WEEK = 3  # rolling 7 nights; a HIGH night overrides this cap

# --- Advice tweaks ---------------------------------------------------------------------------------------------
# IMD (NHAC FAQ): in the plains an actual minimum of 4 °C or less is cold-wave level, 2 °C or less severe. Paala only
# says "very cold night" from one forecast; it never claims IMD has declared a cold wave (that needs two stations on
# two days). The line uses the severe level, 2 °C: at 4 °C it would ride on almost every frost alert, since a clear,
# calm night at 4 °C air is already a frost night at the crop.
COLD_NIGHT_TMIN_C = 2.0
RAIN_SKIP_IRRIGATION_MM = 5.0  # >= this much rain forecast in the next 24 h -> don't advise extra irrigation

# --- Farm offset (learned from morning replies; deferred feature) ----------------------------------------------
FARM_OFFSET_LIMIT_C = 2.0

# "Not sure" messages go only where frost is plausible: the coldest model's ground estimate is within this margin
# of the crop threshold. Otherwise a warm night with disagreeing models stays silent. (tune)
NOT_SURE_MARGIN_C = 2.0

# --- Voice (Amazon Polly) --------------------------------------------------------------------------------------
# Kajal (neural) speaks Hindi and Indian English. Each distinct message is synthesised once and cached in S3.
POLLY_VOICES: dict[str, tuple[str, str, str]] = {  # lang -> (VoiceId, Engine, LanguageCode)
    "hi": ("Kajal", "neural", "hi-IN"),
    "en": ("Kajal", "neural", "en-IN"),
}
AUDIO_FORMAT = "mp3"  # sent with sendAudio; an OGG/Opus voice note (sendVoice) needs Polly's ogg_opus (verify)
AUDIO_LINK_TTL_S = 3600  # presigned link Telegram downloads the audio from
