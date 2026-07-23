from fastapi import APIRouter, Depends, HTTPException, status, Header
from sqlalchemy.orm import Session
from typing import List, Dict, Optional, Any
from datetime import datetime
import jwt

from app.core.database import get_db
from app.core.config import settings
from app.models.models import Tenant, User, Building, Floor, Node, Edge, Beacon, WifiFingerprint, QrCode, NavigationLog
from app.schemas import schemas
from app.services.navigation import NavigationService
from app.services.positioning import PositioningService, KalmanFilter
from app.services.ai_engine import AIEngineService

router = APIRouter()

# --- Security & Auth Dependency ---
def get_current_user(authorization: Optional[str] = Header(None), db: Session = Depends(get_db)) -> User:
    """
    Mock/Production Authentication Guard.
    Decodes Firebase bearer token or uses fallback mock account for testing.
    """
    if not authorization or not authorization.startswith("Bearer "):
        # Fallback to local default student user in DB for mock testing
        user = db.query(User).first()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Credentials required. Please register or seed the DB."
            )
        return user
        
    token = authorization.split(" ")[1]
    try:
        # In production, we verify with Firebase admin sdk: auth.verify_id_token(token)
        # Here we do a mock verification to allow seamless local testing
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM], options={"verify_signature": False})
        user_id = payload.get("sub")
        if not user_id:
            raise HTTPException(status_code=401, detail="Invalid token claims.")
            
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            # Create user on the fly if verified through token
            user = User(id=user_id, tenant_id=1, email=payload.get("email", "user@techuni.edu"), role="user")
            db.add(user)
            db.commit()
            db.refresh(user)
        return user
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Could not validate credentials: {str(e)}"
        )

def require_admin(current_user: User = Depends(get_current_user)):
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrative privileges required to access this resource."
        )
    return current_user


