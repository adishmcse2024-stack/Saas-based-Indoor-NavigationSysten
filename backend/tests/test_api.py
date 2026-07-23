import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.core.database import Base, get_db
from app.models.models import Tenant, User, Building, Floor, Node, Edge, Beacon, QrCode, WifiFingerprint, NavigationLog

# Setup SQLite in-memory database for testing
SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"
engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

@pytest.fixture(scope="module")
def client():
    # Create the database tables in SQLite
    Base.metadata.create_all(bind=engine)
    
    # Seed testing data
    db = TestingSessionLocal()
    try:
        tenant = Tenant(id=1, name="Test Campus", domain="test.edu")
        db.add(tenant)
        db.flush()
        
        # Add test user (Admin and Student)
        admin = User(id="uid_admin", tenant_id=1, email="admin@test.edu", role="admin")
        student = User(id="uid_student", tenant_id=1, email="student@test.edu", role="user")
        db.add_all([admin, student])
        
        # Add Building
        bld = Building(id=1, tenant_id=1, name="Admin Block", latitude=12.0, longitude=77.0)
        db.add(bld)
        db.flush()
        
        # Add Floor
        fl = Floor(id=1, building_id=1, floor_number=0, name="Ground Floor", width=100.0, height=80.0)
        db.add(fl)
        db.flush()
        
        # Add Nodes
        n1 = Node(id="N_1", floor_id=1, name="Reception", type="entrance", x=10.0, y=10.0)
        n2 = Node(id="N_2", floor_id=1, name="Office 1", type="room", x=20.0, y=10.0)
        n3 = Node(id="N_3", floor_id=1, name="Office 2", type="room", x=20.0, y=20.0)
        db.add_all([n1, n2, n3])
        db.flush()
        
        # Add Edges
        e1 = Edge(id=1, source_node_id="N_1", target_node_id="N_2", weight=10.0, congestion_factor=1.0)
        e2 = Edge(id=2, source_node_id="N_2", target_node_id="N_3", weight=10.0, congestion_factor=1.0)
        e3 = Edge(id=3, source_node_id="N_2", target_node_id="N_1", weight=10.0, congestion_factor=1.0)
        e4 = Edge(id=4, source_node_id="N_3", target_node_id="N_2", weight=10.0, congestion_factor=1.0)
        db.add_all([e1, e2, e3, e4])
        
        # Add Beacon
        beacon = Beacon(id=1, floor_id=1, uuid="test_uuid", major=1, minor=1, x=15.0, y=15.0, tx_power=-59)
        db.add(beacon)
        
        # Add QR code
        qr = QrCode(id=1, floor_id=1, code_key="qr_test", x=10.0, y=10.0, location_name="Reception QR")
        db.add(qr)
        
        # Add Wifi fingerprint
        wifi = WifiFingerprint(id=1, floor_id=1, x=20.0, y=10.0, rssi_data={"AP_TEST": -60})
        db.add(wifi)
        
        db.commit()
    finally:
        db.close()

    # Override the database dependency
    def override_get_db():
        try:
            db = TestingSessionLocal()
            yield db
        finally:
            db.close()
            
    app.dependency_overrides[get_db] = override_get_db
    
    with TestClient(app) as test_client:
        yield test_client
        
    # Teardown: clean tables
    Base.metadata.drop_all(bind=engine)


def test_get_buildings(client):
    response = client.get("/api/v1/buildings")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["name"] == "Admin Block"

def test_get_floors(client):
    response = client.get("/api/v1/buildings/1/floors")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["name"] == "Ground Floor"

def test_qr_positioning(client):
    response = client.post("/api/v1/positioning/estimate", json={
        "building_id": 1,
        "qr_code_key": "qr_test"
    })
    assert response.status_code == 200
    data = response.json()
    assert data["positioning_mode"] == "QR"
    assert data["x"] == 10.0
    assert data["y"] == 10.0

def test_navigation_routing(client):
    response = client.post("/api/v1/navigation/route", json={
        "building_id": 1,
        "start_node_id": "N_1",
        "end_node_id": "N_3",
        "accessibility_required": False
    })
    assert response.status_code == 200
    data = response.json()
    assert len(data["path"]) == 3
    assert data["path"][0]["id"] == "N_1"
    assert data["path"][2]["id"] == "N_3"
    assert data["total_distance"] == 20.0
    assert data["estimated_duration_seconds"] > 0.0

def test_ai_chatbot_assistant(client):
    response = client.post("/api/v1/ai/assistant", json={
        "query": "take me to reception"
    })
    assert response.status_code == 200
    data = response.json()
    assert data["intent"] == "navigate"
    assert data["matched_node"]["id"] == "N_1"

def test_analytics_logging_and_dashboard(client):
    # Log a session
    log_res = client.post("/api/v1/analytics/log", json={
        "building_id": 1,
        "start_node_id": "N_1",
        "end_node_id": "N_3",
        "path_taken": ["N_1", "N_2", "N_3"],
        "duration_seconds": 35.0,
        "estimated_duration_seconds": 32.5,
        "rating": 5,
        "feedback": "Perfect routing!"
    })
    assert log_res.status_code == 201
    
    # Query admin dashboard
    dash_res = client.get("/api/v1/analytics/dashboard")
    # Since we set the fallback user in dependency override, let's verify if user is retrieved
    assert dash_res.status_code == 200
    dash_data = dash_res.json()
    assert dash_data["total_navigation_sessions"] == 1
    assert dash_data["average_feedback_rating"] == 5.0
