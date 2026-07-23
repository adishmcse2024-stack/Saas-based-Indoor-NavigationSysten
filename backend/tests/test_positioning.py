import pytest
import numpy as np
from app.services.positioning import KalmanFilter, PositioningService
from app.schemas.schemas import BeaconReading, WifiReading
from app.models.models import WifiFingerprint

def test_kalman_filter_noise_reduction():
    # Constant signal with random Gaussian noise centered around -60
    np.random.seed(42)
    raw_rssi = [-60 + int(np.random.normal(0, 3)) for _ in range(20)]
    
    # Batch filter
    smoothed_rssi = KalmanFilter.filter_batch(raw_rssi, process_noise=0.1, measurement_noise=3.0)
    
    # Assert noise reduction (should be stable near -60)
    assert -63 < smoothed_rssi < -57
    # Original final raw RSSI in sequence could be noisier, check Kalman stays closer to mean
    assert abs(smoothed_rssi - (-60)) < abs(raw_rssi[-1] - (-60)) + 3.0

def test_rssi_to_distance_calculation():
    # At tx_power distance is 1.0 meter
    d1 = PositioningService.rssi_to_distance(-59, tx_power=-59, path_loss_exponent=2.0)
    assert d1 == 1.0
    
    # Double distance in free space (path loss 2.0) should correspond to -6 dB drop (approx -65)
    d2 = PositioningService.rssi_to_distance(-65, tx_power=-59, path_loss_exponent=2.0)
    assert pytest.approx(d2, 0.1) == 2.0

def test_beacon_trilateration():
    # Put beacons at (0,0), (10,0), and (0,10)
    positions = [(0.0, 0.0), (10.0, 0.0), (0.0, 10.0)]
    
    # Target is at (3.0, 4.0)
    # Radii: d0 = 5.0, d1 = sqrt(7^2 + 4^2) = sqrt(65) = 8.06, d2 = sqrt(3^2 + 6^2) = sqrt(45) = 6.70
    distances = [5.0, np.sqrt(65.0), np.sqrt(45.0)]
    
    x, y, error = PositioningService.trilaterate(positions, distances)
    
    assert pytest.approx(x, 0.1) == 3.0
    assert pytest.approx(y, 0.1) == 4.0
    assert error < 0.5

def test_wifi_fingerprint_knn_match():
    fingerprints = [
        WifiFingerprint(id=1, floor_id=1, x=5.0, y=5.0, rssi_data={"AP1": -50, "AP2": -70}),
        WifiFingerprint(id=2, floor_id=1, x=15.0, y=5.0, rssi_data={"AP1": -70, "AP2": -50}),
        WifiFingerprint(id=3, floor_id=1, x=10.0, y=15.0, rssi_data={"AP1": -60, "AP2": -60})
    ]
    
    # Scanned readings are very close to fingerprint 3
    scans = [
        WifiReading(bssid="AP1", rssi=-61),
        WifiReading(bssid="AP2", rssi=-59)
    ]
    
    x, y, confidence = PositioningService.wifi_fingerprint_knn(scans, fingerprints, k=2)
    
    # Output should fall closest to fingerprint 3 (10, 15)
    assert 8.0 <= x <= 12.0
    assert 12.0 <= y <= 16.0
    assert confidence >= 0.0
