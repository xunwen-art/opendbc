"""Tesla fuzzy fingerprinting implementation.

This module provides fuzzy matching for Tesla firmware versions when exact
matching fails. It uses platform and version prefixes to identify vehicle models.
"""
import re
from opendbc.car.fw_query_definitions import LiveFwVersions, OfflineFwVersions
from opendbc.car.structs import CarParams
from opendbc.car.tesla.values import CAR

Ecu = CarParams.Ecu

# Tesla FW version pattern examples:
# TeM3_E014p10_0.0.0 (16),E014.17.00        -> Model 3 (version starts with E)
# TeMYG4_Main_0.0.0 (77),Y4003.05.4          -> Model Y Gen4 (version starts with Y)
# TeM3_SP_XP002p2_0.0.0 (23),XPR003.6.0      -> Model X (version starts with X)
# TeMYG4_DCS_Update_0.0.0 (13),Y4P002.27.1   -> Model Y Performance (Y4P prefix)

# Pattern: Te{Platform}_{Variant}_{Build} ({Code}),{Version}
FW_PATTERN = re.compile(
  r'^Te'                           # Tesla prefix
  r'(?P<platform>[A-Z0-9]+?)_'     # Platform: M3, MYG4
  r'(?P<variant>[A-Za-z0-9_]+)_'   # Variant: E014p10, Main, SP, etc.
  r'[\d.]+\s*\(\d+\),'             # Build number with code
  r'(?P<ver>[A-Z][A-Z0-9.]+)$'     # Version: E014.17.00, Y4003.05.4, XPR003.6.0
)

# Version prefix to car model mapping
VERSION_PREFIX_MAP = {
  'E': CAR.TESLA_MODEL_3,      # E-prefix for Model 3 (EPS)
  'EL': CAR.TESLA_MODEL_3,     # EL-prefix for Model 3
  'E4': CAR.TESLA_MODEL_3,     # E4-prefix for Model 3 (Gen4 shared platform)
  'Y': CAR.TESLA_MODEL_Y,      # Y-prefix for Model Y
  'YP': CAR.TESLA_MODEL_Y,     # YP-prefix for Model Y Performance
  'Y4': CAR.TESLA_MODEL_Y,     # Y4-prefix for Model Y Gen4
  'YS': CAR.TESLA_MODEL_Y,     # YS-prefix for Model Y
  'X': CAR.TESLA_MODEL_X,      # X-prefix for Model X
  'XP': CAR.TESLA_MODEL_X,     # XP-prefix for Model X
}


def _parse_fw(fw: bytes) -> tuple[str | None, str | None]:
  """Extract platform and version prefix from FW string.
  
  Args:
    fw: Firmware version bytes
    
  Returns:
    Tuple of (platform, version_prefix) or (None, None) if parsing fails
  """
  try:
    s = fw.decode('utf-8', errors='ignore')
    m = FW_PATTERN.match(s)
    if m:
      return m.group('platform'), m.group('ver')
  except Exception:
    pass
  return None, None


def _get_version_car(ver: str) -> str | None:
  """Determine car model from version prefix.
  
  Args:
    ver: Version string (e.g., 'E014.17.00', 'Y4003.05.4')
    
  Returns:
    CAR constant or None if no match
  """
  # Try longer prefixes first (e.g., Y4P before Y4 before Y)
  for prefix_len in [3, 2, 1]:
    if len(ver) >= prefix_len:
      prefix = ver[:prefix_len]
      if prefix in VERSION_PREFIX_MAP:
        return VERSION_PREFIX_MAP[prefix]
  return None


def match_fw_to_car_fuzzy(live_fw_versions: LiveFwVersions, vin: str,
                          offline_fw_versions: OfflineFwVersions) -> set[str]:
  """Fuzzy match live FW versions to car models.
  
  This is used when exact fingerprint matching fails. It looks at the version
  prefix (E/Y/X) to determine the likely vehicle model.
  
  Args:
    live_fw_versions: Live firmware versions from the vehicle
    vin: Vehicle Identification Number (unused for Tesla)
    offline_fw_versions: Offline firmware database
    
  Returns:
    Set of candidate car platform names (empty if no match or multiple matches)
  """
  candidates: set[str] = set()
  
  # Extract version prefixes from live FW
  for addr, live_versions in live_fw_versions.items():
    for lv in live_versions:
      _, ver = _parse_fw(lv)
      if ver:
        car = _get_version_car(ver)
        if car:
          candidates.add(car)
  
  # Only return if exactly one candidate (fuzzy matching is uncertain)
  if len(candidates) == 1:
    return candidates
  
  return set()
