// lib/widgets/global_app_bar_actions.dart
// Clean AppBar action buttons across all screens: Global Language Toggle (EN / हिन्दी)

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../providers/analysis_provider.dart';

class GlobalAppBarActions extends StatelessWidget {
  const GlobalAppBarActions({super.key});

  @override
  Widget build(BuildContext context) {
    final provider = context.watch<AnalysisProvider>();

    return Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        // Language Selector Toggle
        Container(
          margin: const EdgeInsets.symmetric(vertical: 10, horizontal: 8),
          padding: const EdgeInsets.symmetric(horizontal: 10),
          decoration: BoxDecoration(
            color: Colors.white.withAlpha(25),
            borderRadius: BorderRadius.circular(8),
            border: Border.all(color: Colors.white.withAlpha(50)),
          ),
          child: DropdownButtonHideUnderline(
            child: DropdownButton<String>(
              value: provider.selectedLanguage,
              dropdownColor: const Color(0xFF312E81),
              icon: const Icon(Icons.arrow_drop_down, color: Colors.white, size: 18),
              items: const [
                DropdownMenuItem(
                  value: 'en',
                  child: Text('EN', style: TextStyle(color: Colors.white, fontSize: 12, fontWeight: FontWeight.bold)),
                ),
                DropdownMenuItem(
                  value: 'hi',
                  child: Text('हिन्दी', style: TextStyle(color: Colors.white, fontSize: 12, fontWeight: FontWeight.bold)),
                ),
              ],
              onChanged: (lang) {
                if (lang != null) provider.setSelectedLanguage(lang);
              },
            ),
          ),
        ),
        const SizedBox(width: 8),
      ],
    );
  }
}
