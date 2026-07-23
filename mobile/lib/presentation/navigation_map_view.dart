import 'dart:math';
import 'package:flutter/material.dart';
import 'package:indoor_nav_mobile/models/models.dart';

class NavigationMapView extends StatefulWidget {
  final Floor floor;
  final List<NavNode> path;
  final PositionEstimate? userPosition;
  final List<NavNode> allFloorNodes;

  const NavigationMapView({
    Key? key,
    required this.floor,
    required this.path,
    required this.allFloorNodes,
    this.userPosition,
  }) : super(key: key);

  @override
  State<NavigationMapView> createState() => _NavigationMapViewState();
}

class _NavigationMapViewState extends State<NavigationMapView> with SingleTickerProviderStateMixin {
  late AnimationController _pulseController;

  @override
  void initState() {
    super.initState();
    // Continuous pulse animation for user position beacon
    _pulseController = AnimationController(
      vsync: this,
      duration: const Duration(milliseconds: 1500),
    )..repeat();
  }

  @override
  void dispose() {
    _pulseController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return AnimatedBuilder(
      animation: _pulseController,
      builder: (context, child) {
        return ClipRect(
          child: InteractiveViewer(
            maxScale: 5.0,
            minScale: 0.5,
            child: Center(
              child: AspectRatio(
                aspectRatio: widget.floor.width / widget.floor.height,
                child: Container(
                  margin: const EdgeInsets.all(16.0),
                  decoration: BoxDecoration(
                    color: const Color(0xFF1E293B), // Sleek dark slate canvas background
                    borderRadius: BorderRadius.circular(16),
                    border: Border.all(color: const Color(0xFF334155), width: 2),
                    boxShadow: [
                      BoxShadow(
                        color: Colors.black.withOpacity(0.3),
                        blurRadius: 10,
                        offset: const Offset(0, 5),
                      ),
                    ],
                  ),
                  child: CustomPaint(
                    painter: FloorMapPainter(
                      floor: widget.floor,
                      path: widget.path,
                      allNodes: widget.allFloorNodes,
                      userPosition: widget.userPosition,
                      pulseAnimationValue: _pulseController.value,
                    ),
                  ),
                ),
              ),
            ),
          ),
        );
      },
    );
  }
}

class FloorMapPainter extends CustomPainter {
  final Floor floor;
  final List<NavNode> path;
  final List<NavNode> allNodes;
  final PositionEstimate? userPosition;
  final double pulseAnimationValue;

  FloorMapPainter({
    required this.floor,
    required this.path,
    required this.allNodes,
    this.userPosition,
    required this.pulseAnimationValue,
  });

