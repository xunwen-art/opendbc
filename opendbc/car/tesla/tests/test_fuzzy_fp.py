"""Tests for Tesla fuzzy fingerprinting."""
import pytest
from opendbc.car.tesla.fuzzy_fp import _parse_fw, _get_version_car, match_fw_to_car_fuzzy
from opendbc.car.tesla.values import CAR
from opendbc.car.fw_query_definitions import LiveFwVersions, OfflineFwVersions


class TestParseFw:
  """Tests for _parse_fw function."""

  def test_model3_fw(self):
    """Parse Model 3 firmware."""
    platform, ver = _parse_fw(b'TeM3_E014p10_0.0.0 (16),E014.17.00')
    assert platform == 'M3'
    assert ver == 'E014.17.00'

  def test_model_y_gen4_fw(self):
    """Parse Model Y Gen4 firmware."""
    platform, ver = _parse_fw(b'TeMYG4_Main_0.0.0 (77),Y4003.05.4')
    assert platform == 'MYG4'
    assert ver == 'Y4003.05.4'

  def test_model_x_fw(self):
    """Parse Model X firmware."""
    platform, ver = _parse_fw(b'TeM3_SP_XP002p2_0.0.0 (23),XPR003.6.0')
    assert platform == 'M3'
    assert ver == 'XPR003.6.0'

  def test_model_y_performance_fw(self):
    """Parse Model Y Performance firmware."""
    platform, ver = _parse_fw(b'TeMYG4_Legacy3Y_0.0.0 (5),Y4P003.03.2')
    assert platform == 'MYG4'
    assert ver == 'Y4P003.03.2'

  def test_invalid_fw(self):
    """Invalid firmware returns None."""
    platform, ver = _parse_fw(b'invalid')
    assert platform is None
    assert ver is None

  def test_all_known_fw_versions(self):
    """All known FW versions should be parseable."""
    known_versions = [
      b'TeM3_E014p10_0.0.0 (16),E014.17.00',
      b'TeM3_E014p10_0.0.0 (16),EL014.17.00',
      b'TeM3_ES014p11_0.0.0 (25),ES014.19.0',
      b'TeMYG4_DCS_Update_0.0.0 (13),E4014.28.1',
      b'TeMYG4_Main_0.0.0 (77),E4H015.04.5',
      b'TeMYG4_Legacy3Y_0.0.0 (6),Y4003.04.0',
      b'TeMYG4_Main_0.0.0 (77),Y4003.05.4',
      b'TeM3_SP_XP002p2_0.0.0 (36),XPR003.10.0',
    ]
    for fw in known_versions:
      platform, ver = _parse_fw(fw)
      assert platform is not None, f"Failed to parse platform: {fw}"
      assert ver is not None, f"Failed to parse version: {fw}"


class TestGetVersionCar:
  """Tests for _get_version_car function."""

  def test_model3_prefix(self):
    """E-prefix maps to Model 3."""
    assert _get_version_car('E014.17.00') == CAR.TESLA_MODEL_3
    assert _get_version_car('EL014.17.00') == CAR.TESLA_MODEL_3
    assert _get_version_car('E4H015.04.5') == CAR.TESLA_MODEL_3

  def test_model_y_prefix(self):
    """Y-prefix maps to Model Y."""
    assert _get_version_car('Y4003.05.4') == CAR.TESLA_MODEL_Y
    assert _get_version_car('Y4P003.03.2') == CAR.TESLA_MODEL_Y
    assert _get_version_car('YP002.18.00') == CAR.TESLA_MODEL_Y
    assert _get_version_car('YS002.17') == CAR.TESLA_MODEL_Y

  def test_model_x_prefix(self):
    """X-prefix maps to Model X."""
    assert _get_version_car('XPR003.6.0') == CAR.TESLA_MODEL_X

  def test_unknown_prefix(self):
    """Unknown prefix returns None."""
    assert _get_version_car('Z123.45.67') is None


class TestMatchFwToCarFuzzy:
  """Tests for match_fw_to_car_fuzzy function."""

  def test_exact_match_model3(self):
    """Model 3 firmware returns Model 3."""
    live_fw: LiveFwVersions = {
      (0x730, None): {b'TeM3_E014p10_0.0.0 (16),E014.17.00'},
    }
    offline_fw: OfflineFwVersions = {}
    result = match_fw_to_car_fuzzy(live_fw, '', offline_fw)
    assert result == {CAR.TESLA_MODEL_3}

  def test_exact_match_model_y(self):
    """Model Y firmware returns Model Y."""
    live_fw: LiveFwVersions = {
      (0x730, None): {b'TeMYG4_Main_0.0.0 (77),Y4003.05.4'},
    }
    offline_fw: OfflineFwVersions = {}
    result = match_fw_to_car_fuzzy(live_fw, '', offline_fw)
    assert result == {CAR.TESLA_MODEL_Y}

  def test_exact_match_model_x(self):
    """Model X firmware returns Model X."""
    live_fw: LiveFwVersions = {
      (0x730, None): {b'TeM3_SP_XP002p2_0.0.0 (23),XPR003.6.0'},
    }
    offline_fw: OfflineFwVersions = {}
    result = match_fw_to_car_fuzzy(live_fw, '', offline_fw)
    assert result == {CAR.TESLA_MODEL_X}

  def test_new_version_fuzzy_match(self):
    """New firmware version with same prefix still matches."""
    # This is the key test case: a new FW version not in the database
    # should still match based on the version prefix
    live_fw: LiveFwVersions = {
      (0x730, None): {b'TeM3_E014p10_0.0.0 (99),E015.99.99'},  # New version
    }
    offline_fw: OfflineFwVersions = {}
    result = match_fw_to_car_fuzzy(live_fw, '', offline_fw)
    assert result == {CAR.TESLA_MODEL_3}

  def test_multiple_candidates_returns_empty(self):
    """Multiple different car models returns empty set."""
    # If live FW suggests multiple different cars, fuzzy matching is inconclusive
    live_fw: LiveFwVersions = {
      (0x730, None): {
        b'TeM3_E014p10_0.0.0 (16),E014.17.00',  # Model 3
        b'TeMYG4_Main_0.0.0 (77),Y4003.05.4',   # Model Y
      },
    }
    offline_fw: OfflineFwVersions = {}
    result = match_fw_to_car_fuzzy(live_fw, '', offline_fw)
    assert result == set()  # Multiple candidates = no match

  def test_no_valid_fw_returns_empty(self):
    """No valid firmware returns empty set."""
    live_fw: LiveFwVersions = {
      (0x730, None): {b'invalid'},
    }
    offline_fw: OfflineFwVersions = {}
    result = match_fw_to_car_fuzzy(live_fw, '', offline_fw)
    assert result == set()

  def test_empty_live_fw_returns_empty(self):
    """Empty live firmware returns empty set."""
    live_fw: LiveFwVersions = {}
    offline_fw: OfflineFwVersions = {}
    result = match_fw_to_car_fuzzy(live_fw, '', offline_fw)
    assert result == set()
