// lib/widgets/skill_chip.dart
// A colored chip that represents a matched or missing skill.

import 'package:flutter/material.dart';

enum ChipType { matched, missingRequired, missingPreferred, neutral }

class SkillChip extends StatelessWidget {
  final String label;
  final ChipType type;

  const SkillChip({super.key, required this.label, this.type = ChipType.neutral});

  @override
  Widget build(BuildContext context) {
    final config = _chipConfig(type);
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
      decoration: BoxDecoration(
        color: config.background,
        borderRadius: BorderRadius.circular(20),
        border: Border.all(color: config.border, width: 1),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Icon(config.icon, size: 13, color: config.iconColor),
          const SizedBox(width: 4),
          Text(
            label,
            style: TextStyle(
              color: config.textColor,
              fontSize: 12,
              fontWeight: FontWeight.w500,
            ),
          ),
        ],
      ),
    );
  }

  _ChipConfig _chipConfig(ChipType type) {
    switch (type) {
      case ChipType.matched:
        return _ChipConfig(
          background: const Color(0xFFDCFCE7),
          border: const Color(0xFF86EFAC),
          textColor: const Color(0xFF166534),
          iconColor: const Color(0xFF16A34A),
          icon: Icons.check_circle_outline,
        );
      case ChipType.missingRequired:
        return _ChipConfig(
          background: const Color(0xFFFEE2E2),
          border: const Color(0xFFFCA5A5),
          textColor: const Color(0xFF991B1B),
          iconColor: const Color(0xFFDC2626),
          icon: Icons.cancel_outlined,
        );
      case ChipType.missingPreferred:
        return _ChipConfig(
          background: const Color(0xFFFFFBEB),
          border: const Color(0xFFFDE68A),
          textColor: const Color(0xFF92400E),
          iconColor: const Color(0xFFD97706),
          icon: Icons.warning_amber_outlined,
        );
      case ChipType.neutral:
        return _ChipConfig(
          background: const Color(0xFFF3F4F6),
          border: const Color(0xFFD1D5DB),
          textColor: const Color(0xFF374151),
          iconColor: const Color(0xFF6B7280),
          icon: Icons.circle_outlined,
        );
    }
  }
}

class _ChipConfig {
  final Color background, border, textColor, iconColor;
  final IconData icon;
  _ChipConfig({
    required this.background,
    required this.border,
    required this.textColor,
    required this.iconColor,
    required this.icon,
  });
}