  @override
  void paint(Canvas canvas, Size size) {
    // Scaling calculations to map logical meters to custom paint pixels
    final double scaleX = size.width / floor.width;
    final double scaleY = size.height / floor.height;

    // Draw Grid Lines (Indoor architectural guideline grid)
    final gridPaint = Paint()
      ..color = const Color(0xFF334155).withOpacity(0.4)
      ..strokeWidth = 0.5;

    const double gridSizeMeters = 5.0;
    for (double x = 0; x <= floor.width; x += gridSizeMeters) {
      canvas.drawLine(
        Offset(x * scaleX, 0),
        Offset(x * scaleX, size.height),
        gridPaint,
      );
    }
    for (double y = 0; y <= floor.height; y += gridSizeMeters) {
      canvas.drawLine(
        Offset(0, y * scaleY),
        Offset(size.width, y * scaleY),
        gridPaint,
      );
    }

    // Draw Structural Boundaries (Hallways & Rooms backdrop)
    final boundaryPaint = Paint()
      ..color = const Color(0xFF475569)
      ..style = PaintingStyle.stroke
      ..strokeWidth = 2.0;

    // Drawing floor borders
    canvas.drawRect(
      Rect.fromLTWH(0, 0, size.width, size.height),
      boundaryPaint,
    );

    // Draw Navigation Path
    if (path.length >= 2) {
      final pathPaint = Paint()
        ..shader = const LinearGradient(
          colors: [Color(0xFF22D3EE), Color(0xFFA855F7)], // Cyan to purple gradient path line
        ).createShader(Rect.fromLTWH(0, 0, size.width, size.height))
        ..strokeWidth = 5.0
        ..strokeCap = StrokeCap.round
        ..style = PaintingStyle.stroke;

      final pathSegments = Path();
      // Only draw path sections matching current floor context
      bool segmentStarted = false;
      for (int i = 0; i < path.length; i++) {
        if (path[i].floorId == floor.id) {
          final double px = path[i].x * scaleX;
          final double py = path[i].y * scaleY;
          if (!segmentStarted) {
            pathSegments.moveTo(px, py);
            segmentStarted = true;
          } else {
            pathSegments.lineTo(px, py);
          }
        } else {
          segmentStarted = false; // Interrupted by floor change
        }
      }
      canvas.drawPath(pathSegments, pathPaint);

      // Draw Path Directional Arrows along the route
      final arrowPaint = Paint()
        ..color = const Color(0xFF22D3EE)
        ..style = PaintingStyle.fill;

      for (int i = 0; i < path.length - 1; i++) {
        final nodeA = path[i];
        final nodeB = path[i + 1];
        if (nodeA.floorId == floor.id && nodeB.floorId == floor.id) {
          final double ax = nodeA.x * scaleX;
          final double ay = nodeA.y * scaleY;
          final double bx = nodeB.x * scaleX;
          final double by = nodeB.y * scaleY;

          // Midpoint of route segment
          final double mx = (ax + bx) / 2;
          final double my = (ay + by) / 2;

          // Angle of path segment
          final double angle = atan2(by - ay, bx - ax);

          // Draw a small arrow
          canvas.save();
          canvas.translate(mx, my);
          canvas.rotate(angle);
          final pathArrow = Path()
            ..moveTo(-6, -4)
            ..lineTo(6, 0)
            ..lineTo(-6, 4)
            ..close();
          canvas.drawPath(pathArrow, arrowPaint);
          canvas.restore();
        }
      }
    }

    // Draw Map Nodes (rooms, corridor hubs, lifts, stairs)
    for (var node in allNodes) {
      if (node.floorId != floor.id) continue;

      final double nx = node.x * scaleX;
      final double ny = node.y * scaleY;

      Color nodeColor;
      double radius = 6.0;
      switch (node.type) {
        case "entrance":
          nodeColor = const Color(0xFF10B981); // Emerald Green
          radius = 7.5;
          break;
        case "elevator":
          nodeColor = const Color(0xFFF59E0B); // Amber Yellow
          radius = 7.0;
          break;
        case "stairs":
          nodeColor = const Color(0xFFEF4444); // Rose Red
          radius = 7.0;
          break;
        case "room":
          nodeColor = const Color(0xFF3B82F6); // Royal Blue
          break;
        default:
          nodeColor = const Color(0xFF94A3B8); // Muted grey for corridors
          radius = 4.0;
      }

      // Draw outer circle accent
      final accentPaint = Paint()
        ..color = nodeColor.withOpacity(0.3)
        ..style = PaintingStyle.fill;
      canvas.drawCircle(Offset(nx, ny), radius + 3, accentPaint);

      // Draw solid node center
      final nodePaint = Paint()
        ..color = nodeColor
        ..style = PaintingStyle.fill;
      canvas.drawCircle(Offset(nx, ny), radius, nodePaint);

      // Render text label for room locations
      if (node.type == "room" || node.type == "entrance" || node.type == "elevator" || node.type == "stairs") {
        final textPainter = TextPainter(
          text: TextSpan(
            text: node.name,
            style: const TextStyle(
              color: Colors.white,
              fontSize: 9.0,
              fontWeight: FontWeight.bold,
              backgroundColor: Color(0x990F172A),
            ),
          ),
          textDirection: TextDirection.ltr,
        )..layout();
        
        textPainter.paint(
          canvas,
          Offset(nx - textPainter.width / 2, ny - radius - textPainter.height - 2),
        );
      }
    }

    // Draw Pulse Radar Location for User Position
    if (userPosition != null && userPosition!.floorId == floor.id) {
      final double ux = userPosition!.x * scaleX;
      final double uy = userPosition!.y * scaleY;

      // 1. Radar wave expander ring
      final double pulseRadius = 10.0 + (pulseAnimationValue * 15.0);
      final pulsePaint = Paint()
        ..color = const Color(0xFF3B82F6).withOpacity(1.0 - pulseAnimationValue)
        ..style = PaintingStyle.stroke
        ..strokeWidth = 2.0;
      canvas.drawCircle(Offset(ux, uy), pulseRadius, pulsePaint);

      // 2. High-precision localization inner beacon
      final innerBeaconPaint = Paint()
        ..color = const Color(0xFF3B82F6)
        ..style = PaintingStyle.fill;
      canvas.drawCircle(Offset(ux, uy), 7.0, innerBeaconPaint);

      // 3. White border highlight
      final borderBeaconPaint = Paint()
        ..color = Colors.white
        ..style = PaintingStyle.stroke
        ..strokeWidth = 1.5;
      canvas.drawCircle(Offset(ux, uy), 7.0, borderBeaconPaint);
    }
  }

  @override
  bool shouldRepaint(covariant FloorMapPainter oldDelegate) {
    return oldDelegate.floor.id != floor.id ||
        oldDelegate.path.length != path.length ||
        oldDelegate.userPosition != userPosition ||
        oldDelegate.pulseAnimationValue != pulseAnimationValue;
  }
}
