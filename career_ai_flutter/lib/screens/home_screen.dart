// lib/screens/home_screen.dart
// Root screen with bottom navigation bar holding all 5 screens with global localization.

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../providers/analysis_provider.dart';
import '../utils/app_strings.dart';
import 'resume_analysis_screen.dart';
import 'career_roadmap_screen.dart';
import 'ats_checker_screen.dart';
import 'recruiter_screen.dart';
import 'resume_compare_screen.dart';

class HomeScreen extends StatefulWidget {
  const HomeScreen({super.key});

  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen> {
  int _selectedIndex = 0;

  final List<Widget> _screens = [
    const ResumeAnalysisScreen(),
    const CareerRoadmapScreen(),
    const AtsCheckerScreen(),
    const RecruiterScreen(),
    const ResumeCompareScreen(),
  ];

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      context.read<AnalysisProvider>().loadRoles();
      context.read<AnalysisProvider>().loadApiKeyStatus();
    });
  }

  @override
  Widget build(BuildContext context) {
    final lang = context.watch<AnalysisProvider>().selectedLanguage;

    final destinations = [
      NavigationDestination(
        icon: const Icon(Icons.person_search_outlined),
        selectedIcon: const Icon(Icons.person_search),
        label: AppStrings.of('nav_analysis', lang),
      ),
      NavigationDestination(
        icon: const Icon(Icons.map_outlined),
        selectedIcon: const Icon(Icons.map),
        label: AppStrings.of('nav_roadmap', lang),
      ),
      NavigationDestination(
        icon: const Icon(Icons.fact_check_outlined),
        selectedIcon: const Icon(Icons.fact_check),
        label: AppStrings.of('nav_ats', lang),
      ),
      NavigationDestination(
        icon: const Icon(Icons.leaderboard_outlined),
        selectedIcon: const Icon(Icons.leaderboard),
        label: AppStrings.of('nav_recruiter', lang),
      ),
      NavigationDestination(
        icon: const Icon(Icons.compare_arrows_outlined),
        selectedIcon: const Icon(Icons.compare_arrows),
        label: AppStrings.of('nav_compare', lang),
      ),
    ];

    return Scaffold(
      body: IndexedStack(
        index: _selectedIndex,
        children: _screens,
      ),
      bottomNavigationBar: NavigationBar(
        selectedIndex: _selectedIndex,
        onDestinationSelected: (index) =>
            setState(() => _selectedIndex = index),
        destinations: destinations,
        backgroundColor: Colors.white,
        indicatorColor: const Color(0xFFEEF2FF),
        surfaceTintColor: Colors.transparent,
        labelBehavior: NavigationDestinationLabelBehavior.alwaysShow,
      ),
    );
  }
}
