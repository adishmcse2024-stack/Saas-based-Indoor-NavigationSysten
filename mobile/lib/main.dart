import 'package:flutter/material.dart';
import 'package:indoor_nav_mobile/core/api_service.dart';
import 'package:indoor_nav_mobile/presentation/dashboard_screen.dart';

void main() {
  runApp(const MyApp());
}

class MyApp extends StatelessWidget {
  const MyApp({super.key});

  @override
  Widget build(BuildContext context) {
    // Instantiate our communication broker to FastAPI server
    final apiService = ApiService();

    return MaterialApp(
      title: 'AI Indoor Navigation',
      debugShowCheckedModeBanner: false,
      theme: ThemeData(
        brightness: Brightness.dark,
        primaryColor: const Color(0xFF22D3EE),
        scaffoldBackgroundColor: const Color(0xFF0F172A),
        colorScheme: const ColorScheme.dark(
          primary: Color(0xFF22D3EE),
          secondary: Color(0xFFA855F7),
          surface: Color(0xFF1E293B),
          background: Color(0xFF0F172A),
        ),
        textTheme: const TextTheme(
          titleLarge: TextStyle(fontWeight: FontWeight.bold, letterSpacing: 0.5),
        ),
      ),
      home: DashboardScreen(apiService: apiService),
    );
  }
}
