import pytest
from app.models.models import Node, Edge
from app.services.navigation import NavigationService

# Mock node helper
def make_mock_node(node_id: str, x: float, y: float, type: str = "room", is_accessible: bool = True) -> Node:
    return Node(id=node_id, floor_id=1, name=f"Room {node_id}", type=type, x=x, y=y, is_accessible=is_accessible)

@pytest.fixture
def graph_data():
    # Build a simple mock floor graph
    nodes = {
        "N_A": make_mock_node("N_A", 0.0, 0.0, type="entrance"),
        "N_B": make_mock_node("N_B", 10.0, 0.0, type="corridor"),
        "N_C": make_mock_node("N_C", 10.0, 10.0, type="room"),
        "N_D": make_mock_node("N_D", 20.0, 10.0, type="room", is_accessible=False), # Not accessible
        "N_E": make_mock_node("N_E", 20.0, 0.0, type="elevator")
    }
    
    edges = [
        Edge(source_node_id="N_A", target_node_id="N_B", weight=10.0, congestion_factor=1.0),
        Edge(source_node_id="N_B", target_node_id="N_A", weight=10.0, congestion_factor=1.0),
        
        Edge(source_node_id="N_B", target_node_id="N_C", weight=10.0, congestion_factor=1.0),
        Edge(source_node_id="N_C", target_node_id="N_B", weight=10.0, congestion_factor=1.0),

        # Alternative route to N_C via elevator N_E with higher weight but wheelchair friendly
        Edge(source_node_id="N_B", target_node_id="N_E", weight=10.0, congestion_factor=1.0),
        Edge(source_node_id="N_E", target_node_id="N_C", weight=15.0, congestion_factor=1.0),
        
        # Edge to inaccessible node N_D
        Edge(source_node_id="N_C", target_node_id="N_D", weight=10.0, congestion_factor=1.0, is_accessible=False),
        Edge(source_node_id="N_D", target_node_id="N_C", weight=10.0, congestion_factor=1.0, is_accessible=False)
    ]
    return nodes, edges

def test_a_star_path_finding(graph_data):
    nodes, edges = graph_data
    # Search path from N_A to N_C
    path_nodes, path_edges, total_cost = NavigationService.a_star_path(
        nodes, edges, "N_A", "N_C", accessibility_required=False
    )
    
    assert [n.id for n in path_nodes] == ["N_A", "N_B", "N_C"]
    assert len(path_edges) == 2
    assert total_cost == 20.0

def test_dijkstra_path_finding(graph_data):
    nodes, edges = graph_data
    # Search path from N_A to N_C
    path_nodes, path_edges, total_cost = NavigationService.dijkstra_path(
        nodes, edges, "N_A", "N_C", accessibility_required=False
    )
    
    assert [n.id for n in path_nodes] == ["N_A", "N_B", "N_C"]
    assert len(path_edges) == 2
    assert total_cost == 20.0

def test_accessibility_exclusion(graph_data):
    nodes, edges = graph_data
    # Path to N_D should fail if accessibility is required since node or edge is restricted
    with pytest.raises(ValueError):
        NavigationService.a_star_path(
            nodes, edges, "N_A", "N_D", accessibility_required=True
        )

def test_congestion_rerouting(graph_data):
    nodes, edges = graph_data
    
    # Increase congestion on N_B -> N_C to 3.0.
    # Total path cost N_A -> N_B -> N_C would be: 10 + (10 * 3.0) = 40.0.
    # Path via elevator N_E: N_A -> N_B -> N_E -> N_C would cost: 10 + 10 + 15 = 35.0.
    # The navigation service should choose the elevator path.
    for edge in edges:
        if edge.source_node_id == "N_B" and edge.target_node_id == "N_C":
            edge.congestion_factor = 3.0
            
    path_nodes, _, total_cost = NavigationService.dijkstra_path(
        nodes, edges, "N_A", "N_C", accessibility_required=False
    )
    
    assert [n.id for n in path_nodes] == ["N_A", "N_B", "N_E", "N_C"]
    assert total_cost == 35.0
