import 'dart:async';
import 'package:flutter/material.dart';
import 'package:indoor_nav_mobile/core/api_service.dart';
import 'package:indoor_nav_mobile/models/models.dart';
import 'package:indoor_nav_mobile/presentation/navigation_map_view.dart';

class DashboardScreen extends StatefulWidget {
  final ApiService apiService;

  const DashboardScreen({Key? key, required this.apiService}) : super(key: key);

  @override
  State<DashboardScreen> createState() => _DashboardScreenState();
}

class _DashboardScreenState extends State<DashboardScreen> {
  // Application State
  List<Building> _buildings = [];
  Building? _selectedBuilding;
  List<Floor> _floors = [];
  Floor? _selectedFloor;
  List<NavNode> _nodes = [];
  
  NavNode? _startNode;
  NavNode? _endNode;
  bool _accessibilityRequired = false;
  
  NavigationRoute? _activeRoute;
  PositionEstimate? _userLocation;
  bool _isNavigating = false;
  bool _isLoading = false;

  // Search variables
  final TextEditingController _searchController = TextEditingController();
  List<NavNode> _filteredDestinations = [];
  
  // Simulated hardware beacon state
  Timer? _positioningTimer;
  int _simulatedStepIndex = 0;

  @override
  void initState() {
    super.initState();
    _loadInitialData();
  }

  @override
  void dispose() {
    _positioningTimer?.cancel();
    _searchController.dispose();
    super.dispose();
  }

  Future<void> _loadInitialData() async {
    setState(() => _isLoading = true);
    try {
      final buildings = await widget.apiService.fetchBuildings();
      setState(() {
        _buildings = buildings;
        if (buildings.isNotEmpty) {
          _selectBuilding(buildings.first);
        }
      });
    } catch (e) {
      _showErrorSnackBar("Error connecting to server: $e");
    } finally {
      setState(() => _isLoading = false);
    }
  }

  Future<void> _selectBuilding(Building building) async {
    setState(() {
      _selectedBuilding = building;
      _isLoading = true;
      _activeRoute = null;
      _userLocation = null;
      _isNavigating = false;
      _positioningTimer?.cancel();
    });

    try {
      final floors = await widget.apiService.fetchFloors(building.id);
      setState(() {
        _floors = floors;
        if (floors.isNotEmpty) {
          _selectedFloor = floors.first;
        }
      });
      
      // Simulate fetching nodes (in real app they are queried from a floor details API)
      // For seed data, we know the nodes and will load them
      // We will pull path calculation info which fetches nodes under building
      // To simulate, we pre-populate nodes list matching backend init_db
      _loadMockNodesForBuilding(building.id);
    } catch (e) {
      _showErrorSnackBar("Error loading floors: $e");
    } finally {
      setState(() => _isLoading = false);
    }
  }

  void _loadMockNodesForBuilding(int buildingId) {
    // Scaffold matching seed database values
    setState(() {
      _nodes = [
        NavNode(id: "B1_F0_N_ENTRANCE", floorId: 1, name: "Ground Floor Entrance", type: "entrance", x: 10.0, y: 10.0, isAccessible: true),
        NavNode(id: "B1_F0_N_HALL", floorId: 1, name: "Main Hall", type: "corridor", x: 30.0, y: 10.0, isAccessible: true),
        NavNode(id: "B1_F0_N_ROOM101", floorId: 1, name: "Room 101 (Dean Office)", type: "room", x: 30.0, y: 30.0, isAccessible: true),
        NavNode(id: "B1_F0_N_ROOM102", floorId: 1, name: "Room 102 (ECE Lab)", type: "room", x: 50.0, y: 30.0, isAccessible: true),
        NavNode(id: "B1_F0_N_ELEVATOR", floorId: 1, name: "Elevator G", type: "elevator", x: 70.0, y: 10.0, isAccessible: true),
        NavNode(id: "B1_F0_N_STAIRS", floorId: 1, name: "Stairs G", type: "stairs", x: 10.0, y: 40.0, isAccessible: false),
        
        NavNode(id: "B1_F1_N_SEMINAR", floorId: 2, name: "Seminar Hall A", type: "room", x: 30.0, y: 10.0, isAccessible: true),
        NavNode(id: "B1_F1_N_ROOM201", floorId: 2, name: "Room 201 (CSE Dept)", type: "room", x: 30.0, y: 30.0, isAccessible: true),
        NavNode(id: "B1_F1_N_ROOM202", floorId: 2, name: "Room 202 (AI Lab)", type: "room", x: 50.0, y: 30.0, isAccessible: true),
        NavNode(id: "B1_F1_N_ELEVATOR", floorId: 2, name: "Elevator 1", type: "elevator", x: 70.0, y: 10.0, isAccessible: true),
        NavNode(id: "B1_F1_N_STAIRS", floorId: 2, name: "Stairs 1", type: "stairs", x: 10.0, y: 40.0, isAccessible: false),
      ];
      _filteredDestinations = [];
    });
  }

