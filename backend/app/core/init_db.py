from app.core.database import engine, Base, SessionLocal
from app.models.models import Tenant, User, Building, Floor, Node, Edge, Beacon, QrCode, WifiFingerprint

def init_db():
    # 1. Create tables
    Base.metadata.create_all(bind=engine)
    print("Database tables created.")

    # 2. Seed data
    db = SessionLocal()
    try:
        # Check if tenant already exists
        if db.query(Tenant).first():
            print("Database already seeded.")
            return

        print("Seeding database...")

        # Create Tenant
        tenant = Tenant(name="Tech University", domain="techuni.edu")
        db.add(tenant)
        db.flush()  # Get tenant.id

        # Create Admin and Standard Users
        admin_user = User(id="firebase_uid_admin_123", tenant_id=tenant.id, email="admin@techuni.edu", role="admin")
        student_user = User(id="firebase_uid_student_456", tenant_id=tenant.id, email="student@techuni.edu", role="user")
        db.add_all([admin_user, student_user])

        # Create Building
        building = Building(
            tenant_id=tenant.id,
            name="Engineering Block A",
            description="Main building for Engineering Departments. Features smart classroom and labs.",
            latitude=12.9716,
            longitude=77.5946
        )
        db.add(building)
        db.flush()  # Get building.id

        # Create Floors
        floor_g = Floor(building_id=building.id, floor_number=0, name="Ground Floor", width=100.0, height=80.0)
        floor_1 = Floor(building_id=building.id, floor_number=1, name="First Floor", width=100.0, height=80.0)
        db.add_all([floor_g, floor_1])
        db.flush()

        # Create Nodes for Ground Floor
        nodes_g = [
            Node(id="B1_F0_N_ENTRANCE", floor_id=floor_g.id, name="Ground Floor Entrance", type="entrance", x=10.0, y=10.0, latitude=12.97161, longitude=77.59461),
            Node(id="B1_F0_N_HALL", floor_id=floor_g.id, name="Main Hall", type="corridor", x=30.0, y=10.0),
            Node(id="B1_F0_N_ROOM101", floor_id=floor_g.id, name="Room 101 (Dean Office)", type="room", x=30.0, y=30.0),
            Node(id="B1_F0_N_ROOM102", floor_id=floor_g.id, name="Room 102 (ECE Lab)", type="room", x=50.0, y=30.0),
            Node(id="B1_F0_N_ELEVATOR", floor_id=floor_g.id, name="Elevator G", type="elevator", x=70.0, y=10.0),
            Node(id="B1_F0_N_STAIRS", floor_id=floor_g.id, name="Stairs G", type="stairs", x=10.0, y=40.0),
        ]

        # Create Nodes for First Floor
        nodes_1 = [
            Node(id="B1_F1_N_SEMINAR", floor_id=floor_1.id, name="Seminar Hall A", type="room", x=30.0, y=10.0),
            Node(id="B1_F1_N_ROOM201", floor_id=floor_1.id, name="Room 201 (CSE Dept)", type="room", x=30.0, y=30.0),
            Node(id="B1_F1_N_ROOM202", floor_id=floor_1.id, name="Room 202 (AI Lab)", type="room", x=50.0, y=30.0),
            Node(id="B1_F1_N_ELEVATOR", floor_id=floor_1.id, name="Elevator 1", type="elevator", x=70.0, y=10.0),
            Node(id="B1_F1_N_STAIRS", floor_id=floor_1.id, name="Stairs 1", type="stairs", x=10.0, y=40.0),
        ]

        db.add_all(nodes_g + nodes_1)
        db.flush()

        # Create Edges (Floor 0 links)
        edges = [
            Edge(source_node_id="B1_F0_N_ENTRANCE", target_node_id="B1_F0_N_HALL", weight=20.0),
            Edge(source_node_id="B1_F0_N_HALL", target_node_id="B1_F0_N_ENTRANCE", weight=20.0),
            
            Edge(source_node_id="B1_F0_N_HALL", target_node_id="B1_F0_N_ROOM101", weight=20.0),
            Edge(source_node_id="B1_F0_N_ROOM101", target_node_id="B1_F0_N_HALL", weight=20.0),
            
            Edge(source_node_id="B1_F0_N_ROOM101", target_node_id="B1_F0_N_ROOM102", weight=20.0),
            Edge(source_node_id="B1_F0_N_ROOM102", target_node_id="B1_F0_N_ROOM101", weight=20.0),
            
            Edge(source_node_id="B1_F0_N_HALL", target_node_id="B1_F0_N_ELEVATOR", weight=40.0),
            Edge(source_node_id="B1_F0_N_ELEVATOR", target_node_id="B1_F0_N_HALL", weight=40.0),
            
            Edge(source_node_id="B1_F0_N_ENTRANCE", target_node_id="B1_F0_N_STAIRS", weight=30.0),
            Edge(source_node_id="B1_F0_N_STAIRS", target_node_id="B1_F0_N_ENTRANCE", weight=30.0),

            # Floor 1 links
            Edge(source_node_id="B1_F1_N_SEMINAR", target_node_id="B1_F1_N_ROOM201", weight=20.0),
            Edge(source_node_id="B1_F1_N_ROOM201", target_node_id="B1_F1_N_SEMINAR", weight=20.0),
            
            Edge(source_node_id="B1_F1_N_ROOM201", target_node_id="B1_F1_N_ROOM202", weight=20.0),
            Edge(source_node_id="B1_F1_N_ROOM202", target_node_id="B1_F1_N_ROOM201", weight=20.0),
            
            Edge(source_node_id="B1_F1_N_SEMINAR", target_node_id="B1_F1_N_ELEVATOR", weight=40.0),
            Edge(source_node_id="B1_F1_N_ELEVATOR", target_node_id="B1_F1_N_SEMINAR", weight=40.0),
            
            Edge(source_node_id="B1_F1_N_SEMINAR", target_node_id="B1_F1_N_STAIRS", weight=30.0),
            Edge(source_node_id="B1_F1_N_STAIRS", target_node_id="B1_F1_N_SEMINAR", weight=30.0),

            # Multi-floor links (Elevators and Stairs connect G and 1)
            Edge(source_node_id="B1_F0_N_ELEVATOR", target_node_id="B1_F1_N_ELEVATOR", weight=5.0), # Elevators connect with high efficiency
            Edge(source_node_id="B1_F1_N_ELEVATOR", target_node_id="B1_F0_N_ELEVATOR", weight=5.0),
            
            Edge(source_node_id="B1_F0_N_STAIRS", target_node_id="B1_F1_N_STAIRS", weight=15.0),  # Stairs connect with more weight (effort)
            Edge(source_node_id="B1_F1_N_STAIRS", target_node_id="B1_F0_N_STAIRS", weight=15.0),
        ]
        db.add_all(edges)

        # Create Beacons
        beacons = [
            Beacon(floor_id=floor_g.id, uuid="fda50693-a4e2-4fb1-afcf-c6eb07647825", major=100, minor=1, x=20.0, y=10.0, tx_power=-59),
            Beacon(floor_id=floor_g.id, uuid="fda50693-a4e2-4fb1-afcf-c6eb07647825", major=100, minor=2, x=50.0, y=20.0, tx_power=-59),
            Beacon(floor_id=floor_1.id, uuid="fda50693-a4e2-4fb1-afcf-c6eb07647825", major=200, minor=1, x=20.0, y=10.0, tx_power=-59),
            Beacon(floor_id=floor_1.id, uuid="fda50693-a4e2-4fb1-afcf-c6eb07647825", major=200, minor=2, x=50.0, y=20.0, tx_power=-59),
        ]
        db.add_all(beacons)

        # Create QR Codes
        qrs = [
            QrCode(floor_id=floor_g.id, code_key="qr_entrance_g", x=10.0, y=10.0, location_name="Ground Floor Entrance Gate"),
            QrCode(floor_id=floor_1.id, code_key="qr_seminar_f1", x=30.0, y=10.0, location_name="Seminar Hall A Entrance"),
        ]
        db.add_all(qrs)

        # Create Wi-Fi Fingerprints
        wifi_scans = [
            WifiFingerprint(floor_id=floor_g.id, x=30.0, y=10.0, rssi_data={"UniWiFi-Main": -60, "UniWiFi-ECE": -75}),
            WifiFingerprint(floor_id=floor_1.id, x=30.0, y=30.0, rssi_data={"UniWiFi-Main": -55, "UniWiFi-CSE": -65}),
        ]
        db.add_all(wifi_scans)

        db.commit()
        print("Database seeding completed.")

    except Exception as e:
        db.rollback()
        print(f"Error seeding database: {e}")
        raise
    finally:
        db.close()

if __name__ == "__main__":
    init_db()
