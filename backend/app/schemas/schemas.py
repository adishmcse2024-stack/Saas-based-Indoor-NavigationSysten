from pydantic import BaseModel, Field
from typing import List, Dict, Optional, Any
from datetime import datetime

# Tenant Schemas
class TenantBase(BaseModel):
    name: str
    domain: str

class TenantCreate(TenantBase):
    pass

class Tenant(TenantBase):
    id: int
    created_at: datetime
    class Config:
        from_attributes = True

# User Schemas
class UserBase(BaseModel):
    email: str
    role: str = "user"

class UserCreate(UserBase):
    id: str  # Firebase UID
    tenant_id: int

class User(UserBase):
    id: str
    tenant_id: int
    created_at: datetime
    class Config:
        from_attributes = True

# Building Schemas
class BuildingBase(BaseModel):
    name: str
    description: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None

class BuildingCreate(BuildingBase):
    tenant_id: int

class Building(BuildingBase):
    id: int
    tenant_id: int
    created_at: datetime
    class Config:
        from_attributes = True

# Floor Schemas
class FloorBase(BaseModel):
    floor_number: int
    name: str
    map_url: Optional[str] = None
    width: float = 100.0
    height: float = 100.0

class FloorCreate(FloorBase):
    building_id: int

class Floor(FloorBase):
    id: int
    building_id: int
    created_at: datetime
    class Config:
        from_attributes = True

# Node Schemas
class NodeBase(BaseModel):
    id: str
    name: str
    type: str  # "room", "corridor", "elevator", "stairs", "entrance"
    x: float
    y: float
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    is_accessible: bool = True

class NodeCreate(NodeBase):
    floor_id: int

class Node(NodeBase):
    floor_id: int
    class Config:
        from_attributes = True

# Edge Schemas
class EdgeBase(BaseModel):
    source_node_id: str
    target_node_id: str
    weight: float = 1.0
    congestion_factor: float = 1.0
    is_accessible: bool = True

class EdgeCreate(EdgeBase):
    pass

class Edge(EdgeBase):
    id: int
    class Config:
        from_attributes = True

# Beacon Schemas
class BeaconBase(BaseModel):
    uuid: str
    major: int
    minor: int
    x: float
    y: float
    tx_power: int = -59

class BeaconCreate(BeaconBase):
    floor_id: int

class Beacon(BeaconBase):
    id: int
    floor_id: int
    created_at: datetime
    class Config:
        from_attributes = True

# Wi-Fi Fingerprint Schemas
class WifiFingerprintBase(BaseModel):
    x: float
    y: float
    rssi_data: Dict[str, int]  # BSSID -> RSSI e.g. {"aa:bb:cc...": -65}

class WifiFingerprintCreate(WifiFingerprintBase):
    floor_id: int

class WifiFingerprint(WifiFingerprintBase):
    id: int
    floor_id: int
    created_at: datetime
    class Config:
        from_attributes = True

# QR Code Schemas
class QrCodeBase(BaseModel):
    code_key: str
    x: float
    y: float
    location_name: str

class QrCodeCreate(QrCodeBase):
    floor_id: int

class QrCode(QrCodeBase):
    id: int
    floor_id: int
    created_at: datetime
    class Config:
        from_attributes = True

# Navigation Log Schemas
class NavigationLogBase(BaseModel):
    building_id: int
    start_node_id: str
    end_node_id: str
    path_taken: List[str]
    duration_seconds: float
    estimated_duration_seconds: float
    rating: Optional[int] = None
    feedback: Optional[str] = None

class NavigationLogCreate(NavigationLogBase):
    user_id: Optional[str] = None

class NavigationLog(NavigationLogBase):
    id: int
    user_id: Optional[str] = None
    created_at: datetime
    class Config:
        from_attributes = True

# Complex Routing Requests / Responses
class NavigationRequest(BaseModel):
    building_id: int
    start_node_id: str
    end_node_id: str
    accessibility_required: bool = False

class NavigationResponse(BaseModel):
    path: List[Node]
    edges: List[Edge]
    total_distance: float
    estimated_duration_seconds: float
    congestion_status: str  # "clear", "moderate", "congested"
    route_recommendation_reason: str

# Positioning Requests
class BeaconReading(BaseModel):
    uuid: str
    major: int
    minor: int
    rssi: int

class WifiReading(BaseModel):
    bssid: str
    rssi: int

class UserPositionRequest(BaseModel):
    building_id: int
    beacons: Optional[List[BeaconReading]] = []
    wifi_scans: Optional[List[WifiReading]] = []
    qr_code_key: Optional[str] = None

class UserPositionResponse(BaseModel):
    floor_id: int
    floor_number: int
    x: float
    y: float
    positioning_mode: str  # "QR", "BLE", "WiFi", "Unknown"
    accuracy_meters: float