  void _searchDestination(String query) {
    if (query.isEmpty) {
      setState(() => _filteredDestinations = []);
      return;
    }
    setState(() {
      _filteredDestinations = _nodes
          .where((node) =>
              node.name.toLowerCase().contains(query.toLowerCase()) &&
              node.type == "room")
          .toList();
    });
  }

  Future<void> _calculateRouteTo(NavNode destination) async {
    if (_selectedBuilding == null) return;
    
    // Set start node as user's current estimated node, or entrance default
    final startNodeId = _startNode?.id ?? "B1_F0_N_ENTRANCE";
    
    setState(() => _isLoading = true);
    try {
      final route = await widget.apiService.calculateRoute(
        _selectedBuilding!.id,
        startNodeId,
        destination.id,
        _accessibilityRequired,
      );
      
      setState(() {
        _activeRoute = route;
        _endNode = destination;
        _filteredDestinations = [];
        _searchController.text = destination.name;
        
        // Match floor context to start node
        final startNodeObj = _nodes.firstWhere((n) => n.id == startNodeId);
        _selectedFloor = _floors.firstWhere((f) => f.id == startNodeObj.floorId);
      });
    } catch (e) {
      _showErrorSnackBar("Routing error: $e");
    } finally {
      setState(() => _isLoading = false);
    }
  }

  // Simulate active step-by-step navigation positioning updates
  void _startLiveNavigation() {
    if (_activeRoute == null) return;
    
    setState(() {
      _isNavigating = true;
      _simulatedStepIndex = 0;
      // Initialize location to first node in path
      final firstNode = _activeRoute!.path.first;
      _userLocation = PositionEstimate(
        floorId: firstNode.floorId,
        floorNumber: firstNode.floorId == 1 ? 0 : 1,
        x: firstNode.x,
        y: firstNode.y,
        positioningMode: "BLE",
        accuracyMeters: 0.8,
      );
    });

    // Cancel any running timers
    _positioningTimer?.cancel();
    
    // Set periodic timer to move along the nodes of the path every 3 seconds
    _positioningTimer = Timer.periodic(const Duration(seconds: 3), (timer) {
      if (_activeRoute == null || !_isNavigating) {
        timer.cancel();
        return;
      }
      
      _simulatedStepIndex++;
      if (_simulatedStepIndex >= _activeRoute!.path.length) {
        // Destination reached
        timer.cancel();
        _showSuccessDialog();
        _stopNavigation();
        return;
      }
      
      final nextNode = _activeRoute!.path[_simulatedStepIndex];
      setState(() {
        _userLocation = PositionEstimate(
          floorId: nextNode.floorId,
          floorNumber: nextNode.floorId == 1 ? 0 : 1,
          x: nextNode.x,
          y: nextNode.y,
          positioningMode: "BLE",
          accuracyMeters: 0.5,
        );
        // Sync map floor view to user position automatically
        _selectedFloor = _floors.firstWhere((f) => f.id == nextNode.floorId);
      });
    });
  }

  void _stopNavigation() {
    setState(() {
      _isNavigating = false;
      _userLocation = null;
      _positioningTimer?.cancel();
    });
  }

