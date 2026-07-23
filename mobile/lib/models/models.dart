class Building {
  final int id;
  final String name;
  final String description;
  final double? latitude;
  final double? longitude;

  Building({
    required this.id,
    required this.name,
    required this.description,
    this.latitude,
    this.longitude,
  });

  factory Building.fromJson(Map<String, dynamic> json) {
    return Building(
      id: json['id'],
      name: json['name'],
      description: json['description'] ?? '',
      latitude: (json['latitude'] as num?)?.toDouble(),
      longitude: (json['longitude'] as num?)?.toDouble(),
    );
  }
}

class Floor {
  final int id;
  final int buildingId;
  final int floorNumber;
  final String name;
  final String? mapUrl;
  final double width;
  final double height;

  Floor({
    required this.id,
    required this.buildingId,
    required this.floorNumber,
    required this.name,
    this.mapUrl,
    required this.width,
    required this.height,
  });

  factory Floor.fromJson(Map<String, dynamic> json) {
    return Floor(
      id: json['id'],
      buildingId: json['building_id'],
      floorNumber: json['floor_number'],
      name: json['name'],
      mapUrl: json['map_url'],
      width: (json['width'] as num).toDouble(),
      height: (json['height'] as num).toDouble(),
    );
  }
}

class NavNode {
  final String id;
  final int floorId;
  final String name;
  final String type; // "room", "corridor", "elevator", "stairs", "entrance"
  final double x;
  final double y;
  final bool isAccessible;

  NavNode({
    required this.id,
    required this.floorId,
    required this.name,
    required this.type,
    required this.x,
    required this.y,
    required this.isAccessible,
  });

  factory NavNode.fromJson(Map<String, dynamic> json) {
    return NavNode(
      id: json['id'],
      floorId: json['floor_id'],
      name: json['name'],
      type: json['type'],
      x: (json['x'] as num).toDouble(),
      y: (json['y'] as num).toDouble(),
      isAccessible: json['is_accessible'] ?? true,
    );
  }
}

class NavEdge {
  final String sourceNodeId;
  final String targetNodeId;
  final double weight;
  final double congestionFactor;

  NavEdge({
    required this.sourceNodeId,
    required this.targetNodeId,
    required this.weight,
    required this.congestionFactor,
  });

  factory NavEdge.fromJson(Map<String, dynamic> json) {
    return NavEdge(
      sourceNodeId: json['source_node_id'],
      targetNodeId: json['target_node_id'],
      weight: (json['weight'] as num).toDouble(),
      congestionFactor: (json['congestion_factor'] as num).toDouble(),
    );
  }
}

class PositionEstimate {
  final int floorId;
  final int floorNumber;
  final double x;
  final double y;
  final String positioningMode;
  final double accuracyMeters;

  PositionEstimate({
    required this.floorId,
    required this.floorNumber,
    required this.x,
    required this.y,
    required this.positioningMode,
    required this.accuracyMeters,
  });

  factory PositionEstimate.fromJson(Map<String, dynamic> json) {
    return PositionEstimate(
      floorId: json['floor_id'],
      floorNumber: json['floor_number'],
      x: (json['x'] as num).toDouble(),
      y: (json['y'] as num).toDouble(),
      positioningMode: json['positioning_mode'],
      accuracyMeters: (json['accuracy_meters'] as num).toDouble(),
    );
  }
}

class NavigationRoute {
  final List<NavNode> path;
  final List<NavEdge> edges;
  final double totalDistance;
  final double estimatedDurationSeconds;
  final String congestionStatus;
  final String recommendationReason;

  NavigationRoute({
    required this.path,
    required this.edges,
    required this.totalDistance,
    required this.estimatedDurationSeconds,
    required this.congestionStatus,
    required this.recommendationReason,
  });

  factory NavigationRoute.fromJson(Map<String, dynamic> json) {
    return NavigationRoute(
      path: (json['path'] as List).map((n) => NavNode.fromJson(n)).toList(),
      edges: (json['edges'] as List).map((e) => NavEdge.fromJson(e)).toList(),
      totalDistance: (json['total_distance'] as num).toDouble(),
      estimatedDurationSeconds: (json['estimated_duration_seconds'] as num).toDouble(),
      congestionStatus: json['congestion_status'],
      recommendationReason: json['route_recommendation_reason'] ?? '',
    );
  }
}
