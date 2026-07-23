from sqlalchemy import Column, Integer, String, Float, Boolean, ForeignKey, DateTime, JSON, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base

class Tenant(Base):
    __tablename__ = "tenants"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    domain = Column(String(100), unique=True, index=True, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    buildings = relationship("Building", back_populates="tenant", cascade="all, delete-orphan")
    users = relationship("User", back_populates="tenant", cascade="all, delete-orphan")


class User(Base):
    __tablename__ = "users"

    id = Column(String(128), primary_key=True, index=True)  # Firebase UID
    tenant_id = Column(Integer, ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False)
    email = Column(String(100), unique=True, index=True, nullable=False)
    role = Column(String(20), default="user")  # 'admin', 'user', 'staff'
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    tenant = relationship("Tenant", back_populates="users")
    navigation_logs = relationship("NavigationLog", back_populates="user")


class Building(Base):
    __tablename__ = "buildings"

    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(100), nullable=False)
    description = Column(Text, nullable=True)
    latitude = Column(Float, nullable=True)  # Real GPS coordinate for outdoor transitioning
    longitude = Column(Float, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    tenant = relationship("Tenant", back_populates="buildings")
    floors = relationship("Floor", back_populates="building", cascade="all, delete-orphan")
    navigation_logs = relationship("NavigationLog", back_populates="building")


class Floor(Base):
    __tablename__ = "floors"

    id = Column(Integer, primary_key=True, index=True)
    building_id = Column(Integer, ForeignKey("buildings.id", ondelete="CASCADE"), nullable=False)
    floor_number = Column(Integer, nullable=False)  # 0 for Ground, 1 for First Floor, -1 for Basement
    name = Column(String(50), nullable=False)       # e.g., "Ground Floor"
    map_url = Column(String(255), nullable=True)     # Floorplan SVG/PNG image link in Firebase Storage
    width = Column(Float, default=100.0)             # Local coordinate canvas width in meters
    height = Column(Float, default=100.0)            # Local coordinate canvas height in meters
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    building = relationship("Building", back_populates="floors")
    nodes = relationship("Node", back_populates="floor", cascade="all, delete-orphan")
    beacons = relationship("Beacon", back_populates="floor", cascade="all, delete-orphan")
    wifi_fingerprints = relationship("WifiFingerprint", back_populates="floor", cascade="all, delete-orphan")
    qr_codes = relationship("QrCode", back_populates="floor", cascade="all, delete-orphan")


class Node(Base):
    __tablename__ = "nodes"

    id = Column(String(50), primary_key=True, index=True)  # Format: "Bld_Floor_Node" e.g., "B1_F0_N1"
    floor_id = Column(Integer, ForeignKey("floors.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(100), nullable=False)             # Room 101, Corridor-A, Elevators-1
    type = Column(String(30), nullable=False)              # "room", "corridor", "elevator", "stairs", "entrance"
    x = Column(Float, nullable=False)                      # Local grid X offset in meters
    y = Column(Float, nullable=False)                      # Local grid Y offset in meters
    latitude = Column(Float, nullable=True)                # Actual geo-location if near outdoor perimeter
    longitude = Column(Float, nullable=True)
    is_accessible = Column(Boolean, default=True)          # Wheelchair friendly

    # Relationships
    floor = relationship("Floor", back_populates="nodes")


class Edge(Base):
    __tablename__ = "edges"

    id = Column(Integer, primary_key=True, index=True)
    source_node_id = Column(String(50), ForeignKey("nodes.id", ondelete="CASCADE"), nullable=False)
    target_node_id = Column(String(50), ForeignKey("nodes.id", ondelete="CASCADE"), nullable=False)
    weight = Column(Float, default=1.0)                    # Spatial distance/base travel cost
    congestion_factor = Column(Float, default=1.0)         # Dynamically updated by AI predictions (1.0 = clear, >2.0 = congested)
    is_accessible = Column(Boolean, default=True)          # True if wheelchair can use this corridor/elevator


class Beacon(Base):
    __tablename__ = "beacons"

    id = Column(Integer, primary_key=True, index=True)
    floor_id = Column(Integer, ForeignKey("floors.id", ondelete="CASCADE"), nullable=False)
    uuid = Column(String(64), nullable=False, index=True)
    major = Column(Integer, nullable=False)
    minor = Column(Integer, nullable=False)
    x = Column(Float, nullable=False)                      # Local grid X location
    y = Column(Float, nullable=False)                      # Local grid Y location
    tx_power = Column(Integer, default=-59)                # Reference RSSI at 1 meter (used for path loss calc)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    floor = relationship("Floor", back_populates="beacons")


class WifiFingerprint(Base):
    __tablename__ = "wifi_fingerprints"

    id = Column(Integer, primary_key=True, index=True)
    floor_id = Column(Integer, ForeignKey("floors.id", ondelete="CASCADE"), nullable=False)
    x = Column(Float, nullable=False)                      # Local X coordinate
    y = Column(Float, nullable=False)                      # Local Y coordinate
    rssi_data = Column(JSON, nullable=False)               # Dict of BSSID -> RSSI value, e.g. {"00:11:22:33:44:55": -62}
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    floor = relationship("Floor", back_populates="wifi_fingerprints")


class QrCode(Base):
    __tablename__ = "qr_codes"

    id = Column(Integer, primary_key=True, index=True)
    floor_id = Column(Integer, ForeignKey("floors.id", ondelete="CASCADE"), nullable=False)
    code_key = Column(String(100), unique=True, index=True, nullable=False)  # Scanned token string
    x = Column(Float, nullable=False)                      # Local X coordinate
    y = Column(Float, nullable=False)                      # Local Y coordinate
    location_name = Column(String(100), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    floor = relationship("Floor", back_populates="qr_codes")


class NavigationLog(Base):
    __tablename__ = "navigation_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String(128), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    building_id = Column(Integer, ForeignKey("buildings.id", ondelete="CASCADE"), nullable=False)
    start_node_id = Column(String(50), nullable=False)
    end_node_id = Column(String(50), nullable=False)
    path_taken = Column(JSON, nullable=False)              # List of node IDs traversed: ["N1", "N2", "N3"]
    duration_seconds = Column(Float, nullable=False)       # Total time spent traversing
    estimated_duration_seconds = Column(Float, nullable=False) # AI predicted ETA
    rating = Column(Integer, nullable=True)                # User rating (1 to 5)
    feedback = Column(Text, nullable=True)                 # Short text review
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    user = relationship("User", back_populates="navigation_logs")
    building = relationship("Building", back_populates="navigation_logs")
