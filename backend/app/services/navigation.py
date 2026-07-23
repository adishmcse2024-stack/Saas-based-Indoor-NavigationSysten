import math
import heapq
from typing import List, Dict, Tuple, Optional, Set
from app.models.models import Node, Edge

class NavigationService:
    @staticmethod
    def get_heuristic(node_a: Node, node_b: Node) -> float:
        """
        Euclidean distance heuristic for A* pathfinding.
        Assumes both nodes are on the same floor or local grid.
        """
        return math.sqrt((node_a.x - node_b.x)**2 + (node_a.y - node_b.y)**2)

    @classmethod
    def a_star_path(
        cls,
        nodes: Dict[str, Node],
        edges: List[Edge],
        start_id: str,
        end_id: str,
        accessibility_required: bool = False
    ) -> Tuple[List[Node], List[Edge], float]:
        """
        A* Pathfinding Algorithm optimized for single-floor navigation.
        Incorporates dynamic edge weights (congestion) and accessibility filters.
        
        Returns:
            Tuple containing:
            - Ordered list of Node objects representing the path
            - Ordered list of Edge objects representing the transitions
            - Total traversal distance/cost
        """
        if start_id not in nodes or end_id not in nodes:
            raise ValueError("Start or End node not found in node dataset.")

        # Build adjacency list
        # graph[source] = [(target, edge_cost, edge_object), ...]
        graph: Dict[str, List[Tuple[str, float, Edge]]] = {node_id: [] for node_id in nodes}
        for edge in edges:
            # Accessibility filter
            if accessibility_required and not edge.is_accessible:
                continue
            
            # Source & Target check
            if edge.source_node_id in graph and edge.target_node_id in graph:
                # Dynamic weight = distance * congestion
                cost = edge.weight * edge.congestion_factor
                graph[edge.source_node_id].append((edge.target_node_id, cost, edge))

        # A* variables
        # Heap item format: (f_score, current_node_id)
        open_set: List[Tuple[float, str]] = []
        heapq.heappush(open_set, (0.0, start_id))
        
        # Track backtracking paths
        came_from: Dict[str, str] = {}
        edge_used: Dict[str, Edge] = {}
        
        # g_score[node] = cost of shortest path from start to node
        g_score: Dict[str, float] = {node_id: float('inf') for node_id in nodes}
        g_score[start_id] = 0.0
        
        # f_score[node] = estimated total cost from start to goal through node
        f_score: Dict[str, float] = {node_id: float('inf') for node_id in nodes}
        f_score[start_id] = cls.get_heuristic(nodes[start_id], nodes[end_id])
        
        visited: Set[str] = set()

        while open_set:
            _, current = heapq.heappop(open_set)
            
            if current == end_id:
                # Reconstruct path
                path_nodes: List[Node] = []
                path_edges: List[Edge] = []
                temp = current
                while temp in came_from:
                    path_nodes.append(nodes[temp])
                    path_edges.append(edge_used[temp])
                    temp = came_from[temp]
                path_nodes.append(nodes[start_id])
                
                # Reverse to get start-to-end ordering
                path_nodes.reverse()
                path_edges.reverse()
                return path_nodes, path_edges, g_score[end_id]

            if current in visited:
                continue
            visited.add(current)

            for neighbor_id, cost, edge in graph[current]:
                if neighbor_id in visited:
                    continue
                
                # Accessibility check for neighbor node
                if accessibility_required and not nodes[neighbor_id].is_accessible:
                    continue

                tentative_g_score = g_score[current] + cost
                if tentative_g_score < g_score[neighbor_id]:
                    came_from[neighbor_id] = current
                    edge_used[neighbor_id] = edge
                    g_score[neighbor_id] = tentative_g_score
                    h_score = cls.get_heuristic(nodes[neighbor_id], nodes[end_id])
                    f_score[neighbor_id] = tentative_g_score + h_score
                    heapq.heappush(open_set, (f_score[neighbor_id], neighbor_id))

        raise ValueError("No path exists between the start and end destinations.")

    @classmethod
    def dijkstra_path(
        cls,
        nodes: Dict[str, Node],
        edges: List[Edge],
        start_id: str,
        end_id: str,
        accessibility_required: bool = False
    ) -> Tuple[List[Node], List[Edge], float]:
        """
        Modified Dijkstra's Algorithm for multi-floor routing.
        Allows transition across floor graphs via vertical corridors (elevators, stairs).
        
        Returns:
            Tuple containing:
            - Ordered list of Node objects representing the path
            - Ordered list of Edge objects representing the transitions
            - Total traversal distance/cost
        """
        if start_id not in nodes or end_id not in nodes:
            raise ValueError("Start or End node not found in node dataset.")

        # Build adjacency list
        graph: Dict[str, List[Tuple[str, float, Edge]]] = {node_id: [] for node_id in nodes}
        for edge in edges:
            if accessibility_required and not edge.is_accessible:
                continue
            if edge.source_node_id in graph and edge.target_node_id in graph:
                cost = edge.weight * edge.congestion_factor
                graph[edge.source_node_id].append((edge.target_node_id, cost, edge))

        # Dijkstra priority queue: (cumulative_cost, current_node_id)
        pq: List[Tuple[float, str]] = []
        heapq.heappush(pq, (0.0, start_id))
        
        came_from: Dict[str, str] = {}
        edge_used: Dict[str, Edge] = {}
        distances: Dict[str, float] = {node_id: float('inf') for node_id in nodes}
        distances[start_id] = 0.0
        
        visited: Set[str] = set()

        while pq:
            current_distance, current = heapq.heappop(pq)
            
            if current == end_id:
                path_nodes: List[Node] = []
                path_edges: List[Edge] = []
                temp = current
                while temp in came_from:
                    path_nodes.append(nodes[temp])
                    path_edges.append(edge_used[temp])
                    temp = came_from[temp]
                path_nodes.append(nodes[start_id])
                
                path_nodes.reverse()
                path_edges.reverse()
                return path_nodes, path_edges, current_distance

            if current in visited:
                continue
            visited.add(current)

            for neighbor_id, cost, edge in graph[current]:
                if neighbor_id in visited:
                    continue
                if accessibility_required and not nodes[neighbor_id].is_accessible:
                    continue

                new_distance = current_distance + cost
                if new_distance < distances[neighbor_id]:
                    distances[neighbor_id] = new_distance
                    came_from[neighbor_id] = current
                    edge_used[neighbor_id] = edge
                    heapq.heappush(pq, (new_distance, neighbor_id))

        raise ValueError("No path exists between the start and end destinations.")
