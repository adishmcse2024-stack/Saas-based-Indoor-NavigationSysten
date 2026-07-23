import numpy as np
from typing import List, Dict, Tuple, Optional
from app.schemas.schemas import BeaconReading, WifiReading
from app.models.models import Beacon, WifiFingerprint

class KalmanFilter:
    """
    1D Kalman Filter implementation for RSSI smoothing.
    """
    def __init__(self, process_noise: float = 0.1, measurement_noise: float = 3.0, estimated_error: float = 1.0, initial_value: float = -60.0):
        self.q = process_noise      # Process noise covariance
        self.r = measurement_noise  # Measurement noise covariance
        self.p = estimated_error    # Estimation error covariance
        self.x = initial_value      # Value estimate
        
    def filter(self, measurement: float) -> float:
        # Prediction update
        self.p = self.p + self.q
        
        # Measurement update (correction)
        k = self.p / (self.p + self.r)  # Kalman gain
        self.x = self.x + k * (measurement - self.x)
        self.p = (1.0 - k) * self.p
        return self.x

    @classmethod
    def filter_batch(cls, measurements: List[float], process_noise: float = 0.1, measurement_noise: float = 3.0) -> float:
        """
        Filters a batch of raw RSSI measurements and returns the final smoothed estimate.
        """
        if not measurements:
            return -100.0
        kf = cls(process_noise, measurement_noise, initial_value=measurements[0])
        for val in measurements[1:]:
            kf.filter(val)
        return kf.x


class PositioningService:
    @staticmethod
    def rssi_to_distance(rssi: float, tx_power: int = -59, path_loss_exponent: float = 2.5) -> float:
        """
        Converts RSSI (dBm) to distance (meters) using the Log-Distance Path Loss Model:
        RSSI = tx_power - 10 * n * log10(d)
        """
        if rssi >= 0:
            return 0.0
        # If signal is extremely weak, cap it to prevent math overflow or huge distance estimations
        if rssi < -100:
            rssi = -100
        
        ratio = (tx_power - rssi) / (10 * path_loss_exponent)
        return 10 ** ratio

    @classmethod
    def trilaterate(cls, beacon_positions: List[Tuple[float, float]], distances: List[float]) -> Tuple[float, float, float]:
        """
        Performs linear least-squares trilateration for BLE Beacons.
        
        Args:
            beacon_positions: List of (x, y) coordinates of the active beacons
            distances: Calculated distances to those beacons in meters
            
        Returns:
            Tuple: (estimated_x, estimated_y, accuracy_error)
        """
        n = len(beacon_positions)
        if n < 3:
            raise ValueError("Trilateration requires at least 3 beacons with valid signals.")
            
        # Matrix A and Vector B initialization
        A = []
        B = []
        
        # We linearize the equations by subtracting the last beacon's equation from the rest
        xn, yn = beacon_positions[-1]
        dn = distances[-1]
        
        for i in range(n - 1):
            xi, yi = beacon_positions[i]
            di = distances[i]
            
            # Row coefficient for x and y
            A.append([2 * (xn - xi), 2 * (yn - yi)])
            
            # Vector output row
            val = (di**2) - (dn**2) - (xi**2) + (xn**2) - (yi**2) + (yn**2)
            B.append(val)
            
        A_mat = np.array(A)
        B_mat = np.array(B)
        
        try:
            # Solve using least-squares: A * X = B
            x_est, residuals, _, _ = np.linalg.lstsq(A_mat, B_mat, rcond=None)
            x, y = float(x_est[0]), float(x_est[1])
            
            # Estimate mean error residual (variance of fitting)
            error = float(np.sqrt(np.mean(residuals)) if residuals.size > 0 else 0.0)
            return x, y, error
        except Exception as e:
            # Fallback to centroid if matrix is singular (collinear beacons)
            x_fallback = float(np.mean([bp[0] for bp in beacon_positions]))
            y_fallback = float(np.mean([bp[1] for bp in beacon_positions]))
            return x_fallback, y_fallback, 3.0

    @classmethod
    def wifi_fingerprint_knn(
        cls,
        scans: List[WifiReading],
        fingerprints: List[WifiFingerprint],
        k: int = 3,
        missing_ap_penalty: float = -95.0
    ) -> Tuple[float, float, float]:
        """
        Locates user using Wi-Fi Fingerprinting via k-Nearest Neighbors (k-NN)
        with signal distance weighting.
        
        Returns:
            Tuple: (estimated_x, estimated_y, confidence/accuracy)
        """
        if not scans or not fingerprints:
            raise ValueError("Scans and database fingerprints must not be empty.")
            
        scan_dict = {s.bssid: s.rssi for s in scans}
        scores = []
        
        for fp in fingerprints:
            fp_data = fp.rssi_data  # Dict: BSSID -> RSSI
            
            # Get union of all BSSIDs to calculate signal distance
            all_bssids = set(scan_dict.keys()).union(set(fp_data.keys()))
            
            squared_diff_sum = 0.0
            for bssid in all_bssids:
                s_rssi = scan_dict.get(bssid, missing_ap_penalty)
                fp_rssi = fp_data.get(bssid, missing_ap_penalty)
                squared_diff_sum += (s_rssi - fp_rssi) ** 2
                
            signal_distance = np.sqrt(squared_diff_sum)
            scores.append((signal_distance, fp.x, fp.y))
            
        # Sort by signal distance (ascending, smaller is closer)
        scores.sort(key=lambda item: item[0])
        
        # Take top k matches
        top_k = scores[:k]
        
        # Inverse Distance Weighting (IDW)
        total_weight = 0.0
        weighted_x = 0.0
        weighted_y = 0.0
        
        for dist, x, y in top_k:
            # Avoid division by zero if perfect match
            weight = 1.0 / (dist + 0.001)
            weighted_x += x * weight
            weighted_y += y * weight
            total_weight += weight
            
        est_x = weighted_x / total_weight
        est_y = weighted_y / total_weight
        
        # Confidence score represented by the closest signal distance
        accuracy = float(top_k[0][0] / 10.0) # Scaled metric
        
        return est_x, est_y, accuracy
