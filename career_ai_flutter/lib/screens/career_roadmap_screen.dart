// lib/screens/career_roadmap_screen.dart
// Screen 2: Step-by-step career roadmap with prerequisite milestones and course links.

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'package:url_launcher/url_launcher.dart';
import '../providers/analysis_provider.dart';
import '../models/analysis_result.dart';
import '../widgets/skill_chip.dart';
import '../widgets/global_app_bar_actions.dart';
import '../utils/app_strings.dart';

class CareerRoadmapScreen extends StatelessWidget {
  const CareerRoadmapScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final lang = context.watch<AnalysisProvider>().selectedLanguage;

    return Scaffold(
      backgroundColor: const Color(0xFFF8FAFC),
      appBar: AppBar(
        title: Text(AppStrings.of('s2_roadmap_title', lang)),
        actions: const [
          GlobalAppBarActions(),
        ],
      ),
      body: Consumer<AnalysisProvider>(
        builder: (context, provider, _) {
          return SingleChildScrollView(
            padding: const EdgeInsets.all(16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                // ── Role Selector ─────────────────────────────────
                _buildRoleSelector(context, provider),
                const SizedBox(height: 16),

                // ── Fetch Button ──────────────────────────────────
                SizedBox(
                  width: double.infinity,
                  child: ElevatedButton.icon(
                    icon: provider.roadmapState == LoadingState.loading
                        ? const SizedBox(
                            width: 18,
                            height: 18,
                            child: CircularProgressIndicator(
                              color: Colors.white,
                              strokeWidth: 2,
                            ),
                          )
                        : const Icon(Icons.route_outlined),
                    label: Text(
                      provider.roadmapState == LoadingState.loading
                          ? 'Building Roadmap...'
                          : 'Generate Learning Roadmap',
                    ),
                    onPressed: provider.roadmapState == LoadingState.loading
                        ? null
                        : () => provider.fetchRoadmap(),
                  ),
                ),
                const SizedBox(height: 20),

                // ── Error ─────────────────────────────────────────
                if (provider.roadmapState == LoadingState.error)
                  _buildError(provider.roadmapError),

                // ── Roadmap Steps ─────────────────────────────────
                if (provider.roadmapState == LoadingState.success &&
                    provider.roadmapResult != null)
                  _buildRoadmap(context, provider.roadmapResult!),

                // ── Empty State ───────────────────────────────────
                if (provider.roadmapState == LoadingState.idle)
                  _buildEmptyState(),
              ],
            ),
          );
        },
      ),
    );
  }

  Widget _buildRoleSelector(BuildContext context, AnalysisProvider provider) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(14),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Text(
              'Select Your Target Role',
              style: TextStyle(fontWeight: FontWeight.w700, fontSize: 14),
            ),
            const SizedBox(height: 10),
            if (provider.roles.isEmpty)
              const LinearProgressIndicator()
            else
              DropdownButtonHideUnderline(
                child: DropdownButton<String>(
                  value: provider.selectedRole.isNotEmpty
                      ? provider.selectedRole
                      : null,
                  isExpanded: true,
                  hint: const Text('Select role'),
                  borderRadius: BorderRadius.circular(12),
                  items: provider.roles
                      .map((r) => DropdownMenuItem(
                          value: r,
                          child: Text(r,
                              style: const TextStyle(fontSize: 14))))
                      .toList(),
                  onChanged: (v) {
                    if (v != null) provider.setSelectedRole(v);
                  },
                ),
              ),
          ],
        ),
      ),
    );
  }

  Widget _buildRoadmap(BuildContext context, RoadmapResult roadmap) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Container(
          padding: const EdgeInsets.all(14),
          decoration: BoxDecoration(
            color: const Color(0xFFEEF2FF),
            borderRadius: BorderRadius.circular(12),
          ),
          child: Row(
            children: [
              const Icon(Icons.lightbulb_outline,
                  color: Color(0xFF4F46E5), size: 20),
              const SizedBox(width: 10),
              Expanded(
                child: Text(
                  'Learning roadmap for: ${roadmap.role}',
                  style: const TextStyle(
                    fontWeight: FontWeight.w600,
                    color: Color(0xFF3730A3),
                  ),
                ),
              ),
            ],
          ),
        ),
        const SizedBox(height: 16),
        ...roadmap.steps.asMap().entries.map((entry) {
          final index = entry.key;
          final step = entry.value;
          final isLast = index == roadmap.steps.length - 1;
          return _buildStepCard(step, isLast);
        }),
      ],
    );
  }

  Widget _buildStepCard(RoadmapStep step, bool isLast) {
    return IntrinsicHeight(
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          // ── Timeline line ─────────────────────────────────────
          Column(
            children: [
              Container(
                width: 36,
                height: 36,
                decoration: BoxDecoration(
                  color: const Color(0xFF4F46E5),
                  shape: BoxShape.circle,
                  boxShadow: [
                    BoxShadow(
                      color: const Color(0xFF4F46E5).withOpacity(0.3),
                      blurRadius: 8,
                      offset: const Offset(0, 2),
                    ),
                  ],
                ),
                child: Center(
                  child: Text(
                    '${step.stepNumber}',
                    style: const TextStyle(
                      color: Colors.white,
                      fontWeight: FontWeight.w700,
                      fontSize: 14,
                    ),
                  ),
                ),
              ),
              if (!isLast)
                Expanded(
                  child: Container(
                    width: 2,
                    color: const Color(0xFFE5E7EB),
                    margin: const EdgeInsets.symmetric(vertical: 4),
                  ),
                ),
            ],
          ),
          const SizedBox(width: 14),

          // ── Step content ──────────────────────────────────────
          Expanded(
            child: Padding(
              padding: EdgeInsets.only(bottom: isLast ? 0 : 20),
              child: Card(
                margin: EdgeInsets.zero,
                child: Padding(
                  padding: const EdgeInsets.all(16),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        step.title,
                        style: const TextStyle(
                          fontSize: 15,
                          fontWeight: FontWeight.w700,
                          color: Color(0xFF111827),
                        ),
                      ),
                      if (step.description.isNotEmpty) ...[
                        const SizedBox(height: 6),
                        Text(
                          step.description,
                          style: const TextStyle(
                            fontSize: 13,
                            color: Color(0xFF6B7280),
                          ),
                        ),
                      ],
                      const SizedBox(height: 10),
                      Wrap(
                        spacing: 6,
                        runSpacing: 6,
                        children: step.skills
                            .map((s) =>
                                SkillChip(label: s, type: ChipType.neutral))
                            .toList(),
                      ),
                      if (step.resourceName.isNotEmpty) ...[
                        const SizedBox(height: 12),
                        const Divider(height: 1),
                        const SizedBox(height: 10),
                        InkWell(
                          onTap: () => _launchUrl(step.resourceUrl),
                          borderRadius: BorderRadius.circular(8),
                          child: Container(
                            padding: const EdgeInsets.symmetric(
                                horizontal: 12, vertical: 8),
                            decoration: BoxDecoration(
                              color: const Color(0xFFF0FDF4),
                              borderRadius: BorderRadius.circular(8),
                              border: Border.all(
                                  color: const Color(0xFFBBF7D0)),
                            ),
                            child: Row(
                              mainAxisSize: MainAxisSize.min,
                              children: [
                                const Icon(Icons.play_circle_outline,
                                    size: 16,
                                    color: Color(0xFF16A34A)),
                                const SizedBox(width: 6),
                                Flexible(
                                  child: Text(
                                    step.resourceName,
                                    style: const TextStyle(
                                      fontSize: 12,
                                      color: Color(0xFF166534),
                                      fontWeight: FontWeight.w600,
                                    ),
                                  ),
                                ),
                                const SizedBox(width: 4),
                                const Icon(Icons.open_in_new,
                                    size: 12,
                                    color: Color(0xFF16A34A)),
                              ],
                            ),
                          ),
                        ),
                      ],
                    ],
                  ),
                ),
              ),
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildEmptyState() {
    return Center(
      child: Padding(
        padding: const EdgeInsets.symmetric(vertical: 60),
        child: Column(
          children: [
            Icon(Icons.map_outlined,
                size: 72, color: Colors.grey.shade300),
            const SizedBox(height: 16),
            Text(
              'Select a job role and tap\n"Generate Learning Roadmap"',
              textAlign: TextAlign.center,
              style: TextStyle(
                fontSize: 15,
                color: Colors.grey.shade500,
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildError(String error) {
    return Container(
      margin: const EdgeInsets.only(bottom: 16),
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: const Color(0xFFFEF2F2),
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: const Color(0xFFFCA5A5)),
      ),
      child: Row(
        children: [
          const Icon(Icons.error_outline, color: Color(0xFFDC2626)),
          const SizedBox(width: 10),
          Expanded(
              child: Text(error,
                  style: const TextStyle(color: Color(0xFF991B1B)))),
        ],
      ),
    );
  }

  Future<void> _launchUrl(String url) async {
    final uri = Uri.tryParse(url);
    if (uri != null && await canLaunchUrl(uri)) {
      await launchUrl(uri, mode: LaunchMode.externalApplication);
    }
  }
}