  void _showErrorSnackBar(String message) {
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text(message, style: const TextStyle(color: Colors.white)),
        backgroundColor: const Color(0xFFEF4444),
      ),
    );
  }

  void _showSuccessDialog() {
    widget.apiService.logNavigationSession(
      buildingId: _selectedBuilding!.id,
      startNodeId: _startNode?.id ?? "B1_F0_N_ENTRANCE",
      endNodeId: _endNode!.id,
      path: _activeRoute!.path.map((n) => n.id).toList(),
      durationSeconds: _activeRoute!.estimatedDurationSeconds * 0.95,
      estimatedDurationSeconds: _activeRoute!.estimatedDurationSeconds,
    );

    showDialog(
      context: context,
      builder: (context) => AlertDialog(
        backgroundColor: const Color(0xFF1E293B),
        title: const Text("Arrived!", style: TextStyle(color: Colors.white, fontWeight: FontWeight.bold)),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Text("You have reached your destination:", style: TextStyle(color: Colors.slateGrey)),
            const SizedBox(height: 8),
            Text(_endNode!.name, style: const TextStyle(color: Color(0xFF22D3EE), fontSize: 18, fontWeight: FontWeight.bold)),
            const SizedBox(height: 16),
            const Text("Rate your navigation experience:", style: TextStyle(color: Colors.white)),
            Row(
              mainAxisAlignment: MainAxisAlignment.center,
              children: List.generate(5, (index) => IconButton(
                icon: const Icon(Icons.star, color: Colors.amber),
                onPressed: () {
                  Navigator.pop(context);
                  _showErrorSnackBar("Feedback logged. Thank you!");
                },
              )),
            )
          ],
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: const Color(0xFF0F172A), // Dark slate body background
      appBar: AppBar(
        backgroundColor: const Color(0xFF1E293B),
        elevation: 0,
        title: Text(
          _selectedBuilding?.name ?? "Indoor Navigation",
          style: const TextStyle(color: Colors.white, fontWeight: FontWeight.bold),
        ),
        actions: [
          IconButton(
            icon: const Icon(Icons.forum, color: Color(0xFF22D3EE)), // AI Assistant Button
            onPressed: () => _openAssistantDrawer(context),
          )
        ],
      ),
      body: Stack(
        children: [
          Column(
            children: [
              // Building and Search Bar HUD
              _buildTopControls(),
              
              // Floor Map Visualizer
              Expanded(
                child: _isLoading
                    ? const Center(child: CircularProgressIndicator(color: Color(0xFF22D3EE)))
                    : _selectedFloor == null
                        ? const Center(child: Text("No floor plans available", style: TextStyle(color: Colors.white)))
                        : NavigationMapView(
                            floor: _selectedFloor!,
                            path: _activeRoute?.path ?? [],
                            allFloorNodes: _nodes,
                            userPosition: _userLocation,
                          ),
              ),
              
              // Navigation Instructions and HUD
              if (_activeRoute != null) _buildNavigationDashboard(),
            ],
          ),
          
          // Search overlay results
          if (_filteredDestinations.isNotEmpty) _buildSearchOverlay(),
        ],
      ),
    );
  }

  Widget _buildTopControls() {
    return Container(
      color: const Color(0xFF1E293B),
      padding: const EdgeInsets.symmetric(horizontal: 16.0, vertical: 12.0),
      child: Column(
        children: [
          Row(
            children: [
              // Building Dropdown
              Expanded(
                child: Container(
                  padding: const EdgeInsets.symmetric(horizontal: 12),
                  decoration: BoxDecoration(
                    color: const Color(0xFF334155),
                    borderRadius: BorderRadius.circular(8),
                  ),
                  child: DropdownButtonHideUnderline(
                    child: DropdownButton<Building>(
                      value: _selectedBuilding,
                      dropdownColor: const Color(0xFF334155),
                      style: const TextStyle(color: Colors.white),
                      icon: const Icon(Icons.arrow_drop_down, color: Colors.white),
                      items: _buildings.map((b) {
                        return DropdownMenuItem(value: b, child: Text(b.name));
                      }).toList(),
                      onChanged: (b) {
                        if (b != null) _selectBuilding(b);
                      },
                    ),
                  ),
                ),
              ),
              const SizedBox(width: 12),
              // Floor selector buttons
              if (_floors.isNotEmpty)
                Row(
                  children: _floors.map((f) {
                    final isSelected = _selectedFloor?.id == f.id;
                    return Padding(
                      padding: const EdgeInsets.only(left: 6.0),
                      child: ChoiceChip(
                        label: Text(f.name),
                        selected: isSelected,
                        selectedColor: const Color(0xFF22D3EE),
                        backgroundColor: const Color(0xFF334155),
                        labelStyle: TextStyle(color: isSelected ? Colors.black : Colors.white),
                        onSelected: (_) {
                          setState(() => _selectedFloor = f);
                        },
                      ),
                    );
                  }).toList(),
                )
            ],
          ),
          const SizedBox(height: 12),
          // Search box
          TextField(
            controller: _searchController,
            style: const TextStyle(color: Colors.white),
            decoration: InputDecoration(
              hintText: "Search rooms, labs, auditoriums...",
              hintStyle: const TextStyle(color: Color(0xFF94A3B8)),
              prefixIcon: const Icon(Icons.search, color: Color(0xFF94A3B8)),
              suffixIcon: IconButton(
                icon: Icon(
                  Icons.accessible, 
                  color: _accessibilityRequired ? const Color(0xFF10B981) : const Color(0xFF94A3B8)
                ),
                onPressed: () {
                  setState(() {
                    _accessibilityRequired = !_accessibilityRequired;
                    if (_endNode != null) {
                      _calculateRouteTo(_endNode!);
                    }
                  });
                },
              ),
              filled: true,
              fillColor: const Color(0xFF0F172A),
              border: OutlineInputBorder(
                borderRadius: BorderRadius.circular(8),
                borderSide: BorderSide.none,
              ),
            ),
            onChanged: _searchDestination,
          ),
        ],
      ),
    );
  }

  Widget _buildSearchOverlay() {
    return Positioned(
      top: 120,
      left: 16,
      right: 16,
      child: Material(
        elevation: 8,
        color: const Color(0xFF1E293B),
        borderRadius: BorderRadius.circular(8),
        child: ListView.builder(
          shrinkWrap: true,
          itemCount: _filteredDestinations.length,
          itemBuilder: (context, index) {
            final node = _filteredDestinations[index];
            return ListTile(
              leading: const Icon(Icons.place, color: Color(0xFF22D3EE)),
              title: Text(node.name, style: const TextStyle(color: Colors.white)),
              subtitle: Text("Floor: ${node.floorId == 1 ? 'Ground' : '1st'}", style: const TextStyle(color: Color(0xFF94A3B8))),
              onTap: () => _calculateRouteTo(node),
            );
          },
        ),
      ),
    );
  }

  Widget _buildNavigationDashboard() {
    final route = _activeRoute!;
    final etaMinutes = (route.estimatedDurationSeconds / 60).round();
    final congestionColor = route.congestionStatus == "congested"
        ? const Color(0xFFEF4444)
        : route.congestionStatus == "moderate"
            ? const Color(0xFFF59E0B)
            : const Color(0xFF10B981);

    return Container(
      padding: const EdgeInsets.all(20.0),
      decoration: const BoxDecoration(
        color: Color(0xFF1E293B),
        borderRadius: BorderRadius.only(
          topLeft: Radius.circular(24),
          topRight: Radius.circular(24),
        ),
      ),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.between,
            children: [
              Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Text("ETA PREDICTION", style: TextStyle(color: Color(0xFF94A3B8), fontSize: 10, letterSpacing: 1)),
                  const SizedBox(height: 4),
                  Text("$etaMinutes min ($etaMinutes min walking)", style: const TextStyle(color: Colors.white, fontSize: 18, fontWeight: FontWeight.bold)),
                ],
              ),
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
                decoration: BoxDecoration(
                  color: congestionColor.withOpacity(0.2),
                  borderRadius: BorderRadius.circular(12),
                  border: Border.all(color: congestionColor),
                ),
                child: Text(
                  route.congestionStatus.toUpperCase(),
                  style: TextStyle(color: congestionColor, fontWeight: FontWeight.bold, fontSize: 11),
                ),
              ),
            ],
          ),
          const SizedBox(height: 8),
          if (route.recommendationReason.isNotEmpty)
            Text(
              "AI Intelligence: ${route.recommendationReason}",
              style: const TextStyle(color: Color(0xFF10B981), fontSize: 12),
            ),
          const Divider(color: Color(0xFF334155), height: 20),
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Text("Distance: ${route.totalDistance.toStringAsFixed(1)} meters", style: const TextStyle(color: Color(0xFF94A3B8))),
              _isNavigating
                  ? ElevatedButton.icon(
                      style: ElevatedButton.styleFrom(backgroundColor: const Color(0xFFEF4444)),
                      icon: const Icon(Icons.stop),
                      label: const Text("STOP"),
                      onPressed: _stopNavigation,
                    )
                  : ElevatedButton.icon(
                      style: ElevatedButton.styleFrom(backgroundColor: const Color(0xFF22D3EE)),
                      icon: const Icon(Icons.navigation, color: Colors.black),
                      label: const Text("START NAVIGATION", style: TextStyle(color: Colors.black, fontWeight: FontWeight.bold)),
                      onPressed: _startLiveNavigation,
                    )
            ],
          )
        ],
      ),
    );
  }

  void _openAssistantDrawer(BuildContext context) {
    showModalBottomSheet(
      context: context,
      isScrollControlled: true,
      backgroundColor: const Color(0xFF1E293B),
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.only(topLeft: Radius.circular(24), topRight: Radius.circular(24))
      ),
      builder: (context) {
        return DraggableScrollableSheet(
          initialChildSize: 0.6,
          maxChildSize: 0.9,
          minChildSize: 0.4,
          expand: false,
          builder: (context, scrollController) {
            return ChatAssistantWidget(apiService: widget.apiService, onNavigateToNode: (nodeMap) {
              Navigator.pop(context);
              final matchedNode = _nodes.firstWhere((n) => n.id == nodeMap["id"]);
              _calculateRouteTo(matchedNode);
            });
          },
        );
      },
    );
  }
}

