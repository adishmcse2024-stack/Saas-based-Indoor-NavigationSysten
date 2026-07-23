import 'dart:convert';
import 'package:http/http.dart' as http;
import 'package:indoor_nav_mobile/models/models.dart';

class ApiService {
  // Use 10.0.2.2 for Android emulator to redirect to localhost, or standard localhost for iOS/Web.
  final String baseUrl;
  String? _token;

  ApiService({this.baseUrl = "http://10.0.2.2:8000/api/v1"});

  void setToken(String token) {
    _token = token;
  }

  Map<String, String> get _headers {
    final headers = {
      "Content-Type": "application/json",
    };
    if (_token != null) {
      headers["Authorization"] = "Bearer $_token";
    }
    return headers;
  }

  Future<List<Building>> fetchBuildings() async {
    try {
      final response = await http.get(
        Uri.parse("$baseUrl/buildings"),
        headers: _headers,
      );

      if (response.statusCode == 200) {
        final List data = jsonDecode(response.body);
        return data.map((b) => Building.fromJson(b)).toList();
      } else {
        throw Exception("Failed to load buildings: ${response.body}");
      }
    } catch (e) {
      throw Exception("Network error fetching buildings: $e");
    }
  }

  Future<List<Floor>> fetchFloors(int buildingId) async {
    try {
      final response = await http.get(
        Uri.parse("$baseUrl/buildings/$buildingId/floors"),
        headers: _headers,
      );

      if (response.statusCode == 200) {
        final List data = jsonDecode(response.body);
        return data.map((f) => Floor.fromJson(f)).toList();
      } else {
        throw Exception("Failed to load building floors: ${response.body}");
      }
    } catch (e) {
      throw Exception("Network error fetching building floors: $e");
    }
  }

  Future<NavigationRoute> calculateRoute(
    int buildingId,
    String startNodeId,
    String endNodeId,
    bool accessibilityRequired,
  ) async {
    try {
      final response = await http.post(
        Uri.parse("$baseUrl/navigation/route"),
        headers: _headers,
        body: jsonEncode({
          "building_id": buildingId,
          "start_node_id": startNodeId,
          "end_node_id": endNodeId,
          "accessibility_required": accessibilityRequired,
        }),
      );

      if (response.statusCode == 200) {
        return NavigationRoute.fromJson(jsonDecode(response.body));
      } else {
        final error = jsonDecode(response.body);
        throw Exception(error['detail'] ?? "Routing failed.");
      }
    } catch (e) {
      throw Exception("Network error calculating route: $e");
    }
  }

  Future<PositionEstimate> estimatePosition({
    required int buildingId,
    List<Map<String, dynamic>>? beacons,
    List<Map<String, dynamic>>? wifiScans,
    String? qrCodeKey,
  }) async {
    try {
      final response = await http.post(
        Uri.parse("$baseUrl/positioning/estimate"),
        headers: _headers,
        body: jsonEncode({
          "building_id": buildingId,
          "beacons": beacons ?? [],
          "wifi_scans": wifiScans ?? [],
          "qr_code_key": qrCodeKey,
        }),
      );

      if (response.statusCode == 200) {
        return PositionEstimate.fromJson(jsonDecode(response.body));
      } else {
        final error = jsonDecode(response.body);
        throw Exception(error['detail'] ?? "Positioning failed.");
      }
    } catch (e) {
      throw Exception("Network error estimating position: $e");
    }
  }

  Future<Map<String, dynamic>> askAssistant(String query) async {
    try {
      final response = await http.post(
        Uri.parse("$baseUrl/ai/assistant"),
        headers: _headers,
        body: jsonEncode({"query": query}),
      );

      if (response.statusCode == 200) {
        return jsonDecode(response.body);
      } else {
        throw Exception("Assistant query failed.");
      }
    } catch (e) {
      throw Exception("Network error with AI assistant: $e");
    }
  }

  Future<void> logNavigationSession({
    required int buildingId,
    required String startNodeId,
    required String endNodeId,
    required List<String> path,
    required double durationSeconds,
    required double estimatedDurationSeconds,
  }) async {
    try {
      await http.post(
        Uri.parse("$baseUrl/analytics/log"),
        headers: _headers,
        body: jsonEncode({
          "building_id": buildingId,
          "start_node_id": startNodeId,
          "end_node_id": endNodeId,
          "path_taken": path,
          "duration_seconds": durationSeconds,
          "estimated_duration_seconds": estimatedDurationSeconds,
        }),
      );
    } catch (e) {
      // Fail silently for analytics log
      print("Error logging analytics session: $e");
    }
  }
}