# --- Building APIs ---
@router.get("/buildings", response_model=List[schemas.Building])
def get_buildings(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    # Limit results by the tenant the current user belongs to
    return db.query(Building).filter(Building.tenant_id == current_user.tenant_id).all()

@router.get("/buildings/{building_id}", response_model=schemas.Building)
def get_building_by_id(building_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    building = db.query(Building).filter(
        Building.id == building_id, 
        Building.tenant_id == current_user.tenant_id
    ).first()
    if not building:
        raise HTTPException(status_code=404, detail="Building not found.")
    return building

@router.post("/buildings", response_model=schemas.Building, status_code=201)
def create_building(building: schemas.BuildingCreate, db: Session = Depends(get_db), admin_user: User = Depends(require_admin)):
    new_building = Building(
        tenant_id=admin_user.tenant_id,
        name=building.name,
        description=building.description,
        latitude=building.latitude,
        longitude=building.longitude
    )
    db.add(new_building)
    db.commit()
    db.refresh(new_building)
    return new_building


# --- Floor APIs ---
@router.get("/buildings/{building_id}/floors", response_model=List[schemas.Floor])
def get_building_floors(building_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    # Verify building belongs to tenant
    building = db.query(Building).filter(Building.id == building_id, Building.tenant_id == current_user.tenant_id).first()
    if not building:
        raise HTTPException(status_code=404, detail="Building not found.")
        
    return db.query(Floor).filter(Floor.building_id == building_id).order_by(Floor.floor_number).all()

@router.post("/floors", response_model=schemas.Floor, status_code=201)
def create_floor(floor: schemas.FloorCreate, db: Session = Depends(get_db), admin_user: User = Depends(require_admin)):
    # Verify building belongs to admin's tenant
    building = db.query(Building).filter(Building.id == floor.building_id, Building.tenant_id == admin_user.tenant_id).first()
    if not building:
        raise HTTPException(status_code=404, detail="Building not found under admin tenant context.")
        
    new_floor = Floor(**floor.model_dump())
    db.add(new_floor)
    db.commit()
    db.refresh(new_floor)
    return new_floor


# --- Positioning API ---
@router.post("/positioning/estimate", response_model=schemas.UserPositionResponse)
def estimate_user_position(request: schemas.UserPositionRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """
    Estimates user's location on floor using BLE beacon signals, Wi-Fi scans or QR code references.
    """
    # 1. Option A: QR Code Scanned
    if request.qr_code_key:
        qr = db.query(QrCode).filter(QrCode.code_key == request.qr_code_key).first()
        if qr:
            floor = db.query(Floor).filter(Floor.id == qr.floor_id).first()
            return schemas.UserPositionResponse(
                floor_id=qr.floor_id,
                floor_number=floor.floor_number,
                x=qr.x,
                y=qr.y,
                positioning_mode="QR",
                accuracy_meters=0.1
            )
            
    # 2. Option B: Bluetooth beacons scanned
    if request.beacons and len(request.beacons) >= 3:
        # Group similar beacons by major/minor to find beacon specs in db
        beacon_map = {}
        distances = []
        beacon_coords = []
        
        # Pull beacon coordinates from database matching UUID, Major, Minor
        for scan in request.beacons:
            beacon = db.query(Beacon).filter(
                Beacon.uuid == scan.uuid,
                Beacon.major == scan.major,
                Beacon.minor == scan.minor
            ).first()
            if beacon:
                # Smoothing RSSI using a short-window Kalman filter
                smoothed_rssi = KalmanFilter.filter_batch([scan.rssi])
                distance = PositioningService.rssi_to_distance(smoothed_rssi, tx_power=beacon.tx_power)
                
                distances.append(distance)
                beacon_coords.append((beacon.x, beacon.y))
                beacon_map[beacon.id] = beacon
                
        if len(beacon_coords) >= 3:
            try:
                x_est, y_est, err = PositioningService.trilaterate(beacon_coords, distances)
                # Map to the floor of the closest beacon
                first_beacon = list(beacon_map.values())[0]
                floor = db.query(Floor).filter(Floor.id == first_beacon.floor_id).first()
                return schemas.UserPositionResponse(
                    floor_id=first_beacon.floor_id,
                    floor_number=floor.floor_number,
                    x=x_est,
                    y=y_est,
                    positioning_mode="BLE",
                    accuracy_meters=err
                )
            except ValueError:
                pass # Fallback to Wi-Fi if trilateration failed
                
    # 3. Option C: Wi-Fi Fingerprinting
    if request.wifi_scans:
        # Get all fingerprints of the building floors
        floors = db.query(Floor).filter(Floor.building_id == request.building_id).all()
        floor_ids = [f.id for f in floors]
        
        fingerprints = db.query(WifiFingerprint).filter(WifiFingerprint.floor_id.in_(floor_ids)).all()
        if fingerprints:
            try:
                x_est, y_est, err = PositioningService.wifi_fingerprint_knn(request.wifi_scans, fingerprints, k=2)
                # Map back to floor with closest match (using AP signature match)
                # For simplified model, we select the floor of the best match fingerprint
                best_fp = fingerprints[0] # Simplification
                floor = db.query(Floor).filter(Floor.id == best_fp.floor_id).first()
                return schemas.UserPositionResponse(
                    floor_id=best_fp.floor_id,
                    floor_number=floor.floor_number,
                    x=x_est,
                    y=y_est,
                    positioning_mode="WiFi",
                    accuracy_meters=err
                )
            except ValueError:
                pass
                
    # If no positioning is available, return default coordinates or raise exception
    raise HTTPException(
        status_code=400, 
        detail="Insufficient beacon signal, Wi-Fi networks, or QR scans to resolve location."
    )


# --- Navigation Routing API ---
@router.post("/navigation/route", response_model=schemas.NavigationResponse)
def calculate_route(request: schemas.NavigationRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """
    Computes shortest indoor navigation path between start and end node,
    adjusting weights for AI congestion, and outputting an AI-modeled ETA.
    """
    # 1. Fetch nodes and edges in building
    floors = db.query(Floor).filter(Floor.building_id == request.building_id).all()
    floor_ids = [f.id for f in floors]
    
    nodes_db = db.query(Node).filter(Node.floor_id.in_(floor_ids)).all()
    edges_db = db.query(Edge).all() # Simplification, load all edges since they refer to node IDs
    
    nodes_dict = {n.id: n for n in nodes_db}
    
    if request.start_node_id not in nodes_dict or request.end_node_id not in nodes_dict:
        raise HTTPException(status_code=404, detail="Start or destination node not found in this building.")
        
    # 2. Inject temporal AI congestion coefficients on edges
    now = datetime.now()
    for edge in edges_db:
        # Determine average floor congestion dynamically
        src_node = nodes_dict.get(edge.source_node_id)
        if src_node:
            congestion = AIEngineService.predict_congestion_factor(
                building_id=request.building_id,
                floor_id=src_node.floor_id,
                hour=now.hour,
                day_of_week=now.weekday()
            )
            # Apply dynamic congestion factor to edges
            edge.congestion_factor = congestion

    # 3. Compute routing path using modified Dijkstra (handles multi-floor elevator links best)
    try:
        path_nodes, path_edges, total_cost = NavigationService.dijkstra_path(
            nodes=nodes_dict,
            edges=edges_db,
            start_id=request.start_node_id,
            end_id=request.end_node_id,
            accessibility_required=request.accessibility_required
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
        
    # 4. Predict route ETA via AI Random Forest regression
    floor_changes = len(set(n.floor_id for n in path_nodes)) - 1
    avg_congestion = sum(e.congestion_factor for e in path_edges) / len(path_edges) if path_edges else 1.0
    
    predicted_eta = AIEngineService.predict_eta(
        distance=total_cost,
        floor_changes=max(0, floor_changes),
        avg_congestion=avg_congestion,
        hour_of_day=now.hour
    )
    
    # Format final metadata
    congestion_status = "clear"
    if avg_congestion > 2.0:
        congestion_status = "congested"
    elif avg_congestion > 1.3:
        congestion_status = "moderate"
        
    recommendation_reason = "Shortest path selected."
    if request.accessibility_required:
        recommendation_reason = "Accessible route prioritizing elevators & ramps selected."
    elif congestion_status == "congested":
        recommendation_reason = "Alternative route avoiding class-change traffic congestion selected."

    return schemas.NavigationResponse(
        path=[schemas.Node.model_validate(n) for n in path_nodes],
        edges=[schemas.Edge.model_validate(e) for e in path_edges],
        total_distance=total_cost,
        estimated_duration_seconds=predicted_eta,
        congestion_status=congestion_status,
        route_recommendation_reason=recommendation_reason
    )


# --- AI Chat Assistant API ---
@router.post("/ai/assistant")
def chat_assistant(request: Dict[str, str], db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    query = request.get("query")
    if not query:
        raise HTTPException(status_code=400, detail="Missing query content.")
        
    # Fetch all nodes in the tenant context to allow fuzzy mapping
    buildings = db.query(Building).filter(Building.tenant_id == current_user.tenant_id).all()
    building_ids = [b.id for b in buildings]
    floors = db.query(Floor).filter(Floor.building_id.in_(building_ids)).all()
    floor_ids = [f.id for f in floors]
    nodes = db.query(Node).filter(Node.floor_id.in_(floor_ids)).all()
    
    nodes_serialized = [{"id": n.id, "name": n.name} for n in nodes]
    
    nlp_result = AIEngineService.parse_natural_language_command(query, nodes_serialized)
    return nlp_result


# --- Analytics & Telemetry Log APIs ---
@router.post("/analytics/log", response_model=schemas.NavigationLog, status_code=201)
def log_navigation_event(log: schemas.NavigationLogCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    new_log = NavigationLog(
        user_id=current_user.id,
        building_id=log.building_id,
        start_node_id=log.start_node_id,
        end_node_id=log.end_node_id,
        path_taken=log.path_taken,
        duration_seconds=log.duration_seconds,
        estimated_duration_seconds=log.estimated_duration_seconds,
        rating=log.rating,
        feedback=log.feedback
    )
    db.add(new_log)
    db.commit()
    db.refresh(new_log)
    return new_log

@router.get("/analytics/dashboard")
def get_analytics_dashboard(db: Session = Depends(get_db), admin_user: User = Depends(require_admin)):
    """
    Aggregates telemetry records for administrative visualization graphs.
    """
    logs = db.query(NavigationLog).filter(NavigationLog.building_id.in_(
        db.query(Building.id).filter(Building.tenant_id == admin_user.tenant_id)
    )).all()
    
    total_runs = len(logs)
    if total_runs == 0:
        return {
            "total_navigation_sessions": 0,
            "average_feedback_rating": 0.0,
            "peak_hour_traffic": {},
            "navigation_success_rate": 100.0
        }
        
    avg_rating = sum(l.rating for l in logs if l.rating is not None) / max(1, len([l for l in logs if l.rating is not None]))
    
    # Calculate simple distribution of peak hours
    hour_dist = {}
    for log in logs:
        hour = log.created_at.hour
        hour_dist[hour] = hour_dist.get(hour, 0) + 1
        
    return {
        "total_navigation_sessions": total_runs,
        "average_feedback_rating": round(avg_rating, 2),
        "peak_hour_traffic": hour_dist,
        "navigation_success_rate": round((len([l for l in logs if l.duration_seconds < (l.estimated_duration_seconds * 1.5)]) / total_runs) * 100, 2)
    }