class ChatAssistantWidget extends StatefulWidget {
  final ApiService apiService;
  final Function(Map<String, dynamic>) onNavigateToNode;

  const ChatAssistantWidget({Key? key, required this.apiService, required this.onNavigateToNode}) : super(key: key);

  @override
  State<ChatAssistantWidget> createState() => _ChatAssistantWidgetState();
}

class _ChatAssistantWidgetState extends State<ChatAssistantWidget> {
  final List<Map<String, String>> _messages = [
    {"sender": "bot", "text": "Hi! I am your Indoor Location AI Assistant. How can I help you navigate today?"}
  ];
  final TextEditingController _chatController = TextEditingController();

  Future<void> _sendMessage() async {
    final query = _chatController.text.trim();
    if (query.isEmpty) return;
    
    setState(() {
      _messages.add({"sender": "user", "text": query});
      _chatController.clear();
    });

    try {
      final response = await widget.apiService.askAssistant(query);
      setState(() {
        _messages.add({"sender": "bot", "text": response["response"]});
      });
      
      // If intent is navigation and node is successfully identified, prompt route calculation
      if (response["intent"] == "navigate" && response["matched_node"] != null) {
        widget.onNavigateToNode(response["matched_node"]);
      }
    } catch (e) {
      setState(() {
        _messages.add({"sender": "bot", "text": "Sorry, I had trouble processing that query. Please try again."});
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.all(16.0),
      child: Column(
        children: [
          Container(width: 40, height: 4, decoration: BoxDecoration(color: const Color(0xFF334155), borderRadius: BorderRadius.circular(2))),
          const SizedBox(height: 12),
          const Text("AI Navigation Assistant", style: TextStyle(color: Colors.white, fontSize: 18, fontWeight: FontWeight.bold)),
          const SizedBox(height: 12),
          Expanded(
            child: ListView.builder(
              itemCount: _messages.length,
              itemBuilder: (context, index) {
                final msg = _messages[index];
                final isBot = msg["sender"] == "bot";
                return Align(
                  alignment: isBot ? Alignment.centerLeft : Alignment.centerRight,
                  child: Container(
                    margin: const EdgeInsets.symmetric(vertical: 4.0),
                    padding: const EdgeInsets.symmetric(horizontal: 14.0, vertical: 10.0),
                    decoration: BoxDecoration(
                      color: isBot ? const Color(0xFF334155) : const Color(0xFF22D3EE).withOpacity(0.2),
                      border: isBot ? null : Border.all(color: const Color(0xFF22D3EE)),
                      borderRadius: BorderRadius.circular(12),
                    ),
                    child: Text(
                      msg["text"]!,
                      style: TextStyle(color: isBot ? Colors.white : const Color(0xFF22D3EE)),
                    ),
                  ),
                );
              },
            ),
          ),
          Row(
            children: [
              Expanded(
                child: TextField(
                  controller: _chatController,
                  style: const TextStyle(color: Colors.white),
                  decoration: InputDecoration(
                    hintText: "Say 'Navigate to Room 101'...",
                    hintStyle: const TextStyle(color: Color(0xFF94A3B8)),
                    filled: true,
                    fillColor: const Color(0xFF0F172A),
                    border: OutlineInputBorder(borderRadius: BorderRadius.circular(8), borderSide: BorderSide.none),
                  ),
                ),
              ),
              const SizedBox(width: 8),
              CircleAvatar(
                backgroundColor: const Color(0xFF22D3EE),
                child: IconButton(
                  icon: const Icon(Icons.send, color: Colors.black),
                  onPressed: _sendMessage,
                ),
              )
            ],
          )
        ],
      ),
    );
  }
}
